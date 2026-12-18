"""効果音。録音（拍子木・GM の打楽器）と、金属・紙・木の響きの合成を重ねて作る。
どの関数も dict(y=(n, 2) の音, loud=いちばん大きい瞬間のラウドネスの目標, rate=[ゲームでの速さのゆれ], alt=[ほかの鳴り方の名前]) を返す。
loud の目安は前の効果音の大きさ（fx.loud_max）に合わせている（ゲームの中の音量の釣り合いを変えないため）"""
import math
import random
import numpy as np
from scipy.signal import resample
from audio_io import SR, read_file
import fx
from instruments import lib

ALC = '/Library/Application Support/Logic/Alchemy Samples/'
STICKS = ALC + 'Sound Effects/Foley/Small Wood Sticks.wav'
# 拍子木の録音の中の「カッ」：(始まり秒, 長さ, 大きさ dB)。前半ほど硬くて明るい
CLACK = [(2.1265, .035, -9.4), (5.1845, .035, -11.2), (6.5154, .022, -10.6), (7.1178, .03, -9.8), (7.4677, .035, -6.1), (8.6528, .02, -7.4),
         (8.8288, .018, -8.2), (11.4978, .03, -10.8), (9.3706, .03, -11.5)]

_inst = {}


def inst(name):
    if name not in _inst:
        _inst[name] = lib()[name]()
    return _inst[name]


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def buf(sec):
    return np.zeros((int(sec * SR) + 1, 2), np.float32)


def put(out, y, t, db=0.0, pan=0.0, width=1.0):
    if y.ndim == 1:
        y = np.repeat(y[:, None], 2, 1)
    if pan or width != 1.0:
        y = fx.pan(y, pan, width)
    a = int(t * SR)
    n = min(len(y), len(out) - a)
    if n > 0:
        out[a:a + n] += y[:n] * fx.db(db)


def stretch(y, rate):
    """速さを変える（rate > 1 で高く短く）"""
    if abs(rate - 1) < 1e-3:
        return y
    return resample(y, max(8, int(round(len(y) / rate))), axis=0).astype(np.float32)


def fade(y, a=.001, r=.3):
    """頭 a 秒で立ち上げ、後ろ r の割合でなめらかに消す"""
    y = y.copy()
    na, nr = max(1, int(a * SR)), max(1, int(len(y) * r))
    y[:na] *= np.linspace(0, 1, na)[:, None] if y.ndim == 2 else np.linspace(0, 1, na)
    w = 0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nr))
    y[-nr:] *= w[:, None] if y.ndim == 2 else w
    return y


def clack(k, rate=1.0):
    """木の「カッ」1つ（拍子木の録音から切り出す。大きさはそろえてある）"""
    s, L, lv = CLACK[k]
    src = read_file(STICKS)
    y = src[int(s * SR):int((s + L + .015) * SR)].mean(axis=1)
    y = fade(y, .0005, .35) * fx.db(-10 - lv)
    return stretch(np.repeat(y[:, None], 2, 1), rate)


def thump(f=200, dur=.05):
    """盤の胴鳴り（打った瞬間に少し高く、すぐ下がる低い響き）"""
    t = np.arange(int(dur * SR)) / SR
    ph = 2 * np.pi * np.cumsum(f * (1 + .35 * np.exp(-t / .004))) / SR
    return (np.sin(ph) * np.exp(-t / (dur / 5))).astype(np.float32)


def noise(sec, seed=1):
    return np.random.default_rng(seed).standard_normal((int(sec * SR), 2)).astype(np.float32)


def metal(f0, dur, ratios=(1, 2.76, 5.40, 8.93), amps=(1, .5, .28, .14), seed=1):
    """小さな金属の「チン」（棒の振動の、ずれた倍音）。高い倍音ほど早く消える"""
    rnd = np.random.default_rng(seed)
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros(len(t))
    for k, (r, a) in enumerate(zip(ratios, amps)):
        f = f0 * r * (1 + rnd.uniform(-.004, .004))
        if f > SR * .45:
            continue
        y += a * np.sin(2 * np.pi * f * t + rnd.uniform(0, 6.28)) * np.exp(-t / (dur / (3 + 2.2 * k)))
    y *= np.minimum(1, t / .0008)
    return y.astype(np.float32)


def notes(name, ns, sec):
    return inst(name).render(ns, sec, random.Random(1))


def room(y, rt=.35, wet=-14.0, bright=1.0):
    ir = fx.make_ir(rt=rt, pre=.003, size=.3, damp=.45, er=.6, bright=bright)
    return y + fx.reverb(y, ir, hp=150, lp=10000) * fx.db(wet)


