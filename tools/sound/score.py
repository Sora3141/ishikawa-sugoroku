"""曲を書くための仕組み（楽譜の書き方と、伴奏・ベース・ドラムの型から音符を作る道具）。

■ 曲の組み立て
    s = Song('spring', bpm=104, meter=4)               # meter：1小節の拍数（4 か 3）
    s.sec('A', 'G | Em7 | Cmaj7 | D:2 D7:2')            # 区間と和音（1小節ずつ。:2 などで長さ）
    s.form('intro', 'A', 'B', 'A#2', loop='A')          # 並び。'A#2' は A の和音で中身を変えた2回目。loop から先が輪になる
    p = s.part('lead', 'flute', role='lead', pan=.1)    # パート（楽器・役・左右）
    p.write('A', 'mf d5:4 b4:8 d5 e5:4. g5:8 | ...')    # 自分で書く（'A#2' と書けば2回目だけ）
    s.part('bass', 'upright', role='bass').gen(['A', 'B'], bass('R..5 R.A.'))  # 型から作る

■ 音符の書き方（空白で区切る。| は小節線で、長さが合っているか確かめる）
    e5 c#4 bb3        高さ（オクターブつき。c4 がまん中のド）  r = 休み
    :1 :2 :4 :8 :16   長さ（全・2分・4分・8分・16分）。:4. は付点。書かなければ前と同じ長さ
    [c5:8 d5 e5]      3連符（中の長さの 2/3 になる）
    ~                 次の同じ高さの音とつなぐ（タイ）   例：g5:2~ g5:8
    >  ^  '  _  =     アクセント・マルカート・スタッカート・テヌート・次の音へなめらかに（スラー）。音の前でも後ろでも（^c5:4 = c5:4^）
    (f5)g5:4          装飾音（g5 の頭に短く f5）
    pp p mp mf f ff   強さ（このあとの音すべて）   <  >  次の強さの記号まで、だんだん強く・弱く
    b:+2              ベンド（音の後半で半音2つ上げる。-1 なら下げる）

■ 和音の書き方：C Cm C7 Cmaj7 Cm7 C6 Cm6 C9 Cadd9 Csus4 Csus2 C7sus4 Cdim Cdim7 Cm7b5 Caug C7b9 C69、/E で最低音、N は和音なし
"""
import math
import random
import re
import zlib

NOTE = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
DYN = {'ppp': 30, 'pp': 42, 'p': 56, 'mp': 70, 'mf': 84, 'f': 98, 'ff': 112, 'fff': 122}
QUAL = {
    '': [0, 4, 7], 'm': [0, 3, 7], '7': [0, 4, 7, 10], 'maj7': [0, 4, 7, 11], 'M7': [0, 4, 7, 11], 'm7': [0, 3, 7, 10],
    'mM7': [0, 3, 7, 11], '6': [0, 4, 7, 9], 'm6': [0, 3, 7, 9], '9': [0, 4, 7, 10, 14], 'maj9': [0, 4, 7, 11, 14],
    'm9': [0, 3, 7, 10, 14], 'add9': [0, 4, 7, 14], 'madd9': [0, 3, 7, 14], 'sus4': [0, 5, 7], 'sus2': [0, 2, 7],
    '7sus4': [0, 5, 7, 10], 'dim': [0, 3, 6], 'dim7': [0, 3, 6, 9], 'm7b5': [0, 3, 6, 10], 'aug': [0, 4, 8],
    '7b9': [0, 4, 7, 10, 13], '69': [0, 4, 7, 9, 14], '7#9': [0, 4, 7, 10, 15], 'aug7': [0, 4, 8, 10], 'm11': [0, 3, 7, 10, 17],
}


class ScoreError(Exception):
    pass


def pitch(tok):
    m = re.fullmatch(r'([a-g])(#|b)?(-?\d)', tok)
    if not m:
        raise ScoreError(f'高さが読めない: {tok}')
    return 12 * (int(m.group(3)) + 1) + NOTE[m.group(1)] + (1 if m.group(2) == '#' else -1 if m.group(2) == 'b' else 0)


