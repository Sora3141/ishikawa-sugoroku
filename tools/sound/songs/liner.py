"""流星の旅（金箔ライナー・九谷流星号＝いちばん速い乗り物）：チェレスタが流れ星のように降り、金管が高くのび、弦がかけ上がる。変ニ長調・168。
前奏4小節（明るいパッドの上に流れ星が3つ → 弦が2オクターブかけ上がる → 3-3-2 の打ち込みで発進）
→ A（トランペットが高く長くのびる。4つ打ちのキック・裏のオープンハイハット・ベースのオクターブで走る）
→ A'（ホルンが下で支え、流れ星が増える）→ B（弦が歌い、ハープが16分で流れる。ライドで少しひらける）
→ C（ホ長調へ跳ぶ「流星群」：半分の速さのノリで、チェレスタと鉄琴がきらめく → 4つ打ちにもどり、弦のかけ上がりで変ニ長調へ帰る）
→ A の変奏（全員。弦が1オクターブ上で重ね、鉄琴が旋律をなぞる）→ A''（最後は Ab7 で輪の頭へ）"""
from score import Song, bass, comp, pad, arp, drums, parse_notes, chord

NAMES = ['c', 'db', 'd', 'eb', 'e', 'f', 'gb', 'g', 'ab', 'a', 'bb', 'b']
DB_MAJOR = {1, 3, 5, 6, 8, 10, 0}


def name(m):
    return f'{NAMES[m % 12]}{m // 12 - 1}'


def run(start, n, d='16', scale=DB_MAJOR):
    """弦のかけ上がり：start（MIDI の高さ）から音階を n 音のぼる"""
    ms, m = [], start
    while len(ms) < n:
        if m % 12 in scale:
            ms.append(m)
        m += 1
    return ' '.join(f'{name(x)}:{d}' if i == 0 else name(x) for i, x in enumerate(ms))


def star(top, sym):
    """流れ星：top から和音の音（9度も足す）を32分で10音、速く降りる（休みと合わせて2拍）"""
    c = chord(sym)
    pcs = set(c['pcs']) | {(c['root'] + 2) % 12}
    ms = [m for m in range(top, top - 40, -1) if m % 12 in pcs][:10]
    assert min(ms) >= 64, (sym, ms)
    return ' '.join(f'{name(x)}:32' if i == 0 else name(x) for i, x in enumerate(ms)) + ' r:8.'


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


