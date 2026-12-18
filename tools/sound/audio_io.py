"""音のファイルの読み書き（ステレオの float32、44.1kHz）。

- consolidated の .caf（16bit の生データ）は、ファイルを開いたまま必要なところだけ読む（memmap）
- ほかの形式（aif・wav・拡張子なし）は afconvert で float32 の WAV にして、キャッシュに置いてから読む
"""
import os
import struct
import subprocess
import hashlib
import warnings
import numpy as np
from scipy.io import wavfile

warnings.filterwarnings('ignore', message='Chunk')

SR = 44100
CACHE = os.environ.get('ISHI_SOUND_CACHE', os.path.expanduser('~/Library/Caches/ishikawa-sugoroku-sound'))
os.makedirs(CACHE, exist_ok=True)
_mm = {}


def caf_frames(path):
    """CAF の生データを (frames, ch) の配列として返す（コピーしない）"""
    if path in _mm:
        return _mm[path]
    with open(path, 'rb') as f:
        head = f.read(8)
        assert head[:4] == b'caff', path
        fmt = None
        while True:
            h = f.read(12)
            if len(h) < 12:
                raise ValueError('data がない: ' + path)
            typ, size = h[:4], struct.unpack('>q', h[4:])[0]
            if typ == b'desc':
                rate, fid, flags, bpp, fpp, ch, bits = struct.unpack('>d4sIIIII', f.read(32))
                fmt = (rate, fid, flags, ch, bits)
                f.seek(size - 32, 1)
            elif typ == b'data':
                off = f.tell() + 4   # 編集回数の4バイト
                n = (size - 4) if size > 0 else os.path.getsize(path) - off
                break
            else:
                f.seek(size, 1)
    rate, fid, flags, ch, bits = fmt
    assert fid == b'lpcm' and abs(rate - SR) < 1, (path, fmt)
    little = bool(flags & 2)
    isfloat = bool(flags & 1)
    dt = ('<' if little else '>') + ('f4' if isfloat else {16: 'i2', 24: None, 32: 'i4'}[bits])
    arr = np.memmap(path, dtype=dt, mode='r', offset=off, shape=(n // (bits // 8 * ch), ch))
    scale = 1.0 if isfloat else 1.0 / (2 ** (bits - 1))
    _mm[path] = (arr, scale)
    return _mm[path]


def read_region(path, start=0, end=None):
    """素材の [start, end) を float32 の (n, 2) で返す"""
    if path.endswith('.caf') and 'onsolidated' in path:
        arr, scale = caf_frames(path)
        a = np.asarray(arr[start:end], dtype=np.float32) * scale
    else:
        a = read_file(path)[start:end]
    if a.ndim == 1:
        a = a[:, None]
    if a.shape[1] == 1:
        a = np.repeat(a, 2, axis=1)
    return a


_files = {}


def read_file(path):
    if path in _files:
        return _files[path]
    key = hashlib.md5(path.encode()).hexdigest()[:16]
    wav = os.path.join(CACHE, key + '.wav')
    if not os.path.exists(wav) or os.path.getmtime(wav) < os.path.getmtime(path):
        subprocess.run(['afconvert', '-f', 'WAVE', '-d', 'LEF32@44100', path, wav], check=True, capture_output=True)
    sr, a = wavfile.read(wav)
    assert sr == SR, (path, sr)
    a = a.astype(np.float32)
    if a.ndim == 1:
        a = a[:, None]
    _files[path] = a
    return a


def write_wav(path, a, bits=24):
    """(n, 2) の float を WAV に。24bit（m4a にする前の中間）"""
    a = np.clip(a, -1, 1)
    if bits == 32:
        wavfile.write(path, SR, a.astype(np.float32))
        return
    # 24bit は scipy が直接書けないので、32bit 整数で書く（afconvert は読める）
    wavfile.write(path, SR, (a * (2 ** 31 - 1)).astype(np.int32))
