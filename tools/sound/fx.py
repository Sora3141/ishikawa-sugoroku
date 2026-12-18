"""ミックスの道具（すべてオフライン、(n, 2) の float32）。

eq      ：ピーク・シェルフ・ハイパス・ローパス（RBJ の式）
comp    ：コンプレッサー（RMS で検出。かかり・もどりの速さ、ソフトニー）
reverb  ：作った残響（初期反射＋帯域ごとに減衰の速さが違う残響）を畳み込む
delay   ：ステレオのディレイ（くり返すたびにこもる）
limiter ：先読みのピークリミッター（4倍オーバーサンプルで真のピークを見る）
lufs    ：ラウドネス（ITU-R BS.1770-4、ゲートつき）
"""
import math
import numpy as np
from scipy.signal import sosfilt, oaconvolve, resample_poly, butter
from scipy.ndimage import minimum_filter1d, maximum_filter1d, uniform_filter1d
from audio_io import SR


def db(x):
    return 10 ** (x / 20)


# ---------- EQ ----------
def _biquad(kind, f, q=0.707, gain=0.0):
    A = 10 ** (gain / 40)
    w = 2 * math.pi * f / SR
    cw, sw = math.cos(w), math.sin(w)
    al = sw / (2 * q)
    if kind == 'peak':
        b = [1 + al * A, -2 * cw, 1 - al * A]; a = [1 + al / A, -2 * cw, 1 - al / A]
    elif kind == 'low':   # ローシェルフ
        s = 2 * math.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * cw + s), 2 * A * ((A - 1) - (A + 1) * cw), A * ((A + 1) - (A - 1) * cw - s)]
        a = [(A + 1) + (A - 1) * cw + s, -2 * ((A - 1) + (A + 1) * cw), (A + 1) + (A - 1) * cw - s]
    elif kind == 'high':  # ハイシェルフ
        s = 2 * math.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * cw + s), -2 * A * ((A - 1) + (A + 1) * cw), A * ((A + 1) + (A - 1) * cw - s)]
        a = [(A + 1) - (A - 1) * cw + s, 2 * ((A - 1) - (A + 1) * cw), (A + 1) - (A - 1) * cw - s]
    elif kind == 'hp':
        b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]; a = [1 + al, -2 * cw, 1 - al]
    elif kind == 'lp':
        b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2]; a = [1 + al, -2 * cw, 1 - al]
    else:
        raise ValueError(kind)
    return np.array([b[0] / a[0], b[1] / a[0], b[2] / a[0], 1.0, a[1] / a[0], a[2] / a[0]])


def eq(x, bands):
    """bands: [('hp', 80), ('peak', 300, 1.0, -3), ('high', 8000, .7, 2), ...]"""
    if not bands:
        return x
    sos = np.array([_biquad(b[0], b[1], *(b[2:] if len(b) > 2 else ())) if b[0] in ('hp', 'lp') else _biquad(b[0], b[1], b[2] if len(b) > 2 else .707, b[3] if len(b) > 3 else 0) for b in bands])
    return sosfilt(sos, x, axis=0).astype(np.float32)


# ---------- ダイナミクス ----------
def _env_db(x, win):
    p = (x.astype(np.float64) ** 2).mean(axis=1)
    p = uniform_filter1d(p, max(1, int(win * SR)), mode='nearest')
    return 10 * np.log10(p + 1e-12)


