"""大ふぶき（強いふぶき小僧が付いているあいだのフィールド）：吹雪にあおられ、追い立てられる。ハ短調・152。
前奏4小節（ティンパニのロール、チューブラーベルの鐘、合唱がわき上がり、ドラムのタム回し）
→ A（ホルンの主題。3-3-2 のトロンボーンと弦の刻みで追い立てる）
→ A'（主題はバイオリンが1オクターブ上で、ホルンは下で対旋律。合唱とトランペットが加わる）
→ B（変イ長調から、トランペットが吹雪の中をあがくように歌う。弦が渦を巻く）
→ B'（同じ歌をトランペットとバイオリンの2オクターブで、合唱も）
→ C（ソの音の上で、タムと「ううう」の合唱がうなる。後半はスネアのロールでせり上がる）
→ A''（全員。主題をホルン・バイオリン・トロンボーンの3オクターブで）→ A へ輪"""
from score import Song, bass, comp, pad, arp, drums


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


def roll(p, n=16):
    """16分音符のロール（1小節）"""
    return ' '.join([f'{p}:16'] + [p] * (n - 1))


# 主題（ホルン）：「ダン、ダダ、ダーン」と上がり、半音上（ナポリの♭II）で同じ形をくり返して、変イへ広がり、導音で戻る
THEME = ("^c4:4 g3:8 c4:8 eb4:4. d4:8 | c4:2. r:4 | ^db4:4 ab3:8 db4:8 f4:4. eb4:8 | eb4:4 d4:8 c4:8 c4:2 | "
         "^ab4:4 eb4:8 ab4:8 c5:4. bb4:8 | ab4:4. g4:8 f4:2 | f4:4 ab4:4 g4:4. f4:8 | eb4:4 c4:4 b3:4 d4:4")
# A' のホルンの対旋律：主題の下を、ゆっくり半音で下りる
UNDER = "g4:2. f4:4 | eb4:2. d4:4 | db4:2. eb4:4 | c4:1 | c4:2. eb4:4 | f4:2. d4:4 | f4:2 f4:2 | eb4:2 d4:2"
# B の歌（トランペット）：長い音で吹雪にあらがい、2小節ずつ上へ
SONG = ("eb5:2. c5:8 eb5:8 | f5:2. d5:8 f5:8 | g5:2 bb5:4 g5:4 | f5:4. eb5:8 eb5:2 | "
        "ab5:2. f5:8 ab5:8 | bb5:4. ab5:8 f5:2 | eb5:4 c5:4 d5:4 f5:4 | g5:2 f5:4 d5:4")
# B のホルン：拍の裏から「タタ・ターン」と押す
PUSH = ("r:4 c4:8 c4:8 eb4:4 c4:4 | r:4 d4:8 d4:8 f4:4 d4:4 | r:4 eb4:8 eb4:8 g4:4 bb4:4 | g4:2. r:4 | "
        "r:4 c4:8 c4:8 f4:4 ab4:4 | r:4 db4:8 db4:8 f4:4 ab4:4 | c4:4 eb4:4 d4:4 f4:4 | b3:2 ab3:2")
# C の「ううう」：ソの上でうなり、4小節目は風のように半音下へ流れる
HOWL = "g4:1 | ab4:2. c5:4 | eb5:2 d5:4 c5:4 | c5:1b:-1 | f4:2 ab4:2 | c5:2 eb5:2 | d5:2 c5:2 | b4:1"

TIMP_A = ("^c3:4. c3:4. g2:4 | c3:4. c3:4. g2:8 g2:8 | c3:4. c3:4. c3:4 | c3:4. c3:4. g2:16 g2 g2 g2 | "
          "ab2:4. ab2:4. eb3:4 | f2:4. f2:4. c3:4 | d3:4 r:4 g2:4 r:4 | c3:4 r:4 g2:8 g2:16 g2 g2:8 g2:8")
TIMP_B = ("^ab2:4 r:2. | bb2:4 r:2. | eb3:4 r:2. | c3:4 r:2. | f2:4 r:2. | db3:4 r:2. | ab2:4 r:4 bb2:4 r:4 | "
          "g2:4 r:4 g2:16 g2 g2 g2 g2:8 g2:8")
TIMP_C = 'mp ' + ' | '.join(['g2:4. g2:4. g2:4'] * 6) + f' | < {roll("g2")} | {roll("g2")} ff'