def hall(y, rt=1.3, wet=-11.0):
    ir = fx.make_ir(rt=rt, pre=.012, size=.7, damp=.5, er=.35, bright=.95)
    return y + fx.reverb(y, ir, hp=250, lp=9000) * fx.db(wet)


# ---------- サイコロ ----------
def _dice(seed):
    """転がっているサイコロの「カチャ」：盤に当たる 1〜3 打のかたまり（間・強さ・高さ・左右を毎回変える）"""
    rnd = random.Random(seed)
    out = buf(.22)
    n = [1, 2, 2, 3, 2, 3][seed % 6]
    t = rnd.uniform(0, .004)
    for i in range(n):
        g = -i * rnd.uniform(4, 7.5)
        put(out, clack(rnd.randrange(len(CLACK)), rnd.uniform(.93, 1.1)), t, g, rnd.uniform(-.35, .35))
        put(out, thump(rnd.uniform(170, 250), .045), t, g - 17)
        t += rnd.uniform(.011, .028)
    return dict(y=room(out, .28, -16), loud=-28.5, rate=[.94, 1.08])


def dice():
    r = _dice(0)
    r['alt'] = ['dice2', 'dice3', 'dice4', 'dice5', 'dice6']
    return r


def dice_stop():
    """サイコロが止まる：2つが跳ねながら落ち着いて「コトッ」、少しおいてチェレスタが「ポロン」"""
    out = buf(2.0)
    a = [(0, 4, 0), (.088, 0, -5), (.152, 3, -9), (.197, 6, -13), (.228, 5, -17), (.246, 2, -21)]
    b = [(.031, 7, -3), (.112, 1, -8), (.171, 8, -12), (.207, 0, -16), (.236, 3, -22)]
    for seq, p in ((a, -.2), (b, .22)):
        for t, k, g in seq:
            put(out, clack(k, 1.0 + g / 200), t, g, p)
            put(out, thump(200 + g * 2, .06), t, g - 13)
    out = room(out, .35, -15)
    ch = notes('celesta', [dict(t=0, d=.4, m=79, v=66), dict(t=.075, d=1.0, m=84, v=74)], 1.7)
    ch += notes('glock', [dict(t=.075, d=.8, m=84, v=60)], 1.7) * fx.db(-9)
    put(out, hall(ch, 1.2, -12), .34)
    return dict(y=out, loud=-16.4)


# ---------- お金 ----------
def coin():
    """お金が入る「チャリン」：短い1音目から4度上へ。鉄琴とチェレスタに、金属の「チン」と細かなきらめき"""
    out = buf(1.8)
    n1, n2 = 83, 88
    ns = [dict(t=0, d=.07, m=n1, v=96), dict(t=.075, d=.9, m=n2, v=106)]
    put(out, notes('glock', ns, 1.8), 0)
    put(out, notes('celesta', ns, 1.8), 0, -6)
    put(out, metal(hz(n1 + 24), .07, seed=2), 0, -16, .1)
    put(out, metal(hz(n2 + 24), .22, seed=3), .075, -14, -.1)
    rnd = random.Random(4)
    for k in range(6):   # きらめき
        t = .1 + k * .055 + rnd.uniform(0, .02)
        put(out, metal(rnd.uniform(6500, 9500), .05, seed=10 + k), t, -27 - k * 2.5, rnd.uniform(-.6, .6))
    return dict(y=hall(out, 1.1, -10), loud=-14.3)


def buy():
    """物件を買う：レジの「ガチャッ」と引き出しの「シャッ」、ベルの「チーン」、小銭"""
    out = buf(1.7)
    put(out, clack(0, .78), 0, 0, -.1)
    put(out, clack(4, .7), .018, -3, .1)
    put(out, thump(120, .09), 0, -7)
    dr = fx.eq(noise(.13, 5), [('hp', 700), ('lp', 3200)]) * np.exp(-np.arange(int(.13 * SR)) / SR / .04)[:, None]
    put(out, dr, .035, -19)
    bell = metal(2093, 1.3, ratios=(1, 2.32, 4.25, 6.63), amps=(1, .45, .25, .1), seed=7)
    put(out, bell, .06, -6, .15)
    put(out, notes('glock', [dict(t=0, d=.9, m=96, v=84)], 1.6), .06, -10, .15)
    rnd = random.Random(8)
    for k in range(5):   # 小銭
        put(out, metal(rnd.uniform(4800, 7600), .06, seed=20 + k), .09 + k * .035 + rnd.uniform(0, .015), -20 - k * 2, rnd.uniform(-.5, .5))
    return dict(y=room(out, .5, -12), loud=-13.0)


