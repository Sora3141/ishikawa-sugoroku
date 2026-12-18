#!/usr/bin/env python3
"""曲・ジングル・効果音を作って、audio/ に書き出す（音は出さない。ファイルにだけ書く）。

使い方（リポジトリの根から）
    python3 tools/sound/build.py                 全部
    python3 tools/sound/build.py spring title    名前を選ぶ（bgm・jingle・sfx のどれでも）
    python3 tools/sound/build.py --wav spring    m4a にせず、途中の WAV だけ（確かめ用。WAV_DIR に置く）

流れ：楽譜（songs/*.py）→ パートごとに楽器で鳴らす → 役ごとの大きさにそろえる → EQ・コンプ・左右・残響 → 輪にする（余韻を頭へ）
      → 全体の仕上げ（ゆるいコンプ・リミッター・ラウドネス）→ AAC（m4a）→ audio/manifest.json
"""
import os
import sys
import hashlib
import json
import math
import time
import random
import importlib
import subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from audio_io import SR, write_wav, CACHE   # noqa: E402
import fx   # noqa: E402
from instruments import lib   # noqa: E402
import midi   # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'audio')
WAV_DIR = os.environ.get('WAV_DIR', os.path.join(CACHE, 'wav'))
os.makedirs(WAV_DIR, exist_ok=True)

# 役ごとの大きさ（主旋律を 0 として、ラウドネスの差 dB）
ROLE_DB = {'lead': 0, 'lead2': -4, 'counter': -5, 'bass': -4, 'comp': -8, 'pad': -11, 'arp': -9, 'drums': -3, 'perc': -11, 'fx': -9, 'solo': 0}
# 役ごとの残響の送り（hall・room）と左右
ROLE_SEND = {'lead': (.16, 0), 'lead2': (.2, 0), 'counter': (.2, 0), 'bass': (.02, 0), 'comp': (.14, .05), 'pad': (.3, 0), 'arp': (.24, 0),
             'drums': (.05, .14), 'perc': (.12, .12), 'fx': (.3, 0), 'solo': (.16, 0)}
# 楽器ごとの EQ（濁りをとる・輪郭を出す）
INST_EQ = {
    'piano': [('hp', 50), ('peak', 280, 1.0, -1.5), ('high', 3200, .7, 2.5)],
    'strings': [('hp', 80), ('peak', 320, 1.0, -2.0), ('high', 4500, .7, 2.5)],
    'flute': [('hp', 220), ('peak', 1000, 1.2, -2.0), ('high', 3200, .7, 4.0)],
    'clarinet': [('hp', 130), ('peak', 1000, 1.2, -1.5), ('high', 3000, .7, 3.0)],
    'sax': [('hp', 140), ('peak', 600, 1.0, -1.0), ('high', 3500, .7, 2.0)],
    'trumpets': [('hp', 140), ('peak', 1300, 1.0, 1.0), ('high', 4000, .7, 1.5)],
    'brass': [('hp', 90), ('peak', 350, 1.0, -1.5)],
    'horns': [('hp', 70), ('peak', 380, 1.0, -1.5)],
    'horn': [('hp', 70), ('peak', 380, 1.0, -1.0)],
    'trombones': [('hp', 50), ('peak', 300, 1.0, -1.0)],
    'tuba': [('hp', 30), ('lp', 5000, .7)],
    'upright': [('hp', 35), ('peak', 900, 1.2, 2.0), ('lp', 7000, .7)],
    'ebass': [('hp', 35), ('peak', 800, 1.2, 1.5), ('lp', 6000, .7)],
    'guitar': [('hp', 90), ('peak', 220, 1.0, -2.0), ('high', 6000, .7, 1.0)],
    'nylon': [('hp', 90), ('peak', 220, 1.0, -2.0)],
    'kit': [('hp', 30), ('peak', 60, 1.0, 1.5), ('peak', 420, 1.0, -2.0), ('high', 9000, .7, -2.5)],
    'celesta': [('hp', 300)], 'glock': [('hp', 400)], 'musicbox': [('hp', 300)], 'vibes': [('hp', 150)], 'marimba': [('hp', 120)],
    'harp': [('hp', 70)], 'cello': [('hp', 45), ('peak', 300, 1.0, -1.5)], 'contrabass': [('hp', 28), ('lp', 4000, .7)], 'pizz': [('hp', 80)], 'koto': [('hp', 120)], 'bellpad': [('hp', 200)],
    'brightpad': [('hp', 150), ('lp', 9000, .7)], 'skypad': [('hp', 150), ('lp', 9000, .7)], 'choir': [('hp', 150)], 'oohs': [('hp', 150)],
}
DEFAULT_PAN = {'bass': 0, 'drums': 0, 'lead': 0}


