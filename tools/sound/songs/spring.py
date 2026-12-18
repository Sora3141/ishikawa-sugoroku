"""春（3〜5月のフィールド）：桜の兼六園と、水を張った田んぼの道を、てくてく行く。ト長調・112。
前奏4小節 → A（フルート）→ A'（クラリネットが下で支える）→ B（ひろがる）→ A の変奏（クラリネットが歌い、フルートは休む）→ A'（全員）→ A へ輪"""
from score import Song, bass, comp, pad, arp, drums


def make():
    s = Song('spring', bpm=112, meter=4, seed=11)
    s.sec('intro', 'Gmaj7 | Cmaj7 | Gmaj7 | Am7:2 D7:2')
    s.sec('A', 'Gmaj7 | Bm7 | Em7:2 Am7:2 | Dm7:2 G7:2 | Cmaj7 | Cm6 | Bm7:2 E7:2 | Am7:2 D7:2')
    s.sec('A2', 'Gmaj7 | Bm7 | Em7:2 Am7:2 | Dm7:2 G7:2 | Cmaj7 | Cm6 | Am7:2 D7:2 | G')
    s.sec('B', 'Cmaj7 | D/C | Bm7 | Em7 | Am7 | Bm7 | Cmaj7:2 D:2 | D7sus4:2 D7:2')
    s.form('intro', 'A', 'A2', 'B', 'A#c', 'A2#2', loop='A')

    A = ('mf r:8 d5:8 g5 b5 a5:4. g5:8 | f#5:4 d5:4 b4:4 r:8 d5:8 | e5:8 g5 b5 d6 c6:4. b5:8 | a5:4 g5:8 f5 d5:2 | '
         'e5:8 g5 c6 e6 d6:4. c6:8 | eb6:4 c6:8 a5 g5:2 | f#5:4 d5:8 b5 e5:4 g#5:8 b5 | a5:4. g5:8 f#5:2')
    A2 = ('mf r:8 d5:8 g5 b5 d6:4. b5:8 | a5:4 f#5:4 d5:4 r:8 d5:8 | e5:8 g5 b5 e6 d6:4. b5:8 | c6:4 b5:8 a5 g5:4 f5:4 | '
          '< e5:8 g5 c6 e6 f g6:4. e6:8 | eb6:4. d6:8 c6:4 a5:4 | mf b5:4 a5:8 g5 a5:4 c6:4 | b5:2. r:4')
    B = ('mf g5:4. e5:8 b5:2 | a5:4. f#5:8 d6:2 | b5:4 a5:8 f#5 d5:4 f#5:4 | g5:2. r:4 | '
         '< c5:8 e5 a5 c6 b5:4 a5:4 | a5:8 b5 d6 f#6 f e6:4 d6:4 | e6:4 d6:8 c6 a5:4 f#5:4 | mf g5:2 f#5:2')

    fl = s.part('flute', 'flute', role='lead', pan=.05, send=(.2, 0))
    fl.write('intro', 'r:1 | r:1 | mp b5:4. a5:8 g5:4 d5:4 | e5:4 g5:4 a5:4 r:4')
    fl.write('A', A).write('A2', A2).write('B', B).rest('A#c').write('A2#2', A2)

    # クラリネット：A' と B では下で支える声部、A の変奏では主役（1オクターブ下で A を歌う）
    cl = s.part('clar', 'clarinet', role='counter', pan=-.3)
    cl.write(['A2', 'A2#2'], 'mp b4:2 f#4:2 | f#4:2 a4:2 | g4:2 g4:2 | f4:2 f4:2 | e4:2 g4:2 | eb4:2 g4:2 | a4:2 c5:4 a4:4 | b4:1')
    cl.write('B', 'mp r:2 c5:8 d5 e5 g5 | r:2 d5:8 e5 f#5 a5 | d5:1 | e5:2. r:4 | e4:2 a4:2 | b4:2 d5:2 | c5:2 a4:2 | a4:2 c5:2')
    cl2 = s.part('clar_solo', 'clarinet', role='lead', pan=-.1, octave=-1, db=-1)
    cl2.write('A#c', A)

    # ピアノ：3-3-2 のはずむ刻み。前奏と変奏はやわらかく分散
    pno = s.part('piano', 'piano', role='comp', pan=.22, width=.8)
    pno.gen(['A', 'A2', 'B', 'A2#2'], comp('x--x--x-', lo=57, hi=76, n=4, vel=66, add=[14]))
    pno.gen(['intro', 'A#c'], arp('0 2 3 4 5 4 3 2', lo=55, hi=86, vel=56, add=[14]))

    s.part('bass', 'upright', role='bass').gen(['A', 'A2', 'B', 'A2#2'], bass('R---5-W-', lo=31, hi=50)) \
        .gen(['intro', 'A#c'], bass('R-------', lo=31, hi=50))

    st = s.part('strings', 'strings', role='pad', width=1.3)
    st.gen(['intro', 'A2', 'B', 'A#c', 'A2#2'], pad(lo=55, hi=79, n=4, vel=58))

    hp = s.part('harp', 'harp', role='arp', pan=-.4)
    hp.gen(['intro', 'B'], arp('0 1 2 3 4 5 6 5 4 3 2 1 2 3 4 5', lo=43, hi=91, vel=60, n=7))

    gl = s.part('glock', 'glock', role='perc', pan=.4, db=-2)
    gl.write('A2#2', 'r:8 d6:8 g6 b6 r:2 | r:1 | r:8 e6:8 g6 b6 r:2 | r:1 | r:8 g6:8 c7 e7 r:2 | r:1 | r:1 | b6:2 r:2')

    dr = s.part('drums', 'kit', role='drums')
    dr.gen('intro', drums(fill='light', shaker='................'))
    dr.gen('A', drums(kick='x.......x.x.....', side='....x.......x...', hh='x.o.x.o.x.o.x.o.', fill='light'))
    dr.gen(['A2', 'A2#2'], drums(kick='x.......x.x.....', snare='....x.......x...', hh='x.o.x.o.x.o.x.o.', shaker='.g.g.g.g.g.g.g.g', fill='snare', crash=True))
    dr.gen('B', drums(kick='x.....x...x.....', snare='....x.......x...', ride='x.o.x.o.x.o.x.o.', fill='tom', crash=True))
    dr.gen('A#c', drums(kick='x...............', side='............x...', hh='x...o...x...o...', fill='light'))
    return s


SONGS = {'spring': ('bgm', make)}