def trailing(fn, x, sec):
    """直前 sec 秒の窓で fn（最小・最大）をとる"""
    R = max(1, int(sec * SR)) | 1
    return fn(x, R, origin=(R - 1) // 2)


def comp(x, thr=-18.0, ratio=3.0, attack=.01, release=.15, knee=6.0, makeup=0.0, detect=None):
    """detect を渡すと、そちらの大きさで x を押さえる（サイドチェイン）"""
    lv = _env_db(x if detect is None else detect, attack)
    over = lv - thr
    gr = np.where(over <= -knee / 2, 0, np.where(over >= knee / 2, over * (1 - 1 / ratio), (1 - 1 / ratio) * (over + knee / 2) ** 2 / (2 * knee)))
    # もどり：減らす量はすぐ、もどすのはゆっくり（直前の最大値を保ってから、なめらかに）
    gr = np.maximum(gr, uniform_filter1d(trailing(maximum_filter1d, gr, release), int(release * SR) | 1))
    return (x * db(-gr + makeup)[:, None]).astype(np.float32)


def limiter(x, ceiling=-1.0, look=.005, release=.08):
    """先読みのピークリミッター。真のピーク（4倍オーバーサンプル）で ceiling dB を超えないように"""
    up = np.abs(resample_poly(x, 4, 1, axis=0)).max(axis=1)
    m = len(up) // 4
    pk = up[:m * 4].reshape(m, 4).max(axis=1)
    pk = np.pad(pk, (0, max(0, len(x) - m)), mode='edge')[:len(x)]
    need = np.minimum(1.0, db(ceiling) / np.maximum(pk, 1e-9))
    W = max(1, int(look * SR))
    w = np.hanning(2 * W + 3)[1:-1]
    mn = minimum_filter1d(need, 2 * W + 1, mode='nearest')
    g = np.convolve(np.pad(mn, W, mode='edge'), w / w.sum(), mode='valid')   # 先読みの窓の中の最小をならす → need 以下が保たれる（端は外を 0 とみなさない）
    g = np.minimum(g, uniform_filter1d(trailing(minimum_filter1d, g, release), int(release * SR) | 1))   # 下げたあとはゆっくり戻す
    return (x * g[:, None]).astype(np.float32)


def saturate(x, drive=1.0, mix=1.0):
    """やわらかいひずみ（tanh）。drive 1 でほんのり"""
    if drive <= 0:
        return x
    y = np.tanh(x * drive) / math.tanh(drive)
    return (x * (1 - mix) + y * mix).astype(np.float32)


# ---------- 空間 ----------
def pan(x, p=0.0, width=1.0):
    """p：-1 左〜+1 右（中央で 0dB の等パワー）。width：左右の広がり（0 で真ん中に1本）"""
    m, sd = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2 * width
    th = (max(-1, min(1, p)) + 1) * math.pi / 4
    gl, gr = math.cos(th) * math.sqrt(2), math.sin(th) * math.sqrt(2)
    return np.stack([(m + sd) * gl, (m - sd) * gr], 1).astype(np.float32)


_ir_cache = {}


def make_ir(rt=1.8, pre=.02, size=1.0, damp=.5, er=.35, seed=7, bright=1.0):
    """残響の素（ステレオ）。rt：500Hz の残響時間（秒）。damp：高い音ほど早く消える度合い。er：初期反射の量"""
    key = (rt, pre, size, damp, er, seed, bright)
    if key in _ir_cache:
        return _ir_cache[key]
    rng = np.random.default_rng(seed)
    n = int((rt * 1.5 + pre) * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    centers = [125, 250, 500, 1000, 2000, 4000, 8000, 14000]
    for fc in centers:
        r = rt * (fc / 500) ** (-damp * .5) if fc > 500 else rt * (1 + .15 * math.log2(500 / fc))
        lo, hi = fc / math.sqrt(2), min(fc * math.sqrt(2), SR / 2 * .95)
        sos = butter(2, [lo, hi], btype='band', fs=SR, output='sos')
        nz = sosfilt(sos, rng.standard_normal((n, 2)), axis=0)
        env = np.exp(-6.9 * np.maximum(0, t - pre) / r)
        g = bright ** math.log2(fc / 1000) if fc > 1000 else 1.0
        out += nz * env[:, None] * g
    # 残響の立ち上がり（拡散するまで）
    build = np.clip((t - pre) / (.035 * size), 0, 1) ** 1.5
    out *= build[:, None]
    # 初期反射：まばらな反射を左右ばらばらに
    k = 18
    for i in range(k):
        d = pre * .4 + (pre * .6 + .06 * size) * (i / k) ** 1.3 + rng.random() * .004
        idx = int(d * SR)
        if idx < n:
            g = er * (1 - i / k) ** 1.2 * (.6 + .4 * rng.random())
            p = rng.random()
            out[idx, 0] += g * math.cos(p * math.pi / 2) * 2
            out[idx, 1] += g * math.sin(p * math.pi / 2) * 2
    # 正規化（エネルギーで）
    out /= math.sqrt((out ** 2).sum() / 2) + 1e-9
    _ir_cache[key] = out.astype(np.float32)
    return _ir_cache[key]


def reverb(x, ir, hp=200, lp=9000):
    """畳み込みの残響（ウェットだけ返す）。送る前に低音と高すぎる音を切る（濁らせない）"""
    pre = eq(x, [('hp', hp, .7), ('lp', lp, .7)])
    y = np.stack([oaconvolve(pre[:, 0], ir[:, 0])[:len(x)], oaconvolve(pre[:, 1], ir[:, 1])[:len(x)]], 1)
    return y.astype(np.float32)


def delay(x, time=.375, fb=.35, repeats=6, lp=3500, spread=.6):
    """ピンポンのディレイ（ウェットだけ）。くり返すたびに高い音をけずり、左右に交互に"""
    out = np.zeros_like(x)
    D = max(1, int(time * SR))
    cur = x.mean(axis=1, keepdims=True)
    for k in range(1, repeats + 1):
        if D * k >= len(x):
            break
        cur = eq(np.repeat(cur[:, :1], 2, 1), [('lp', lp, .6)])[:, :1] * fb
        side = spread if k % 2 else -spread
        sh = np.zeros(len(x), dtype=np.float32)
        sh[D * k:] = cur[:len(x) - D * k, 0]
        out[:, 0] += sh * (1 - side)
        out[:, 1] += sh * (1 + side)
    return out.astype(np.float32)


# ---------- 測る ----------
def _kweight(x):
    # BS.1770 の K 特性（44.1kHz 用に係数を作る）：高域シェルフ＋ハイパス
    sh = _biquad('high', 1681.974450955533, .7071752369554196, 3.999843853973347)
    hp = _biquad('hp', 38.13547087602444, .5003270373238773)
    return sosfilt(np.array([sh, hp]), x, axis=0)


def lufs(x):
    y = _kweight(x.astype(np.float64))
    B, H = int(.4 * SR), int(.1 * SR)
    if len(y) < B:
        z = (y ** 2).mean(axis=0).sum()
        return -0.691 + 10 * math.log10(z + 1e-12)
    zs = np.array([(y[i:i + B] ** 2).mean(axis=0).sum() for i in range(0, len(y) - B + 1, H)])
    l = -0.691 + 10 * np.log10(zs + 1e-12)
    zs = zs[l > -70]
    if not len(zs):
        return -120.0
    rel = -0.691 + 10 * math.log10(zs.mean()) - 10
    l2 = -0.691 + 10 * np.log10(zs + 1e-12)
    zs = zs[l2 > rel]
    return -0.691 + 10 * math.log10(zs.mean())


def true_peak_db(x):
    return 20 * math.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max() + 1e-12)


# ---------- 音の高さの帯の配り方を、目安の形に近づける ----------
OCT = [63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
TONAL_TARGET = [0.0, 1.0, 1.0, 0.5, 0.0, -3.5, -8.0, -11.0, -17.0]   # 1kHz を 0 とした、オクターブごとの量（生楽器・オーケストラ寄りのゲーム音楽の目安）


def octave_bands(x):
    from scipy.signal import welch
    f, P = welch(x.mean(axis=1), SR, nperseg=8192)
    out = []
    for fc in OCT:
        sel = (f >= fc / 2 ** .5) & (f < fc * 2 ** .5)
        out.append(10 * math.log10(P[sel].sum() + 1e-20))
    out = np.array(out)
    return out - out[OCT.index(1000)]


def tonal_match(x, target=None, limit=4.5, amount=.7):
    """帯ごとの差の amount 倍を、オクターブ幅のピークの EQ で直す（±limit dB まで。全体の傾きだけを見て、平均は動かさない）"""
    tgt = np.array(target or TONAL_TARGET)
    cur = octave_bands(x)
    diff = (tgt - cur) * amount
    diff -= diff[1:8].mean()
    diff = np.clip(diff, -limit, limit)
    diff[0] = min(diff[0], 1.5)    # いちばん低い帯は上げすぎない（低音のうなりを足さない）
    diff[-1] = min(diff[-1], 2.0)  # いちばん高い帯も（シャリシャリにしない）
    bands = [('peak', fc, 1.41, float(g)) for fc, g in zip(OCT, diff) if abs(g) > .3 and fc < SR / 2 * .9]
    return eq(x, bands), diff


def loud_max(x, win=.4):
    """いちばん大きい瞬間のラウドネス（400ミリ秒の窓。効果音のように短い音の大きさをそろえるのに使う）"""
    y = _kweight(x.astype(np.float64))
    B = int(win * SR)
    p = (y ** 2).sum(axis=1)
    if len(p) < B:
        p = np.pad(p, (0, B - len(p)))
    m = uniform_filter1d(p, B, mode='constant')
    return -0.691 + 10 * math.log10(m.max() + 1e-12)