def _modules():
    """songs/ の楽譜を全部読む（書きかけで読めないものは飛ばして知らせる。ほかの曲の書き出しを止めない）"""
    for f in sorted(os.listdir(os.path.join(HERE, 'songs'))):
        if not f.endswith('.py') or f.startswith('_'):
            continue
        try:
            yield importlib.import_module('songs.' + f[:-3])
        except Exception as e:   # noqa: BLE001
            print(f'（songs/{f} が読めないので飛ばす：{type(e).__name__}: {e}）', file=sys.stderr)


def load_song(name):
    """名前の曲を探す。songs/<名前>.py があればそれ（読めなければそのエラーを出す）、なければ全部の中から。
    BGM とジングルで同じ名前があるときは、SONGS の名前を 'jingle/storm' のように種類つきにする（書き出す名前は / の後ろ）"""
    if '/' not in name and os.path.exists(os.path.join(HERE, 'songs', name + '.py')):
        mod = importlib.import_module('songs.' + name)
        if name in getattr(mod, 'SONGS', {}):
            return mod.SONGS[name]
    for mod in _modules():
        if name in getattr(mod, 'SONGS', {}):
            return mod.SONGS[name]
    raise KeyError(name)


def all_names():
    out = {}
    for mod in _modules():
        for n, (kind, _) in getattr(mod, 'SONGS', {}).items():
            out[n] = kind
    return out


# ---------- 1曲を音にする ----------
_insts = {}


def inst(name):
    if name not in _insts:
        _insts[name] = lib()[name]()
    return _insts[name]


def mix_segment(parts, seconds, mixconf, bpm, gains=None):
    """パートの音符を鳴らして混ぜる（残響まで）。gains を渡せばその大きさで（前奏は本編と同じにする）"""
    N = int(seconds * SR)
    rnd = random.Random(7)
    REF = -20.0
    bus = np.zeros((N, 2), np.float32)
    sends = {'hall': np.zeros((N, 2), np.float32), 'room': np.zeros((N, 2), np.float32), 'delay': np.zeros((N, 2), np.float32)}
    gains = dict(gains or {})
    levels = []
    for p, evs in parts:
        if not evs:
            continue
        y = inst(p['inst']).render(evs, seconds, rnd)[:N]
        if len(y) < N:
            y = np.pad(y, ((0, N - len(y)), (0, 0)))
        m = p['mix']
        y = fx.eq(y, INST_EQ.get(p['inst'], []) + m.get('eq', []))
        target = REF + ROLE_DB.get(p['role'], -6) + m.get('db', 0)
        if p['name'] not in gains:
            l = fx.lufs(y)
            if l < -90:
                continue
            gains[p['name']] = target - l
            levels.append((p['name'], p['inst'], round(l, 1), round(gains[p['name']], 1)))
        y = y * fx.db(gains[p['name']])
        if p['role'] == 'bass' or m.get('comp'):
            c = m.get('comp', (3.0, 2.0))   # (比, しきい値を目安の大きさより何 dB 上に)
            y = fx.comp(y, thr=target + c[1], ratio=c[0], attack=.008, release=.12)
        if p['inst'] == 'kit':
            y = fx.comp(y, thr=target + 3, ratio=2.5, attack=.02, release=.15, makeup=1.0)
        y = fx.pan(y, m.get('pan', DEFAULT_PAN.get(p['role'], 0)), m.get('width', 1.0))
        hs, rs = m.get('send', ROLE_SEND.get(p['role'], (.15, 0)))
        sends['hall'] += y * hs
        sends['room'] += y * rs
        if m.get('delay'):
            sends['delay'] += y * m['delay']
        bus += y
    hall = mixconf.get('hall', dict(rt=2.1, pre=.024, damp=.55, er=.3, bright=.9))
    room = mixconf.get('room', dict(rt=.75, pre=.006, size=.5, damp=.4, er=.5, bright=1.0))
    if np.abs(sends['hall']).max() > 0:
        bus += fx.reverb(sends['hall'], fx.make_ir(**hall)) * fx.db(mixconf.get('hall_db', 0))
    if np.abs(sends['room']).max() > 0:
        bus += fx.reverb(sends['room'], fx.make_ir(**room), hp=120, lp=11000)
    if np.abs(sends['delay']).max() > 0:
        bus += fx.delay(sends['delay'], **mixconf.get('delay', dict(time=60 / bpm * .75, fb=.3)))
    return bus, gains, levels


