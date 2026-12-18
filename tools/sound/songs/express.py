"""急行の旅（のと急行・かが特急・白山号で走るあいだ）：ギターの裏打ちとハイハットで線路を「ガタンゴトン」と刻み、前のめりに走る。イ長調・152。
前奏4小節（警笛の「ファーン」が遠ざかって音が下がる → ギターの刻みが4分・8分・16分と細かくなって走り出す → 金管で発車）
→ A（トランペット。ギター・ベース・ハイハットだけで軽く）→ A'（ホルンが下で支え、フルートが合いの手）
→ B（フルートが歌い、トランペットが答える。ライドで少しひらける）
→ C（嬰ヘ短調。鉄橋を渡る：ホルンの低い旋律、タムのとどろき、トロンボーンの 3-3-2 の打ち込み、最後はスネアで盛り上げる）
→ A の変奏（全員。フルートが1オクターブ上で重ね、鉄琴がきらめく）→ A''（最後は F→G→A の終止で輪の頭へ）"""
from score import Song, bass, comp, pad, strum, drums, parse_notes


def bars(*pieces):
    """区間を小節で分けて、それぞれ別の型で作る。pieces は (小節数, 型) の並び（型が None なら休み）"""
    def fn(ctx):
        M = ctx['meter']
        assert abs(sum(n for n, _ in pieces) * M - ctx['beats']) < 1e-6, '小節数が区間と合わない'
        out, b0 = [], 0.0
        for nb, g in pieces:
            L = nb * M
            if g is not None:
                ch = [(max(cb, b0) - b0, min(cb + cd, b0 + L) - max(cb, b0), c)
                      for cb, cd, c in ctx['chords'] if min(cb + cd, b0 + L) - max(cb, b0) > 1e-9]
                nxt = next((c for cb, cd, c in ctx['chords'] if cb >= b0 + L - 1e-9), ctx['next_chord'])
                for n in g(dict(ctx, chords=ch, beats=L, next_chord=nxt)):
                    out.append(dict(n, b=n['b'] + b0))
            b0 += L
        return out
    return fn


def txt(text):
    """文字の楽譜を、型と同じように bars の中で使う"""
    def fn(ctx):
        notes, beats = parse_notes(text, ctx['meter'])
        assert abs(beats - ctx['beats']) < 1e-6, text
        return notes
    return fn


TRAIN = 'x.oxx.oxx.oxx.ox'   # ハイハットの「ガタンゴトン」（拍の頭・裏・その次の16分）


