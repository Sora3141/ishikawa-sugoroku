"""ジングル（短い曲。輪にしない。最後はリタルダンドで止めて、残響まで入れる）"""
from score import Song, bass, comp, pad, drums


def dest():
    """目的地に着いた：金管のファンファーレ。♭VI→♭VII→I の晴れやかな終わり。変ロ長調"""
    s = Song('dest', bpm=152, meter=4, seed=5)
    s.tail = 2.6
    s.tempo_end = (8, .78)
    s.mix = dict(hall=dict(rt=2.2, pre=.026, damp=.5, er=.3, bright=.95), keep=1.4)
    s.sec('a', 'Bb:2 Eb/Bb:2 | Gb:2 Ab:2')
    s.sec('b', 'Bb')
    s.form('a', 'b')
    s.part('trumpets', 'trumpets', role='lead').write('a', 'f ^bb4:8. bb4:16 bb4:8 d5:8 f5:4 g5:4 | ^gb5:4. gb5:8 ^ab5:4. ab5:8') \
        .write('b', 'ff ^bb5:1')
    s.part('horns', 'horns', role='counter', pan=-.25).write('a', 'f d4:2 eb4:2 | db4:2 eb4:2').write('b', 'ff d4:1')
    s.part('trombones', 'trombones', role='comp', pan=.25).gen('a', comp('X-.xX-.x', lo=46, hi=65, n=3, vel=94)) \
        .gen('b', comp('X-------', lo=46, hi=65, n=3, vel=104))
    s.part('violins', 'strings', role='lead2', pan=-.12).write('a', 'r:1 | r:2 mf ab4:16 bb4 c5 db5 eb5 f5 gb5 ab5').write('b', 'f bb5:1')
    s.part('strings', 'strings', role='pad', width=1.3).gen('b', pad(lo=50, hi=74, n=4, vel=80))
    s.part('glock', 'glock', role='perc', pan=.35).write('b', 'f d6:8 f6:8 bb6:2.')
    s.part('timpani', 'timpani', role='perc', db=2).write('a', 'f bb2:4 r:2. | gb2:4 r:4 ab2:4 r:4') \
        .write('b', 'f bb2:16 bb2 bb2 bb2 bb2 bb2 bb2 bb2 ff bb2:2')
    s.part('bass', 'ebass', role='bass').gen('a', bass('R-.RR-.R', lo=31, hi=50)).gen('b', bass('R-------', lo=31, hi=50))
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('a', drums(kick='x...x...x...x...', snare='....x.......x.xx', crash=True))
    dr.gen('b', drums(kick='x...............', crash=True))
    return s


def plus():
    """プラス駅：お金が入る。フルートと鉄琴がかけ上がり、最後に金管が「パッ」。ハ長調"""
    s = Song('plus', bpm=168, meter=4, seed=7)
    s.tail = 2.0
    s.tempo_end = (6, .85)
    s.mix = dict(keep=1.0)
    s.sec('a', 'C:2 F:2')
    s.sec('b', 'G:2 C:2')
    s.form('a', 'b')
    mel_a, mel_b = 'mf c5:8 e5 g5 c6 a5:8 c6 f6:4', 'g5:8 b5 d6 g6 ^e6:4 r:4'
    s.part('flute', 'flute', role='lead').write('a', mel_a).write('b', mel_b)
    s.part('glock', 'glock', role='lead2', pan=.3, db=-1).write('a', mel_a).write('b', mel_b)
    s.part('marimba', 'marimba', role='arp', pan=-.3).write('a', 'mf c4:8 g4 e4 g4 f4 a4 c5 a4').write('b', 'g4:8 b4 d5 b4 ^c5:4 r:4')
    s.part('pizz', 'pizz', role='comp', pan=-.15).gen(['a', 'b'], comp("x.x.x.x.", lo=55, hi=72, n=3, vel=72))
    s.part('trumpets', 'trumpets', role='counter', pan=.1).write('a', 'r:1').write('b', 'r:2 f ^g5:4 r:4')
    s.part('horns', 'horns', role='counter', pan=-.2).write('a', 'r:1').write('b', 'r:2 f ^e4:4 r:4')
    s.part('bass', 'upright', role='bass').gen('a', bass('R-5-R-5-', lo=31, hi=50)).gen('b', bass('R-5-R---', lo=31, hi=50))
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('a', drums(kick='x.......x.......', hh='x.x.x.x.x.x.x.x.', tamb='..x...x...x...x.'))
    dr.gen('b', drums(kick='x.......x.......', snare='........X.......', hh='x.x.x.x.........', crash='........x.......'))
    return s


def minus():
    """マイナス駅：お金が出ていく。トロンボーンとチューバが3つつまずいて、最後の音がしおれて下がる"""
    s = Song('minus', bpm=126, meter=6, seed=9)
    s.tail = 1.8
    s.tempo_end = (3, .8)
    s.mix = dict(hall=dict(rt=1.4, pre=.016, damp=.6, er=.4, bright=.8), keep=.8)
    s.sec('a', 'N')
    s.form('a')
    line = "mf ^g3:8 r:8 ^f#3:8 r:8 ^f3:8 r:8 e3:2.b:-2"
    s.part('trombones', 'trombones', role='lead').write('a', line)
    s.part('tuba', 'tuba', role='bass', octave=-1, db=-1).write('a', line)
    s.part('clarinet', 'clarinet', role='counter', pan=-.3).write('a', "mp r:8 c5:8' r:8 b4:8' r:8 bb4:8' r:4 a4:4 r:4")
    return s


SONGS = {'dest': ('jingle', dest), 'plus': ('jingle', plus), 'minus': ('jingle', minus)}