def render_sfx(name, maker, wav_only=False):
    """効果音：作った音を、いちばん大きい瞬間のラウドネスでそろえ、ピークを抑えて書き出す"""
    t0 = time.time()
    r = maker()
    y = fx.eq(r['y'], [('hp', 30, .7)])
    for _ in range(2):
        y = y * fx.db(r['loud'] - fx.loud_max(y))
        y = fx.limiter(y, -1.0, look=.002, release=.05)
    y = trim_tail(y, -62)
    stats = dict(sec=round(len(y) / SR, 3), loud=round(fx.loud_max(y), 1), tp=round(fx.true_peak_db(y), 1))
    wav = os.path.join(WAV_DIR, f'sfx-{name}.wav')
    write_wav(wav, y)
    res = dict(stats=stats, wav=wav, levels=[], secs=round(time.time() - t0, 1))
    if not wav_only:
        e = export(name, 'sfx', wav, stats)
        for k in ('rate', 'alt'):
            if r.get(k):
                e[k] = r[k]
        res['entry'] = e
    return res


def render(name, kind, maker, wav_only=False):
    if kind == 'sfx':
        return render_sfx(name, maker, wav_only)
    t0 = time.time()
    spec = maker().build()
    total, loop_sec, loop_beat, tail = spec['seconds'], spec['loop_sec'], spec['loop_beat'], spec['tail']
    mixconf, bpm = spec['mixconf'], spec['bpm']
    if kind == 'bgm':
        # 本編（輪）と前奏を別々に鳴らす。本編は、頭より少し早い音（前ノリ・ずらし）を終わりへ、終わりの余韻を頭へ折りたたむ
        P = .3
        body_parts = [(p, [dict(e, t=e['t'] - loop_sec + P) for e in p['events'] if e['b'] >= loop_beat - 1e-6]) for p in spec['parts']]
        intro_parts = [(p, [e for e in p['events'] if e['b'] < loop_beat - 1e-6]) for p in spec['parts']]
        Bsec = total - loop_sec
        bmix, gains, levels = mix_segment(body_parts, P + Bsec + tail, mixconf, bpm)
        Ps, B, A = int(P * SR), int(Bsec * SR), int(loop_sec * SR)
        body = bmix[Ps:Ps + B].copy()
        body[B - Ps:] += bmix[:Ps]
        rest = bmix[Ps + B:]
        k = 0
        while k < len(rest):
            n = min(B, len(rest) - k)
            body[:n] += rest[k:k + n]
            k += n
        if A > 0:
            imix, _, lv2 = mix_segment(intro_parts, loop_sec + tail, mixconf, bpm, gains)
            levels += lv2
            intro = imix[:A].copy()
            # 前奏の終わり 30ミリ秒で、本編の終わり（輪の頭の直前の音）へなめらかに移る → 前奏→本編もつながる
            X = min(A, int(.03 * SR))
            w = np.linspace(0, 1, X)[:, None] ** 2
            intro[-X:] = intro[-X:] * (1 - w) + body[-X:] * w
        else:
            intro = np.zeros((0, 2), np.float32)
        # 仕上げは「前奏＋本編＋本編」に通して、2回目の本編を使う（コンプの状態がつなぎ目でそろう）
        y = master(np.concatenate([intro, body, body]), kind, mixconf)
        out = np.concatenate([y[:A], y[A + B:]])
    else:
        bus, gains, levels = mix_segment([(p, p['events']) for p in spec['parts']], total + tail, mixconf, bpm)
        out = master(bus, kind, mixconf)
        # 最後の音のあとは keep 秒だけ残響を残し、後ろ 7 割でなめらかに消す（ジングルのあいだ BGM を下げているので、長すぎないように）
        keep = mixconf.get('keep', 1.2)
        end = min(len(out), int((total + keep) * SR))
        out = out[:end].copy()
        f = int(keep * .7 * SR)
        out[end - f:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, f)))[:, None]
        out = trim_tail(out)
        A = 0
    stats = dict(sec=round(len(out) / SR, 3), lufs=round(fx.lufs(out), 1), tp=round(fx.true_peak_db(out), 1))
    if kind == 'jingle':
        stats['duck'] = round(min(len(out) / SR, total + .3), 3)
    if kind == 'bgm':
        stats['loopStart'] = round(A / SR, 4)
        stats['seam'] = seam_score(out, A)
    wav = os.path.join(WAV_DIR, f'{kind}-{name}.wav')
    write_wav(wav, out)
    res = dict(stats=stats, wav=wav, levels=levels, secs=round(time.time() - t0, 1))
    if not wav_only:
        res['entry'] = export(name, kind, wav, stats)
        os.makedirs(os.path.join(OUT, 'midi'), exist_ok=True)
        midi.write(os.path.join(OUT, 'midi', f'{kind}-{name}.mid'), spec)   # GarageBand で開ける楽譜
    return res