def make():
    s = Song('storm', bpm=152, meter=4, seed=17)
    s.mix = dict(hall=dict(rt=2.6, pre=.022, damp=.6, er=.3, bright=.85))
    s.sec('intro', 'Cm | Cm | Db/C | G7b9')
    s.sec('A', 'Cm | Cm | Db/C | Cm | Ab | Fm6 | Dm7b5:2 G7:2 | Cm:2 G7:2')
    s.sec('B', 'Ab | Bb | Eb | Cm | Fm | Db | Ab:2 Bb:2 | G7b9')
    s.sec('C', 'Cm/G | Ab/G | Cm/G | Ab/G | Fm/G | Ab/G | G7sus4 | G7b9')
    s.form('intro', 'A', 'A#2', 'B', 'B#2', 'C', 'A#3', loop='A')

    # 主題：A はホルン、A' はバイオリン（1オクターブ上）、A'' はホルン・バイオリン・トロンボーン（1オクターブ下）
    hn = s.part('horns', 'horns', role='lead', pan=-.2)
    hn.write('intro', 'r:1 | r:1 | mp < db4:1 | f ab4:2 g4:2').write('A', 'mf ' + THEME).rest(['A#2', 'B', 'B#2', 'C']).write('A#3', 'f ' + THEME)
    vn = s.part('violins', 'strings', role='lead', pan=-.1, octave=1)
    vn.write('A#2', 'mf ' + THEME).write('B#2', 'mf ' + SONG).write('A#3', 'f ' + THEME)
    s.part('tb_theme', 'trombones', role='counter', pan=.18, octave=-1).write('A#3', 'f ' + THEME)
    # B の歌：トランペット
    s.part('trumpets', 'trumpets', role='lead', pan=.12).write('B', 'mf ' + SONG).write('B#2', 'mf ' + SONG)
    # ホルンの2番手：A' は主題の下の対旋律、B は裏から押す
    h2 = s.part('horns2', 'horns', role='counter', pan=-.32)
    h2.write('A#2', 'mp ' + UNDER).write('B', 'mp ' + PUSH).write('B#2', 'mf ' + PUSH)

    # 低い金管の打ちこみ（3-3-2）。B は長くのばして支える
    tb = s.part('trombones', 'trombones', role='comp', pan=.26)
    stab = lambda v=86: comp('X..x..x.', lo=46, hi=65, n=3, vel=v, art='stac', gate=.5, root=False)
    long = comp('X-------', lo=46, hi=65, n=3, vel=74, root=False)
    tb.gen('intro', per_bar(None, None, None, stab(96)))
    tb.gen(['A', 'A#2'], stab()).rest('A#3')   # A'' は主題を吹く（tb_theme）
    tb.gen(['B', 'B#2'], long)
    tb.gen('C', per_bar(None, None, None, None, None, None, comp('X-------', lo=46, hi=65, n=3, vel=84, root=False), stab(100)))
    tp = s.part('tp_stab', 'trumpets', role='comp', pan=-.12)
    tp.gen(['A#2', 'A#3'], comp('X..x..x.', lo=60, hi=74, n=3, vel=84, art='stac', gate=.5, root=False))
    tu = s.part('tuba', 'tuba', role='comp', db=-1)
    tu.gen('intro', per_bar(None, None, None, stac(bass('R..R..R.', lo=31, hi=46, vel=100))))
    tu.gen(['A#2', 'A#3'], stac(bass('R..R..R.', lo=31, hi=46, vel=92)))
    tu.gen(['B', 'B#2'], bass('R-------', lo=31, hi=46, vel=80))

    # 低音（エレキベース）：3-3-2 の8分で追い立てる。B はまっすぐな8分、C はソをのばしてから刻む
    bs = s.part('bass', 'ebass', role='bass')
    drive = bass('RrrRrrRr', lo=31, hi=48)
    bs.gen('intro', per_bar(bass('R-------', lo=31, hi=48), bass('R-------', lo=31, hi=48), drive, bass('RrrRrrRA', lo=31, hi=48)))
    bs.gen(['A', 'A#2', 'A#3'], per_bar(*[drive] * 7, bass('RrrRrrRA', lo=31, hi=48)))
    bs.gen(['B', 'B#2'], per_bar(*[bass('RrRrRrRr', lo=31, hi=48)] * 7, bass('RrRrRrRA', lo=31, hi=48)))
    bs.gen('C', per_bar(*[bass('R-------', lo=31, hi=48)] * 6, bass('RrRrRrRr', lo=31, hi=48), bass('RRRRRRRR', lo=31, hi=48)))

    # 弦の刻み（16分。3-3-2 のアクセント）。C は後半だけ、だんだん強く
    st = s.part('str16', 'strings', role='arp', pan=.12, width=1.1)
    saw = lambda v=66, p='Xooxooxoxooxooxo': comp(p, lo=55, hi=70, n=3, vel=v, gate=.6)
    st.gen('intro', per_bar(None, None, saw(54), saw(62)))
    st.gen(['A', 'A#2', 'B', 'B#2', 'A#3'], saw())
    st.gen('C', per_bar(None, None, None, None, saw(52, 'x' * 16), saw(58, 'x' * 16), saw(64, 'x' * 16), saw(72, 'x' * 16)))
    # 渦を巻く弦（B）
    s.part('swirl', 'strings', role='arp', pan=-.28, db=-1).gen(['B', 'B#2'], arp('0 1 2 3 4 5 6 7 6 5 4 3 2 1 2 3', lo=62, hi=91, vel=56, n=8, gate=1.0))

    # 合唱：「ううう」（前奏・A・B・C）と「ああ」（A'・B'・A''）
    oo = s.part('oohs', 'oohs', role='pad', width=1.3)
    oo.gen('intro', per_bar(pad(lo=52, hi=70, n=4, vel=40, root=False), pad(lo=52, hi=70, n=4, vel=48, root=False),
                            pad(lo=52, hi=70, n=4, vel=56, root=False), pad(lo=52, hi=70, n=4, vel=66, root=False)))
    oo.gen(['A', 'B'], pad(lo=52, hi=70, n=4, vel=50, root=False))
    oo.gen('C', pad(lo=50, hi=67, n=4, vel=50, root=False)).rest(['A#2', 'B#2', 'A#3'])
    ch = s.part('choir', 'choir', role='pad', width=1.4)
    ch.gen('A#2', pad(lo=55, hi=74, n=4, vel=60, root=False)).gen('B#2', pad(lo=55, hi=74, n=4, vel=66, root=False)) \
        .gen('A#3', pad(lo=55, hi=76, n=4, vel=72, root=False))
    s.part('howl', 'oohs', role='lead2', pan=.08).write('C', 'mf ' + HOWL)

    # ティンパニとチューブラーベル
    tim = s.part('timpani', 'timpani', role='perc', db=2)
    tim.write('intro', f'pp {roll("c3")} | < {roll("c3")} | f ^c3:4. c3:4. c3:4 | g2:4. g2:4. g2:8 g2:8')
    tim.write(['A', 'A#2', 'A#3'], 'f ' + TIMP_A).write(['B', 'B#2'], 'f ' + TIMP_B).write('C', TIMP_C)
    bell = s.part('bell', 'tubular', role='perc', pan=.3, db=-1)
    bell.write('intro', 'mf c5:1 | r:1 | c5:1 | r:1').write('C', 'mf g4:1 | r:1 | r:1 | r:1 | g4:1 | r:1 | r:1 | r:1') \
        .write('A#3', 'f c5:1 | r:1 | r:1 | r:1 | ab4:1 | r:1 | r:1 | r:1')

    # ドラム：A は 3-3-2 のキックとハイハット、B は4つ打ちと16分、C はタムだけで、最後にスネアのロール
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('intro', per_bar(None, drums(kick='x...............'), drums(kick='x.....x.....x...', tomlo='x.....x.....x...'), drums(fill='tom')))
    dr.gen('A', drums(kick='x.....x.....x...', snare='....x.......x...', hh='x.x.x.x.x.x.x.x.', crash=True, fill='snare'))
    dr.gen('A#2', drums(kick='x.....x.x...x...', snare='....x.......x...', ride='x.x.x.x.x.x.x.x.', crash=True, fill='tom'))
    dr.gen('B', drums(kick='x...x...x...x...', snare='....x.......x...', hh='xoxoxoxoxoxoxoxo', crash=True, fill='snare'))
    dr.gen('B#2', drums(kick='x...x...x...x...', snare='....x.......x..g', ride='x.x.x.x.x.x.x.x.', crash=True, fill='tom'))
    ta = drums(kick='x.......x.......', tomlo='x.....x.....x...', tommid='...o.....o......')
    tb2 = drums(kick='x.......x.......', tomlo='x.....x.....x...', tommid='..........o.o.o.')
    dr.gen('C', per_bar(ta, tb2, ta, tb2, ta, tb2, drums(kick='x.......x.......', snare='gggggggggggggggg'),
                        drums(kick='x...x...x...x...', snare='ooooooooxxxxXXXX')))
    dr.gen('A#3', drums(kick='x.....x.x...x...', snare='....x.......x...', ride='x.x.x.x.x.x.x.x.', crash=True, fill='snare'))
    return s


SONGS = {'storm': ('bgm', make)}
