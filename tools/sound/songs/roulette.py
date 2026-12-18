"""目的地ルーレット：どこに止まるか、ぐるぐる回るのを見守る。イ長調・168。数秒で止まることが多いので、頭からすぐ盛り上がる。
前奏1小節（ミの上で、スネアとティンパニのロール、木琴がかけ上がり、金管がふくらむ）
→ A（フルートと木琴の主題。マリンバが16分でぐるぐる回り、タンバリンの裏打ちで駆ける）
→ B（嬰ヘ短調へそれて、バイオリンが歌う。木琴が渦を巻き、最後は♭VI→♭VII で持ち上げる）
→ C（4小節。スネアのロールと金管のふくらみで、だんだんせり上がる）
→ A'（全員。トランペットが1オクターブ下で主題を重ね、ホルンが支える）→ A へ輪"""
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


def roll(p, n=16):
    """16分音符のロール（1小節）"""
    return ' '.join([f'{p}:16'] + [p] * (n - 1))


# 主題：2小節ずつ同じ形で、和音の上をくるくる上がる。後半はシンコペーションで追いこむ
THEME = ("e5:8 a5:8 c#6:4 b5:8 a5:8 e5:4 | f#5:8 a5:8 c#6:4 b5:8 a5:8 f#5:4 | "
         "d5:8 f#5:8 a5:8 b5:8 c#6:4 a5:4 | b5:4. a5:8 g#5:2 | "
         "e5:8 a5:8 c#6:4 b5:8 a5:8 e6:4 | c#6:8 b5:8 g#5:4 f5:8 g#5:8 b5:4 | "
         "a5:8 c#6:4 a5:8 d#6:8 f#6:4 d#6:8 | e6:8 d6:4 b5:8 g#5:8 b5:4 e5:8")
# B の歌（バイオリン）：のびやかに。7小節目の ♭VI→♭VII でぐっと持ち上げる
SONG = ("c#6:4. a5:8 f#5:4 a5:4 | b5:4. a5:8 f#5:2 | e5:8 a5:8 c#6:8 e6:8~ e6:4 c#6:4 | b5:2. g#5:4 | "
        "c#6:4. a5:8 f#5:4 c#6:4 | d6:4. c#6:8 a5:4 f#5:4 | f6:4 c6:4 g6:4 d6:4 | a5:8 c#6:8 e6:4 d6:4 b5:4")
# A' のホルン：主題の下で長く支える
HOLD = "c#4:2. e4:4 | c#4:2 e4:2 | f#4:2. a4:4 | e4:2 g#4:2 | e4:2. c#4:4 | f4:2 g#4:2 | a4:2 a4:2 | a4:2 g#4:2"
# B のホルン
HOLD_B = "f#4:2. a4:4 | f#4:1 | e4:2. c#4:4 | e4:1 | a4:2. f#4:4 | a4:1 | a4:2 b4:2 | c#5:2 b4:2"
# 鉄琴のきらめき（4小節ごとの終わり）
SPARK = "r:1 | r:1 | r:1 | r:2 g#6:8 b6:8 e7:4 | r:1 | r:1 | r:1 | r:2 g#6:8 b6:8 d7:8 e7:8"