def seam_score(x, a):
    """つなぎ目（終わり→輪の頭）の段差が、ふだんのとなりどうしの差の何倍か（1 前後ならなめらか）"""
    d = np.abs(np.diff(x, axis=0)).max(axis=1)
    typ = np.percentile(d, 99) + 1e-9
    j = np.abs(x[a] - x[-1]).max()
    return round(float(j / typ), 2)


TARGET = {'bgm': -16.0, 'jingle': -14.0}


def master(x, kind, mixconf):
    x = fx.eq(x, [('hp', 24, .7)] + mixconf.get('master_eq', []))
    # 帯ごとの配り方を目安に寄せる（ジングルは楽器が少ない曲もあるので弱めに）
    amount = mixconf.get('tonal_amount', .7 if kind == 'bgm' else .35)
    if amount > 0:
        x, _ = fx.tonal_match(x, mixconf.get('tonal_target'), amount=amount)
    l = fx.lufs(x)
    x = fx.comp(x, thr=l + 5, ratio=1.8, attack=.03, release=.3, knee=8)
    tgt = mixconf.get('lufs', TARGET.get(kind, -16))
    for _ in range(2):   # リミッターで少し下がるので2回
        x = x * fx.db(tgt - fx.lufs(x))
        x = fx.limiter(x, -1.5)   # AAC にすると少しはみ出すので、-1.5 dB の余裕
    return x


def trim_tail(x, floor=-60):
    pk = np.abs(x).max()
    thr = max(1e-5, pk * fx.db(floor))
    idx = np.where(np.abs(x).max(axis=1) > thr)[0]
    end = (idx[-1] + int(.05 * SR)) if len(idx) else len(x)
    x = x[:min(len(x), end)].copy()
    f = min(len(x), int(.03 * SR))
    x[-f:] *= np.linspace(1, 0, f)[:, None]
    return x


def export(name, kind, wav, stats):
    d = os.path.join(OUT, kind)
    os.makedirs(d, exist_ok=True)
    m4a = os.path.join(d, f'{name}.m4a')
    br = {'bgm': '128000', 'jingle': '128000', 'sfx': '96000'}[kind]
    subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', br, '-q', '127', wav, m4a], check=True)
    e = dict(file=f'audio/{kind}/{name}.m4a', sec=stats['sec'])
    if kind == 'bgm':
        e['loop'] = True
        e['loopStart'] = stats['loopStart']
    if kind == 'jingle':
        e['duck'] = stats['duck']   # ここまで BGM を下げる（そのあとの残響のあいだに戻しはじめる）
    return e


