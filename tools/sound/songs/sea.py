"""船の航路：日本海を船で行くあいだ。海風にゆられる 8分の6拍子（付点4分＝116）。ヘ長調。
8分の6は、1小節を付点4分2つ（meter=2・1拍＝付点4分）で数える。[ ] の中は3連（4分＝8分2つぶん、8分＝8分1つぶん）。
前奏4小節（ハープのさざ波と弦のふくらみ、鉄琴のきらめき）→ A（フルートが波に乗って歌う）
→ B（ニ短調から：弦が大きく歌い、フルートがあいだで答える。ホルンがやわらかく支える）
→ A'（フルートの主題に、チェロの対旋律と鉄琴のきらめき、タンブリン）
→ C（凪：変ロの和音の上でクラリネットがゆったり）→ C'（フルートが上に重なり、船の鐘が鳴る）→ A へ輪"""
from score import Song, bass, comp, pad, arp

V = {'X': 120, 'x': 98, 'o': 78, 'g': 46}


def kit(*bars, last=None, crash=False):
    """ドラムを1小節ずつの型で並べる（区間が長ければくり返す）。last は最後の小節（フィル）、crash は区間の頭のシンバル"""
    def fn(ctx):
        n = int(round(ctx['beats'] / ctx['meter']))
        out = []
        for k in range(n):
            src = last if (last and k == n - 1) else bars[k % len(bars)]
            for piece, pat in src.items():
                pat = pat.replace(' ', '')
                unit = ctx['meter'] / len(pat)
                out += [dict(b=k * ctx['meter'] + i * unit, piece=piece, v=V[ch]) for i, ch in enumerate(pat) if ch != '.']
        if crash:
            out = [o for o in out if not (o['b'] == 0 and o['piece'] in ('hh', 'ride'))] + [dict(b=0, piece='crash', v=96)]
        return out
    return fn