def make():
    s = Song('liner', bpm=168, meter=4, seed=37)
    s.mix = dict(hall=dict(rt=2.3, pre=.026, damp=.5, er=.28, bright=1.0))
    s.sec('intro', 'Gbmaj7 | Ab | Gbmaj7 | Ab7sus4:2 Ab7:2')
    s.sec('A', 'Db | Eb/Db | Bbm7 | Ab7sus4:2 Ab7:2 | Gbmaj7 | Ab/Gb | Fm7:2 Bbm7:2 | Ebm7:2 Ab7:2')
    s.sec('A2', 'Db | Eb/Db | Bbm7 | Ab7sus4:2 Ab7:2 | Gbmaj7 | Gbm6 | Db/Ab:2 Ab7:2 | Db')
    s.sec('B', 'Gbmaj7 | Ab7 | Fm7 | Bbm7 | Gbmaj7 | Ab7 | Db/F:2 Bbm7:2 | Ebm7:2 Ab7sus4:4 Ab7:4')
    s.sec('C', 'Emaj7 | C#m7 | Amaj7 | B | Emaj7 | C#m7 | Amaj7:2 B:2 | Ab7sus4:2 Ab7:2')
    s.sec('A3', 'Db | Eb/Db | Bbm7 | Ab7sus4:2 Ab7:2 | Gbmaj7 | Gbm6 | Db/Ab:2 Bbm7:2 | Ebm7:2 Ab7:2')
    s.form('intro', 'A', 'A2', 'B', 'C', 'A#2', 'A3', loop='A')

    # 主題：高い長い音（のびる）と、次の小節へ跳ね上げる8分2つ
    head = 'ab5:2. f5:8 ab5:8 | bb5:2. g5:8 bb5:8 | ab5:4. f5:8 db5:2 | eb5:4. db5:8 c5:2 | bb5:2. ab5:8 gb5:8 | '
    A = head + 'ab5:4. gb5:8 eb5:2 | c5:4. db5:8 f5:4 ab5:4 | gb5:4. f5:8 eb5:2'
    A2 = head + 'a5:4. gb5:8 eb5:2 | f5:4. ab5:8 gb5:4 c5:4 | db5:2. r:4'
    A3 = head + 'a5:4. gb5:8 eb5:2 | f5:4. ab5:8 f5:4 db5:4 | gb5:4. f5:8 eb5:2'

    tp = s.part('trumpets', 'trumpets', role='lead', pan=.05)
    tp.write('intro', 'r:1 | r:1 | mp < db5:1 | f >eb5:4. >eb5:4. >eb5:4')
    tp.write('A', 'mf ' + A).write('A2', 'mf ' + A2)
    tp.write('C', 'r:1 | r:1 | r:1 | r:1 | r:1 | r:1 | r:1 | mf < db5:2 c5:2')
    tp.write('A#2', 'f ' + A).write('A3', 'f ' + A3)

    # 弦：B の旋律（バイオリンの高いところで歌う）
    sl = s.part('strings_lead', 'strings', role='lead', pan=-.1)
    sl.write('B', 'mf bb5:2. db6:4 | c6:4. bb5:8 ab5:4 eb6:4 | eb6:2. c6:4 | db6:4. c6:8 bb5:4 f5:4 | '
                  '< gb5:4 bb5:4 db6:4 f6:4 | eb6:2. gb6:4 | f ab6:2 f6:4 db6:4 | gb6:4. f6:8 eb6:4 c6:4')
    # 変奏：弦がトランペットの1オクターブ上で重ねる
    sh = s.part('strings_hi', 'strings', role='lead2', pan=-.18, octave=1, db=-3)
    sh.write('A#2', 'f ' + A).write('A3', 'f ' + A3)
    # 弦のかけ上がり（16分で音階をのぼる）：句の終わりの長い音のあいだに
    sr = s.part('strings_run', 'strings', role='lead2', pan=-.3, width=1.2)
    sr.write('intro', f'r:1 | r:2 mp < {run(56, 8)} | {run(70, 16)} | f ^ab6:4. ^ab6:4. ^ab6:4')
    sr.write('A', f'mf r:1 | r:1 | r:1 | r:2 {run(68, 8)} | r:1 | r:1 | r:1 | r:2 {run(72, 8)}')
    sr.write('A2', f'mf r:1 | r:1 | r:1 | r:2 {run(68, 8)} | r:1 | r:1 | r:1 | r:2 < {run(68, 8)}')
    sr.write('C', f'r:1 | r:1 | r:1 | r:1 | r:1 | r:1 | r:1 | mp < {run(68, 16)}')
    sr.write('A#2', f'f r:1 | r:1 | r:1 | r:2 {run(80, 8)} | r:1 | r:1 | r:1 | r:2 {run(80, 8)}')
    sr.write('A3', f'f r:1 | r:1 | r:1 | r:2 {run(80, 8)} | r:1 | r:1 | r:1 | r:2 {run(68, 8)}')

    # ホルン：前奏の打ち込み、A' と B と変奏は下で支える声部（3度・7度をなめらかに）
    hn = s.part('horns', 'horns', role='counter', pan=-.25)
    hn.write('intro', 'r:1 | r:1 | mp < f4:1 | f >db5:4. >db5:4. >c5:4')
    hn.write('A2', 'mp f4:1 | g4:1 | f4:1 | gb4:2 gb4:2 | f4:1 | gb4:1 | f4:2 gb4:2 | f4:1')
    hn.write('B', 'mp f4:1 | gb4:1 | f4:1 | f4:1 | db4:1 | gb4:1 | f4:2 f4:2 | gb4:2 gb4:2')
    hn.write('C', 'r:1 | r:1 | r:1 | r:1 | p < g#4:1 | g#4:1 | g#4:2 f#4:2 | mf gb4:2 gb4:2')
    hn.write('A#2', 'mf f4:1 | g4:1 | f4:1 | gb4:2 gb4:2 | f4:1 | eb4:1 | eb4:2 db4:2 | db4:2 c4:2')
    hn.write('A3', 'mf f4:1 | g4:1 | f4:1 | gb4:2 gb4:2 | f4:1 | gb4:1 | f4:2 f4:2 | db4:2 c4:2')

    tb = s.part('trombones', 'trombones', role='comp', pan=.25)
    tb.gen('intro', bars((3, None), (1, comp('X..X..X.', lo=50, hi=67, n=3, vel=96, gate=.7))))
    tb.gen(['A#2', 'A3'], comp('x..x..x.', lo=48, hi=65, n=3, vel=74, gate=.5))

    # 流れ星（チェレスタ）：句のあいだに降ってくる。だんだん増える
    cel = s.part('celesta', 'celesta', role='arp', pan=.32, delay=.22, db=2)
    cel.write('intro', f'mf {star(97, "Gbmaj7")} r:2 | {star(99, "Ab")} r:2 | {star(101, "Gbmaj7")} r:2 | r:1')
    cel.write('A', f'mf r:2 {star(92, "Db")} | r:1 | r:1 | r:1 | r:2 {star(94, "Gbmaj7")} | r:1 | r:1 | r:1')
    cel.write('A2', f'mf r:2 {star(92, "Db")} | r:1 | r:2 {star(89, "Bbm7")} | r:1 | r:2 {star(94, "Gbmaj7")} | r:1 | '
                    f'r:2 {star(92, "Ab7")} | r:1')
    cel.write('B', f'mf r:1 | r:2 {star(96, "Ab7")} | r:1 | r:2 {star(94, "Bbm7")} | r:1 | r:2 {star(99, "Ab7")} | r:1 | r:1')
    cel.write(['A#2', 'A3'], f'mf r:2 {star(97, "Db")} | r:2 {star(99, "Eb")} | r:2 {star(97, "Bbm7")} | r:1 | '
                             f'r:2 {star(98, "Gbmaj7")} | r:2 {star(99, "Ab")} | r:1 | r:1')

    # C（流星群）：チェレスタが主役、鉄琴が同じ旋律をなぞる
    Cmel = ('g#5:8 b5:8 d#6:8 e6:8~ e6:2 | d#6:8 c#6:8 b5:8 g#5:8~ g#5:2 | a5:8 c#6:8 e6:8 g#6:8~ g#6:2 | '
            'f#6:8 d#6:8 b5:8 f#5:8~ f#5:2 | g#5:8 b5:8 d#6:8 e6:8~ e6:4 f#6:8 g#6:8 | b6:4. g#6:8 e6:4 c#6:4 | '
            'c#6:4 e6:4 d#6:4 f#6:4 | db6:4 eb6:4 c6:2')
    s.part('celesta_c', 'celesta', role='lead2', pan=.12, delay=.25).write('C', 'mf ' + Cmel)
    s.part('glock', 'glock', role='perc', pan=-.3, db=-1, delay=.15).write('C', 'mp ' + Cmel)
    s.part('glock_hi', 'glock', role='perc', pan=.36, octave=1, db=0).write(['A#2', 'A3'], 'mf ' + A)

    pno = s.part('piano', 'piano', role='comp', pan=.22, width=.8)
    pno.gen(['A', 'A2', 'A#2', 'A3'], comp('x..x..x.', lo=58, hi=77, n=4, vel=66, gate=.7))

    hp = s.part('harp', 'harp', role='arp', pan=-.38)
    hp.gen('B', arp('0 1 2 3 4 5 4 3 2 1 2 3 4 5 6 7', lo=50, hi=88, vel=62, n=8))
    hp.gen('C', arp('0 2 4 2 1 3 5 3', lo=52, hi=88, vel=60, n=6))

    s.part('brightpad', 'brightpad', role='pad', width=1.4).gen('intro', pad(lo=56, hi=79, n=4, vel=64))
    s.part('skypad', 'skypad', role='pad', width=1.4).gen('C', pad(lo=56, hi=80, n=4, vel=62))
    st = s.part('strings', 'strings', role='pad', width=1.3)
    st.gen(['A2', 'A#2', 'A3'], pad(lo=55, hi=77, n=4, vel=58))
    st.gen('B', pad(lo=50, hi=70, n=3, vel=54))
    st.gen('C', bars((4, None), (4, pad(lo=52, hi=74, n=4, vel=56))))

    b = s.part('bass', 'ebass', role='bass')
    oct8 = bass('R8R8R8R8', lo=31, hi=48)
    b.gen('intro', bars((2, bass('R-------', lo=31, hi=48)), (1, oct8), (1, bass('R..R..R.', lo=31, hi=48))))
    b.gen(['A', 'A2', 'A#2', 'A3'], oct8)
    b.gen('B', bass('R-R8R-58', lo=31, hi=48))
    b.gen('C', bars((4, bass('R-------', lo=28, hi=45)), (4, bass('R8R8R8R8', lo=28, hi=45))))

    dr = s.part('drums', 'kit', role='drums')
    four = dict(kick='x...x...x...x...', snare='....x.......x...', hh='x...x...x...x...', hhopen='..x...x...x...x.')
    dr.gen('intro', bars((1, drums(hh='gggggggggggggggg')),
                         (1, drums(kick='x...x...x...x...', hh='o.g.o.g.o.g.o.g.')),
                         (1, drums(**four)),
                         (1, drums(kick='x.....x.....x...', crash='x.....x.....x...', snare='..........oxxxXX'))))
    dr.gen('A', bars((7, drums(**four, crash=True)), (1, drums(fill='snare'))))
    dr.gen('A2', bars((7, drums(**four, tamb='....o.......o...', crash=True)), (1, drums(fill='snare'))))
    dr.gen('B', bars((7, drums(kick='x...x...x...x...', snare='....x.......x...', ride='x.x.x.x.x.x.x.x.', crash=True)), (1, drums(fill='tom'))))
    # C：半分の速さのノリ → 4つ打ちにもどる → スネアの連打で帰る
    dr.gen('C', bars((4, drums(kick='x.........x.....', snare='........x.......', bell='..o...o...o...o.', crash=True)),
                     (2, drums(kick='x...x...x...x...', snare='....x.......x...', hh='xoxoxoxoxoxoxoxo', crash=True)),
                     (1, drums(kick='x...x...x...x...', snare='x.o.x.o.x.o.x.o.')),
                     (1, drums(kick='x...x...x...x...', snare='ooooooooxxxxXXXX'))))
    dr.gen('A#2', bars((7, drums(**four, shaker='.g.g.g.g.g.g.g.g', crash=True)), (1, drums(fill='snare'))))
    dr.gen('A3', bars((7, drums(**four, shaker='.g.g.g.g.g.g.g.g', crash=True)), (1, drums(fill='tom'))))
    return s


SONGS = {'liner': ('bgm', make)}
