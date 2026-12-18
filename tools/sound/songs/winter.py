"""冬（12〜2月のフィールド）：雪のワルツ。しんしんと降る雪と、遠くに白く光る白山。ホ長調・116・3拍子。
前奏4小節（ハープが上から雪のように下りる。ハ長調の和音を一度だけ通って、ふしぎな明るさ）
→ A（16小節。チェレスタが歌い、ハープとピチカートの「ズン・チャッ・チャッ」、高いところで雪のきらめき）
→ B（16小節。嬰ハ短調へ。弦が大きく歌い、ホルンが下で寄りそう。鈴が入る）
→ C（8小節。ハ長調へ転じて、ホルンがひとりで白山を歌う。最後にティンパニがふくらむ）
→ A'（16小節。全員。チェレスタに鉄琴を重ね、弦が対旋律）→ A へ輪"""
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
    s = Song('winter', bpm=116, meter=3, seed=12)
    s.mix = dict(hall=dict(rt=2.9, pre=.032, damp=.45, er=.26, bright=.95))   # 雪の夜の広い残響
    s.sec('intro', 'Emaj7 | Cmaj7 | Amaj7 | B7sus4:2 B7:4')
    s.sec('A', 'Emaj7 | C#m7 | Amaj7 | B7sus4:2 B7:4 | Emaj7 | G#m7 | Amaj7 | F#m7:2 B7:4 | '
               'C#m7 | G#m7 | Amaj7 | E/G# | F#m7 | B7sus4:2 B7:4 | E | F#m7:2 B7:4')
    s.sec('B', 'C#m | C#m/B | Amaj7 | G#7 | C#m | F#m7 | D#m7b5:2 G#7:4 | C#m | '
               'Amaj7 | B | G#m7 | C#m7 | F#m7 | B7 | Emaj7 | B7sus4:2 B7:4')
    s.sec('C', 'Cmaj7 | Bm7 | Am7 | Gmaj7 | Cmaj7 | Am7 | F#m7b5 | B7')
    s.form('intro', 'A', 'B', 'C', 'A#2', loop='A')

    # A：上から3つ下りる音（雪のひとひら）と、のばす音
    A = ("e6:4 d#6:4 b5:4 | g#5:2. | a5:4 c#6:4 e6:4 | f#6:2 d#6:4 | "
         "e6:4 d#6:4 b5:4 | d#6:2. | c#6:4 e6:4 a6:4 | g#6:2 f#6:4 | "
         "e6:4. d#6:8 c#6:4 | b5:2 d#6:4 | c#6:4. b5:8 a5:4 | g#5:2. | "
         "a5:4 c#6:4 f#6:4 | e6:2 d#6:4 | e6:2. | f#5:4 a5:4 d#6:4")
    # B：弦の歌（嬰ハ短調）
    B = ("g#5:2. | e5:4 f#5:4 g#5:4 | a5:2 c#6:4 | f#6:4 d#6:4 b#5:4 | "
         "c#6:2. | e6:4 c#6:4 a5:4 | a5:2 b#5:4 | c#6:2. | "
         "< e6:2. | d#6:4 c#6:4 b5:4 | b5:4 c#6:4 d#6:4 | f e6:2. | "
         "f#6:4 e6:4 c#6:4 | > d#6:2 a5:4 | b5:2. | mf e6:2 d#6:4")
    # C：ホルンの歌（白山）
    C = "mp e4:2 g4:4 | f#4:2 a4:4 | c5:4. b4:8 a4:4 | b4:2. | < e5:2 d5:4 | c5:2 e5:4 | a4:2 c5:4 | mf b4:2 d#5:4"

    ce = s.part('celesta', 'celesta', role='lead', pan=.08, send=(.24, 0))
    ce.write('A', 'mp ' + A).write('A#2', 'mf ' + A)
    # 鉄琴：A' だけチェレスタと同じ高さで重ねる
    s.part('glock', 'glock', role='lead2', pan=.22, db=-4).write('A#2', 'mp ' + A)

    # 雪のきらめき（チェレスタの高い音）：歌がのばすところで、上からこぼれる
    fk = s.part('flakes', 'celesta', role='arp', pan=-.35, send=(.34, 0))
    fk.write('intro', "p b6:4 r:2 | g6:4 r:2 | c#7:4 r:2 | r:2. ")
    fk.write(['A', 'A#2'], "r:2. | r:4 b6:8 g#6:8 e6:8 c#6:8 | r:2. | r:2. | r:2. | r:4 d#7:8 b6:8 g#6:8 f#6:8 | r:2. | r:2. | "
                           "r:2. | r:2. | r:2. | r:4 e7:8 b6:8 g#6:8 e6:8 | r:2. | r:2. | r:4 g#6:8 e6:8 b5:8 g#5:8 | r:2.")
    fk.write('C', "r:4 g6:8 e6:8 c6:8 b5:8 | r:2. | r:4 e6:8 c6:8 a5:8 g5:8 | r:2. | r:4 b6:8 g6:8 e6:8 c6:8 | r:2. | r:2. | r:2.")

    vl = s.part('violins', 'strings', role='lead', pan=-.12, db=-1)
    vl.write('B', 'mf ' + B)
    # A' の対旋律（歌がのばす小節で動く）
    vl2 = s.part('strings_counter', 'strings', role='counter', pan=-.25)
    vl2.write('A#2', "mp b4:2. | e5:4 d#5:4 c#5:4 | c#5:2. | b4:2 a4:4 | g#4:2. | b4:4 c#5:4 d#5:4 | e5:2. | c#5:2 b4:4 | "
                     "g#4:2. | f#4:2 g#4:4 | a4:2. | e5:2 b4:4 | c#5:2. | b4:2 a4:4 | g#4:4 b4:4 e5:4 | a4:2 a4:4")

    hn = s.part('horn', 'horn', role='counter', pan=.25)
    hn.write('B', "mp g#4:2. | g#4:2 f#4:4 | e4:2. | d#4:2 b#3:4 | c#4:2 e4:4 | c#4:2. | c#4:2 b#3:4 | c#4:2. | "
                  "c#4:2 e4:4 | d#4:2. | d#4:2 f#4:4 | e4:2. | e4:2 c#4:4 | d#4:2 f#4:4 | e4:2 g#4:4 | a4:2 a4:4")
    s.part('horn_solo', 'horn', role='lead', pan=.12, send=(.3, 0)).write('C', C)

    st = s.part('strings', 'strings', role='pad', width=1.4)
    st.gen('intro', pad(lo=52, hi=74, n=4, vel=44))
    st.gen('A', pad(lo=56, hi=76, n=4, vel=44))
    st.gen('B', pad(lo=50, hi=69, n=4, vel=50))
    st.gen('C', pad(lo=52, hi=72, n=4, vel=42, add=[14]))
    st.gen('A#2', pad(lo=56, hi=76, n=4, vel=52))

    # ハープ：前奏は上から下りる雪、そのあとはワルツの分散和音
    hp = s.part('harp', 'harp', role='arp', pan=-.4)
    hp.write('intro', "mp d#7:16 b6 g#6 e6 d#6 b5 g#5 e5 d#5 b4 g#4 e4 | b6:16 g6 e6 c6 b5 g5 e5 c5 b4 g4 e4 c4 | "
                      "g#6:16 e6 c#6 a5 g#5 e5 c#5 a4 g#4 e4 c#4 a3 | f#6:16 e6 b5 f#5 e5 b4 f#4 e4 f#4 a4 b4 d#5")
    hp.gen(['A', 'A#2'], arp('0 1 2 3 4 5', lo=48, hi=88, vel=58, n=7, gate=1.4))
    hp.gen('B', arp('0 2 4 5 4 2', lo=45, hi=84, vel=56, n=7, gate=1.4))
    hp.gen('C', arp('6 5 4 3 2 1', lo=50, hi=91, vel=54, n=8, gate=1.8))   # 下りる分散和音：降る雪

    # ピチカート：ズン・チャッ・チャッ の「チャッ・チャッ」
    pz = s.part('pizz', 'pizz', role='comp', pan=.3)
    pz.gen(['A', 'B', 'A#2'], comp('.xx', lo=55, hi=71, n=3, vel=62))
    # 低音：コントラバスのピチカートで「ズン」（E1 まで下りる）。B・A' は弦の低音もいっしょにのばす
    s.part('bass', 'upright', role='bass').gen(['intro', 'A', 'C', 'A#2'], bass('R..', lo=28, hi=45, vel=90)) \
        .gen('B', bass('R.5', lo=28, hi=45, vel=86))
    s.part('cello', 'strings', role='bass', db=-4).gen(['B', 'A#2'], bass('R--', lo=36, hi=48, vel=80))

    # 鈴（GM のジングルベル）
    sz = s.part('suzu', 'gmperc', role='perc', pan=.35)
    J = dict(j=83)
    sz.gen('intro', beats({}, J, b4=dict(j='..o.x.')))
    sz.gen('A', beats(dict(j='o.g.g.'), J))
    sz.gen('B', beats(dict(j='x.o.o.'), J, b16=dict(j='x.o.xx')))
    sz.gen('A#2', beats(dict(j='x.oxo.'), J, b16=dict(j='x.oxxx')))
    # トライアングル：大きな区切りの頭に「チーン」
    tri = s.part('triangle', 'gmperc', role='perc', pan=-.3, db=-3)
    T = dict(t=81)
    tri.gen('intro', beats({}, T, b1=dict(t='x..')))
    tri.gen(['A', 'A#2'], beats({}, T, b1=dict(t='x..'), b9=dict(t='o..')))
    tri.gen('B', beats({}, T, b1=dict(t='x..'), b9=dict(t='x..')))

    # ティンパニ：白山の大きさ。C の終わりでふくらんで A' へ
    tp = s.part('timpani', 'timpani', role='perc', db=2)
    tp.write('intro', "pp e2:2. | r:2. | r:2. | r:2.")
    tp.write('B', "mp c#3:4 r:2 | r:2. | r:2. | g#2:4 r:2 | c#3:4 r:2 | r:2. | r:2. | c#3:4 r:2 | "
                  "r:2. | b2:4 r:2 | r:2. | c#3:4 r:2 | r:2. | b2:4 r:2 | e2:4 r:2 | b2:4 r:4 b2:4")
    tp.write('C', "r:2. | r:2. | r:2. | r:2. | r:2. | r:2. | pp < b2:16 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 | "
                  "b2:16 b2 b2 b2 b2 b2 b2 b2 mf b2:4")
    tp.write('A#2', "f e2:4 r:2 | r:2. | r:2. | b2:4 r:2 | mf e2:4 r:2 | r:2. | r:2. | f#2:4 r:4 b2:4 | "
                    "c#3:4 r:2 | r:2. | r:2. | g#2:4 r:2 | r:2. | b2:4 r:2 | e2:4 r:2 | f#2:4 r:4 b2:4")
    return s


SONGS = {'winter': ('bgm', make)}
