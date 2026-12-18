"""Apple の GM 音源で鳴らす楽器（チェレスタ・グロッケン・ハープ・琴など、GarageBand に録音がないもの）。
音符の並びを MIDI にして render_dls（Swift）で書き出し、(n, 2) の配列で返す。"""
import os
import json
import struct
import subprocess
import hashlib
import tempfile
import numpy as np
from scipy.io import wavfile
from audio_io import SR, CACHE

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(CACHE, 'render_dls')


def _bin():
    src = os.path.join(HERE, 'render_dls.swift')
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(src):
        subprocess.run(['swiftc', '-O', src, '-o', BIN], check=True, capture_output=True)
    return BIN


def _vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def midi_bytes(notes, ch=0, bend_range=2):
    """notes: [{t, d, m, v, bend=(始まる割合, 半音)?}]（秒）。テンポ 120（1拍 0.5秒）・1拍 960 で書く"""
    tick = lambda s: int(round(s * 1920))
    ev = [(0, bytes([0xB0 | ch, 101, 0])), (0, bytes([0xB0 | ch, 100, 0])), (0, bytes([0xB0 | ch, 6, bend_range])), (0, bytes([0xB0 | ch, 38, 0]))]
    for n in notes:
        on, off = tick(n['t']), max(tick(n['t']) + 4, tick(n['t'] + n['d']))
        ev.append((on, bytes([0x90 | ch, int(n['m']), int(max(1, min(127, n['v'])))])))
        ev.append((off, bytes([0x80 | ch, int(n['m']), 0])))
        if n.get('bend'):
            b0, amt = n['bend']
            for q in range(13):
                tt = on + int((off - on) * (b0 + (1 - b0) * q / 12))
                val = int(8192 + 8191 * max(-1, min(1, amt * (1 - (1 - q / 12) ** 2) / bend_range)))
                ev.append((tt, bytes([0xE0 | ch, val & 0x7F, val >> 7])))
            ev.append((off + 2, bytes([0xE0 | ch, 0, 64])))
    ev.sort(key=lambda e: (e[0], e[1][0] & 0xF0 != 0x80))
    trk, last = b'', 0
    trk += b'\x00\xFF\x51\x03' + (500000).to_bytes(3, 'big')
    for t, e in ev:
        trk += _vlq(t - last) + e
        last = t
    trk += b'\x00\xFF\x2F\x00'
    return b'MThd' + struct.pack('>IHHH', 6, 0, 1, 960) + b'MTrk' + struct.pack('>I', len(trk)) + trk


def render(program, notes, seconds, perc=False):
    data = midi_bytes(notes, ch=9 if perc else 0)
    key = hashlib.md5(data + f'{program}{perc}{seconds:.4f}'.encode()).hexdigest()[:20]
    wav = os.path.join(CACHE, f'dls_{key}.wav')
    if not os.path.exists(wav):
        with tempfile.TemporaryDirectory() as td:
            mid = os.path.join(td, 'a.mid')
            open(mid, 'wb').write(data)
            job = os.path.join(td, 'j.json')
            json.dump(dict(midi=mid, out=wav, program=program, perc=perc, seconds=seconds), open(job, 'w'))
            subprocess.run([_bin(), job], check=True, capture_output=True)
    sr, a = wavfile.read(wav)
    return a.astype(np.float32)
