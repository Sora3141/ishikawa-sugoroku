"""タイトル：旅のはじまり。金管のファンファーレで幕を開けて、ポップスの行進で進む。変ロ長調・136。
前奏4小節（ファンファーレ・ティンパニ・弦のかけ上がり）→ A（トランペット）→ B（弦が歌い、ホルンが答える）
→ C（フルートとピチカートで軽く）→ A'（全員。鉄琴と弦が重ねる）→ A へ輪"""
from score import Song, bass, comp, pad, arp, drums


def make():
    s = Song('title', bpm=136, meter=4, seed=3)
    s.mix = dict(hall=dict(rt=2.4, pre=.028, damp=.5, er=.3, bright=.95))
    s.sec('intro', 'Bb | Gm7:2 C7:2 | Ebmaj7:2 F:2 | Bb:2 F7:2')
    s.sec('A', 'Bb | Dm7 | Ebmaj7 | F7 | Gm7 | Cm7:2 F7:2 | Bb:2 Gm7:2 | C7:2 F7:2')
    s.sec('B', 'Ebmaj7 | D7 | Gm7 | Gm7/F | Cm7 | F7 | Dm7:2 G7:2 | Cm7:2 F7:2')
    s.sec('C', 'Gm7 | Ebmaj7 | Cm7 | F7sus4:2 F7:2 | Gm7 | Ebmaj7 | Am7b5:2 D7:2 | Gm7:2 F7:2')
    s.form('intro', 'A', 'B', 'C', 'A#2', loop='A')

    A = ('r:8 f4:8 bb4:8 c5:8 d5:4 f5:4 | a5:4. g5:8 f5:4 d5:4 | eb5:8 f5:8 g5:8 bb5:8~ bb5:4 g5:4 | a5:4 f5:8 eb5:8 c5:2 | '
         'd5:8 g5:8 bb5:4 a5:8 g5:8 f5:4 | eb5:4 g5:4 f5:4 a5:4 | bb5:4. f5:8 g5:4 d5:4 | e5:4 g5:8 bb5:8 a5:4 r:4')

    tp = s.part('trumpets', 'trumpets', role='lead')
    tp.write('intro', 'f ^bb4:8. bb4:16 bb4:8 d5:8 f5:4. d5:8 | g5:4. f5:8 e5:4 g5:4 | bb5:4. g5:8 a5:4 c5:4 | ^bb5:4 ^bb5:8 r:8 ^a5:4 r:4')
    tp.write('A', 'mf ' + A).rest(['B', 'C']).write('A#2', 'f ' + A)

    hn = s.part('horns', 'horns', role='counter', pan=-.25)
    guide = 'd4:1 | c4:1 | bb3:1 | a3:1 | d4:1 | bb3:2 a3:2 | d4:2 d4:2 | bb3:2 a3:2'
    hn.write('intro', 'mf d4:1 | d4:2 e4:2 | g4:2 f4:2 | f4:2 eb4:2')
    hn.write('A', 'mp ' + guide).write('A#2', 'mf ' + guide)
    hn.write('B', 'mp r:2 bb3:8 c4:8 d4:8 f4:8 | f#4:1 | g4:2 f4:2 | d4:1 | r:2 g3:8 bb3:8 c4:8 d4:8 | eb4:1 | f4:2 f4:2 | g4:2 eb4:2')

    tb = s.part('trombones', 'trombones', role='comp', pan=.25)
    tb.gen('intro', comp('X-.xX-..', lo=46, hi=65, n=3, vel=92))
    tb.gen('A#2', comp('x-.x..x.', lo=46, hi=65, n=3, vel=78, gate=.6))

    tim = s.part('timpani', 'timpani', role='perc', db=2)
    tim.write('intro', 'f bb2:4 r:2. | g2:4 r:4 c3:4 r:4 | eb3:4 r:4 f2:4 r:4 | bb2:4 r:4 f2:8 f2:16 f2 f2:4')

    vln = s.part('violins', 'strings', role='lead', pan=-.12)
    vln.write('intro', 'r:1 | r:1 | r:1 | r:2 mf f4:16 g4 a4 bb4 c5 d5 eb5 f5')
    vln.write('B', 'mf g5:2. bb5:4 | a5:4. f#5:8 d5:2 | bb5:4 a5:8 bb5:8 d6:4 bb5:4 | a5:2 g5:4 f5:4 | '
                   'g5:2. eb5:4 | f5:4. a5:8 c6:4 eb6:4 | d6:4 c6:4 b5:4 d6:4 | eb6:4 d6:8 c6:8 a5:4 f5:4')
    s.part('violins_hi', 'strings', role='lead2', pan=-.2, octave=1, db=-2).write('A#2', 'f ' + A)

    st = s.part('strings', 'strings', role='pad', width=1.3)
    st.gen(['A', 'A#2'], pad(lo=53, hi=74, n=4, vel=60))
    st.gen('B', pad(lo=46, hi=65, n=3, vel=54))
    st.gen('C', pad(lo=55, hi=76, n=4, vel=46))

    pno = s.part('piano', 'piano', role='comp', pan=.2, width=.8)
    pno.gen(['A', 'A#2'], comp('x-.x-.x-', lo=58, hi=77, n=4, vel=70))
    pno.gen('B', comp('x-o-x-o-', lo=58, hi=77, n=4, vel=66))
    pno.gen('C', arp('0 1 2 3 4 3 2 1', lo=55, hi=84, vel=54, add=[14]))

    fl = s.part('flute', 'flute', role='lead', pan=.1)
    fl.write('C', 'mp r:4 d5:8 f5:8 g5:4 bb5:4 | g5:2 eb5:4 f5:4 | g5:4. f5:8 eb5:4 c5:4 | bb4:2 a4:2 | '
                  'r:4 d5:8 f5:8 g5:4 d6:4 | bb5:2 g5:4 bb5:4 | c6:4 a5:4 f#5:4 a5:4 | g5:2 a5:4 c6:4')
    s.part('pizz', 'pizz', role='arp', pan=-.3).gen('C', arp('0 . 2 . 1 . 3 .', lo=50, hi=79, vel=70))
    s.part('glock', 'glock', role='perc', pan=.35, octave=1, db=-3).write('A#2', 'mf ' + A)

    b = s.part('bass', 'ebass', role='bass')
    b.gen('intro', bass('R---R---', lo=31, hi=50))
    b.gen(['A', 'A#2'], bass('R-.R5-W-', lo=31, hi=50))
    b.gen('B', bass('R-R-5-A-', lo=31, hi=50))
    b.gen('C', bass('R---5---', lo=31, hi=50))

    dr = s.part('drums', 'kit', role='drums')
    dr.gen('intro', drums(kick='x.......x.......', snare='............g.g.', fill='tom', crash=True))
    dr.gen('A', drums(kick='x.....x.x.......', snare='....x.......x...', hh='x.x.x.x.x.x.x.x.', fill='snare', crash=True))
    dr.gen('B', drums(kick='x.......x.x.....', snare='....x.......x...', ride='x.x.x.x.x.x.x.x.', fill='tom', crash=True))
    dr.gen('C', drums(kick='x.......x.......', side='....x.......x...', hh='x...x...x...x...', fill='light'))
    dr.gen('A#2', drums(kick='x.....x.x.......', snare='....x.......x..g', hh='x...x...x...x...', hhopen='..x...x...x...x.', fill='snare', crash=True))
    return s


SONGS = {'title': ('bgm', make)}
