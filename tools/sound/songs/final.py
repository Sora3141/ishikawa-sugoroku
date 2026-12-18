"""最終結果：何年もの旅が終わり、順位を発表する。旅をふり返る、ゆったりと壮大な曲。ニ長調・80。
前奏2小節（ピアノが主題の頭を予告）→ A（ピアノひとりで主題。弦がうすく支える）
→ A'（弦が主題を歌い、ホルンが合間に答える）→ B（ロ短調から上へ上へとせり上がる。合唱が入り、ティンパニのロール）
→ C（いちばんの山：ホ長調に上がって、高い弦・ホルン・合唱・ハープで主題を大きく）
→ D（終わりの4小節：ハ長調の和音にふっと降りて静まり、ピアノがひとり主題のかけらを弾いて A へ戻る）→ A へ輪"""
from score import Song, comp, pad, arp, drums


def make():
    s = Song('final', bpm=80, meter=4, seed=31)
    s.mix = dict(hall=dict(rt=2.8, pre=.03, damp=.42, er=.28, bright=1.0))
    s.sec('intro', 'Gmaj7 | A7sus4:2 A7:2')
    s.sec('A', 'D | A/C# | Bm7 | F#m/A | Gmaj7 | D/F# | Em7:2 Gm6:2 | D/A:2 A7:2')
    s.sec('B', 'Bm | Gmaj7 | Em7 | A:2 A/G:2 | F#m7 | Bm7 | G:2 A:2 | C:2 B7:2')
    s.sec('C', 'E | B/D# | C#m7 | G#m/B | Amaj7 | E/G# | F#m7:2 Am6:2 | E/B:2 B7:2')
    s.sec('D', 'Cmaj7 | G/B | Em7 | A7sus4:2 A7:2')
    s.form('intro', 'A', 'A#2', 'B', 'C', 'D', loop='A')

    # 主題：6度とび上がって、ゆっくり降りてくる。7小節目の Gm6（短調の4の和音）で一度だけ影がさす
    theme = ['a4:4 f#5:2 e5:8 d5:8', 'e5:2. c#5:4', 'a4:4 d5:2 c#5:8 b4:8', 'c#5:2. a4:4',
             'b4:4 g5:2 f#5:8 e5:8', 'f#5:2. d5:4', 'e5:4. f#5:8 g5:4 bb4:4', 'a4:2. r:4']
    # 山（C）：主題を全音上・1オクターブ上で。6小節目はいちばん高い b6 まで
    climax = ('b5:4 g#6:2 f#6:8 e6:8 | f#6:2. d#6:4 | b5:4 e6:2 d#6:8 c#6:8 | d#6:2. b5:4 | '
              'c#6:4 a6:2 g#6:8 f#6:8 | g#6:2 b6:4 e6:4 | f#6:4. g#6:8 a6:4 c6:4 | b5:1')

    # ピアノの主旋律（静かなところの主役なので、弦の主旋律より少し小さく）
    pm = s.part('piano', 'piano', role='lead', pan=.08, db=-3, send=(.22, 0))
    pm.write('intro', 'p d5:4 b5:2 a5:8 g5:8 | e5:2 c#5:2')
    pm.write('A', 'mp ' + ' | '.join(theme))
    pm.write('D', 'p g4:4 e5:2 d5:8 c5:8 | d5:2. b4:4 | b4:4 g5:2 f#5:8 e5:8 | pp e5:2 c#5:2')

    # ピアノの伴奏：A と D は左手の分散和音、A' と B は8分で流れ、山では和音を1拍ずつ打つ
    pa = s.part('piano_acc', 'piano', role='comp', pan=.18, width=.8)
    pa.gen(['intro', 'D'], arp('0 2 3 4 5 4 3 2', lo=43, hi=74, vel=48, add=[14]))
    pa.gen('A', arp('0 1 2 3 4 3 2 1', lo=38, hi=64, vel=46, add=[14]))
    pa.gen('A#2', arp('0 2 3 4 5 4 3 2', lo=43, hi=76, vel=54, add=[14]))
    pa.gen('B', arp('0 1 2 3 4 5 4 3', lo=43, hi=79, vel=62))
    pa.gen('C', comp('L-x-x-x-', lo=55, hi=79, n=4, vel=84, lh=(31, 45)))

    # 弦の主旋律：A' はやさしく、B でせり上がり、山でいちばん高く
    vl = s.part('violins', 'strings', role='lead', pan=-.12, eq=[('high', 6000, .7, 3.0), ('high', 11000, .7, 4.0)])
    vl.write('A#2', 'mp ' + ' | '.join(theme[:5]) + ' | f#5:2 a5:4 d5:4 | ' + theme[6] + ' | a4:2 r:4 a4:8 c#5:8')
    vl.write('B', 'mf d5:4 c#5:8 d5:8 f#5:2 | e5:4. d5:8 b4:2 | e5:4 d5:8 e5:8 g5:2 | f#5:4. e5:8 c#5:2 | '
                  '< f#5:4 e5:8 f#5:8 a5:2 | b5:4. a5:8 f#5:2 | g5:4 b5:4 a5:4 c#6:4 | e6:2 d#6:2 ff')
    vl.write('C', 'ff ' + climax)

    # ホルン：A' と B では主旋律ののばす音のあいだに答え、山では主題を2オクターブ下で一緒に
    hn = s.part('horns', 'horns', role='counter', pan=-.3)
    hn.write('A#2', 'p d4:1 | r:4 c#4:8 e4:8 a4:2 | f#4:2 d4:2 | r:4 c#4:8 e4:8 f#4:2 | '
                    'g4:2 d4:2 | r:4 a3:8 d4:8 f#4:4 a4:4 | b3:2 d4:2 | d4:2 c#4:2')
    hn.write('B', 'mp f#4:2 d4:2 | d4:2 g4:2 | b3:2 e4:2 | c#4:2 e4:2 | < a4:2 c#5:2 | d5:2 a4:2 | b4:2 c#5:2 | c5:2 b4:2 f')
    s.part('horns_theme', 'horns', role='lead2', pan=-.22, octave=-2).write('C', 'f ' + climax)

    # 弦の和音（全区間。強さで静けさと山の差をつける）
    st = s.part('strings', 'strings', role='pad', width=1.4, eq=[('high', 6000, .7, 3.0), ('high', 11000, .7, 4.0)])
    st.gen('intro', pad(lo=55, hi=76, n=4, vel=44))
    st.gen('A', pad(lo=57, hi=79, n=3, vel=40))
    st.gen('A#2', pad(lo=52, hi=74, n=4, vel=54))
    st.gen('B', pad(lo=52, hi=76, n=4, vel=68))
    st.gen('C', pad(lo=55, hi=81, n=5, vel=98))
    st.gen('D', pad(lo=60, hi=84, n=4, vel=42))

    # 低い弦（チェロとコントラバスの線。下へ一歩ずつ降りる）
    lo = s.part('cellos', 'strings', role='bass', gate=1.0, db=-2)
    lo.write('A#2', 'p d3:1 | c#3:1 | b2:1 | a2:1 | g2:1 | f#2:1 | e2:2 g2:2 | a2:1')
    lo.write('B', 'mp b2:1 | g2:1 | e2:1 | a2:2 g2:2 | < f#2:1 | b2:1 | g2:2 a2:2 | c3:2 b2:2 ff')
    lo.write('C', 'ff e3:1 | d#3:1 | c#3:1 | b2:1 | a2:1 | g#2:1 | f#2:2 a2:2 | b2:1')
    lo.write('D', 'pp c3:1 | b2:1 | e2:1 | a2:1')

    # 低音の支え：静かなところはピアノの左手の低い音、B と山はチューバ（コントラバスの代わり）がチェロの1オクターブ下
    pb = s.part('piano_bass', 'piano', role='bass', gate=1.0)
    pb.write('A', 'p d2:1 | c#2:1 | b1:1 | a1:1 | g1:1 | f#1:1 | e1:2 g1:2 | a1:1')
    pb.write('A#2', 'mp d2:1 | c#2:1 | b1:1 | a1:1 | g1:1 | f#1:1 | e1:2 g1:2 | a1:1')
    pb.write('C', 'f e2:1 | d#2:1 | c#2:1 | b1:1 | a1:1 | g#1:1 | f#1:2 a1:2 | b1:1')
    pb.write('D', 'pp c2:1 | b1:1 | e1:1 | a1:1')
    # コントラバス：チェロの線を1オクターブ下で（弦の合奏の録音は C2 より下がないので GM で足す。いちばん下の支え）
    s.part('contrabass', 'contrabass', role='bass', octave=-1, db=-3, gate=1.0) \
        .write('A#2', 'p d3:1 | c#3:1 | b2:1 | a2:1 | g2:1 | f#2:1 | e2:2 g2:2 | a2:1') \
        .write('B', 'mp b2:1 | g2:1 | e2:1 | a2:2 g2:2 | < f#2:1 | b2:1 | g2:2 a2:2 | c3:2 b2:2 ff') \
        .write('C', 'ff e3:1 | d#3:1 | c#3:1 | b2:1 | a2:1 | g#2:1 | f#2:2 a2:2 | b2:1') \
        .write('D', 'pp c3:1 | b2:1 | e2:1 | a2:1')
    tu = s.part('tuba', 'tuba', role='bass', db=-2, gate=1.0, eq=[('low', 100, .7, 6.0)])
    tu.write('B', 'p b1:1 | g1:1 | e1:1 | a1:2 g1:2 | < f#1:1 | b1:1 | g1:2 a1:2 | c2:2 b1:2 f')
    tu.write('C', 'f e2:1 | d#2:1 | c#2:1 | b1:1 | a1:1 | g#1:1 | f#1:2 a1:2 | b1:1')

    # チェレスタ：A の後半と終わりに、思い出のきらめき
    ce = s.part('celesta', 'celesta', role='perc', pan=.32)
    ce.write('A', 'r:1 | r:1 | r:1 | r:1 | p r:2 f#6:4 d6:4 | r:2 a6:4 f#6:4 | r:4 g6:4 r:4 bb6:4 | a6:2 r:2')
    ce.write('D', 'p r:2 b6:4 g6:4 | r:2 d7:4 b6:4 | r:2 g6:4 e6:4 | r:2 e6:2')
    # チューブラーベル：山の頭で、旅の終わりを告げる鐘
    s.part('bells', 'tubular', role='perc', pan=-.15, db=1).write('C', 'f e5:1 | r:1 | r:1 | r:1 | a4:1 | r:1 | r:1 | r:1')

    # 合唱：B と D は「ウー」、山は「アー」
    s.part('oohs', 'oohs', role='pad', pan=.1, width=1.3).gen('B', pad(lo=55, hi=74, n=4, vel=62)).gen('D', pad(lo=57, hi=76, n=3, vel=48))
    s.part('choir', 'choir', role='pad', width=1.4, db=2, eq=[('high', 5000, .7, 2.0)]).gen('C', pad(lo=55, hi=79, n=4, vel=100))

    # ハープ：前奏は上へ流し、B は和音をかき鳴らし、山は16分で大きく波打つ
    hp = s.part('harp', 'harp', role='arp', pan=-.38)
    hp.gen('intro', arp('0 1 2 3 4 5 6 7 8 9 8 7 6 5 4 3', lo=43, hi=91, vel=56, n=9))
    hp.gen('B', comp('x---x---', lo=50, hi=79, n=5, vel=64, roll=.035))
    hp.gen('C', arp('0 1 2 3 4 5 6 7 8 7 6 5 4 3 2 1', lo=40, hi=91, vel=74, n=9))
    hp.gen('D', comp('x-------', lo=52, hi=84, n=5, vel=50, roll=.05))

    tim = s.part('timpani', 'timpani', role='perc', db=2)
    tim.write('B', 'r:1 | r:1 | r:1 | r:1 | r:1 | r:1 | r:2 p < a2:16 a2 a2 a2 a2 a2 a2 a2 | '
                   'b2:16 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 b2 ff')
    tim.write('C', 'ff e3:4 r:2. | b2:4 r:2. | r:1 | r:1 | a2:4 r:2. | f e3:4 r:2. | r:1 | b2:2 r:2')
    s.part('cymbal', 'kit', role='perc', db=-2).gen('C', drums(crash=True))
    return s


SONGS = {'final': ('bgm', make)}