def make():
    s = Song('roulette', bpm=168, meter=4, seed=23)
    s.mix = dict(hall=dict(rt=1.9, pre=.02, damp=.5, er=.32, bright=.95))
    s.sec('intro', 'E7')
    s.sec('A', 'A | F#m7 | Dmaj7 | E | A | C#7 | F#m7:2 B7:2 | Bm7:2 E7:2')
    s.sec('B', 'F#m | D | A/C# | E | F#m | D | F:2 G:2 | A:2 E7:2')
    s.sec('C', 'F#m7 | Dmaj7 | Bm7 | E7sus4:2 E7:2')
    s.form('intro', 'A', 'B', 'C', 'A#2', loop='A')

    # 主題：フルートと木琴（同じ高さ）。A' はトランペットが1オクターブ下で重なる
    fl = s.part('flute', 'flute', role='lead', pan=.08)
    fl.write('A', 'mf ' + THEME).write('A#2', 'f ' + THEME)
    xy = s.part('xylo', 'xylo', role='lead2', pan=.28)
    xy.write('intro', 'mf < g#4:16 b4 d5 e5 g#5 b5 d6 e6 g#6 b6 d7 e7 f r:4').write('A', 'mf ' + THEME).write('A#2', 'f ' + THEME)
    s.part('tp_mel', 'trumpets', role='lead2', pan=-.1, octave=-1).write('A#2', 'mf ' + THEME)

    # B と C の歌：バイオリン
    vn = s.part('violins', 'strings', role='lead', pan=-.12)
    vn.write('B', 'mf ' + SONG).write('C', 'mp < f#5:2 a5:2 | a5:2 c#6:2 | d6:2 f#6:2 | e6:2 d6:4 f g#6:4')

    hn = s.part('horns', 'horns', role='counter', pan=-.25)
    hn.write('B', 'mp ' + HOLD_B).write('A#2', 'mf ' + HOLD)

    # 回る音：A はマリンバ、B と C は木琴が16分で渦を巻く
    s.part('marimba', 'marimba', role='arp', pan=-.3).gen(['A', 'A#2'], arp('0 1 2 3 4 3 2 1 0 1 2 3 4 3 2 1', lo=57, hi=84, vel=62, n=5, gate=1.2))
    sp = s.part('xylo_spin', 'xylo', role='arp', pan=.34)
    sp.gen('B', arp('0 1 2 3 4 5 4 3 2 1 2 3 4 5 6 7', lo=69, hi=96, vel=58, n=8, gate=1.1))
    sp.gen('C', per_bar(*[arp('0 1 2 3 4 5 6 7 0 1 2 3 4 5 6 7', lo=lo, hi=lo + 27, vel=v, n=8, gate=1.1)
                          for lo, v in ((66, 54), (69, 60), (71, 66), (74, 74))]))

    # ピチカート：A は裏打ち、B は分散
    pz = s.part('pizz', 'pizz', role='comp', pan=.2)
    pz.gen(['A', 'A#2'], comp('.x.x.x.x', lo=57, hi=72, n=3, vel=68))
    pz.gen('B', arp('0 2 1 3 0 2 1 3', lo=50, hi=74, vel=66, n=4, gate=.8))

    # 金管：前奏はふくらみ、A' は 3-3-2 の打ちこみ、B は ♭VI→♭VII の大きな和音、C はだんだん強く
    br = s.part('brass', 'brass', role='comp', pan=.18)
    br.gen('intro', comp('X-------', lo=52, hi=70, n=4, vel=78, root=False))
    br.gen('B', per_bar(*[None] * 6, comp('X--.X--.', lo=52, hi=72, n=4, vel=98), comp('X..x..x.', lo=52, hi=72, n=4, vel=90, art='stac', gate=.5)))
    br.gen('C', per_bar(*[comp('X-------', lo=52, hi=70, n=4, vel=v, root=False) for v in (64, 74, 84, 98)]))
    tb = s.part('trombones', 'trombones', role='comp', pan=.28)
    tb.gen('A#2', comp('X..x..x.', lo=48, hi=64, n=3, vel=84, art='stac', gate=.5, root=False))

    # 弦（下で和音をのばす）
    st = s.part('strings', 'strings', role='pad', width=1.3)
    st.gen('A', pad(lo=57, hi=76, n=4, vel=50)).gen('B', pad(lo=52, hi=72, n=4, vel=54)).gen('A#2', pad(lo=57, hi=76, n=4, vel=58))

    # 低音：オクターブで跳ねる8分。C は同じ音で刻んでせり上がる
    bs = s.part('bass', 'ebass', role='bass')
    bs.gen('intro', bass('RRRRRRRR', lo=33, hi=50))
    bs.gen(['A', 'A#2'], bass('R8R8R8R8', lo=33, hi=50))
    bs.gen('B', per_bar(*[bass('R8R85858', lo=33, hi=50)] * 7, bass('R8R8R8RA', lo=33, hi=50)))
    bs.gen('C', bass('RRRRRRRR', lo=33, hi=50))

    # 鉄琴・ティンパニ
    s.part('glock', 'glock', role='perc', pan=.4, db=-1).write('A', 'mf ' + SPARK).write('A#2', 'f ' + SPARK)
    tim = s.part('timpani', 'timpani', role='perc', db=1)
    tim.write('intro', f'p < {roll("e2")} f')
    tim.write(['A', 'A#2'], 'f ^a2:4 r:2. | r:1 | r:1 | r:1 | ^a2:4 r:2. | r:1 | r:1 | b2:4 r:4 e2:8 e2:8 e2:4')
    tim.write('B', 'r:1 | r:1 | r:1 | r:1 | r:1 | r:1 | f ^f2:4. r:8 ^g2:4. r:8 | a2:4 r:4 e2:4 r:4')
    tim.write('C', f'mp < {roll("f#2")} | {roll("d3")} | {roll("b2")} | {roll("e2")} ff')

    # ドラム：前奏はスネアのロール、A は4つ打ちとタンバリンの裏打ち、B はライド、C はロールでせり上がる
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('intro', drums(kick='x...x...x...x...', snare='ggggooooxxxxXXXX'))
    dr.gen('A', drums(kick='x...x...x...x...', snare='....x.......x...', hh='x.x.x.x.x.x.x.x.', tamb='..x...x...x...x.', crash=True, fill='snare'))
    groove_b = drums(kick='x...x...x...x...', snare='....x.......x...', ride='x.x.x.x.x.x.x.x.', tamb='..x...x...x...x.')
    dr.gen('B', per_bar(drums(kick='x...x...x...x...', snare='....x.......x...', ride='x.x.x.x.x.x.x.x.', tamb='..x...x...x...x.', crash=True),
                        *[groove_b] * 5, drums(kick='X.....x.X.....x.', snare='X.....x.X.....x.', crash2='X.......X.......'), drums(fill='tom')))
    dr.gen('C', per_bar(drums(kick='x...x...x...x...', snare='gggggggggggggggg'), drums(kick='x...x...x...x...', snare='oooooooooooooooo'),
                        drums(kick='x...x...x...x...', snare='xxxxxxxxxxxxxxxx'), drums(kick='x.x.x.x.x.x.x.x.', snare='xxxxxxxxXXXXXXXX')))
    dr.gen('A#2', drums(kick='x...x...x...x...', snare='....x.......x...', hh='xoxoxoxoxoxoxoxo', tamb='..x...x...x...x.', crash=True, fill='snare'))
    return s


SONGS = {'roulette': ('bgm', make)}
