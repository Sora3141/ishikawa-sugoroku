"""曲の楽譜を MIDI ファイル（SMF 形式1）にする。GarageBand・Logic で開いて、楽器を替えたり手で直したりできるように。
パートごとに1トラック（名前つき）。音の位置は拍にそろえたもの（人の手のゆれは入れない）。ドラムは10チャンネルの GM の打楽器の番号へ"""
import struct

PROGRAM = {
    'piano': 0, 'epiano': 4, 'celesta': 8, 'glock': 9, 'musicbox': 10, 'vibes': 11, 'marimba': 12, 'xylo': 13, 'tubular': 14, 'organ': 19,
    'accordion': 21, 'harmonica': 22, 'nylon': 24, 'guitar': 25, 'steelgtr': 25, 'upright': 32, 'ebass': 33, 'pizz': 45, 'harp': 46,
    'timpani': 47, 'cello': 42, 'contrabass': 43, 'strings': 48, 'choir': 52, 'oohs': 53, 'trumpets': 56, 'trombones': 57, 'tuba': 58, 'horn': 60, 'horns': 60, 'brass': 61,
    'sax': 65, 'clarinet': 71, 'piccolo': 72, 'flute': 73, 'panflute': 75, 'shakuhachi': 77, 'whistle': 78, 'ocarina': 79,
    'bellpad': 88, 'brightpad': 89, 'skypad': 91, 'shamisen': 106, 'koto': 107, 'kalimba': 108, 'steeldrum': 114, 'taiko': 116,
}
DRUM = {'kick': 36, 'snare': 38, 'rim': 37, 'side': 37, 'snare2': 40, 'hh': 42, 'hh2': 42, 'hhhalf': 42, 'hhopen': 46, 'hhwide': 46,
        'hhfoot': 44, 'tomlo': 43, 'tommid': 47, 'tomhi': 50, 'crash': 49, 'crash2': 57, 'ride': 51, 'bell': 53, 'rideedge': 59, 'splash': 55,
        'clap': 39, 'tamb': 54, 'shaker': 70, 'cowbell': 56, 'sticks': 75}
PPQ = 480


def _vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append(0x80 | (n & 0x7F))
        n >>= 7
    return bytes(reversed(out))


def _track(events):
    """events：[(tick, bytes)] → MTrk"""
    data, last = b'', 0
    for tick, msg in sorted(events, key=lambda e: (e[0], e[1][0] & 0xF0 != 0x80)):   # 同じ時刻なら、音を止めるのが先
        data += _vlq(tick - last) + msg
        last = tick
    data += b'\x00\xff\x2f\x00'
    return b'MTrk' + struct.pack('>I', len(data)) + data


def write(path, spec):
    """spec：Song.build() の結果"""
    bpm, meter = spec['bpm'], spec['meter']
    tempo = [(0, b'\xff\x51\x03' + struct.pack('>I', int(60_000_000 / bpm))[1:]),
             (0, b'\xff\x58\x04' + bytes([meter, 2, 24, 8]))]
    tracks = [_track(tempo)]
    ch = 0
    for p in spec['parts']:
        if not p['events']:
            continue
        name = p['name'].encode('utf-8')
        evs = [(0, b'\xff\x03' + _vlq(len(name)) + name)]
        drum = p['inst'] in ('kit', 'gmperc')
        if drum:
            c = 9
        else:
            c = ch
            ch = (ch + 1) % 16
            if ch == 9:
                ch = 10
            evs.append((0, bytes([0xC0 | c, PROGRAM.get(p['inst'], 0)])))
        for e in p['events']:
            on = int(round(e['b'] * PPQ))
            if drum:
                m = DRUM.get(e['piece']) if 'piece' in e else e.get('m')
                if m is None:
                    continue
                d = PPQ // 8
            else:
                m = e['m']
                d = max(1, int(round(e['d'] * bpm / 60 * PPQ)))
            v = max(1, min(127, int(round(e['v']))))
            evs.append((on, bytes([0x90 | c, m & 0x7F, v])))
            evs.append((on + d, bytes([0x80 | c, m & 0x7F, 0])))
        tracks.append(_track(evs))
    with open(path, 'wb') as f:
        f.write(b'MThd' + struct.pack('>IHHH', 6, 1, len(tracks), PPQ) + b''.join(tracks))
