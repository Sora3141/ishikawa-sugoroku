"""楽器の一覧。名前 → 鳴らし方（録音の .exs・Alchemy の1音ずつの録音・Apple の GM 音源・生ドラム）。

どの楽器も render(notes, seconds, rnd) で (n, 2) を返す。notes は [{t, d, m, v, art?, legato?, bend?, vib?}]（秒）。
"""
import os
import re
import glob
import math
import numpy as np
from audio_io import SR, read_file
from sampler import ExsInstrument, mix_into, _cubic, db
import dls

LOGIC = '/Library/Application Support/Logic/Sampler Instruments/'
ORCH = LOGIC + '09 Orchestral/'
ALC = '/Library/Application Support/Logic/Alchemy Samples/'
DKD = LOGIC + '03 Drums & Percussion/04 Drum Kit Designer/'


class Exs:
    """art（奏法）ごとに .exs を持てる。'sus' が基本"""
    def __init__(self, arts, **kw):
        self.arts = {k: (ExsInstrument(v, **kw) if isinstance(v, str) else ExsInstrument(v[0], **{**kw, **v[1]})) for k, v in arts.items()}

    def render(self, notes, seconds, rnd):
        out = np.zeros((int(seconds * SR) + 1, 2), np.float32)
        for n in notes:
            inst = self.arts.get(n.get('art', 'sus')) or self.arts['sus']
            y = inst.note(n['m'], n['v'], n['d'], rnd, legato=n.get('legato', False), bend=n.get('bend'), vib=n.get('vib'), rel=n.get('rel'))
            mix_into(out, y, int(n['t'] * SR))
        return out


class Folder:
    """Alchemy の「名前 C4.wav」のように1音ずつ録ったもの。近い高さの録音を速さで合わせる"""
    NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

    def __init__(self, folder, release=.4, attack=.004, vel_db=20, trim=0, max_len=None, bright=None, start=0.0):
        self.samples = []
        for f in glob.glob(os.path.join(folder, '*.wav')):
            m = re.search(r' ([A-G])(#?)(-?\d)\.wav$', f)
            if m:
                midi = 12 * (int(m.group(3)) + 2) + self.NOTE[m.group(1)] + (1 if m.group(2) else 0)   # Alchemy は C3=60
                self.samples.append((midi, f))
        self.samples.sort()
        assert self.samples, folder
        self.release, self.attack, self.vel_db, self.trim, self.max_len, self.bright, self.start = release, attack, vel_db, trim, max_len, bright, start
        self._lvl = {}

    def render(self, notes, seconds, rnd):
        out = np.zeros((int(seconds * SR) + 1, 2), np.float32)
        for n in notes:
            root, f = min(self.samples, key=lambda s: abs(s[0] - n['m']) + (0.1 if s[0] < n['m'] else 0))
            src = read_file(f)
            if src.shape[1] == 1:
                src = np.repeat(src, 2, 1)
            if f not in self._lvl:
                self._lvl[f] = 10 * math.log10(float((src[:int(.3 * SR)].astype(np.float64) ** 2).mean()) + 1e-12)
            ratio = 2 ** ((n['m'] - root) / 12)
            n_on = int(n['d'] * SR)
            n_tot = n_on + int(self.release * 3 * SR)
            if self.max_len:
                n_tot = min(n_tot, int(self.max_len * SR))
            pos = int(self.start * SR) + np.arange(n_tot) * ratio
            pos = pos[pos < len(src) - 3]
            y = _cubic(src, pos)
            env = np.ones(len(y), np.float32)
            a = int(self.attack * SR)
            env[:a] = np.linspace(0, 1, a)[:len(env[:a])]
            if len(y) > n_on:
                env[n_on:] *= np.exp(-np.arange(len(y) - n_on) / SR / (self.release / 6.9))
            f2 = min(len(y), int(.05 * SR))
            env[-f2:] *= np.linspace(1, 0, f2)
            vv = max(1, min(127, n['v']))
            y = y * env[:, None] * db(-self.vel_db * (1 - vv / 127) - 20 - self._lvl[f] + self.trim)
            mix_into(out, y, int(n['t'] * SR))
        return out


class GM:
    """Apple の GM 音源（1本ずつ Swift で書き出す）"""
    def __init__(self, program, perc=False, trim=0.0):
        self.program, self.perc, self.trim = program, perc, trim

    def render(self, notes, seconds, rnd):
        a = dls.render(self.program, notes, seconds + 3, perc=self.perc)[:int(seconds * SR) + 1]
        out = np.zeros((int(seconds * SR) + 1, 2), np.float32)
        out[:len(a)] = a
        return out * db(self.trim)


