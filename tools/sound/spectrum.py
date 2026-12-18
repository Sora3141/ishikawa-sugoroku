"""音の高さの帯ごとの量（1/3オクターブ、dB）を出す。耳の代わりに、こもり・きつさ・低音の出すぎを見る"""
import sys, numpy as np
from scipy.signal import welch
from scipy.io import wavfile
BANDS = [31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]


def bands(x, sr=44100):
    f, P = welch(x.mean(axis=1) if x.ndim > 1 else x, sr, nperseg=8192)
    out = []
    for fc in BANDS:
        lo, hi = fc / 2 ** .5, fc * 2 ** .5
        sel = (f >= lo) & (f < hi)
        out.append(10 * np.log10(P[sel].sum() + 1e-20))
    out = np.array(out)
    return out - out[5]   # 1kHz を 0 に


if __name__ == '__main__':
    for p in sys.argv[1:]:
        sr, a = wavfile.read(p)
        a = a.astype(np.float64)
        a /= np.abs(a).max()
        print(p.split('/')[-1][:24].ljust(24), ' '.join(f'{b:+6.1f}' for b in bands(a)))
    print(' ' * 24, ' '.join(f'{int(b) if b >= 1 else b:>6}' for b in BANDS))
