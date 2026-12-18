"""楽器の録音（.exs のゾーン）で音符を鳴らす、自前のサンプラー。

- 音符ごとに、鍵盤と強さに合うゾーンを選ぶ（強さの段・グループの絞り込み・同じ強さが複数あれば順番に）
- 録音の高さとの差だけ速さを変える（3次の補間。ビブラート・ベンドのように途中で変えてもよい）
- 録音より長くのばすときはループ（あれば）、なければ最後を自然に小さくして消す
- 音符が終わったら、楽器ごとの余韻（release）で小さくする。ピアノの高音（ダンパーなし）は長く
- 強さで音量（段の中を補う）、段が1つしかない楽器は明るさ（こもり）も変える
- レガート：前の音とつながる音は、録音の立ち上がりを飛ばして、なめらかに入る
"""
import bisect
import warnings
import math
import numpy as np
from scipy.signal import lfilter
from audio_io import SR, read_region
import exs as exsmod

warnings.filterwarnings('ignore', message='Chunk')

_inst_cache = {}


def db(x):
    return 10 ** (x / 20)


class ExsInstrument:
    def __init__(self, path, *, group_filter=None, release=0.25, release_nodamp=1.2, attack=0.003, vel_layers=True,
                 vel_db=18.0, vel_curve=1.0, bright=None, trim=0.0, tail_fade=0.6, skip_legato=0.06, max_len=None, norm=True,
                 key_db=0.0):
        key = path
        if key not in _inst_cache:
            _inst_cache[key] = exsmod.parse(path)
        self.exs = _inst_cache[key]
        self.release, self.release_nodamp, self.attack = release, release_nodamp, attack
        self.vel_db, self.vel_curve, self.bright, self.trim = vel_db, vel_curve, bright, trim
        self.tail_fade, self.skip_legato, self.max_len = tail_fade, skip_legato, max_len
        self.norm, self.key_db = norm, key_db   # key_db：1オクターブ上がるごとに足す dB（高い音を少し小さく、など）
        self._lvl = {}
        groups = self.exs['groups']
        zs = []
        # 1つの素材ファイルの中で、次のゾーンが始まるところまでを、そのゾーンの最長とする（consolidated の切れ目）
        starts = {}
        for z in self.exs['zones']:
            starts.setdefault(z['sample'], set()).add(z['start'])
        starts = {k: sorted(v) for k, v in starts.items()}
        for z in self.exs['zones']:
            g = groups[z['group']] if 0 <= z['group'] < len(groups) else None
            if group_filter and not group_filter(g['name'] if g else '', z):
                continue
            s = self.exs['samples'][z['sample']] if 0 <= z['sample'] < len(self.exs['samples']) else None
            if not s or not s['path']:
                continue
            st = starts[z['sample']]
            k = bisect.bisect_right(st, z['start'])
            nxt = st[k] if k < len(st) else None
            end = z['end'] if z['end'] > z['start'] else (nxt or z['start'] + SR * 10)
            if nxt and s['consolidated']:
                end = min(end, nxt)
            loop = z['loop'] and z['start'] <= z['lstart'] < z['lend'] <= end and z['lend'] - z['lstart'] > 200
            gvlo, gvhi = (g['vlo'], g['vhi']) if g else (0, 127)
            zs.append(dict(z, path=s['path'], end=end, loop=loop, vlo=max(z['vlo'], gvlo), vhi=min(z['vhi'] or 127, gvhi),
                           gain=(g['vol'] if g else 0) + z['vol'], nodamp='No Damp' in (g['name'] if g else ''), gname=g['name'] if g else ''))
        if not zs:
            raise ValueError('ゾーンがない: ' + path)
        self.zones = zs
        self.vel_layers = vel_layers and len(set((z['vlo'], z['vhi']) for z in zs)) > 1
        self.rr = {}
        self._buf = {}

    def pick(self, m, v, rnd):
        cand = [z for z in self.zones if z['lo'] <= m <= z['hi'] and z['vlo'] <= v <= z['vhi']]
        if not cand:   # 鍵盤の外：いちばん近いゾーン
            near = min(self.zones, key=lambda z: (min(abs(m - z['lo']), abs(m - z['hi'])), abs(v - (z['vlo'] + z['vhi']) / 2)))
            cand = [z for z in self.zones if z['root'] == near['root'] and z['vlo'] <= v <= z['vhi']] or [near]
        if len(cand) == 1:
            return cand[0]
        k = (m, v)
        i = self.rr.get(k, int(rnd.random() * len(cand)))
        self.rr[k] = (i + 1) % len(cand)
        return cand[i % len(cand)]

    def level(self, z):
        """録音の頭 0.25 秒の平均の大きさ（dB）。どの段も同じ大きさにそろえてあるので、ならしてから強さで付け直す"""
        key = (z['path'], z['start'])
        if key not in self._lvl:
            y = self.data(z)[:int(.25 * SR)]
            self._lvl[key] = 10 * math.log10(float((y.astype(np.float64) ** 2).mean()) + 1e-12)
        return self._lvl[key]

    def data(self, z):
        key = (z['path'], z['start'], z['end'])
        if key not in self._buf:
            self._buf[key] = read_region(z['path'], z['start'], z['end'])
        return self._buf[key]

    def note(self, m, v, dur, rnd, *, legato=False, bend=None, vib=None, rel=None, offset=0.0):
        """1つの音符を (n, 2) で返す。dur＝押している秒数（None で録音の終わりまで）。bend=(始まる割合, 半音) vib=(速さ, セント, 始まる秒)"""
        z = self.pick(m, int(max(1, min(127, v))), rnd)
        src = self.data(z)
        ratio0 = 2 ** ((m - z['root'] + z['coarse']) / 12 + z['fine'] / 1200)
        rel = rel if rel is not None else (self.release_nodamp if z['nodamp'] else self.release)
        # dur=None は「録音を最後まで鳴らす」（打楽器）
        n_on = max(1, int(dur * SR)) if dur is not None else max(1, int((len(src) - 3) / ratio0))
        n_tot = n_on + int(rel * 4 * SR)
        if self.max_len:
            n_tot = min(n_tot, int(self.max_len * SR))
        # 読む位置（速さが途中で変わるときは積み上げ）
        skip = int((self.skip_legato if legato else 0) * SR) + int(offset * SR)
        if bend or vib:
            t = np.arange(n_tot) / SR
            semi = np.zeros(n_tot)
            if bend:
                b0, amt = bend
                tb = b0 * (n_on / SR)
                ramp = np.clip((t - tb) / max(.02, n_on / SR - tb), 0, 1)
                semi += amt * (1 - (1 - ramp) ** 2)
            if vib:
                rate, cents, start = vib
                depth = np.clip((t - start) / .25, 0, 1) * cents / 100
                semi += depth * np.sin(2 * np.pi * rate * t + rnd.random() * 6)
            rate = ratio0 * 2 ** (semi / 12)
            pos = skip + np.concatenate([[0], np.cumsum(rate[:-1])])
        else:
            pos = skip + np.arange(n_tot) * ratio0
        L = len(src)
        if z['loop']:
            ls, le = z['lstart'] - z['start'], z['lend'] - z['start']
            over = pos >= le
            pos = np.where(over, ls + np.mod(pos - ls, le - ls), pos)
            valid = n_tot
        else:
            valid = int(np.searchsorted(pos, L - 3))
        if valid < n_tot:
            pos = pos[:valid]
            n_tot = valid
        y = _cubic(src, pos)
        # 包絡：立ち上がり・押しているあいだ・余韻
        env = np.ones(n_tot, dtype=np.float32)
        a = int((0.012 if legato else self.attack) * SR)
        if a > 1:
            env[:a] = np.linspace(0, 1, a) ** (1.5 if legato else 1)
        if n_tot > n_on:
            tt = np.arange(n_tot - n_on) / SR
            env[n_on:] *= np.exp(-tt / (rel / 6.9 * 1.0)) if rel > 0 else 0   # rel 秒で -60dB
        if not z['loop']:   # 録音の終わりが近いところは、ぷつっと切らずに小さく
            f = int(min(self.tail_fade, n_tot / SR * .3) * SR)
            if f > 1 and n_tot >= len(src) / ratio0 - SR * .05 - f:
                env[-f:] *= np.linspace(1, 0, f) ** 2
        y *= env[:, None]
        # 強さ
        vv = max(1, min(127, v))
        g = db(-self.vel_db * (1 - (vv / 127) ** self.vel_curve))
        if self.norm:
            g *= db(-20 - self.level(z) + self.key_db * (m - 60) / 12)
        else:
            g *= db(z['gain'])
        y *= g * db(self.trim)
        if self.bright:   # 段が1つの楽器：弱いほどこもらせる（1次の低域通過）
            lo, hi = self.bright
            fc = lo * (hi / lo) ** (vv / 127)
            if fc < 16000:
                k = math.exp(-2 * math.pi * fc / SR)
                y = lfilter([1 - k], [1, -k], y, axis=0).astype(np.float32)
        return y


def _cubic(src, pos):
    i = np.floor(pos).astype(np.int64)
    f = (pos - i).astype(np.float32)[:, None]
    n = len(src)
    im1 = np.clip(i - 1, 0, n - 1)
    i0 = np.clip(i, 0, n - 1)
    i1 = np.clip(i + 1, 0, n - 1)
    i2 = np.clip(i + 2, 0, n - 1)
    xm1, x0, x1, x2 = src[im1], src[i0], src[i1], src[i2]
    c1 = .5 * (x1 - xm1)
    c2 = xm1 - 2.5 * x0 + 2 * x1 - .5 * x2
    c3 = .5 * (x2 - xm1) + 1.5 * (x0 - x1)
    return (((c3 * f + c2) * f + c1) * f + x0).astype(np.float32)


def mix_into(out, y, at):
    """out（(N,2)）の at サンプル目から y を足す（はみ出しは捨てる）"""
    if at >= len(out) or at + len(y) <= 0:
        return
    s0 = max(0, -at)
    e = min(len(y), len(out) - at)
    out[at + s0:at + e] += y[s0:e]