def chord(sym):
    if sym == 'N':
        return None
    m = re.fullmatch(r'([A-G])(#|b)?([^/]*)(?:/([A-G])(#|b)?)?', sym)
    if not m or m.group(3) not in QUAL:
        raise ScoreError(f'和音が読めない: {sym}')
    root = NOTE[m.group(1).lower()] + (1 if m.group(2) == '#' else -1 if m.group(2) == 'b' else 0)
    bass = root if not m.group(4) else NOTE[m.group(4).lower()] + (1 if m.group(5) == '#' else -1 if m.group(5) == 'b' else 0)
    iv = QUAL[m.group(3)]
    return dict(sym=sym, root=root % 12, bass=bass % 12, iv=iv, pcs=sorted(set((root + i) % 12 for i in iv)),
                third=(root + iv[1]) % 12 if len(iv) > 1 else None, fifth=(root + 7) % 12 if 7 in iv else (root + iv[2]) % 12 if len(iv) > 2 else None,
                seventh=next(((root + i) % 12 for i in iv if i in (9, 10, 11) and len(iv) > 3), None))


def dur(tok):
    m = re.fullmatch(r'(1|2|4|8|16|32)(\.{0,2})', tok)
    if not m:
        raise ScoreError(f'長さが読めない: :{tok}')
    d = 4 / int(m.group(1))
    return d * (1.5 if m.group(2) == '.' else 1.75 if m.group(2) == '..' else 1)


def parse_notes(text, bar_beats, where=''):
    """文字の楽譜 → [{b（拍）, d（拍）, m, v, acc, art, legato, grace, bend}]。長さは拍（4分音符=1）"""
    out, b, d, vel, hair = [], 0.0, 1.0, DYN['mf'], None
    tie_next, slur_next, bar_start, bar_no, tup = False, False, 0.0, 1, 1.0
    marks = []   # (拍, 強さ) … < > の線をあとで引く
    toks = text.replace('|', ' | ').replace('[', ' [ ').replace(']', ' ] ').split()
    for tok in toks:
        if tok == '|':
            if abs((b - bar_start) - bar_beats) > 1e-6:
                raise ScoreError(f'{where} {bar_no}小節目の長さが {b - bar_start:g} 拍（{bar_beats} 拍のはず）')
            bar_start, bar_no = b, bar_no + 1
            continue
        if tok == '[':
            tup = 2 / 3
            continue
        if tok == ']':
            tup = 1.0
            continue
        if tok in DYN:
            vel = DYN[tok]
            marks.append((b, vel, 'set'))
            continue
        if tok in ('<', '>'):
            marks.append((b, vel, tok))
            continue
        m = re.fullmatch(r"([>^'_]*)(?:\(([a-g][#b]?-?\d)\))?([a-g][#b]?-?\d|r)(?::([0-9.]+))?([>^'_=~]*)(?:b:([+-]\d+(?:\.\d+)?))?", tok)
        if not m:
            raise ScoreError(f'{where} 読めない記号: {tok}')
        pre, grace, p, dd, arts, bend = m.groups()
        arts = pre + arts   # 記号は音の前でも後ろでもよい（^bb4:8 も bb4:8^ も同じ）
        if dd:
            d = dur(dd)
        length = d * tup
        if p == 'r':
            b += length
            tie_next = slur_next = False
            continue
        mm = pitch(p)
        if tie_next and out and out[-1]['m'] == mm and abs(out[-1]['b'] + out[-1]['d'] - b) < 1e-6:
            out[-1]['d'] += length
            tie_next = '~' in arts
            b += length
            continue
        n = dict(b=b, d=length, m=mm, v=vel, acc=0, art='sus', legato=slur_next, grace=pitch(grace) if grace else None,
                 bend=(0.5, float(bend)) if bend else None, gate=None)
        if '>' in arts:
            n['acc'] = 14
        if '^' in arts:
            n['acc'] = 20
            n['gate'] = .7
        if "'" in arts:
            n['art'] = 'stac'
            n['gate'] = .45
        if '_' in arts:
            n['gate'] = 1.0
        slur_next = '=' in arts
        tie_next = '~' in arts
        out.append(n)
        b += length
    if abs((b - bar_start) - bar_beats) > 1e-6 and abs(b - bar_start) > 1e-6:
        raise ScoreError(f'{where} {bar_no}小節目（最後）の長さが {b - bar_start:g} 拍（{bar_beats} 拍のはず）')
    # < > ：次の強さの記号までの音の強さを線でつなぐ
    for k, (mb, mv, kind) in enumerate(marks):
        if kind in ('<', '>'):
            nxt = next(((b2, v2) for b2, v2, k2 in marks[k + 1:] if k2 == 'set'), None)
            target = nxt[1] if nxt else mv + (14 if kind == '<' else -14)
            end = nxt[0] if nxt else b
            for n in out:
                if mb <= n['b'] < end:
                    n['v'] = mv + (target - mv) * (n['b'] - mb) / max(1e-6, end - mb)
    return out, b