# ---------- 画面 ----------
def ui():
    """ボタン：やわらかい木の「ポッ」（マリンバの短い音に、軽い打鍵の音）"""
    out = buf(.32)
    put(out, notes('marimba', [dict(t=0, d=.12, m=84, v=82)], .32), 0)
    clk = fx.eq(noise(.004, 3), [('hp', 2500), ('lp', 6000)])
    put(out, fade(clk, .0002, .6), 0, -22)
    return dict(y=room(out, .22, -18), loud=-18.6, rate=[.96, 1.06])


def card():
    """カード：紙を引く「シュッ」、はじく「パチ」、チェレスタのきらめき"""
    out = buf(1.5)
    L = .17
    t = np.arange(int(L * SR)) / SR
    env = np.minimum(1, t / .025) * np.exp(-np.maximum(0, t - .025) / .045)
    sw = noise(L, 6) * env[:, None]
    sw = np.concatenate([fx.eq(sw[:len(sw) // 2], [('hp', 1500), ('lp', 4500)]), fx.eq(sw[len(sw) // 2:], [('hp', 2500), ('lp', 7500)])])
    put(out, sw, 0, -17, -.25)
    put(out, clack(5, 1.7), .115, -14, .2)
    ns = [dict(t=k * .045, d=.5 + k * .15, m=m, v=68 + k * 7) for k, m in enumerate([76, 79, 83, 88])]
    sp = notes('celesta', ns, 1.4) + notes('glock', ns[2:], 1.4) * fx.db(-10)
    put(out, sp, .12, 0, 0, 1.2)
    return dict(y=hall(out, 1.2, -10), loud=-15.8)


# ---------- 時間で変わるフィルター・左右 ----------
def svf(x, fc, q=2.0, mode='bp'):
    """時間で中心が動く帯域フィルター（状態変数フィルター）。fc は数か、x と同じ長さの配列。bp は中心で 1 倍"""
    X = np.asarray(x, np.float64)
    mono = X.ndim == 1
    if mono:
        X = X[:, None]
    n = len(X)
    g = np.tan(np.pi * np.clip(np.broadcast_to(np.asarray(fc, np.float64), (n,)), 20, SR * .45) / SR)
    k = 1.0 / q
    a1 = 1 / (1 + g * (g + k))
    a2, a3 = (g * a1).tolist(), (g * g * a1).tolist()
    a1 = a1.tolist()
    out = np.zeros_like(X)
    for c in range(X.shape[1]):
        xc, ic1, ic2, oc = X[:, c].tolist(), 0.0, 0.0, [0.0] * n
        for i in range(n):
            v3 = xc[i] - ic2
            v1 = a1[i] * ic1 + a2[i] * v3
            v2 = ic2 + a2[i] * ic1 + a3[i] * v3
            ic1, ic2 = 2 * v1 - ic1, 2 * v2 - ic2
            oc[i] = k * v1 if mode == 'bp' else v2
        out[:, c] = oc
    return (out[:, 0] if mono else out).astype(np.float32)


def pan_sweep(y, p0, p1):
    """1本の音を、左右 p0 → p1 へ動かす（-1 左〜1 右、真ん中で 0 dB）"""
    p = np.linspace(p0, p1, len(y))
    th = (p + 1) * np.pi / 4
    return (np.stack([np.cos(th), np.sin(th)], 1) * np.sqrt(2) * y[:, None]).astype(np.float32)


def env_ar(n_sec, a, r, shape=1.0):
    """立ち上がり a 秒・そのあと消えていく（shape > 1 でゆっくり）"""
    t = np.arange(int(n_sec * SR)) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.clip(1 - np.maximum(0, t - a) / max(r, 1e-4), 0, 1) ** shape
    return e.astype(np.float32)


# ---------- 細かな音 ----------
def tick():
    """目盛りの「カチ」：数字がくるくる変わるあいだ何度も鳴るので、短く軽く"""
    out = buf(.09)
    put(out, clack(2, 1.9), 0, 0)
    put(out, fade(fx.eq(noise(.006, 11), [('hp', 3000), ('lp', 9000)]), .0002, .7), 0, -14)
    put(out, svf(noise(.03, 13)[:, 0], 1400, q=2.0) * np.exp(-np.arange(int(.03 * SR)) / SR / .006), 0, -9)   # 小さな胴鳴り
    # 何度も続けて鳴るので、前の音（-19.9）より少し控えめでよい（とがった音なのでピークで決まる）
    return dict(y=room(out, .15, -22), loud=-19.9, rate=[.95, 1.08])


def flap():
    """発車標がめくれる「パタ」：薄い板が止め具に2度当たる"""
    out = buf(.16)
    for t, f, g, p in ((0, 2600, 0, -.1), (.028, 1800, -6, .12)):
        b = svf(noise(.03, 12 + f)[:, 0], f, q=1.6) * np.exp(-np.arange(int(.03 * SR)) / SR / .007)
        put(out, b, t, g, p)
    put(out, clack(6, 2.2), 0, -12)
    put(out, svf(noise(.05, 14)[:, 0], 900, q=2.5) * np.exp(-np.arange(int(.05 * SR)) / SR / .012), 0, -7)   # 板の胴鳴り
    return dict(y=room(out, .2, -20), loud=-19.3, rate=[.94, 1.06])


def step():
    """線路のつなぎ目「タタン」：車輪が継ぎ目を2回こえる（低い胴の音＋鉄の小さな響き）"""
    out = buf(.36)
    for j, (t, g) in enumerate(((0, 0), (.075, -3))):
        put(out, thump(95, .09), t, g)
        k = svf(noise(.04, 30 + j)[:, 0], 700, q=1.2) * np.exp(-np.arange(int(.04 * SR)) / SR / .01)
        put(out, k, t, g - 6)
        put(out, metal(2400, .06, seed=40 + j), t + .002, g - 26)
    out = fx.eq(out, [('lp', 5000)])
    return dict(y=room(out, .25, -18), loud=-35.8, rate=[.95, 1.05])


def roll():
    """ドラムロールの1打（順位発表で何度も鳴る）：スネアを軽く"""
    y = inst('kit').render([dict(t=0, piece='snare', v=58)], .25, random.Random(2))
    return dict(y=room(y, .3, -16), loud=-32.6, rate=[.92, 1.1])


def cymbal():
    """シンバル（決算のはじまり・1位の発表）：クラッシュ2枚。録音は1.5秒で切れるので、残響と細かな余韻でのばす"""
    y = inst('kit').render([dict(t=0, piece='crash', v=118), dict(t=.004, piece='crash2', v=104)], 2.8, random.Random(3))
    t = np.arange(len(y)) / SR
    tail = fx.eq(noise(len(y) / SR + 1e-3, 9)[:len(y)], [('hp', 4500), ('lp', 12000)]) * (np.exp(-t / .9) * np.minimum(1, t / .05))[:, None]
    y = y + tail * fx.db(-30)
    y = hall(y, 2.0, -7)
    return dict(y=fade(y, .0005, .25), loud=-16.6)


def lose():
    """お金が減る：マリンバが短調で3つ下がり、チューバが「ぼん」としおれる。小銭がこぼれる"""
    out = buf(1.7)
    ns = [dict(t=0, d=.1, m=79, v=86), dict(t=.11, d=.1, m=75, v=80), dict(t=.22, d=.5, m=72, v=76)]
    put(out, notes('marimba', ns, 1.7), 0)
    put(out, notes('pizz', [dict(t=.22, d=.3, m=60, v=80)], 1.7), 0, -7, -.2)
    put(out, notes('tuba', [dict(t=.22, d=.6, m=36, v=88, bend=(.35, -2))], 1.7), 0, -5)
    rnd = random.Random(5)
    for k in range(5):
        put(out, metal(6200 - k * 650, .06, seed=60 + k), .3 + k * .07 + rnd.uniform(0, .02), -24 - k * 2.5, rnd.uniform(-.5, .5))
    return dict(y=hall(out, 1.0, -13), loud=-19.4)


def start():
    """はじめ：チェレスタが「ポロン」と上がる"""
    ns = [dict(t=k * .08, d=.6 + k * .2, m=m, v=74 + k * 6) for k, m in enumerate([72, 79, 84])]
    y = notes('celesta', ns, 2.0) + notes('glock', ns[1:], 2.0) * fx.db(-9)
    rnd = random.Random(6)
    for k in range(4):
        put(y, metal(rnd.uniform(7000, 9500), .05, seed=70 + k), .2 + k * .06, -30 - k * 2, rnd.uniform(-.6, .6))
    return dict(y=hall(y, 1.3, -10), loud=-19.0)


# ---------- ふぶき・風・移動 ----------
BELLTREE = ALC + 'Soundscapes/Single Samples/The Bell Tree.wav'
DROPS = ALC + 'Sound Effects/Natural/Water Drop/Droplets 02.wav'


def snow():
    """ふぶき小僧のいたずら：雪まじりの風が「ひゅるる」と抜けて、氷のような鈴がこぼれる"""
    out = buf(1.7)
    L = 1.0
    t = np.arange(int(L * SR)) / SR
    fc = 650 + 1500 * np.sin(np.pi * np.minimum(1, t / .55)) ** 2 * np.exp(-t / .9)
    g = svf(noise(L, 81)[:, 0], fc, q=1.3) * env_ar(L, .14, .86, 1.6)
    put(out, pan_sweep(g, -.6, .5), 0, 0)
    bt = read_file(BELLTREE)[int(.5 * SR):int(1.5 * SR), 0]
    put(out, fade(np.repeat(bt[:, None], 2, 1), .03, .6), .08, -12, .2, 1.3)
    ns = [dict(t=.12 + k * .085, d=.5, m=m, v=66 + k * 3) for k, m in enumerate([91, 88, 86, 84])]
    put(out, notes('celesta', ns, 1.6) + notes('glock', ns, 1.6) * fx.db(-8), 0, -5)
    return dict(y=hall(out, 1.4, -10), loud=-18.0)


def wind():
    """雪で動けない：ひゅうひゅうと吹く強い風（帯域がゆれる2本と、低いうなり）"""
    L = 2.2
    t = np.arange(int(L * SR)) / SR
    out = buf(L)
    rnd = np.random.default_rng(91)
    for c, (f0, ph) in enumerate(((520, 0.0), (760, 1.7))):
        wob = np.cumsum(rnd.standard_normal(len(t))) / SR * 30
        wob = np.convolve(wob, np.ones(2205) / 2205, mode='same')
        fc = f0 * (1 + .35 * np.sin(2 * np.pi * .7 * t + ph) + .25 * wob)
        w = svf(noise(L, 92 + c)[:, 0], fc, q=2.6) * env_ar(L, .35, 1.85, 1.3)
        put(out, pan_sweep(w, -.5 + c, .3 - c * .6), 0, -2 * c)
    low = fx.eq(noise(L, 95), [('lp', 220), ('hp', 40)]) * env_ar(L, .4, 1.8, 1.5)[:, None]
    put(out, low, 0, -8)
    return dict(y=room(out, .5, -16), loud=-21.0)


def whoosh():
    """瞬間移動の「ひゅっ」：左から右へ、高くなりながら抜ける"""
    L = .55
    t = np.arange(int(L * SR)) / SR
    fc = 380 * (3200 / 380) ** ((t / L) ** 1.4)
    e = np.sin(np.pi * np.minimum(1, t / L)) ** 1.5 * np.minimum(1, t / .02)
    w = svf(noise(L, 101)[:, 0], fc, q=1.8) * e
    ph = 2 * np.pi * np.cumsum(900 * (2400 / 900) ** (t / L)) / SR
    w += .06 * np.sin(ph) * e
    out = pan_sweep(w.astype(np.float32), -.7, .7)
    return dict(y=room(out, .4, -14), loud=-18.0)


def pop():
    """「ぽん」：水滴の録音に、泡がはじける高さの上がる音を重ねる"""
    out = buf(.3)
    d = read_file(DROPS)[int(.6 * SR):int(.75 * SR), 0]
    put(out, stretch(fade(np.repeat(d[:, None], 2, 1), .001, .5), 1.15), 0, -2)
    L = .09
    t = np.arange(int(L * SR)) / SR
    ph = 2 * np.pi * np.cumsum(380 * (1150 / 380) ** np.minimum(1, t / .06)) / SR
    b = np.sin(ph) * np.minimum(1, t / .002) * np.exp(-t / .025)
    put(out, b.astype(np.float32), 0, -6)
    return dict(y=room(out, .2, -20), loud=-18.6, rate=[.95, 1.06])


SONGS = {
    'dice': ('sfx', dice), 'dice2': ('sfx', lambda: _dice(1)), 'dice3': ('sfx', lambda: _dice(2)), 'dice4': ('sfx', lambda: _dice(3)),
    'dice5': ('sfx', lambda: _dice(4)), 'dice6': ('sfx', lambda: _dice(5)),
    'diceStop': ('sfx', dice_stop), 'coin': ('sfx', coin), 'buy': ('sfx', buy), 'ui': ('sfx', ui), 'card': ('sfx', card),
    'tick': ('sfx', tick), 'flap': ('sfx', flap), 'step': ('sfx', step), 'roll': ('sfx', roll), 'cymbal': ('sfx', cymbal), 'lose': ('sfx', lose),
    'start': ('sfx', start), 'snow': ('sfx', snow), 'wind': ('sfx', wind), 'whoosh': ('sfx', whoosh), 'pop': ('sfx', pop),
}
