"""ふぶき小僧（付いているあいだのフィールド）：雪の小鬼が、うしろからこそこそ付いてきて、いたずらをする。ニ短調・126。
前奏4小節（チューバとピチカートの忍び足に、クラリネットが減七の和音ではい上がり、ビブラスラップで「ぎくっ」と止まる）
→ A（クラリネットのスタッカートの主題。木琴がすき間でからかう）
→ A'（フルートと1オクターブ上の木琴が主題をまねして、クラリネットは低い音でぬるぬる動く。ウッドブロックの忍び足）
→ B（合奏が「ぴたっ」と止まるすき間を、クラリネットとチューバがオクターブで忍び歩く）
→ C（ヘ長調にそれて小僧がはしゃぐ。フルートと木琴の「ひひっ」、チェレスタの雪、弦がうっすら）
→ A''（全員。ホルンの対旋律とスタッカートの和音、スネア）→ A へ輪"""
from score import Song, bass, comp, pad, drums


def per_bar(*makers):
    """1小節ずつ型を変える（makers を順にくり返す。None の小節は休み）"""
    def fn(ctx):
        m, out = ctx['meter'], []
        for i in range(int(round(ctx['beats'] / m))):
            mk = makers[i % len(makers)]
            if mk is None:
                continue
            a, z = i * m, (i + 1) * m
            ch = [(max(cb, a) - a, min(cb + cd, z) - max(cb, a), c) for cb, cd, c in ctx['chords'] if cb < z - 1e-9 and cb + cd > a + 1e-9]
            nxt = next((c for cb, cd, c in ctx['chords'] if cb <= z + 1e-9 < cb + cd), ctx['next_chord'])
            out += [dict(n, b=n['b'] + a) for n in mk(dict(ctx, beats=m, chords=ch, next_chord=nxt))]
        return out
    return fn


def stac(fn, gate=.5):
    """型から作った音を、スタッカートの録音で短く"""
    return lambda ctx: [dict(n, art='stac', gate=gate) for n in fn(ctx)]


def theme(d1, d2):
    """A の主題（クラリネット）：半音下からすべりこむ忍び足と、「たっ」と止まる4分音符。後半は高くはね、減5度（ラ♭）でにやり"""
    return (f"{d1} c#5:8' d5' r:8 f5' e5' r:8 d5' r:8 | a4:8' r:8 a4' bb4' a4:4^ r:4 | "
            "f#5:8' g5' r:8 bb5' a5' r:8 g5' r:8 | e5:8' r:8 e5' f5' e5:4^ r:4 | "
            f"< r:8 a5:8' g#5' a5' r:8 d6:8' c#6' d6' | {d2} r:8 ab5:8' g5' f5' d5' f5' ab5:4^ | "
            "g5:8' f5' e5' d5' c#5' e5' g5' bb5' | a5:8' r:8 d5:4^ r:2")


# B の忍び歩き（クラリネット。チューバが1オクターブ下でなぞる）。止まった合奏のすき間を、3拍目から歩き出す
SNEAK = ("^g4:8 r:8 r:4 d4:8' f4' g4' a4' | bb4:8' a4' g4' f#4' g4:4^ r:4 | "
         "^d4:8 r:8 r:4 a3:8' c4' d4' e4' | f4:8' e4' d4' c#4' d4:4^ r:4 | "
         "^eb4:8 r:8 bb3:8' db4' eb4' g4' bb4' g4' | a4:8' r:8 g4' r:8 e4' r:8 c#4' r:8 | "
         "a3:8' d4' f4' a4' ab4' f4' d4' bb3' | a3:8' c#4' e4' g4' ^bb4:4 a4:4'")

# C の「ひひっ」（フルートと木琴）：装飾音つきの同じ音2つで笑い、ヘ長調を駆けまわる
GIGGLE = ("(e5)f5:8' (e5)f5' a5' c6' a5' f5' r:4 | (f#5)g5:8' (f#5)g5' bb5' e6' d6' bb5' r:4 | "
          "a5:8' c6' f6' e6' f6' c6' a5' f5' | d6:4^ bb5:8' r:8 ab5:4^ f5:8' r:8 | "
          "c6:8' a5' f5' c5' r:8 c5' (b4)c5' f5' | f#5:4^ a5:8' c6' r:8 a5' f#5' d5' | "
          "bb5:8' a5' g5' f5' e5' g5' bb5' c6' | d6:8' r:8 ab5' r:8 c#6:8' r:8 e5:4'")

# 低い対旋律（A' はクラリネット、A'' はホルン）：主題のすき間を、半音でぬるぬるつなぐ
SLINK = ("r:4 a3:8= d4:8= f4:2 | e4:2. r:8 f4:8= | g4:4. f#4:8= g4:4 bb4:4 | a4:2 g4:4 e4:4 | "
         "f4:2. d4:4 | f4:4 ab4:2 f4:4 | g4:2 g4:4 c#4:4 | d4:2 c#4:4 r:4")