def parse_chords(text, bar_beats, where=''):
    """'C | Am:2 F:2 | G7' → [(拍, 長さ, 和音)]"""
    out, b, bar_start, bar_no = [], 0.0, 0.0, 1
    toks = text.replace('|', ' | ').split()
    for tok in toks:
        if tok == '|':
            if abs((b - bar_start) - bar_beats) > 1e-6:
                raise ScoreError(f'{where} 和音の {bar_no}小節目の長さが {b - bar_start:g} 拍')
            bar_start, bar_no = b, bar_no + 1
            continue
        sym, _, dd = tok.partition(':')
        d = dur(dd) if dd else bar_beats
        out.append((b, d, chord(sym)))
        b += d
    if abs((b - bar_start) - bar_beats) > 1e-6:
        raise ScoreError(f'{where} 和音の最後の小節の長さが {b - bar_start:g} 拍')
    return out, b


# ---------- 曲 ----------
class Song:
    def __init__(self, name, bpm, meter=4, swing=0.0, seed=1):
        self.name, self.bpm, self.meter, self.swing = name, bpm, meter, swing
        self.secs, self.parts, self.order, self.loop_at = {}, [], [], 0
        self.rnd = random.Random(seed)
        self.mix = {}
        self.tail = 3.0
        self.tempo_end = None   # ジングルの終わりのリタルダンド：(何拍目から, 最後の速さの割合)

    def sec(self, name, chords, bars=None):
        ch, beats = parse_chords(chords, self.meter, where=f'{self.name}/{name}')
        if bars and abs(beats - bars * self.meter) > 1e-6:
            raise ScoreError(f'{self.name}/{name} の和音が {beats / self.meter:g} 小節（{bars} のはず）')
        self.secs[name] = dict(chords=ch, beats=beats)
        return self

    def form(self, *names, loop=None):
        self.order = list(names)
        for n in names:
            if n.split('#')[0] not in self.secs:
                raise ScoreError(f'{self.name}: 区間 {n} の和音がない')
        self.loop_at = names.index(loop) if loop else 0
        return self

    def part(self, name, inst, role='lead', **mix):
        p = Part(self, name, inst, role, mix)
        self.parts.append(p)
        return p

    # 並びの中の区間の始まり（拍）
    def layout(self):
        t, out = 0.0, []
        for n in self.order:
            base = n.split('#')[0]
            out.append(dict(name=n, base=base, start=t, beats=self.secs[base]['beats'], chords=self.secs[base]['chords']))
            t += self.secs[base]['beats']
        return out, t

    def beat_sec(self, b):
        """拍 → 秒（終わりのリタルダンドも考える）"""
        spb = 60 / self.bpm
        if not self.tempo_end or b <= self.tempo_end[0]:
            return b * spb
        b0, r = self.tempo_end
        _, total = self.layout()
        # b0 から最後まで、速さが 1 → r に直線で落ちる（秒は積分）
        L = max(1e-6, total - b0)
        x = min(b, total) - b0
        k = (r - 1) / L
        sec = b0 * spb + spb * (math.log(1 + k * x) / k if abs(k) > 1e-9 else x)
        if b > total:
            sec += (b - total) * spb / r
        return sec

    def chord_at(self, beat):
        lay, _ = self.layout()
        for s in lay:
            if s['start'] <= beat < s['start'] + s['beats'] + 1e-9:
                for cb, cd, c in s['chords']:
                    if s['start'] + cb <= beat + 1e-9 < s['start'] + cb + cd:
                        return c
        return None

    def build(self):
        """全パートの音符を秒にして返す：[{name, inst, role, mix, notes|hits}]、と長さの情報"""
        lay, total = self.layout()
        loop_beat = lay[self.loop_at]['start'] if lay else 0
        res = []
        for p in self.parts:
            evs = p.events(lay)
            res.append(dict(name=p.name, inst=p.inst, role=p.role, mix=p.mix, kind=p.kind, events=evs))
        return dict(parts=res, beats=total, loop_beat=loop_beat, seconds=self.beat_sec(total), loop_sec=self.beat_sec(loop_beat),
                    bpm=self.bpm, meter=self.meter, tail=self.tail, mixconf=self.mix)