NAME = {
    'bgm': dict(title='タイトル', spring='春', summer='夏', autumn='秋', winter='冬', imp='ふぶき小僧が付いているとき', storm='大ふぶき', roulette='目的地ルーレット',
                kessan='決算', final='最終結果', express='急行の旅（のと急行・かが特急・白山号）', liner='流星の旅（金箔ライナー・九谷流星号）', sea='船の航路'),
    'jingle': dict(opening='出発式', dest='目的地が決まった', goal='目的地に着いた', plus='プラス駅', minus='マイナス駅', lucky='当たり・うれしい', miss='はずれ', mono='独占',
                   impAppear='ふぶき小僧の登場', storm='大ふぶきの登場', newyear='新年', event='臨時収入', win='勝利（1位）'),
    'sfx': dict(ui='ボタン', tick='カチ（目盛り）', flap='発車標のめくれ', dice='サイコロが転がる（1）', dice2='サイコロが転がる（2）', dice3='サイコロが転がる（3）',
                dice4='サイコロが転がる（4）', dice5='サイコロが転がる（5）', dice6='サイコロが転がる（6）', diceStop='サイコロが止まる', step='線路のつなぎ目',
                roll='ルーレットの目盛り', cymbal='シンバル', coin='お金', lose='お金が減る', card='カード', buy='買う', start='はじめ', snow='雪', wind='風',
                whoosh='ひゅっ', pop='ぽん'),
}
OLD = os.path.join(HERE, 'old')   # 作り直す前の音（くらべる用。git の HEAD から取り出す。コミットしない）


def keep_old(kind, name):
    """作り直す前の音を、くらべる用に取っておく（まだなければ git の HEAD から）"""
    os.makedirs(OLD, exist_ok=True)
    dst = os.path.join(OLD, f'{kind}-{name}.m4a')
    if not os.path.exists(dst):
        r = subprocess.run(['git', 'show', f'HEAD:audio/{kind}/{name}.m4a'], cwd=ROOT, capture_output=True)
        if r.returncode == 0:
            open(dst, 'wb').write(r.stdout)
    return os.path.exists(dst)


