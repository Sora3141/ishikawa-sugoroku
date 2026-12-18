#!/usr/bin/env python3
"""楽譜の検査（耳の代わり）：和音とぶつかる長い音・旋律どうしの半音のぶつかり・楽器の音域。
使い方：python3 tools/sound/check.py [名前…] [--notes]（--notes で、録音がなくて鳴らない音も1音ずつ確かめる）"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build   # noqa: E402

RANGE = {'flute': (60, 96), 'clarinet': (52, 91), 'sax': (49, 81), 'horn': (41, 77), 'horns': (41, 77), 'trumpets': (55, 82),
         'trombones': (40, 72), 'tuba': (28, 58), 'brass': (40, 82), 'strings': (36, 96), 'piano': (21, 108), 'upright': (28, 60),
         'ebass': (28, 64), 'guitar': (40, 84), 'celesta': (60, 108), 'glock': (67, 108), 'harp': (24, 103), 'marimba': (45, 96),
         'xylo': (65, 108), 'koto': (50, 86), 'shakuhachi': (59, 88), 'vibes': (53, 89), 'pizz': (36, 88), 'musicbox': (60, 103),
         'piccolo': (74, 105), 'cello': (36, 76), 'contrabass': (28, 60), 'oboe': (58, 91), 'timpani': (40, 57), 'choir': (48, 81), 'accordion': (53, 89), 'nylon': (40, 84)}
MELODIC = ('lead', 'lead2', 'counter', 'solo')


def chord_ok(pc, c):
    """和音 c の上で、長くのばしてよい音か（和音の音・よく使うテンション）。だめなら理由"""
    r = (pc - c['root']) % 12
    iv = {i % 12 for i in c['iv']}
    if r in iv:
        return None
    third = c['iv'][1] % 12 if len(c['iv']) > 1 else None
    dom = 10 in iv and third == 4
    if r == 2 and 6 not in iv:            # 9th
        return None
    if r == 9 and third == 4 and 8 not in iv:   # 13th（長三和音・属七）
        return None
    if r == 5 and third == 3:             # 11th（短三和音）
        return None
    if r == 5 and third == 4:
        return '長三和音の上の4度（ぶつかる）'
    if r == 1:
        return '短9度（ぶつかる）'
    if r == 11 and dom:
        return '属七の上の長7度'
    if r == 10 and 11 in iv:
        return 'maj7 の上の短7度'
    if r == 6 and 7 in iv:
        return '#11（とがる）'
    if r == 3 and third == 4:
        return '長三和音の上の短3度'
    if r == 8 and 7 in iv:
        return '5度の上の短6度'
    return f'和音の外（根音から {r} 半音）'


def check(name):
    kind, maker = build.load_song(name)
    if kind == 'sfx':
        return []
    song = maker()
    spec = song.build()
    meter = spec['meter']
    warn = []
    mel = [p for p in spec['parts'] if p['role'] in MELODIC and p['inst'] != 'kit']
    lay, _ = song.layout()
    for p in spec['parts']:
        if p['inst'] == 'kit':
            continue
        lo, hi = RANGE.get(p['inst'], (0, 127))
        for e in p['events']:
            if not lo <= e['m'] <= hi:
                warn.append(f"{p['name']}: 拍{e['b']:.2f} 高さ {e['m']} が音域 {lo}-{hi} の外")
                break
    for p in mel:
        for e in p['events']:
            c = song.chord_at(e['b'])
            if c is None:
                continue
            beats_len = e['d'] * spec['bpm'] / 60
            strong = abs(e['b'] % 1) < 1e-6 and (abs(e['b'] % meter) < 1e-6 or (meter == 4 and abs(e['b'] % meter - 2) < 1e-6))
            if beats_len >= .7 or (strong and beats_len >= .45):
                why = chord_ok(e['m'] % 12, c)
                if why:
                    sec = next(s['name'] for s in lay if s['start'] <= e['b'] < s['start'] + s['beats'])
                    bar = int((e['b'] - next(s['start'] for s in lay if s['name'] == sec)) // meter) + 1
                    warn.append(f"{p['name']}: {sec} {bar}小節 拍{(e['b'] % meter) + 1:g} {e['m']}（{c['sym']}）{why}")
    # 旋律どうしの半音・長7度のぶつかり（両方 0.5 拍以上重なる）
    for i, a in enumerate(mel):
        for b in mel[i + 1:]:
            for x in a['events']:
                for y in b['events']:
                    ov = min(x['t'] + x['d'], y['t'] + y['d']) - max(x['t'], y['t'])
                    if ov * spec['bpm'] / 60 >= .5 and (x['m'] - y['m']) % 12 in (1, 11):
                        warn.append(f"{a['name']}×{b['name']}: 拍{max(x['b'], y['b']):.1f} {x['m']} と {y['m']} が半音でぶつかる")
    return warn


def silent_notes(name):
    """楽器の録音がない高さ・奏法で、ほとんど鳴らない音（1音ずつ鳴らして確かめる。少し時間がかかる）"""
    import random
    import numpy as np
    kind, maker = build.load_song(name)
    if kind == 'sfx':
        return []
    spec = maker().build()
    bad = []
    for p in spec['parts']:
        if p['inst'] == 'kit':
            continue
        ins = build.inst(p['inst'])
        for m, art in sorted({(e['m'], e.get('art', 'sus')) for e in p['events']}):
            y = ins.render([dict(t=0, d=.4, m=m, v=90, art=art)], 1.0, random.Random(1))
            r = 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-12)
            if r < -60:
                bad.append(f"{p['name']}（{p['inst']}）: 高さ {m}・{art} がほとんど鳴らない（{r:.0f} dB）")
    return bad


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    names = args or [n for n, k in build.all_names().items() if k != 'sfx']
    for n in names:
        w = check(n) + (silent_notes(n) if '--notes' in sys.argv else [])
        print(f'== {n}: {len(w)} 件')
        for x in w:
            print('  ', x)