class Part:
    def __init__(self, song, name, inst, role, mix):
        self.song, self.name, self.inst, self.role = song, name, inst, role
        self.mix = dict(mix)
        self.kind = 'drums' if inst == 'kit' else 'notes'
        self.content = {}   # 区間名 → ('text', 文字) | ('gen', 関数)
        self.human = mix.pop('human', (6, 6) if role != 'drums' else (3, 5))   # (タイミングのばらつき ms, 強さのばらつき)
        self.gate = mix.pop('gate', .92)
        self.octave = mix.pop('octave', 0)
        self.vel = mix.pop('vel', 0)   # 強さの全体のずらし

    def write(self, secs, text):
        for s in ([secs] if isinstance(secs, str) else secs):
            self.content[s] = ('text', text)
        return self

    def gen(self, secs, fn):
        for s in ([secs] if isinstance(secs, str) else secs):
            self.content[s] = ('gen', fn)
        return self

    def rest(self, secs):
        for s in ([secs] if isinstance(secs, str) else secs):
            self.content[s] = ('rest', None)
        return self

    def events(self, lay):
        song = self.song
        rnd = random.Random(zlib.crc32(f'{song.name}/{self.name}'.encode()))   # 実行ごとに変わらない種（hash は実行ごとに変わる）
        out = []
        prev = {}   # 型から作るときの、前の区間の続き（声部のつながり）
        for k, s in enumerate(lay):
            c = self.content.get(s['name']) or self.content.get(s['base'])
            if not c or c[0] == 'rest':
                continue
            ctx = dict(song=song, sec=s, meter=song.meter, chords=s['chords'], beats=s['beats'], rnd=rnd, prev=prev,
                       next_chord=(lay[k + 1]['chords'][0][2] if k + 1 < len(lay) else (lay[song.loop_at]['chords'][0][2] if lay else None)),
                       last_sec=k == len(lay) - 1, occurrence=sum(1 for x in lay[:k] if x['base'] == s['base']))
            if c[0] == 'text':
                notes, beats = parse_notes(c[1], song.meter, where=f'{song.name}/{self.name}/{s["name"]}')
                if abs(beats - s['beats']) > 1e-6 and beats > 1e-6:
                    raise ScoreError(f'{song.name}/{self.name}/{s["name"]}: 音符が {beats / song.meter:g} 小節（区間は {s["beats"] / song.meter:g} 小節）')
            else:
                notes = c[1](ctx)
            for n in notes:
                n = dict(n)
                n['b'] += s['start']
                out.append(n)
        return self.finish(out, rnd)

    def finish(self, notes, rnd):
        """拍 → 秒、強さの味付け（拍の頭・高い音）、人の揺れ、スウィング、レガート"""
        song, spb = self.song, 60 / self.song.bpm
        res = []
        for n in sorted(notes, key=lambda n: n['b']):
            b = n['b']
            pos = b % song.meter
            if song.swing and abs((b % 1) - .5) < 1e-6:
                b += song.swing / 6   # 裏の8分を遅らせる（swing 1 で3連のはね）
            t = song.beat_sec(b)
            if self.kind == 'drums':
                v = n['v'] + rnd.gauss(0, self.human[1]) + self.vel
                res.append(dict(t=max(0, t + rnd.gauss(0, self.human[0] / 1000)), piece=n['piece'], v=max(1, min(127, v)), b=n['b']))
                continue
            accent = 6 if pos < 1e-6 else 3 if (song.meter == 4 and abs(pos - 2) < 1e-6) else 0 if abs(pos - round(pos)) < 1e-6 else -4
            v = n['v'] + n.get('acc', 0) + accent + rnd.gauss(0, self.human[1]) + self.vel
            gate = n.get('gate') or self.gate
            end = song.beat_sec(n['b'] + n['d'])
            d = (end - song.beat_sec(n['b'])) * gate
            tt = max(0, t + rnd.gauss(0, self.human[0] / 1000))
            m = n['m'] + 12 * self.octave
            if n.get('grace') is not None:
                g = min(.07, d * .3)
                res.append(dict(t=tt, d=g, m=n['grace'] + 12 * self.octave, v=max(1, min(127, v - 12)), art='sus', b=n['b']))
                tt += g
                d -= g
            res.append(dict(t=tt, d=max(.03, d), m=m, v=max(1, min(127, v)), art=n.get('art', 'sus'), legato=n.get('legato', False), bend=n.get('bend'), b=n['b']))
        return res