def write_audition(man):
    """試聴ページ（tools/audition.html）。音を出すのはページを開いた人がボタンを押したときだけ"""
    new = {(k, n.split('/')[-1]) for n, k in all_names().items()}
    TITLE = {'bgm': 'BGM（前奏は1回、そのあと輪になる）', 'jingle': 'ジングル（1回だけ）', 'sfx': '効果音'}
    rows = []
    for kind in ('bgm', 'jingle', 'sfx'):
        rows.append(f'<h2>{TITLE[kind]}</h2>')
        for n, e in man.get(kind, {}).items():
            old = f'sound/old/{kind}-{n}.m4a' if (kind, n) in new and os.path.exists(os.path.join(OLD, f'{kind}-{n}.m4a')) else ''
            info = f"{e['sec']}秒" + (f"・前奏 {e['loopStart']}秒" if e.get('loopStart') else '')
            tag = '<i>新</i>' if (kind, n) in new else '<i class="o">前のまま</i>'
            btn = f'<button data-f="../{e["file"]}" data-l="{e.get("loopStart", 0)}" data-loop="{1 if kind == "bgm" else 0}">▶</button>'
            if kind == 'bgm':
                btn += f'<button data-f="../{e["file"]}" data-l="{e.get("loopStart", 0)}" data-loop="1" data-seam="1" title="輪のつなぎ目の6秒前から">つなぎ目</button>'
            if old:
                btn += f'<button class="o" data-f="{old}" data-l="0" data-loop="{1 if kind == "bgm" else 0}">前の音</button>'
            rows.append(f'<div class="r">{tag}<b>{NAME[kind].get(n, n)}</b><small>{kind}/{n}・{info}</small>{btn}</div>')
    html = """<!doctype html><meta charset="utf-8"><title>音の試聴</title>
<style>body{font:15px/1.6 system-ui,sans-serif;max-width:820px;margin:24px auto;padding:0 16px}h2{margin:28px 0 6px;border-bottom:1px solid #ccc}
.r{display:flex;align-items:center;gap:8px;padding:3px 0}.r b{width:15em}.r small{color:#888;width:15em}i{font-style:normal;font-size:12px;background:#2a7;color:#fff;border-radius:4px;padding:0 5px}
i.o{background:#aaa}button{font:inherit;padding:2px 10px;border-radius:6px;border:1px solid #bbb;background:#fafafa;cursor:pointer}button.o{color:#777}button.on{background:#ffe08a}
#bar{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:1px solid #eee}</style>
<h1>音の試聴</h1><p>tools/sound/build.py が書いたもの。「新」が作り直した音、「前の音」が作り直す前の音。BGM は前奏を1回鳴らしたあと、ゲームと同じように輪になる。「つなぎ目」は輪の終わりの6秒前から鳴らす（つなぎ目がなめらかか聴く用）。</p>
<div id="bar"><button id="stop">■ 止める</button> 音量 <input id="vol" type="range" min="0" max="1" step=".05" value=".7"> <span id="now"></span></div>
ROWS
<script>
let ctx, src, gain; const bufs = {};
async function load(f) { if (!bufs[f]) bufs[f] = fetch(f).then(r => r.arrayBuffer()).then(a => ctx.decodeAudioData(a)); return bufs[f]; }
function stop() { try { src && src.stop(); } catch (e) {} src = null; document.querySelectorAll('button.on').forEach(b => b.classList.remove('on')); now.textContent = ''; }
document.addEventListener('click', async ev => {
  const b = ev.target.closest('button[data-f]'); if (!b) return;
  ctx = ctx || new AudioContext(); gain = gain || ctx.createGain(); gain.connect(ctx.destination); gain.gain.value = +vol.value;
  stop(); b.classList.add('on'); const buf = await load(b.dataset.f);
  src = ctx.createBufferSource(); src.buffer = buf; src.connect(gain);
  if (b.dataset.loop === '1') { src.loop = true; src.loopStart = +b.dataset.l; src.loopEnd = buf.duration; }
  const at = b.dataset.seam ? Math.max(0, buf.duration - 6) : 0; src.start(0, at);
  now.textContent = b.closest('.r').querySelector('b').textContent + '（' + buf.duration.toFixed(2) + '秒）';
  src.onended = () => b.classList.remove('on');
});
document.getElementById('stop').onclick = stop; vol.oninput = () => gain && (gain.gain.value = +vol.value);
</script>
""".replace('ROWS', '\n'.join(rows))
    open(os.path.join(ROOT, 'tools', 'audition.html'), 'w').write(html)


def stamp(man):
    """どのファイルにも中身の印（v）を付ける。ゲームは ?v= を付けて読むので、作り直したファイルを前のものとまちがえない"""
    for kind in man.values():
        for e in kind.values():
            f = os.path.join(ROOT, e['file'])
            if os.path.exists(f):
                e['v'] = hashlib.md5(open(f, 'rb').read()).hexdigest()[:8]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    wav_only = '--wav' in sys.argv
    names = all_names()
    todo = [] if '--stamp' in sys.argv else args or list(names)   # --stamp：作り直さずに、一覧の印だけ付けなおす
    man_path = os.path.join(OUT, 'manifest.json')
    man = json.load(open(man_path)) if os.path.exists(man_path) else {}
    for n in todo:
        if n not in names:
            print('そんな名前はない:', n)
            continue
        kind, maker = load_song(n)
        out = n.split('/')[-1]
        if not wav_only:
            keep_old(kind, out)
        r = render(out, kind, maker, wav_only)
        print(f"{kind}/{out}: {r['stats']}  {r['secs']}秒かかった")
        for lv in r['levels']:
            print('   ', lv)
        if not wav_only:
            man.setdefault(kind, {})[out] = r['entry']
    if not wav_only:
        stamp(man)
        json.dump(man, open(man_path, 'w'), ensure_ascii=False, indent=1)
        open(man_path, 'a').write('\n')
        write_audition(man)


if __name__ == '__main__':
    main()
