"""夏（6〜8月のフィールド）：金沢の夏祭り。拍子木が鳴って、大太鼓・篠笛（フルート）・三味線で練り歩く。ニ長調・138。
前奏4小節（拍子木 → 大太鼓の連打 → 笛の呼び込みと全員の「ドン」）
→ A（笛。大太鼓と三味線が合いの手、三味線の刻み）→ B（笛と三味線の掛け合い。弦とギターが入る）
→ A'（三味線が笛を1オクターブ下でなぞり、金管が裏打ち）→ C（盆踊り：ロ短調で、大太鼓「ドン ドン カッカ ドン」がゆったり）
→ B'（掛け合いに金管も加わる）→ A''（全員。ピッコロが笛の1オクターブ上を重ねる）→ A へ輪"""
from score import Song, bass, comp, pad, arp, strum

# 打ち物の型の文字 → 強さ（X 強く x ふつう o やや弱く g ゴースト、数字 1〜9 は 40〜120 のだんだん強く）
V = {'X': 118, 'x': 98, 'o': 76, 'g': 50, **{str(k): 30 + 10 * k for k in range(1, 10)}}


def beats(main, keys=None, **bars):
    """打ち物を型で（1小節を16分などで等分）。keys があれば GM の楽器の高さ（行の名前 → 高さ）、なければドラムの名前。
    b2=…, b8=… でその小節だけ別の型にする"""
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
    s = Song('summer', bpm=138, meter=4, seed=7)
    # 外の祭り：残響は短め。GM の音（和太鼓・三味線）は高いところが少ないので、上を少し足す
    s.mix = dict(hall=dict(rt=1.7, pre=.018, damp=.5, er=.35, bright=.95), master_eq=[('peak', 500, 1.0, 1.5), ('high', 10000, .7, 2.5)])
    s.sec('intro', 'N | N | D | G:2 A7:2')
    s.sec('A', 'D | D | G | A7sus4:2 A7:2 | Bm | G:2 A:2 | D/F#:2 G:2 | Em7:2 A7:2')
    s.sec('B', 'Bm | G | A | D | Bm | G | Em7:2 F#m7:2 | G:2 A7:2')
    s.sec('C', 'Bm7 | Bm7 | G | G | Em7 | Em7 | F#m7 | F#7')
    s.form('intro', 'A', 'B', 'A#2', 'C', 'B#2', 'A#3', loop='A')

    # 笛の節。2小節目と4小節目の4拍目は休んで、大太鼓・三味線が合いの手を入れる
    A = ("(c#6)d6:4. b5:8 a5:8 b5:16 a5:16 f#5:4 | a5:8 f#5:8 e5:8 d5:8 e5:4 r:4 | "
         "(f#6)g6:4. e6:8 d6:8 e6:16 d6:16 b5:4 | d6:8 b5:8 a5:8 g5:8 a5:4 r:4 | "
         "f#5:8 a5:8 b5:8 d6:8 ^f#6:4. e6:8 | d6:4 b5:8 d6:8 c#6:8 e6:8 a5:4 | "
         "d6:8. e6:16 d6:8 b5:8 g5:4 (a5)b5:4 | g5:8 b5:8 e6:8 d6:8 c#6:8 a5:8 b5:8 c#6:8")
    # B：笛が呼びかけ（1〜2・5〜6小節）、三味線が答える（3〜4小節）、最後は全員で「タッ　タタ　ターン」
    B = ("(e6)f#6:2~ f#6:8 e6:8 d6:8 e6:8 | d6:4. b5:8 g5:2 | r:1 | r:2. a5:8 b5:8 | "
         "(c#6)d6:2~ d6:8 b5:8 d6:8 e6:8 | (f#6)g6:4. f#6:8 d6:2 | e6:8 d6:8 b5:8 d6:8 c#6:4 a5:4 | ^b5:8 r:8 b5:8 d6:8 ^e6:4 r:8 a5:8")
    # C：盆踊りの歌。低めで、息の長い節
    C = ("mp b5:2. (c#6)d6:8 b5:8 | a5:8 f#5:8 e5:4 (g5)f#5:2 | g5:4. a5:8 b5:4 d6:4 | e6:4 d6:8 b5:8 d6:2 | "
         "e6:2. d6:8 b5:8 | a5:8 b5:8 g5:4 (f#5)e5:2 | f#5:4. a5:8 c#6:4 e6:4 | < f#6:2 e6:4 a#5:4")

    fl = s.part('flute', 'flute', role='lead', pan=.05, send=(.16, .04))
    fl.write('intro', "r:1 | r:1 | r:8 f (c#6)d6:8 e6:8 f#6:8~ f#6:2 | e6:8 d6:8 b5:8 d6:8 ^e6:8 ^e6:8 r:8 (b5)c#6:8")
    fl.write(['A', 'A#2'], 'mf ' + A).write('B', 'mf ' + B).write('C', C).write('B#2', 'f ' + B).write('A#3', 'f ' + A)

    # ピッコロ：最後の A'' だけ、笛の1オクターブ上
    s.part('piccolo', 'piccolo', role='lead2', pan=.15, octave=1, db=-5).write('A#3', 'f ' + A)

    # 三味線の合いの手・掛け合い
    sh = s.part('shami', 'shamisen', role='counter', pan=-.28)
    ans_A = "r:1 | r:2. ^a4:8 ^d5:8 | r:1 | r:2. a4:16 c#5 e5 g5 | r:1 | r:1 | r:1 | r:2. f#4:16 a4 b4 c#5"
    ans_B = ("r:1 | r:2. g4:16 a4 b4 d5 | e5:16 f#5:16 e5:8 c#5:8 e5:8 a5:8 e5:8 c#5:8 b4:8 | a4:8 d5:8 f#5:8 a5:8 ^d6:4 r:4 | "
             "r:1 | r:2. g4:16 a4 b4 d5 | r:1 | ^b4:8 r:8 b4:8 d5:8 ^e5:4 r:4")
    sh.write(['A', 'A#3'], 'mf ' + ans_A).write('B', 'mf ' + ans_B).write('B#2', 'f ' + ans_B)
    # A' は三味線が笛の1オクターブ下でなぞる（ヘテロフォニー）
    s.part('shami_uni', 'shamisen', role='lead2', pan=-.2, octave=-1, db=-2).write('A#2', 'mf ' + A)

    # 三味線の刻み（下の音域で「ベン・ベベン」）
    sb = s.part('shami_back', 'shamisen', role='arp', pan=.3)
    sb.gen('A', arp('0 2 1 2 0 2 3 2', lo=50, hi=72, vel=62, n=5, gate=1.0))
    sb.gen(['B#2', 'A#3'], arp('0 . 2 3 1 . 2 3 0 . 2 3 1 . 3 2', lo=50, hi=72, vel=60, n=5, gate=1.0))
    sb.gen('C', arp('0 . . . 2 . 1 .', lo=47, hi=71, vel=60, n=5, gate=1.2))

    gt = s.part('guitar', 'guitar', role='comp', pan=.32, width=.8)
    gt.gen('intro', strum('D---D---', vel=74))
    gt.gen(['B', 'B#2'], strum('D.DU.UDU', vel=64))
    gt.gen(['A#2', 'A#3'], strum('D.DU.UDU', vel=70))

    # 金管：前奏の「ドン」、A' の裏打ち、B' の答え（三味線の1オクターブ下）、A'' の 3-3-2
    br = s.part('brass', 'brass', role='comp', pan=-.12, width=.9)
    br.gen('intro', comp('X--.X-.x', lo=57, hi=74, n=3, vel=88, gate=.8))
    br.gen('A#2', comp('..x...x.', lo=57, hi=74, n=3, vel=74, art='stac', gate=.5))
    br.write('B#2', "r:1 | r:1 | mf e4:16 f#4:16 e4:8 c#4:8 e4:8 a4:8 e4:8 c#4:8 b3:8 | a3:8 d4:8 f#4:8 a4:8 ^d5:4 r:4 | "
                    "r:1 | r:1 | r:1 | ^b3:8 r:8 b3:8 d4:8 ^e4:4 r:4")
    br.gen('A#3', comp('x..x..x.', lo=57, hi=74, n=3, vel=78, art='stac', gate=.6))

    st = s.part('strings', 'strings', role='pad', width=1.3)
    st.gen('A', pad(lo=59, hi=79, n=3, vel=44))   # A はうすく高めに（笛の下の空気）
    st.gen(['B', 'B#2', 'A#3'], pad(lo=55, hi=76, n=4, vel=56))
    st.gen('C', pad(lo=50, hi=71, n=4, vel=50))

    b = s.part('bass', 'ebass', role='bass')
    b.gen('intro', bass('R---R---', lo=33, hi=52))
    b.gen(['A', 'A#2', 'A#3'], bass('R.R8.R5.', lo=33, hi=52))   # はずむ祭りのベース
    b.gen(['B', 'B#2'], bass('R--R--5-', lo=33, hi=52))
    b.gen('C', bass('R---R-5-', lo=33, hi=52))

    # 大太鼓（GM の和太鼓）：ドン＝a3（いちばん鳴る低さ）、コ＝d4
    TK = dict(don=57, ko=62)
    tk = s.part('taiko', 'taiko', role='drums', db=-1)
    tk.gen('intro', beats({}, TK, b2=dict(don='........3456789X'), b3=dict(don='X...............'), b4=dict(don='x...x...X.X.....')))
    tk.gen('A', beats(dict(don='x.......x.x.....'), TK, b2=dict(don='x.......x...X.X.'), b4=dict(don='x.......x.......'),
                      b8=dict(don='x.......X.......', ko='..........x.x.xx')))
    tk.gen(['B', 'B#2'], beats(dict(don='x.......x.......', ko='......o.......o.'), TK,
                               b8=dict(don='x...x.x.X.......', ko='............x.xx')))
    tk.gen(['A#2', 'A#3'], beats(dict(don='x.....x.x.x.....', ko='...o.......o....'), TK, b2=dict(don='x.......x...X.X.', ko='...o............'),
                                 b8=dict(don='x.......X...X...', ko='..........xx..xx')))
    tk.gen('C', beats(dict(don='x...x.......x...'), TK, b8=dict(don='x...x...3456789X')))   # ドン ドン（カッカ）ドン

    # 手拍子と締め太鼓の「テンテケ」（リム）、ささら（シェイカー）
    kt = s.part('kit', 'kit', role='drums', db=-6)
    kt.gen('intro', beats({}, b3=dict(clap='X...............'), b4=dict(clap='x...x...X.X.....', shaker='o.o.o.o.x.x.....')))
    kt.gen('A', beats(dict(clap='....x.......x...', rim='o.ggo.ggo.ggo.gg', shaker='g.o.g.o.g.o.g.o.'),
                      b8=dict(clap='....x...x.x.x.x.', rim='o.ggo.gg........', shaker='g.o.g.o.........')))
    kt.gen(['B', 'B#2'], beats(dict(clap='....x.......x...', rim='o.ggo.ggo.ggo.gg', shaker='gooxgooxgooxgoox'),
                               b8=dict(clap='x...x.x.X.......', shaker='x...x.x.x.......')))
    kt.gen(['A#2', 'A#3'], beats(dict(clap='....x.......x...', rim='x.oox.oox.oox.oo', shaker='gooxgooxgooxgoox'),
                                 b8=dict(clap='....x...x.x.x.x.', rim='x.oox.oo........', shaker='gooxgoox........')))
    kt.gen('C', beats(dict(rim='........x.x.....', clap='............o...', shaker='o...o...o...o...'),
                      b8=dict(clap='....o...o.o.x.x.', shaker='o.o.o.o.gogogogo')))

    # 鉦（当たり鉦）の「チキチン」：GM のアゴゴ
    kn = s.part('kane', 'gmperc', role='perc', pan=.42)
    K = dict(k=67)
    kn.gen('A', beats(dict(k='..o...o...o...o.'), K))
    kn.gen(['B'], beats(dict(k='x...o...x...o...'), K))
    kn.gen(['A#2', 'B#2', 'A#3'], beats(dict(k='gox.gox.gox.gox.'), K))
    kn.gen('C', beats(dict(k='x.......o.......'), K))

    # 拍子木（GM のクラベス）：前奏の「カーン、カーン、カンカンカカカ」と、盆踊りの合図
    hy = s.part('hyoshigi', 'gmperc', role='perc', pan=-.1, db=5)
    H = dict(h=75)
    hy.gen('intro', beats({}, H, b1=dict(h='X.......X.......'), b2=dict(h='x...x...x.x.6789')))
    hy.gen('C', beats({}, H, b1=dict(h='X...............'), b8=dict(h='x...x...x.x.6789')))

    # チャッパ（手びらがね）：区間の頭の「シャーン」
    cp = s.part('chappa', 'gmperc', role='perc', pan=-.35, db=-2)
    CP = dict(c=55)
    cp.gen('intro', beats({}, CP, b3=dict(c='x...............')))
    for sec in ('B', 'A#2', 'B#2', 'A#3'):
        cp.gen(sec, beats({}, CP, b1=dict(c='x...............'), b8=dict(c='........x.......')))
    return s


SONGS = {'summer': ('bgm', make)}