def make():
    s = Song('sea', bpm=116, meter=2, seed=41)
    s.mix = dict(hall=dict(rt=2.6, pre=.026, damp=.45, er=.3, bright=1.0))
    s.sec('intro', 'Fmaj7 | Bb/F | Fmaj7 | C7sus4:4 C7:4')
    s.sec('A', 'F | Am7 | Bbmaj7 | C7sus4:4 C7:4 | F | Dm7 | Gm7 | C7 | '
               'F | A7 | Dm | Bbm6 | F/C | D7 | Gm7:4 C7:4 | F:4 C7:4')
    s.sec('B', 'Dm | Bb | C | F/A | Gm7 | Bb/C | Am7 | Dm7 | '
               'Bbmaj7 | C/Bb | Am7 | Dm7 | Gm7 | Bb/C | C7sus4 | C7')
    s.sec('C', 'Bbmaj7 | C/Bb | Am7 | Dm7 | Gm7 | Am7:4 Dm7:4 | Gm7 | C7sus4:4 C7:4')
    s.form('intro', 'A', 'B', 'A#2', 'C', 'C#2', loop='A')

    # 主題（フルート）：ド・ファ・ラと波を上って、高いドで一息。12小節目の Bbm6 で少しさびしく
    # 後半（9小節目〜）は少しずつふくらんで 11小節目でいちばん強く、終わりへ向けて引いていく
    A = ('[c5:8 f5 a5] c6:4 | [e6:4 d6:8] c6:4 | [d6:4 c6:8 bb5:4 a5:8] | f5:4 [e5:4 c5:8] | '
         '[c5:8 f5 a5] c6:4 | [f6:4 e6:8] d6:4 | [bb5:4 a5:8 g5:4 bb5:8] | [e5:4 f5:8] g5:4 | '
         '< [c5:8 f5 a5] c6:4 | [e6:4 c#6:8] a5:4 | f [d6:4 e6:8 f6:4 e6:8] | [f6:4 db6:8] bb5:4 | '
         '> a5:4 [c6:4 a5:8] | [f#5:4 a5:8 c6:4 d6:8] | [bb5:4 a5:8] [g5:4 e5:8] | mp f5:4 r:4')
    fl = s.part('flute', 'flute', role='lead', pan=.06, send=(.22, 0))
    fl.write('A', 'mf ' + A).write('A#2', 'mf ' + A)
    # B ではフルートは弦ののばす音のあいだに答える
    s.part('flute_answer', 'flute', role='counter', pan=.24, send=(.26, 0)).write(
        'B', 'mp r:4 [d6:8 e6 f6] | r:2 | r:4 [e6:8 f6 g6] | r:2 | r:2 | r:4 [f6:8 d6 bb5] | r:2 | r:4 [c6:8 d6 f6] | '
             'r:4 [bb5:8 d6 f6] | r:2 | r:4 [g6:8 e6 c6] | r:2 | r:2 | r:2 | r:4 [bb5:8 c6 f6] | r:2').write(
        'C#2', 'mp f6:2 | e6:2 | c6:4 [b5:4 a5:8] | a5:2 | d6:2 | c6:4 a5:4 | d6:4 [f6:4 d6:8] | c6:4 bb5:4')

    # 弦：B で大きく歌う
    s.part('violins', 'strings', role='lead', pan=-.1).write(
        'B', 'mf a5:2 | [bb5:4 a5:8] f5:4 | g5:2 | [a5:4 c6:8] f6:4 | f6:4 [d6:4 bb5:8] | c6:2 | [e6:4 d6:8] c6:4 | a5:2 | '
             '< d6:2 | [e6:4 d6:8] c6:4 | e6:2 | [f6:4 e6:8] d6:4 f | [d6:4 c6:8] bb5:4 | [bb5:4 a5:8] g5:4 | > f5:2 | e5:2 mp')
    # チェロの対旋律（A'）
    s.part('cello', 'strings', role='counter', pan=-.25).write(
        'A#2', 'mp a3:2 | g3:2 | f3:4 [d4:4 f4:8] | c4:4 [bb3:4 g3:8] | a3:2 | [c4:4 a3:8] f3:4 | bb3:2 | [e3:4 g3:8] bb3:4 | '
               'c4:2 | c#4:2 | a3:2 | db4:2 | c4:2 | c4:4 [a3:4 f#3:8] | d4:4 bb3:4 | a3:4 [g3:4 e3:8]')
    # クラリネット：凪のところの歌
    s.part('clar', 'clarinet', role='lead', pan=.12).write(
        'C', 'mp [d5:4 f5:8] a5:4 | [g5:4 e5:8] c5:4 | e5:2 | [f5:4 e5:8] d5:4 | [d5:4 f5:8] bb5:4 | a5:4 [f5:4 d5:8] | '
             '[bb5:4 a5:8 g5:4 bb5:8] | f5:4 e5:4')

    st = s.part('strings', 'strings', role='pad', width=1.4)
    st.gen('intro', pad(lo=53, hi=77, n=4, vel=50))
    st.gen(['A', 'A#2'], pad(lo=53, hi=76, n=4, vel=56))
    st.gen('B', pad(lo=50, hi=72, n=4, vel=62))
    st.gen('C', pad(lo=55, hi=79, n=4, vel=46))
    s.part('horns', 'horns', role='pad', pan=-.2).gen('B', pad(lo=50, hi=67, n=3, vel=56))

    # ハープ：8分で上り下りする波。B と前奏は16分でこまかく
    hp = s.part('harp', 'harp', role='arp', pan=-.32)
    hp.gen('intro', arp('0 1 2 3 4 5 6 5 4 3 2 1', lo=41, hi=86, vel=56, n=7))
    hp.gen(['A', 'A#2'], arp('0 1 2 3 2 1', lo=41, hi=77, vel=60, n=5))
    hp.gen('B', arp('0 1 2 3 4 5 6 5 4 3 2 1', lo=41, hi=86, vel=58, n=7))
    hp.gen('C', arp('0 2 3 4 3 2', lo=46, hi=82, vel=52, add=[14]))

    s.part('vibes', 'vibes', role='comp', pan=.3).gen('C', comp('x--o--', lo=57, hi=79, n=4, vel=58, add=[14]))

    b = s.part('bass', 'upright', role='bass')
    b.gen('intro', bass('R-----', lo=33, hi=52))
    b.gen(['A', 'A#2'], bass('R--5--', lo=33, hi=52))
    b.gen('B', bass('R----5', lo=33, hi=52))
    b.gen('C', bass('R-----', lo=33, hi=52))

    # 鉄琴：日の光が波にきらめく
    gl = s.part('glock', 'glock', role='perc', pan=.36, db=-2)
    gl.write('intro', 'r:2 | r:2 | mp r:4 [c6:8 f6 a6] | g6:4 r:4')
    gl.write('A#2', 'mp r:4 [c7:8 a6 f6] | r:2 | r:2 | r:2 | r:4 [c7:8 a6 f6] | r:2 | r:2 | r:4 [g6:8 bb6 c7] | '
                    'r:4 [c7:8 a6 f6] | r:4 [e6:8 a6 c#7] | r:2 | r:2 | r:4 [a6:8 c7 f7] | r:2 | r:2 | r:4 [g6:8 bb6 e7]')

    dr = s.part('drums', 'kit', role='drums', db=-5)
    fill = dict(kick='x.....o.....', tomhi='......o.o...', tommid='..........o.', tomlo='...........o')
    dr.gen('intro', kit({}, {}, dict(shaker='g.g.g.g.g.g.'), dict(shaker='o.g.o.o.g.o.')))
    dr.gen('A', kit(dict(kick='o...........', shaker='x.o.o.x.o.o.'), last=dict(kick='o.....o.....', shaker='x.o.o.x.o...', side='........g.o.')))
    dr.gen('B', kit(dict(kick='x.....o.....', side='......o.....', ride='o.g.g.o.g.g.'), last=fill, crash=True))
    dr.gen('A#2', kit(dict(kick='x.....o.....', side='......x.....', tamb='x.g.o.x.g.o.', shaker='.g.g.g.g.g.g'), last=fill))
    dr.gen('C', kit(dict(shaker='o.g.g.o.g.g.')))
    dr.gen('C#2', kit(dict(kick='o...........', shaker='o.g.g.o.g.g.', bell='x...........'), dict(kick='o...........', shaker='o.g.g.o.g.g.'),
                      dict(kick='o...........', shaker='o.g.g.o.g.g.'), dict(kick='o...........', shaker='o.g.g.o.g.g.'),
                      last=dict(kick='o.....o.....', shaker='o.g.g.o.....', side='......g.o.x.')))
    return s


SONGS = {'sea': ('bgm', make)}