# ---------- 型から作る道具 ----------
def _grid(pattern, beats_per_bar):
    toks = pattern.replace(' ', '')
    return toks, beats_per_bar / len(toks)


def chord_at(ctx, b):
    for cb, cd, c in ctx['chords']:
        if cb <= b + 1e-9 < cb + cd:
            return c
    return None


def next_chord_after(ctx, b):
    for cb, cd, c in ctx['chords']:
        if cb > b + 1e-9:
            return c
    return ctx['next_chord']


def nearest(pc, ref, lo, hi):
    """音名 pc を ref にいちばん近い高さで（lo〜hi に入れる）"""
    cands = [m for m in range(lo, hi + 1) if m % 12 == pc]
    if not cands:
        cands = [m for m in range(lo - 12, hi + 13) if m % 12 == pc]
    return min(cands, key=lambda m: abs(m - ref))


def bass(pattern, lo=28, hi=48, vel=88, accent=True):
    """ベースの型（1小節ぶん。長さで細かさが決まる。例 'R.5.R.5.' は8分）
    R 根音（/ があれば最低音）  5 5度  3 3度  7 7度  8 1オクターブ上  A 次の和音の根音へ半音でよる  W 次の根音へ音階で歩く
    - のばす  . 休み   小文字（r 5 …）は弱く"""
    def fn(ctx):
        toks, unit = _grid(pattern, ctx['meter'])
        out, ref = [], ctx['prev'].get('bass_ref', (lo + hi) // 2 - 4)
        bars = int(round(ctx['beats'] / ctx['meter']))
        for bar in range(bars):
            for i, ch in enumerate(toks):
                b = bar * ctx['meter'] + i * unit
                if ch in '.-':
                    if ch == '-' and out:
                        out[-1]['d'] += unit
                    continue
                c = chord_at(ctx, b)
                if c is None:
                    continue
                nc = next_chord_after(ctx, b) or c
                up = ch.upper()
                if up == 'R':
                    pc = c['bass']
                elif up == '5':
                    pc = c['fifth'] if c['fifth'] is not None else c['root']
                elif up == '3':
                    pc = c['third'] if c['third'] is not None else c['root']
                elif up == '7':
                    pc = c['seventh'] if c['seventh'] is not None else (c['root'] + 10) % 12
                elif up == '8':
                    pc = c['bass']
                elif up == 'A':
                    tgt = nearest(nc['bass'], ref, lo, hi)
                    m = tgt - 1 if tgt - 1 >= lo else tgt + 1
                    out.append(dict(b=b, d=unit, m=m, v=vel - 10))
                    ref = m
                    continue
                elif up == 'W':
                    tgt = nearest(nc['bass'], ref, lo, hi)
                    step = 2 if tgt > ref else -2
                    m = ref + step if abs(tgt - ref) > 2 else tgt - (1 if tgt > ref else -1)
                    while m % 12 not in _scale_pcs(c) and abs(m - ref) < 3:
                        m += 1 if step > 0 else -1
                    out.append(dict(b=b, d=unit, m=m, v=vel - 8))
                    ref = m
                    continue
                else:
                    raise ScoreError(f'ベースの型が読めない: {ch}')
                m = nearest(pc, ref, lo, hi)
                if up == '8':
                    m = m + 12 if m + 12 <= hi + 7 else m
                v = vel + (6 if accent and abs((b % ctx['meter'])) < 1e-6 else 0) - (14 if ch.islower() else 0)
                out.append(dict(b=b, d=unit, m=m, v=v))
                if up != '8':
                    ref = m
        ctx['prev']['bass_ref'] = ref
        return out
    return fn


def _scale_pcs(c):
    # 和音から作るおおまかな音階（長調・短調）
    r = c['root']
    minor = c['third'] is not None and (c['third'] - r) % 12 == 3
    steps = [0, 2, 3, 5, 7, 8, 10] if minor else [0, 2, 4, 5, 7, 9, 11]
    return {(r + s) % 12 for s in steps}


def voicing(c, prev, lo, hi, n=4, root=True, add=None):
    """和音の形を選ぶ：前の形からの動きがいちばん小さいもの（lo〜hi の中、n 音）"""
    pcs = list(c['pcs'])
    if not root and len(pcs) > 3:
        pcs = [p for p in pcs if p != c['root']]
    if add:
        pcs = sorted(set(pcs) | {(c['root'] + a) % 12 for a in add})
    # 候補：各音名を範囲の中に置く組み合わせから、n 音（重複してよい）
    import itertools
    pool = [m for m in range(lo, hi + 1) if m % 12 in pcs]
    best, bestc = None, 1e9
    target = prev or [lo + (hi - lo) * k // max(1, n - 1) for k in range(n)]
    for combo in itertools.combinations(pool, min(n, len(pool))):
        got = {m % 12 for m in combo}
        need = set(pcs) if len(pcs) <= n else set(pcs) - {c['fifth']}
        if not need <= got:
            continue
        gaps = [b - a for a, b in zip(combo, combo[1:])]
        if gaps and (min(gaps) < 2 or max(gaps) > 9):
            continue
        cost = sum(abs(a - b) for a, b in zip(combo, sorted(target))) + (3 if combo[-1] % 12 == c['root'] and len(combo) > 2 else 0)
        if cost < bestc:
            best, bestc = list(combo), cost
    if best is None:
        best = sorted(nearest(p, (lo + hi) // 2, lo, hi) for p in pcs[:n])
    return best


def comp(pattern, lo=55, hi=74, n=4, vel=72, root=True, add=None, roll=0.0, lh=None, art='sus', gate=.9):
    """和音で刻む（ピアノ・ギター・金管など）。型（1小節）：x 弾く X 強く o 弱く - のばす . 休み  L 左手で最低音（lh=(lo,hi)）
    roll：下から順に少しずつずらす秒（ハープ・ピアノのアルペジオ風）"""
    def fn(ctx):
        toks, unit = _grid(pattern, ctx['meter'])
        out, prev = [], ctx['prev'].get('voice')
        bars = int(round(ctx['beats'] / ctx['meter']))
        cur_c, cur_v = None, prev
        lref = ctx['prev'].get('lh_ref', 40)
        last = []   # いま鳴っている音（- でのばす）
        for bar in range(bars):
            for i, ch in enumerate(toks):
                b = bar * ctx['meter'] + i * unit
                if ch == '-':
                    for nn in last:
                        nn['d'] += unit
                    continue
                if ch == '.':
                    last = []
                    continue
                c = chord_at(ctx, b)
                if c is None:
                    continue
                if c is not cur_c:
                    cur_v = voicing(c, cur_v, lo, hi, n, root, add)
                    cur_c = c
                if ch == 'L':
                    lo2, hi2 = lh or (31, 48)
                    m = nearest(c['bass'], lref, lo2, hi2)
                    lref = m
                    last = [dict(b=b, d=unit, m=m, v=vel + 4, art=art)]
                    out += last
                    continue
                v = vel + (14 if ch == 'X' else -14 if ch == 'o' else 0)
                last = [dict(b=b + (roll * k * ctx['song'].bpm / 60 if roll else 0), d=unit, m=m, v=v - (len(cur_v) - 1 - k) * 2, art=art) for k, m in enumerate(cur_v)]
                out += last
        ctx['prev']['voice'] = cur_v
        ctx['prev']['lh_ref'] = lref
        for nn in out:
            nn['gate'] = gate
        return out
    return fn


def pad(lo=52, hi=76, n=4, vel=64, add=None, root=True, swell=False):
    """和音を長くのばす（弦・パッド）。和音が変わるところで形を変え、なめらかにつなぐ"""
    def fn(ctx):
        out, prev = [], ctx['prev'].get('voice')
        for cb, cd, c in ctx['chords']:
            if c is None:
                continue
            v = voicing(c, prev, lo, hi, n, root, add)
            for m in v:
                same = next((o for o in out if o['m'] == m and abs(o['b'] + o['d'] - cb) < 1e-6), None)
                if same:
                    same['d'] += cd
                else:
                    out.append(dict(b=cb, d=cd, m=m, v=vel, legato=prev is not None, gate=1.0))
            prev = v
        ctx['prev']['voice'] = prev
        return out
    return fn


def arp(pattern, lo=55, hi=84, vel=70, add=None, n=5, gate=1.6):
    """分散和音。型の数字は、和音の音を下から数えた番号（0〜）。. 休み - のばす。例 '0 1 2 3 2 1'（1小節を等分）"""
    def fn(ctx):
        toks = pattern.split()
        unit = ctx['meter'] / len(toks)
        out, prev = [], ctx['prev'].get('arpv')
        bars = int(round(ctx['beats'] / ctx['meter']))
        cur_c, v = None, prev
        for bar in range(bars):
            for i, tk in enumerate(toks):
                b = bar * ctx['meter'] + i * unit
                if tk == '.':
                    continue
                if tk == '-':
                    if out:
                        out[-1]['d'] += unit
                    continue
                c = chord_at(ctx, b)
                if c is None:
                    continue
                if c is not cur_c:
                    # 広い範囲に、和音の音を下から積む
                    pcs = sorted(set(c['pcs']) | ({(c['root'] + a) % 12 for a in add} if add else set()))
                    base = nearest(c['root'], (v[0] if v else lo + 5), lo, lo + 11)
                    v = [m for m in range(base, hi + 1) if m % 12 in pcs][:n + 4]
                    cur_c = c
                k = int(tk)
                m = v[min(k, len(v) - 1)]
                out.append(dict(b=b, d=unit, m=m, v=vel + (6 if i == 0 else 0) - k, gate=gate))
        ctx['prev']['arpv'] = v
        return out
    return fn


def strum(pattern, lo=40, hi=67, vel=74, spread=.012, add=None):
    """ギターのかき鳴らし。型（1小節）：D 下へ  U 上へ  d u 弱く  x ミュートの「チャッ」  - のばす  . 休み"""
    def fn(ctx):
        toks, unit = _grid(pattern, ctx['meter'])
        out = []
        bars = int(round(ctx['beats'] / ctx['meter']))
        cur_c, shape = None, None
        bpm = ctx['song'].bpm
        last = []
        for bar in range(bars):
            for i, ch in enumerate(toks):
                b = bar * ctx['meter'] + i * unit
                if ch == '-':
                    for nn in last:
                        nn['d'] += unit
                    continue
                if ch == '.':
                    last = []
                    continue
                c = chord_at(ctx, b)
                if c is None:
                    continue
                if c is not cur_c:
                    shape = _guitar_shape(c, lo, hi, add)
                    cur_c = c
                down = ch in 'Dd'
                strings = shape if down else shape[-4:][::-1]
                v0 = vel + (10 if ch == 'D' else 0) - (16 if ch.islower() else 0) - (10 if ch in 'Uu' else 0)
                last = []
                for k, m in enumerate(strings):
                    nn = dict(b=b + k * spread * bpm / 60, d=unit, m=m, v=v0 - k * (1 if down else 2), art='mute' if ch == 'x' else 'sus', gate=1.0 if ch != 'x' else .3)
                    out.append(nn)
                    last.append(nn)
        return out
    return fn


def _guitar_shape(c, lo, hi, add):
    pcs = set(c['pcs']) | ({(c['root'] + a) % 12 for a in add} if add else set())
    bass_m = nearest(c['bass'], 45, lo, lo + 12)
    shape = [bass_m]
    m = bass_m
    order = [7, 12, 16, 19, 24, 28]
    while len(shape) < 6:
        m += 1
        if m > hi:
            break
        if m % 12 in pcs and m - shape[-1] >= 3:
            shape.append(m)
    return shape


def drums(grid=16, **lines):
    """ドラムの型（1小節ぶんを lines に。名前は Kit.PIECES）。X 強く x ふつう o やや弱く g ゴースト . 休み
    例：drums(kick='x...x...x...x...', snare='....x.......x...', hh='x.x.x.x.x.x.x.x.')
    fill='名前' で区間の最後の小節をフィルに（FILLS）。crash=True で区間の頭にシンバル"""
    fill = lines.pop('fill', None)
    crash = lines.pop('crash', False)
    every = lines.pop('fill_every', None)

    def fn(ctx):
        bars = int(round(ctx['beats'] / ctx['meter']))
        out = []
        for bar in range(bars):
            is_fill_bar = fill and (bar == bars - 1 or (every and (bar + 1) % every == 0))
            src = FILLS[fill](ctx['meter']) if is_fill_bar else lines
            for piece, pat in src.items():
                pat = pat.replace(' ', '')
                unit = ctx['meter'] / len(pat)
                for i, ch in enumerate(pat):
                    if ch == '.':
                        continue
                    v = {'X': 120, 'x': 98, 'o': 78, 'g': 46}[ch]
                    out.append(dict(b=bar * ctx['meter'] + i * unit, piece=piece, v=v))
        if crash:
            out.append(dict(b=0, piece='crash', v=112))
            out = [o for o in out if not (o['b'] == 0 and o['piece'] in ('hh', 'hh2', 'ride'))]
        return out
    return fn


def _fill_tom(meter):
    if meter == 3:
        return dict(kick='x.....x.....', snare='..x.xx......', tomhi='......xx....', tommid='........xx..', tomlo='..........xx')
    return dict(kick='x.......x.......', snare='....x.x.xx......', hh='x.x.............', tomhi='..........xx....', tommid='............xx..', tomlo='..............xx')


def _fill_snare(meter):
    if meter == 3:
        return dict(kick='x.....x.....', snare='......xoxoXX', hh='x.x.x.......')
    return dict(kick='x.......x.......', snare='........xoxoxxXX', hh='x.x.x.x.........')


def _fill_light(meter):
    if meter == 3:
        return dict(kick='x...........', snare='........g.x.', hh='x.x.x.x.x...')
    return dict(kick='x.......x.......', snare='....x.......g.xx', hh='x.x.x.x.x.x.x...')


FILLS = {'tom': _fill_tom, 'snare': _fill_snare, 'light': _fill_light}

