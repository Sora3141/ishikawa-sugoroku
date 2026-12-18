"""秋（9〜11月のフィールド）：紅葉の兼六園。霞ヶ池に映る赤い葉と、琴の音。イ短調・92。
前奏2小節（琴がすくい上げて、ひと息）
→ A（尺八が歌い、琴が分散和音で支える）→ B（ハ長調の明るさへ。琴が主役、尺八が長い音で寄りそう）
→ A'（弦が A を歌い、尺八が合いの手）→ C（ヘ長調の陽だまり。ピアノがひとりで歌い、琴がさざめく）
→ B'（琴が強く歌い、弦が上で寄りそう）→ A へ輪"""
from score import Song, bass, comp, pad, arp

V = {'X': 118, 'x': 98, 'o': 76, 'g': 50, **{str(k): 30 + 10 * k for k in range(1, 10)}}


def beats(main, keys=None, **bars):
    """打ち物を型で（1小節を等分）。keys があれば GM の楽器の高さ、なければドラムの名前。b2=… でその小節だけ別の型"""
    def fn(ctx):
        n = int(round(ctx['beats'] / ctx['meter']))
        out = []
        for bar in range(n):
            for name, pat in bars.get(f'b{bar + 1}', main).items():
                pat = pat.replace(' ', '')
                unit = ctx['meter'] / len(pat)
                for i, ch in enumerate(pat):
                    if ch in V:
                        e = dict(b=bar * ctx['meter'] + i * unit, v=V[ch])
                        e.update(dict(m=keys[name], d=unit) if keys else dict(piece=name))
                        out.append(e)
        return out
    return fn