class Kit:
    """生ドラム（Drum Kit Designer の SoCal Kit）。音符の m の代わりに piece（下の PIECES の名前）を使う。
    ハイハットは開き具合の段（o1 閉じ〜o7 開き）を選べる。閉じたハイハット・足で閉じると、鳴っている開いた音を止める"""
    PIECES = {
        'kick': (36, None), 'snare': (38, None), 'rim': (40, None), 'side': (37, None), 'snare2': (32, None),
        'hh': (42, 'o1'), 'hh2': (42, 'o2'), 'hhhalf': (42, 'o4'), 'hhopen': (46, 'o6'), 'hhwide': (46, 'o7'), 'hhfoot': (33, 'foot'),
        'tomlo': (43, None), 'tommid': (47, None), 'tomhi': (48, None),
        'crash': (49, None), 'crash2': (57, None), 'ride': (51, None), 'bell': (53, None), 'rideedge': (59, None), 'splash': (31, 'splash'),
    }

    # 太鼓ごとの大きさ（dB）。録音のままだとハイハット・シンバルが明るく大きすぎて、全体がシャリシャリする
    PIECE_DB = {'hh': -6, 'hh2': -6, 'hhhalf': -6, 'hhopen': -7, 'hhwide': -8, 'hhfoot': -6, 'crash': -5, 'crash2': -5, 'splash': -6,
                'ride': -6, 'bell': -6, 'rideedge': -6, 'shaker': -6, 'tamb': -5, 'side': -2}

    def __init__(self, trim=0.0, vel_db=30, curve=1.6):
        path = DKD + 'Drum Kit Designer/Stereo/SoCal Kit.exs'
        self.parts = {}
        for name, (key, g) in self.PIECES.items():
            self.parts[name] = ExsInstrument(path, group_filter=(lambda gn, z, k=key, g=g: z['lo'] == k and (g is None or gn.split(':')[2] == g)),
                                             release=0, attack=0, vel_db=vel_db, vel_curve=curve, tail_fade=.25, trim=trim)
        perc = lambda f, flt=None, **kw: ExsInstrument(DKD + f, group_filter=flt, release=0, attack=0, vel_db=vel_db, vel_curve=curve, tail_fade=.2, trim=trim, **kw)
        self.parts['clap'] = perc('Drum Kit Designer Claps/Stereo/AP v1 Claps.exs', lambda gn, z: 'tight' in gn)
        self.parts['tamb'] = perc('Drum Kit Designer Tambourine/Stereo/AP v1 Tambourine.exs')
        self.parts['shaker'] = perc('Drum Kit Designer Shaker/Stereo/AP v1 Shaker.exs')
        self.parts['cowbell'] = perc('Drum Kit Designer Cowbell/Stereo/AP v1 Cowbell.exs', lambda gn, z: 'open' in gn)
        self.parts['sticks'] = perc('Drum Kit Designer Sticks/Stereo/AP v1 Sticks.exs')

    def render(self, hits, seconds, rnd):
        """hits：[{t, piece, v}]"""
        out = np.zeros((int(seconds * SR) + 1, 2), np.float32)
        hits = sorted(hits, key=lambda h: h['t'])
        HH = ('hh', 'hh2', 'hhfoot', 'hhhalf', 'hhopen', 'hhwide')
        for k, h in enumerate(hits):
            inst = self.parts[h['piece']]
            m = self.PIECES.get(h['piece'], (None,))[0]
            if m is None:
                m = inst.zones[0]['lo']
            y = inst.note(m, h['v'], None, rnd) * db(self.PIECE_DB.get(h['piece'], 0))   # 録音の終わりまで（余韻を切らない）
            if h['piece'] in ('hhopen', 'hhwide', 'hhhalf'):
                # 開いたハイハットは、次にハイハットを打つ（閉じる）ところで 40ミリ秒で止める
                nxt = next((g['t'] for g in hits[k + 1:] if g['piece'] in HH), None)
                if nxt is not None:
                    cut = int((nxt - h['t']) * SR)
                    if cut < len(y):
                        f = min(len(y) - cut, int(.04 * SR))
                        y = y.copy()
                        y[cut:cut + f] *= (np.linspace(1, 0, f) ** 2)[:, None]
                        y[cut + f:] = 0
            mix_into(out, y, int(h['t'] * SR))
        return out