# チューバの「ぶん」（1・3拍）。小節の終わりで半音ずつ次の根音へ寄る
TUBA_A = ("d2:4' r:4 a1:4' r:4 | d2:4' r:4 a1:4' r:8 f#2:8' | g2:4' r:4 d2:4' r:4 | a1:4' r:4 e2:4' r:8 c#2:8' | "
          "d2:4' r:4 a1:4' r:4 | bb1:4' r:4 f2:4' r:4 | e2:4' r:4 a1:4' r:4 | d2:4' r:4 a1:8' bb1' b1' c#2'")

# 木琴のからかい（主題が止まったところで、まねして笑う）
TEASE = ("r:1 | r:2. f6:16 e6 d6 r:16 | r:1 | r:2. g6:16 f6 e6 r:16 | r:1 | r:1 | r:1 | "
         "r:2 a5:16 bb5 a5 g#5 a5:8' e6'")

TICK = "r:8 e5:8 r:8 f5:8 r:8 e5:8 r:8 f5:8"   # ウッドブロック（GM の 76 高・77 低）のチクタク


def make():
    s = Song('imp', bpm=126, meter=4, seed=13)
    s.mix = dict(hall=dict(rt=1.7, pre=.016, damp=.55, er=.4, bright=.9))
    s.sec('intro', 'Dm | Dm | Gm/Bb:2 A7:2 | A7')
    s.sec('A', 'Dm | Dm | Gm | A7 | Dm | Bb7 | Em7b5:2 A7:2 | Dm:2 A7:2')
    s.sec('B', 'Gm | Gm | Dm | Dm | Eb7 | A7 | Dm:2 Bb7:2 | A7b9')
    s.sec('C', 'F | C7/G | F/A | Bb:2 Bdim7:2 | F/C | D7 | Gm7:2 C7:2 | Bb7:2 A7:2')
    s.form('intro', 'A', 'A#2', 'B', 'C', 'A#3', loop='A')

    # クラリネット：前奏のはい上がり → A の主題 → B の忍び歩き → A'' の主題
    cl = s.part('clar', 'clarinet', role='lead', pan=-.08)
    cl.write('intro', "r:1 | r:1 | r:2 mp a3:8' bb3' b3' c4' | c#4:8' r:8 r:4 r:8 e4:8' g4' bb4'")
    cl.write('A', theme('mp', 'mf')).rest(['A#2', 'C']).write('B', 'mp ' + SNEAK).write('A#3', theme('mf', 'f'))
    # チューバ（ファゴットの代わり）：B の忍び歩きを1オクターブ下で
    s.part('tuba_solo', 'tuba', role='counter', pan=.1, octave=-1, db=-2).write('B', 'mp ' + SNEAK)

    # フルートと木琴：A' で主題をまねる（木琴は1オクターブ上）、C で「ひひっ」
    fl = s.part('flute', 'flute', role='lead', pan=.14)
    fl.write('A#2', theme('mp', 'mf')).write('C', 'mf ' + GIGGLE)
    s.part('xylo_hi', 'xylo', role='lead2', pan=.3, octave=1, db=-1).write('A#2', theme('mp', 'mf'))
    s.part('xylo', 'xylo', role='lead2', pan=.3, db=-1).write('C', 'mf ' + GIGGLE)
    tease = s.part('tease', 'xylo', role='counter', pan=.38)
    tease.write('intro', 'r:1 | mp r:2. a5:16 d6 f6 r:16 | r:1 | r:1').write('A', 'mp ' + TEASE).rest('A#2').write('A#3', 'mf ' + TEASE)

    # 低い対旋律：A' はクラリネット、C はのんびりした下の声、A'' はホルン
    s.part('clar_low', 'clarinet', role='counter', pan=-.3).write('A#2', 'mp ' + SLINK) \
        .write('C', 'mp a4:2. r:4 | bb4:2. r:4 | c5:2 a4:4 f4:4 | d4:4 f4:4 ab4:4 f4:4 | a4:2. c5:4 | c5:2 a4:2 | bb4:2 bb4:2 | ab4:2 g4:2')
    s.part('horn', 'horn', role='counter', pan=-.22, db=-1).write('A#3', 'mp ' + SLINK)

    # チューバ（低音）：忍び足の「ぶん」。B は止まる合奏の頭だけ、C ははしゃいだ2拍子
    tu = s.part('tuba', 'tuba', role='bass')
    tu.write('intro', "p d2:4' r:4 a1:4' r:4 | d2:4' r:4 a1:4' r:4 | bb1:4' r:4 a1:4' r:4 | mf ^a1:4 r:2.")
    tu.write('A', 'mp ' + TUBA_A).write('A#2', 'mp ' + TUBA_A).write('A#3', 'mf ' + TUBA_A)
    tu.write('B', "mf ^g1:8 r:8 r:2. | r:1 | ^d2:8 r:8 r:2. | r:1 | ^eb2:8 r:8 r:4 ^eb2:8 r:8 r:4 | "
                  "^a1:8 r:8 r:4 ^a1:8 r:8 r:4 | ^d2:8 r:8 r:4 ^bb1:8 r:8 r:4 | ^a1:8 r:8 a1:8' r:8 a1:8' r:8 < a1:8' r:8")
    tu.gen('C', stac(bass('R...5...', lo=29, hi=45, vel=86)))
    # コントラバス（はじく）：A' から下で重ねて、チューバの「ぶん」に芯を足す
    ub = s.part('upright', 'upright', role='bass', db=-3, pan=-.05)
    ub.write(['A#2', 'A#3'], 'mf ' + TUBA_A).gen('C', bass('R...5...', lo=29, hi=45, vel=84))

    # ピチカート：2・4拍の「ぱっ」。B は止まる合奏の頭だけ
    pz = s.part('pizz', 'pizz', role='comp', pan=.22)
    off = comp('..x...x.', lo=57, hi=69, n=3, vel=66)
    hit = comp('X.......', lo=57, hi=69, n=3, vel=80)
    hit2 = comp('X...X...', lo=57, hi=69, n=3, vel=80)
    pz.gen('intro', per_bar(off, off, off, hit))
    pz.gen(['A', 'A#2', 'A#3'], off)
    pz.gen('B', per_bar(hit, None, hit, None, hit2, hit2, hit2, comp('X.x.x.x.', lo=57, hi=69, n=3, vel=78)))
    pz.gen('C', comp('..x...x.', lo=57, hi=72, n=3, vel=70))

    # ホルン（スタッカートの和音）：B の止まる合奏と、A'' の後打ち
    hn = s.part('horns', 'horns', role='comp', pan=-.15)
    h = lambda p, v=80: comp(p, lo=50, hi=65, n=3, vel=v, art='stac', gate=.5)
    hn.gen('B', per_bar(h('X.......'), None, h('X.......'), None, h('X...X...'), h('X...X...'), h('X...X...'), h('X.x.x.x.', 76)))
    hn.gen('A#3', comp('..x...x.', lo=53, hi=67, n=3, vel=60, art='stac', gate=.5))

    # 弦：C と A'' だけ、うっすら下に敷く
    st = s.part('strings', 'strings', role='pad', width=1.2)
    st.gen('C', pad(lo=53, hi=72, n=4, vel=50)).gen('A#3', pad(lo=50, hi=69, n=3, vel=44))

    # チェレスタ：雪がちらつく（C と A''）
    ce = s.part('celesta', 'celesta', role='perc', pan=.42, db=-1)
    ce.write('C', 'mp r:2 c7:16 a6 f6 c6 r:4 | r:1 | r:2 f7:16 c7 a6 f6 r:4 | r:1 | '
                  'r:2 c7:16 a6 f6 c6 r:4 | r:1 | r:2 bb6:16 g6 e6 c6 r:4 | r:1')
    ce.write('A#3', 'mp r:1 | r:2 a6:16 f6 d6 a5 r:4 | r:1 | r:1 | r:1 | r:2 ab6:16 f6 d6 bb5 r:4 | r:1 | r:1')

    # ウッドブロックのチクタク（前奏・A'・A''）と、ビブラスラップ（58）・ギロ（74）の「ぎくっ」
    wb = s.part('wood', 'gmperc', role='perc', pan=-.38, db=-2)
    wb.write('intro', f'p {TICK} | {TICK} | {TICK} | r:1')
    wb.write('A#2', 'mp ' + ' | '.join([TICK] * 7 + ['r:8 e5:8 r:8 f5:8 e5:16 e5 f5:8 r:4']))
    wb.write('A#3', 'mp ' + ' | '.join([TICK] * 7 + ['r:8 e5:8 r:8 f5:8 e5:16 e5 f5:8 r:4']))
    fx = s.part('fx', 'gmperc', role='perc', pan=.3)
    fx.write('intro', 'r:1 | r:1 | r:1 | mf bb3:2 r:2')
    fx.write('B', 'r:1 | mp r:2. d5:4 | r:1 | r:2. d5:4 | r:1 | mf bb3:2 r:2 | r:1 | r:1')

    # ドラム：A はサイドスティックでそっと、B は止まる合奏、C ははしゃいだ2拍子、A'' は全員
    dr = s.part('drums', 'kit', role='drums')
    soft = dict(kick='o.......o.......', side='....o.......o...', hh='..g...g...g...g.')
    dr.gen('A', drums(**soft, fill='light'))
    dr.gen('A#2', drums(**soft, shaker='.g.g.g.g.g.g.g.g', fill='light'))
    stop = drums(kick='X...............')
    sneak = drums(hhfoot='....o.......o...')
    two = drums(kick='X.......X.......', snare='........o.......')
    dr.gen('B', per_bar(stop, sneak, stop, sneak, two, two, two, drums(kick='x.......x.......', snare='....o.o.oxoxxxXX', hh='x.x.x.x.........')))
    dr.gen('C', drums(kick='x.......x.......', snare='....o.......o...', hh='x.o.x.o.x.o.x.o.', tamb='....o.......o...', fill='snare'))
    dr.gen('A#3', drums(kick='x.......x.x.....', snare='....x.......x...', hh='x.o.x.o.x.o.x.o.', crash=True, fill='tom'))
    return s


SONGS = {'imp': ('bgm', make)}
