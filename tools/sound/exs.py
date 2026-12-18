"""GarageBand / Logic の楽器の定義（.exs）を読む。

.exs は「区切り」が並んだファイル。区切りは 84 バイトの頭（種類・長さ・番号・印・名前64バイト）と中身。
  種類 0=楽器の頭 1=ゾーン（鍵盤と強さの範囲・素材のどこを使うか） 2=グループ（強さの段・音量など） 3=素材 4=パラメーター
印が TBOS のものと JBOS のもの（長さに 0x8000 の印が付く）がある。中身の並びは同じ。
consolidated（1つの大きな .caf にまとめた素材）は、ゾーンの start/end がその .caf の中の位置になる。
"""
import os
import re
import struct

SEARCH = [
    '/Library/Application Support/GarageBand/Instrument Library/Sampler/Sampler Files',
    '/Library/Application Support/Logic/EXS Factory Samples',
]


def _s8(b):
    return b - 256 if b > 127 else b


def parse(path):
    d = open(path, 'rb').read()
    i, zones, groups, samples = 0, [], [], []
    while i + 84 <= len(d):
        t, size, cid = struct.unpack('<III', d[i:i + 12])
        size &= 0x7FFF
        name = d[i + 20:i + 84].split(b'\0')[0].decode('latin1')
        ty = (t >> 24) & 0x0F
        b = d[i:i + 84 + size]
        if ty == 1:
            zones.append(dict(
                id=cid, name=name, opts=b[84], root=b[85], fine=_s8(b[86]), pan=_s8(b[87]), vol=_s8(b[88]), coarse=_s8(b[89]),
                lo=b[90], hi=b[91], vlo=b[93], vhi=b[94],
                start=struct.unpack('<I', b[96:100])[0], end=struct.unpack('<I', b[100:104])[0],
                lstart=struct.unpack('<I', b[104:108])[0], lend=struct.unpack('<I', b[108:112])[0],
                xfade=struct.unpack('<I', b[112:116])[0], loop=bool(b[117] & 1),
                group=struct.unpack('<i', b[172:176])[0], sample=struct.unpack('<i', b[176:180])[0]))
        elif ty == 2:
            r = b[84:]
            groups.append(dict(id=cid, name=name, vol=_s8(r[0]), vlo=r[5], vhi=r[6]))
        elif ty == 3:
            strs = [m.group().decode('latin1') for m in re.finditer(rb'[ -~]{4,}', b[84:])]
            folder = next((s for s in strs if s.startswith('/')), '')
            samples.append(dict(id=cid, name=name, folder=folder, consolidated='Consolidated' in strs or name.endswith('.caf') and 'onso' in name))
        i += 84 + size
    for s in samples:
        s['path'] = resolve(s)
    return dict(path=path, zones=zones, groups=groups, samples=samples)


def resolve(s):
    """素材のファイルの場所を探す（.exs に書いてある場所 → 既知のフォルダの下を名前で）"""
    cand = [os.path.join(s['folder'], s['name'])] if s['folder'] else []
    for c in cand:
        if os.path.exists(c):
            return c
    # 長い名前は「Acoustic Guitar_conso#9FC40.caf」のように縮められていることがある → # の前で始まり、拡張子が同じもの
    pre, ext = (s['name'].split('#')[0], os.path.splitext(s['name'])[1]) if '#' in s['name'] else (None, None)
    for root in SEARCH:
        for dp, _, fs in os.walk(root):
            if s['name'] in fs:
                return os.path.join(dp, s['name'])
            if pre:
                hit = [f for f in fs if f.startswith(pre) and f.endswith(ext)]
                if len(hit) == 1:
                    return os.path.join(dp, hit[0])
    return None