def make():
    s = Song('express', bpm=152, meter=4, seed=21)
    s.mix = dict(hall=dict(rt=1.7, pre=.02, damp=.55, er=.32, bright=.95))
    s.sec('intro', 'A | A | Dmaj7:2 E:2 | F:2 G:2')
    s.sec('A', 'A | E/G# | F#m7 | Dmaj7:2 E:2 | A | C#7 | F#m7:2 B7:2 | Dmaj7:2 E7:2')
    s.sec('A2', 'A | E/G# | F#m7 | Dmaj7:2 E:2 | D | C#m7 | Bm7:2 E7:2 | A')
    s.sec('B', 'Dmaj7 | E | C#m7 | F#m7 | Bm7 | G:2 A:2 | Bm7:2 C#m7:2 | Dmaj7:2 E7sus4:4 E7:4')
    s.sec('C', 'F#m | D | E | C#m7 | F#m | D | Bm7:2 C#7:2 | D:2 E7:2')
    s.sec('A3', 'A | E/G# | F#m7 | Dmaj7:2 E:2 | D | C#m7 | Bm7:2 E7:2 | F:2 G:2')
    s.form('intro', 'A', 'A2', 'B', 'C', 'A#2', 'A3', loop='A')

    # 主題：「タ・ターン、タ・ターン」（8分＋付点4分）が線路のつなぎ目のように続く
    head = 'c#5:8 e5:4. c#5:8 a5:4. | g#5:8 f#5:8 e5:8 b4:8~ b4:4 r:8 b4:8 | c#5:8 f#5:4. c#5:8 a5:4. | '
    A = head + ('f#5:8 e5:8 d5:8 f#5:8 e5:4 r:8 e5:8 | a5:8 e5:4. c#5:8 e5:4. | g#5:4. e#5:8 c#5:8 e#5:8 g#5:4 | '
                'a5:8 g#5:8 f#5:8 e5:8 d#5:8 f#5:8 a5:4 | f#5:4 a5:4 g#5:8 f#5:8 e5:8 d5:8')
    A2 = head + ('f#5:8 e5:8 d5:8 f#5:8 e5:4 g#4:8 b4:8 | d5:8 f#5:4. d5:8 a5:4. | g#5:8 e5:8 c#5:8 e5:8~ e5:4 g#5:4 | '
                 'f#5:4. d5:8 e5:8 g#5:4. | a5:2. r:4')
    A3 = A2.rsplit('|', 1)[0] + '| >a5:4. f5:8 >g5:4. b4:8'
    # 変奏の主題：頭に短い装飾音、音の終わりを少し切る
    Av = A.replace('c#5:8 e5:4.', '(b4)c#5:8 e5:4.', 1).replace('a5:4 | f#5:4', "a5:4 | f#5:4'", 1)

    tp = s.part('trumpets', 'trumpets', role='lead', pan=.06)
    tp.write('intro', 'r:1 | r:1 | f >d5:8 f#5:4. >e5:8 g#5:4. | >a5:4. f5:8 >g5:4. b4:8')
    tp.write('A', 'mf ' + A).write('A2', 'mf ' + A2)
    # B：フルートの長い音のあいだに「タタ・ターン」と答える
    tp.write('B', 'mp r:1 | r:2 ^e5:8 ^e5:8 g#5:4 | r:1 | r:2 ^f#5:8 ^e5:8 c#5:4 | r:1 | r:2 ^a4:8 ^c#5:8 e5:4 | r:1 | r:2 ^d5:8 ^e5:8 g#5:4')
    # C：最後の小節だけ、ホルンと同じかけ上がりに加わる
    tp.write('C', 'r:1 | r:1 | r:1 | r:1 | r:1 | r:1 | r:1 | r:2 mf < g#4:8 b4:8 d5:8 e5:8')
    tp.write('A#2', 'f ' + Av).write('A3', 'f ' + A3)

    # フルート：A' は長い音のすきまに合いの手、B は主役
    fl = s.part('flute', 'flute', role='lead', pan=.14)
    fl.write('A2', "mp r:1 | r:2 e6:8 b5:8 e6:8 g#6:8 | a6:4 r:2. | r:2 b5:8 c#6:8 d6:8 e6:8 | f#6:4' r:2. | r:1 | r:1 | "
                   'r:2. mf e6:16 c#6:16 a5:16 e5:16')
    fl.write('B', 'mf a5:8 c#6:8 e6:4 d6:8 c#6:8 a5:8 f#5:8 | g#5:2 r:2 | c#6:4. b5:8 g#5:8 e5:8 g#5:8 c#6:8 | a5:2 r:2 | '
                  '< d6:4. c#6:8 b5:8 a5:8 f#5:8 d6:8 | f d6:4 b5:4 c#6:2 | f#6:4. d6:8 e6:4. c#6:8 | d6:4 f#6:4 e6:2')
    fh = s.part('flute_hi', 'flute', role='lead2', pan=.2, octave=1, db=-2)
    fh.write('A#2', 'mf ' + A).write('A3', 'mf ' + A3)

    # ホルン：前奏の警笛（音の後半で半音下がる＝遠ざかる）、A' と B は下で支える声部
    hn = s.part('horns', 'horns', role='counter', pan=-.25)
    hn.write('intro', 'mf e4:2.b:-1 r:4 | r:1 | f a4:8 d5:4. b4:8 e5:4. | f5:4. c5:8 d5:4. g4:8')
    guide = 'e4:1 | e4:1 | e4:1 | f#4:2 e4:2 | '
    hn.write('A2', 'mp ' + guide + 'f#4:1 | e4:1 | d4:2 d4:2 | c#4:1')
    hn.write('B', 'mp f#4:1 | e4:1 | e4:1 | c#4:1 | f#4:1 | d4:2 c#4:2 | d4:2 e4:2 | f#4:2 e4:2')
    hn.write('A#2', 'mf ' + guide + 'e4:1 | e#4:1 | f#4:2 d#4:2 | c#4:2 d4:2')
    hn.write('A3', 'mf ' + guide + 'f#4:1 | e4:1 | d4:2 d4:2 | f4:4. c4:8 g4:4. d4:8')

    # C の旋律（鉄橋）：ホルンの中音域で、短調の力強い旋律
    hc = s.part('horns_c', 'horns', role='lead', pan=-.12)
    hc.write('C', 'mf c#4:8 f#4:8 a4:8 c#5:8~ c#5:4 b4:8 a4:8 | a4:4. f#4:8 d4:4 r:4 | b3:8 e4:8 g#4:8 b4:8~ b4:4 a4:8 g#4:8 | '
                  'g#4:4. e4:8 c#4:4 r:4 | < c#4:8 f#4:8 a4:8 c#5:8~ c#5:4 d5:8 e5:8 | f e5:4. d5:8 a4:4 f#4:4 | '
                  'd5:4 b4:4 e#4:4 g#4:4 | a4:4 f#4:4 g#4:8 b4:8 d5:8 e5:8')

    # トロンボーン：前奏の警笛のもう1音（短3度下）と発車の打ち込み、C と終わりの 3-3-2
    tb = s.part('trombones', 'trombones', role='comp', pan=.25)
    tb.gen('intro', bars((1, txt('mf c#4:2.b:-1 r:4')), (1, None),
                         (1, comp('xX--xX--', lo=50, hi=67, n=3, vel=92, gate=.8)),
                         (1, comp('X--xX--x', lo=50, hi=67, n=3, vel=96, gate=.8))))
    tb.gen('C', bars((6, comp('X..X..X.', lo=45, hi=62, n=3, vel=84, gate=.5)),
                     (2, comp('X.x.X.x.', lo=45, hi=62, n=3, vel=84, gate=.5))))
    tb.gen('A#2', comp('x..x..x.', lo=48, hi=65, n=3, vel=78, gate=.5))
    tb.gen('A3', bars((7, comp('x..x..x.', lo=48, hi=65, n=3, vel=78, gate=.5)),
                      (1, comp('X--xX--x', lo=50, hi=67, n=3, vel=98, gate=.8))))

    # ギター：裏打ち（拍の頭はミュートの「チャッ」、裏で下へ、最後の16分で上へ）
    RIDE = 'x.D.x.Dux.D.x.Du'
    gt = s.part('guitar', 'guitar', role='comp', pan=-.2, width=.9, db=2)
    gt.gen('intro', bars((1, strum('x...x...x...x...', vel=78)), (1, strum('x.x.x.x.x.x.x.x.', vel=80)),
                         (1, strum('x.xxx.xxx.xxx.xx', vel=84)), (1, strum('D.....D.D.....Du', vel=80))))
    gt.gen(['A', 'A2'], strum(RIDE, vel=74))
    gt.gen('B', strum('D.duD.duD.duD.du', vel=66))
    gt.gen('C', bars((6, strum('x.xxx.xxx.xxx.xx', vel=80)), (2, strum('D.D.D.D.D.D.DuDu', vel=72))))
    gt.gen('A#2', strum(RIDE, vel=78))
    gt.gen('A3', bars((7, strum(RIDE, vel=78)), (1, strum('D.....D.D.....Du', vel=82))))

    pno = s.part('piano', 'piano', role='comp', pan=.24, width=.8, db=-2)
    pno.gen('B', comp('x..x..x.', lo=57, hi=76, n=4, vel=60))
    pno.gen('A#2', comp('x..x..x.', lo=60, hi=79, n=4, vel=64, gate=.6))
    pno.gen('A3', bars((7, comp('x..x..x.', lo=60, hi=79, n=4, vel=64, gate=.6)), (1, comp('X--xX--x', lo=60, hi=79, n=4, vel=70, gate=.8))))

    b = s.part('bass', 'ebass', role='bass')
    b.gen('intro', bars((2, None), (1, bass('RR--RR--', lo=31, hi=50)), (1, bass('R--RR--R', lo=31, hi=50))))
    b.gen('A', bass('R-.R5-.5', lo=31, hi=50))
    b.gen(['A2', 'A#2'], bass('R-.R5-.A', lo=31, hi=50))
    b.gen('B', bass('R-.R5-W-', lo=31, hi=50))
    b.gen('C', bass('RrrrRrrr', lo=30, hi=47))
    b.gen('A3', bars((7, bass('R-.R5-.A', lo=31, hi=50)), (1, bass('R--RR--R', lo=31, hi=50))))

    st = s.part('strings', 'strings', role='pad', width=1.3)
    st.gen('B', pad(lo=55, hi=76, n=4, vel=56))
    st.gen('C', pad(lo=50, hi=69, n=3, vel=60))
    st.gen(['A#2', 'A3'], pad(lo=57, hi=79, n=4, vel=58))

    # 鉄琴：変奏で「タ・ターン」の頭だけを高く重ねる（1オクターブ上）
    gl = s.part('glock', 'glock', role='perc', pan=.38, octave=1, db=1)
    gl.write('A#2', 'mf c#5:8 e5:4. c#5:8 a5:4. | r:1 | c#5:8 f#5:4. c#5:8 a5:4. | r:1 | a5:8 e5:4. c#5:8 e5:4. | r:1 | r:1 | r:1')
    gl.write('A3', 'mf r:1 | r:1 | r:1 | r:1 | d5:8 f#5:4. d5:8 a5:4. | r:1 | r:1 | a5:4. f5:8 g5:4. b4:8')

    dr = s.part('drums', 'kit', role='drums')
    groove = dict(kick='x.......x.x.....', snare='....x.......x...', hh=TRAIN)
    dr.gen('intro', bars((1, drums(kick='x.......x.......', hh='x...o...x...o...')),
                         (1, drums(kick='x.......x.......', hh='x.o.x.o.x.o.x.o.', snare='............g.g.')),
                         (1, drums(kick='x.x.....x.x.....', snare='....x.......x...', hh=TRAIN)),
                         (1, drums(kick='x.....x.x.....x.', snare='......X.....oxX.', crash='x.......x.......'))))
    dr.gen('A', bars((7, drums(**groove, crash=True)), (1, drums(fill='light'))))
    dr.gen('A2', bars((7, drums(**groove, tamb='....o.......o...', crash=True)), (1, drums(fill='snare'))))
    dr.gen('B', bars((7, drums(kick='x.....x...x.....', snare='....x.......x...', ride='x.oxx.oxx.oxx.ox', crash=True)), (1, drums(fill='tom'))))
    # 鉄橋：タムのとどろき、トロンボーンと同じ 3-3-2 のキック、最後はスネアの連打で盛り上げる
    dr.gen('C', bars((6, drums(kick='x.....x.....x...', snare='....x.......x...', tommid='x.gox.gox.gox.go', crash=True)),
                     (1, drums(kick='x.......x.......', snare='o.o.o.o.o.o.o.o.', tommid='x...x...x...x...')),
                     (1, drums(kick='x...x...x...x...', snare='ooooxxxxxxxxXXXX'))))
    dr.gen('A#2', bars((7, drums(**groove, tamb='....x.......x...', crash=True)), (1, drums(fill='snare'))))
    dr.gen('A3', bars((7, drums(kick='x.......x.x.....', snare='....x.......x..g', hh=TRAIN, tamb='....x.......x...', crash=True)),
                      (1, drums(kick='x.....x.x.....x.', snare='......X.....oxX.', crash='x.......x.......'))))
    return s


SONGS = {'express': ('bgm', make)}