def make():
    s = Song('autumn', bpm=92, meter=4, seed=5)
    s.mix = dict(hall=dict(rt=2.6, pre=.03, damp=.6, er=.28, bright=.85))   # 庭園の静けさ：長めでやわらかい残響
    s.sec('intro', 'Amadd9 | Fmaj7:2 E7sus4:4 E7:4')
    s.sec('A', 'Am | Fmaj7 | Dm7 | E7sus4:2 E7:2 | Am | Fmaj7 | Dm7:2 G7:2 | Cmaj7:2 E7:2')
    s.sec('B', 'Fmaj7 | G | Em7 | Am7 | Dm7 | G7 | Cmaj7:2 Am7:2 | Bm7b5:2 E7:2')
    s.sec('C', 'Dm9 | Am7 | Bbmaj7 | Fmaj7 | Gm7 | Am7 | Bbmaj7:2 Am7:2 | Gm7:2 C7:2')
    s.form('intro', 'A', 'B', 'A#2', 'C', 'B#2', loop='A')

    # A：尺八の歌。4度で上がって、ため息のように下りる
    A = ("< e5:4 a5:4 b5:4. c6:8 | mf (d6)c6:2~ c6:8 > b5:8 a5:8 g5:8 | mp a5:4. f5:8 d5:4 f5:8 a5:8 | (b5)a5:2 g#5:2 | "
         "mp < e5:4 a5:4 b5:4. c6:8 | mf e6:2~ e6:8 d6:8 c6:8 a5:8 | d6:4. c6:8 b5:4 g5:4 | > c6:4. b5:8 g#5:2")
    # B：琴の歌。すくい爪（前打音）と、押し手（音を押し上げる）で
    B = ("(b5)c6:4. a5:8 g5:8 a5:8 c6:4 | d6:4. b5:8 g5:2 | b5:8 a5:8 g5:8 e5:8 g5:4 b5:4 | a5:2b:+2 e5:8 g5:8 a5:8 c6:8 | "
         "(c6)d6:4. c6:8 a5:8 f5:8 a5:4 | g5:4. f5:8 d5:8 f5:8 b5:4 | c6:8 b5:8 g5:8 e5:8 a5:4 c6:4 | d6:4. c6:8 b5:4 g#5:4")
    # C：ピアノの歌（ヘ長調の陽だまり）
    C = ("mp e5:4 f5:4 a5:4 c6:4 | e6:2. d6:8 c6:8 | d6:4. c6:8 bb5:4 f5:4 | a5:2. r:4 | "
         "bb5:4 a5:4 g5:4 f5:4 | e5:2 g5:4 c6:4 | < d6:4. c6:8 c6:4 e5:4 | mf d6:4 bb5:4 g5:4 e5:4")

    sk = s.part('shakuhachi', 'shakuhachi', role='lead', pan=.06, send=(.24, 0))
    sk.write('A', 'mp ' + A)
    # B では琴の下で、長い音で寄りそう（ふくらませて、しぼむ）
    sk.write('B', "mp e5:1 | d5:1 | e5:2 g5:2 | c5:1 | p f5:2 a5:2 | f5:2 d5:2 | mp e5:1 | f5:2 e5:4 d5:4")
    # A' では弦が音をのばすところで、下から合いの手
    sk.write('A#2', "r:1 | r:4 mp a4:8 c5:8 e5:4 r:4 | r:1 | r:2 b4:8 d5:8 e5:4 | r:1 | r:4 c5:8 e5:8 g5:4 r:4 | "
                    "r:1 | r:2 < e5:8 g#5:8 b5:8 d6:8")

    # 琴：前奏と B・B' の主役
    kt = s.part('koto', 'koto', role='lead', pan=-.12, send=(.22, 0))
    kt.write('intro', "mp a3:16 c4 d4 e4 g4 a4 c5 d5 < e5:2 | mf a5:8 g5:8 e5:8 c5:8 (b4)a4:4 g#4:4")
    kt.write('B', 'mf ' + B).write('B#2', 'f ' + B)

    # 琴の分散和音（テン・トン・シャン）
    ka = s.part('koto_arp', 'koto', role='arp', pan=-.3)
    ka.gen(['A', 'A#2'], arp('0 . 2 3 4 . 3 2', lo=50, hi=79, vel=60, n=6, gate=1.4))
    ka.gen('C', arp('0 . 1 2 . 3 4 .', lo=52, hi=81, vel=54, n=6, gate=1.6))

    # 弦：A' で A を歌う
    vl = s.part('violins', 'strings', role='lead', pan=-.1, db=-1)
    vl.write('A#2', 'mp ' + A)
    # B' では琴の上で、長い音で寄りそう（尺八の B の役を弦が1オクターブ上で）
    vl.write('B#2', "mp e6:1 | d6:1 | e6:2 g6:2 | c6:1 | mf f6:2 a6:2 | f6:2 d6:2 | e6:1 | > f6:2 e6:4 d6:4")

    st = s.part('strings', 'strings', role='pad', width=1.3)
    st.gen('intro', pad(lo=52, hi=72, n=4, vel=46))
    st.gen(['A', 'A#2'], pad(lo=52, hi=72, n=4, vel=50))
    st.gen(['B', 'B#2'], pad(lo=50, hi=69, n=4, vel=54))
    st.gen('C', pad(lo=53, hi=74, n=4, vel=46, add=[14]))

    pno = s.part('piano', 'piano', role='comp', pan=.2, width=.8)
    pno.gen('A', comp('x---o---', lo=55, hi=74, n=4, vel=52, roll=.025))
    pno.gen('A#2', comp('x--o--o-', lo=55, hi=74, n=4, vel=56, roll=.02))
    pno.gen(['B', 'B#2'], arp('0 2 4 5 3 4 5 2', lo=48, hi=84, vel=52, add=[14], n=6))
    pno.gen('C', comp('L-x-x-x-', lo=53, hi=71, n=3, vel=48, lh=(36, 52)))
    pl = s.part('piano_solo', 'piano', role='lead', pan=.1, db=-2)
    pl.write('C', C)

    b = s.part('bass', 'upright', role='bass')
    b.gen(['A', 'C'], bass('R-------', lo=31, hi=50))
    b.gen('A#2', bass('R---5---', lo=31, hi=50))
    b.gen(['B', 'B#2'], bass('R--R--5-', lo=31, hi=50))

    # ごく軽い打ち物：シェイカー（ささら）とサイドスティック。B と B' だけ
    kit = s.part('kit', 'kit', role='perc', db=-1)
    kit.gen('B', beats(dict(shaker='g.o.g.o.g.o.g.o.', side='............o...'), b8=dict(shaker='g.o.g.o.g.o.....', side='............o.o.')))
    kit.gen('B#2', beats(dict(shaker='g.o.g.o.g.o.g.o.', side='....o.......o...'),
                         b8=dict(shaker='g.o.g.o.g.o.....', side='....o.......o.o.')))
    kit.gen('A#2', beats(dict(shaker='g...g...g...g...')))

    # ツリーチャイム（GM のベルツリー）：紅葉がはらはら舞う
    tr = s.part('chime', 'gmperc', role='fx', pan=.4, db=-4)
    tr.gen('intro', beats({}, dict(c=84), b1=dict(c='x...............')))
    for sec in ('B', 'C', 'B#2'):
        tr.gen(sec, beats({}, dict(c=84), b1=dict(c='x...............'), b5=dict(c='o...............')))
    return s


SONGS = {'autumn': ('bgm', make)}