def lib():
    """楽器の名前 → 作り方（使うときに作る）"""
    sus_brass = dict(release=.18, attack=.004, vel_db=16, bright=(1400, 16000))
    sus_wind = dict(release=.16, attack=.006, vel_db=16)   # 木管の録音はもともとこもり気味なので、弱さでこもらせない
    stac = dict(release=.08, attack=.002, vel_db=16, bright=(2000, 16000))
    G = lambda p, **kw: (lambda: GM(p, **kw))
    return {
        'piano': lambda: Exs({'sus': LOGIC + '01 Acoustic Pianos/Steinway Grand Piano 2.exs'}, group_filter=lambda g, z: 'pedal' not in g,
                             release=.22, release_nodamp=1.4, attack=.0005, vel_db=26, vel_curve=1.1, tail_fade=1.2, key_db=-1.0),
        'guitar': lambda: Exs({'sus': (LOGIC + '08 Guitars/Acoustic Guitar.exs', dict(group_filter=lambda g, z: g.endswith('_Main') or g.endswith('_Main '))),
                               'mute': (LOGIC + '08 Guitars/Acoustic Guitar.exs', dict(group_filter=lambda g, z: g.endswith('_Mute'), release=.05))},
                              release=.25, attack=.001, vel_db=22, tail_fade=.8),
        'strings': lambda: Exs({'sus': ORCH + '09 Strings/String Ensemble.exs'}, release=.45, attack=.02, vel_db=14, bright=(1500, 16000), skip_legato=.09),
        'flute': lambda: Exs({'sus': ORCH + '01 Woodwinds/Flute Solo Legato.exs', 'stac': (ORCH + '01 Woodwinds/Flute Solo Staccato.exs', stac)}, **sus_wind),
        'clarinet': lambda: Exs({'sus': ORCH + '01 Woodwinds/Clarinet Solo Legato.exs', 'stac': (ORCH + '01 Woodwinds/Clarinet Solo Staccato.exs', stac)}, **sus_wind),
        'sax': lambda: Exs({'sus': ORCH + '01 Woodwinds/Alto Sax.exs'}, **sus_wind),
        'horn': lambda: Exs({'sus': ORCH + '02 Brass/French Horn Solo Legato.exs', 'stac': (ORCH + '02 Brass/French Horn Solo Staccato.exs', stac)}, **sus_brass),
        'horns': lambda: Exs({'sus': ORCH + '02 Brass/French Horns Legato.exs', 'stac': (ORCH + '02 Brass/French Horns Staccato.exs', stac)}, **sus_brass),
        'trumpets': lambda: Exs({'sus': ORCH + '02 Brass/Trumpets Legato.exs', 'stac': (ORCH + '02 Brass/Trumpets Staccato.exs', stac)}, **sus_brass),
        'trombones': lambda: Exs({'sus': ORCH + '02 Brass/Trombones Legato.exs', 'stac': (ORCH + '02 Brass/Trombones Staccato.exs', stac)}, **sus_brass),
        'tuba': lambda: Exs({'sus': ORCH + '02 Brass/Tuba Solo Legato.exs', 'stac': (ORCH + '02 Brass/Tuba Solo Staccato.exs', stac)}, **sus_brass),
        'brass': lambda: Exs({'sus': ORCH + '02 Brass/Full Brass Legato.exs', 'stac': (ORCH + '02 Brass/Full Brass Staccato.exs', stac)}, **sus_brass),
        'upright': lambda: Exs({'sus': LOGIC + '02 Bass/01 Acoustic Bass/Upright Jazz Bass.exs'}, release=.12, attack=.002, vel_db=14),
        'ebass': lambda: Exs({'sus': LOGIC + '02 Bass/02 Electric Bass/Fingerstyle Electric Bass.exs'}, release=.08, attack=.002, vel_db=14),
        'bellpad': lambda: Folder(ALC + 'Mallets/Metal Mallets/Bell Attack Pad', release=1.2, vel_db=18),
        'brightpad': lambda: Folder(ALC + 'Pads/Analog/Lush Bright Pad', release=1.0, attack=.08, vel_db=10),
        'skypad': lambda: Folder(ALC + 'Pads/Digital/Beautiful Sky', release=1.2, attack=.1, vel_db=10),
        'epiano': lambda: Folder(ALC + 'Keys/Electric Pianos/EPiano Mrk II', release=.3, vel_db=22),
        'celesta': G(8), 'glock': G(9), 'musicbox': G(10), 'vibes': G(11), 'marimba': G(12), 'xylo': G(13), 'tubular': G(14),
        'organ': G(19), 'accordion': G(21), 'harmonica': G(22), 'nylon': G(24), 'steelgtr': G(25), 'pizz': G(45), 'harp': G(46),
        'cello': G(42), 'contrabass': G(43),   # 弦の合奏の録音は C2 より下がないので、低い弦は GM で足す
        'timpani': G(47), 'choir': G(52), 'oohs': G(53), 'piccolo': G(72), 'panflute': G(75), 'shakuhachi': G(77), 'whistle': G(78),
        'ocarina': G(79), 'shamisen': G(106), 'koto': G(107), 'kalimba': G(108), 'taiko': G(116), 'steeldrum': G(114),
        'gmperc': G(0, perc=True), 'kit': lambda: Kit(),
    }
