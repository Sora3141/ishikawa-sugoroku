"""ジングルの残り（出発式・一番乗り・当たり・はずれ・独占・ふぶき小僧・大ふぶき・新年・臨時収入・勝利）。
見本（jingles.py の dest・plus・minus）と同じく、輪にしない。最後はリタルダンドで止めて、残響まで入れる。
10個が似ないように、調・拍子・楽器・形を変える：
  出発式 ニ長調 8分の6の行進（弦とホルン）／一番乗り 変ホ長調 サンバ（トランペットと木琴）／勝利 変イ長調 3連の金管と合唱の大きな終わり"""
from score import Song, bass, comp, pad, arp, strum, drums


def opening():
    """出発式：社長たちの列車がそろって金沢駅を出る。8分の6拍子の堂々とした行進（ガタン・ゴトンの揺れ）。
    弦とホルン（1オクターブ下）が旋律、トランペットは同じ音の連打で合いの手、チューバとトロンボーンが「ズン・チャッ・チャッ」。
    3小節目でハープがかけ上がり、最後の和音で駅の鐘（チューブラーベル）が鳴る。ニ長調"""
    s = Song('opening', bpm=150, meter=3, seed=21)
    s.tail = 2.4
    s.tempo_end = (9, .8)
    s.mix = dict(hall=dict(rt=2.4, pre=.03, damp=.5, er=.32, bright=.92), keep=1.5)
    s.sec('a', 'D | G:4. A7:4.')
    s.sec('b', 'Bm7:4. Em7:8 A7:4')
    s.sec('c', 'D')
    s.form('a', 'b', 'c')
    mel_a, mel_b, mel_c = 'f a4:8 d5:8 f#5:8 ^a5:4. | b5:4 a5:8 g5:4 e5:8', 'f#5:4. e5:8 a5:8 c#6:8', 'ff d6:2.'
    s.part('violins', 'strings', role='lead', pan=-.1).write('a', mel_a).write('b', mel_b).write('c', mel_c)
    s.part('horns', 'horns', role='lead2', pan=-.28, octave=-1).write('a', mel_a).write('b', mel_b).write('c', mel_c)
    # トランペット：同じ音の連打（ガタ・ゴト・ゴト）で合いの手。最後だけ上で和音の5度
    s.part('trumpets', 'trumpets', role='counter', pan=.22).write('a', 'r:4. f ^d5:8 d5:8 d5:8 | ^d5:4. ^c#5:4.') \
        .write('b', '^d5:8 d5:8 d5:8 ^e5:4.').write('c', 'ff >a5:2.')
    tb = s.part('trombones', 'trombones', role='comp', pan=.25)
    tb.gen(['a', 'b'], comp('.xx.xx', lo=46, hi=65, n=3, vel=80, gate=.5)).gen('c', comp('X-----', lo=46, hi=65, n=3, vel=102))
    # チューバ：付点4分で「ズン・ズン」。D→A｜G→A｜B→E→A｜D と根音を歩く
    s.part('tuba', 'tuba', role='bass').write('a', 'f d2:4. a1:4. | g1:4. a1:4.').write('b', 'b1:4. e2:8 a1:4').write('c', 'ff d2:2.')
    s.part('strings', 'strings', role='pad', width=1.3).gen(['a', 'b', 'c'], pad(lo=50, hi=69, n=3, vel=64))
    s.part('harp', 'harp', role='arp', pan=-.4).gen('b', arp('0 1 2 3 4 5 6 7 8 9 10 11', lo=50, hi=93, vel=66, n=12))
    s.part('timpani', 'timpani', role='perc', db=2).write('a', 'f d3:4. a2:4. | g2:4. a2:4.') \
        .write('b', 'b2:4. a2:8 a2:16 a2:16 a2:8').write('c', 'ff ^d3:8 mf d3:16 d3 d3 d3 d3 d3 d3 d3 d3 d3')
    s.part('bell', 'tubular', role='perc', pan=-.35, db=1).write('c', 'f d5:2.')
    s.part('glock', 'glock', role='perc', pan=.35, db=-2).write('c', 'mf a5:16 d6 f#6 a6 d7:2')
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('a', drums(kick='x.....x.....', snare='X...xgX...x.', crash=True))
    dr.gen('b', drums(kick='x.....x.....', snare='oooxxxxxXXXX'))
    dr.gen('c', drums(kick='x...........', crash=True))
    return s


def goal():
    """目的地に一番乗り：にぎやかなサンバのお祭り。3-3-2 のシンコペーションでトランペットと木琴（1オクターブ上）が歌い、
    トロンボーンが「ジャッ・ジャッ・ジャ」、ギターのかき鳴らし・手拍子・タンバリン・カウベル。
    最後はホイッスルが鳴って全員で「ジャーン」、鉄琴がきらめく。変ホ長調"""
    s = Song('goal', bpm=176, meter=4, seed=23)
    s.tail = 2.6
    s.tempo_end = (12, .8)
    s.mix = dict(hall=dict(rt=2.0, pre=.022, damp=.5, er=.3, bright=1.0), keep=1.5)
    s.sec('a', 'Eb | G7:2 Cm7:2')
    s.sec('b', 'Fm7:2 Bb7sus4:4 Bb7:4')
    s.sec('c', 'Eb')
    s.form('a', 'b', 'c')
    mel = dict(a='ff r:8 bb4:16 bb4 ^eb5:8 g5:8 r:8 ^bb5:4. | ^b4:8 d5:8 f5:8 ^g5:8~ g5:8 f5:8 ^eb5:8 g5:8',
               b='^ab5:4. g5:8 ^f5:4 ab5:8 bb5:8', c='ff eb5:8^ g5:8^ >bb5:2.')
    tp = s.part('trumpets', 'trumpets', role='lead')
    xy = s.part('xylo', 'xylo', role='lead2', pan=.32, octave=1, db=-2)
    for k, v in mel.items():
        tp.write(k, v)
        xy.write(k, v)
    s.part('horns', 'horns', role='counter', pan=-.25).write('a', 'f g4:2. f4:4 | f4:2 eb4:2').write('b', 'eb4:2 eb4:4 d4:4').write('c', 'ff g4:1')
    tb = s.part('trombones', 'trombones', role='comp', pan=.25)
    tb.gen(['a', 'b'], comp('X..X..X.', lo=46, hi=65, n=3, vel=90, gate=.5)).gen('c', comp('X-------', lo=46, hi=65, n=3, vel=106))
    gt = s.part('guitar', 'guitar', role='comp', pan=-.35, db=-2)
    gt.gen(['a', 'b'], strum('D.uD.uDu', lo=48, hi=72, vel=70)).gen('c', strum('D-------', lo=48, hi=72, vel=82))
    s.part('bass', 'ebass', role='bass').gen(['a', 'b'], bass('R..5R..5', lo=31, hi=50)).gen('c', bass('R-------', lo=31, hi=50))
    s.part('strings', 'strings', role='pad', width=1.3).gen(['b', 'c'], pad(lo=55, hi=79, n=4, vel=70))
    s.part('glock', 'glock', role='perc', pan=.4, db=-1).write('c', 'mf eb6:16 g6 bb6 eb7 g7:2.')
    # ホイッスル（GM の打楽器：71 短い笛・72 長い笛）
    s.part('whistle', 'gmperc', role='perc', pan=-.15, db=-4).write('b', 'r:2 f b4:8 r:8 b4:8 r:8').write('c', 'c5:4 r:2.')
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('a', drums(kick='x..x..x.x..x..x.', snare='....x.......x..x', shaker='xoxoxoxoxoxoxoxo', tamb='..x...x...x...x.',
                      clap='....x.......x...', cowbell='x..x..x...x..x..', crash=True))
    dr.gen('b', drums(kick='x..x..x.x.x.x.x.', snare='....x...x.xxXXXX', shaker='xoxoxoxoxoxoxoxo', tamb='..x...x.........'))
    dr.gen('c', drums(kick='x...............', clap='x...............', crash=True))
    return s


def lucky():
    """当たり：ピッコロとチェレスタ（1オクターブ下）が「ピロリロリン」とかけ上がり、ハープが16分でひと払い、
    最後はハープの和音とトライアングルで「キラン」。はじめにベルツリー。金管なしの軽い音で、プラス駅と分ける。イ長調"""
    s = Song('lucky', bpm=168, meter=4, seed=25)
    s.tail = 2.0
    s.tempo_end = (6, .8)
    s.mix = dict(hall=dict(rt=1.8, pre=.02, damp=.45, er=.3, bright=1.0), keep=1.1)
    s.sec('a', 'D:2 E7sus4:4 E7:4')
    s.sec('b', 'A')
    s.form('a', 'b')
    mel_a, mel_b = 'mf ^f#6:8 a6:8 ^f#6:8 d6:8 e6:8 a6:8 ^g#6:4', 'f ^a6:8 r:8 e6:8 a6:8 c#7:2'
    s.part('piccolo', 'piccolo', role='lead').write('a', mel_a).write('b', mel_b)
    s.part('celesta', 'celesta', role='lead2', pan=-.2, octave=-1).write('a', mel_a).write('b', mel_b)
    hp = s.part('harp', 'harp', role='arp', pan=-.35)
    hp.gen('a', arp('0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15', lo=45, hi=96, vel=62, n=14))
    hp.gen('b', comp('X-------', lo=45, hi=84, n=6, vel=86, roll=.03))
    s.part('vibes', 'vibes', role='comp', pan=.3).gen('a', comp('.x.x.x.x', lo=60, hi=76, n=3, vel=62, gate=.6))
    s.part('bass', 'pizz', role='bass').gen('a', bass('R.5.R.5.', lo=40, hi=57)).gen('b', bass('R.......', lo=40, hi=57))
    s.part('strings', 'strings', role='pad', width=1.3).gen('b', pad(lo=57, hi=81, n=4, vel=62))
    # GM の打楽器：84 ベルツリー（シャラララ）・81 トライアングル（チーン）
    s.part('bells', 'gmperc', role='perc', pan=.4).write('a', 'mf c6:1').write('b', 'f a5:1')
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('a', drums(kick='x.......x.......', hh='x.x.x.x.x.x.x.x.', tamb='....x.......x...', snare='............ooxx'))
    dr.gen('b', drums(kick='x...............', splash='x...............'))
    return s


def miss():
    """はずれ：木琴とマリンバが「ピロ・ピロ・ピロ」と半音ずつずり落ち（変イ→ト→変ト の長三和音を平行に下る）、
    最後は全員で「チャン・チャン」とおどけて締め、ビブラスラップが「カーッ」。4分の3拍子で軽く。ハ長調"""
    s = Song('miss', bpm=152, meter=3, seed=27)
    s.tail = 1.6
    s.tempo_end = (4.5, .85)
    s.mix = dict(hall=dict(rt=1.4, pre=.016, damp=.55, er=.4, bright=.9), keep=.8)
    s.sec('a', 'Ab:4 G:4 Gb:4')
    s.sec('b', 'G7:4 C:2')
    s.form('a', 'b')
    mel_a, mel_b = "mf ^eb6:8 c6:8 ^d6:8 b5:8 ^db6:8 bb5:8", "f ^g5:8' r:8 ^c6:8' r:8 r:4"
    # 木琴は粒が立ちすぎて大きさがそろわないので、マリンバ（1オクターブ下）を主にして、木琴は上で輪郭だけ
    s.part('marimba', 'marimba', role='lead', octave=-1).write('a', mel_a).write('b', mel_b)
    s.part('xylo', 'xylo', role='lead2', pan=.2, db=-7).write('a', mel_a).write('b', mel_b)
    pz = s.part('pizz', 'pizz', role='comp', pan=.3)
    pz.gen('a', comp('x.x.x.', lo=55, hi=72, n=3, vel=70, gate=.5)).gen('b', comp('x.x...', lo=55, hi=72, n=3, vel=76, gate=.5))
    s.part('tuba', 'tuba', role='bass').write('a', "mp ab2:4' g2:4' gb2:4'").write('b', "mf g2:4' c2:4' r:4")
    # GM の打楽器：76・77 木魚（ウッドブロック）で「ポク・ポク」、58 ビブラスラップ
    s.part('blocks', 'gmperc', role='perc', pan=-.2, db=-3).write('a', 'mp e5:4 f5:4 f5:4').write('b', 'p e5:8 r:8 f5:8 r:8 mf bb3:4')
    dr = s.part('drums', 'kit', role='drums', db=-4)   # 打ち込みの粒が立つと全体が小さくなるので控えめに
    dr.gen('a', drums(kick='o...........', hh='o.o.o.o.o.o.'))
    dr.gen('b', drums(kick='o...o.......', snare='o...x.......'))
    return s


def mono():
    """独占：ホルンが誇らしく上って最高音の「ミ」へ、バイオリンが1オクターブ上で重ねる。
    鉄琴がきらきらと降り、最後はハープの和音・オルゴール・ベルのパッドがきらめき、ティンパニがふくらんで止まる。
    IV（Amaj7）→ B/A（リディアの明るさ）→ I。ホ長調"""
    s = Song('mono', bpm=160, meter=4, seed=29)
    s.tail = 2.4
    s.tempo_end = (6, .78)
    s.mix = dict(hall=dict(rt=2.4, pre=.026, damp=.45, er=.3, bright=1.0), keep=1.5)
    s.sec('a', 'Amaj7:2 B/A:2')
    s.sec('b', 'E')
    s.form('a', 'b')
    mel_a, mel_b = 'mf < e4:8 g#4:8 b4:4~ b4:8 c#5:8 d#5:4', 'f e5:1'
    s.part('horns', 'horns', role='lead').write('a', mel_a).write('b', mel_b)
    s.part('violins', 'strings', role='lead2', pan=-.15, octave=1, db=-2).write('a', mel_a).write('b', mel_b)
    s.part('trumpets', 'trumpets', role='counter', pan=.2, db=-2).write('b', 'mf b4:1')
    s.part('strings', 'strings', role='pad', width=1.3).gen(['a', 'b'], pad(lo=52, hi=71, n=4, vel=64))
    s.part('bellpad', 'bellpad', role='pad', pan=.1, db=-2).gen('b', pad(lo=64, hi=83, n=3, vel=84))
    s.part('harp', 'harp', role='arp', pan=-.35).gen('b', comp('X-------', lo=40, hi=88, n=7, vel=88, roll=.025))
    s.part('glock', 'glock', role='perc', pan=.35).write('a', 'mf e7:16 c#7 a6 g#6 e6:4 d#7:16 b6 a6 f#6 d#6:4') \
        .write('b', 'e6:16 g#6 b6 e7 g#7:2.')
    s.part('musicbox', 'musicbox', role='perc', pan=-.35, db=-2).write('b', 'r:4 b6:16 g#6 e6 b5 e6:2')
    s.part('bass', 'ebass', role='bass').gen('a', bass('R---R---', lo=31, hi=50)).gen('b', bass('R-------', lo=31, hi=50))
    s.part('timpani', 'timpani', role='perc', db=1).write('a', 'r:2 mp < b2:16 b2 b2 b2 b2 b2 b2 b2').write('b', 'f e2:4 r:2.')
    s.part('drums', 'kit', role='drums').gen('b', drums(kick='x...............', crash=True))
    return s


def imp_appear():
    """ふぶき小僧の登場：ピチカートとチューバのスタッカートが「抜き足・差し足」で半音ずつ忍び寄り、
    チェレスタが全音音階でふわっと降りる。口笛がとぼけた節を吹いて、最後は不気味な Dm(maj7) とクイーカの「キュッ」。
    少しはねる。ニ短調"""
    s = Song('impAppear', bpm=144, meter=4, swing=.5, seed=31)
    s.tail = 2.2
    s.tempo_end = (6, .85)
    s.mix = dict(hall=dict(rt=2.0, pre=.03, damp=.6, er=.35, bright=.85), keep=1.3)
    s.sec('a', 'N')
    s.sec('b', 'DmM7')
    s.form('a', 'b')
    creep_a, creep_b = "mp d3:8' r:8 f3:8' r:8 g#3:8' r:8 a3:8' r:8", "c#3:8' r:8 d3:8' r:8 r:2"
    s.part('pizz', 'pizz', role='bass', pan=-.2).write('a', creep_a).write('b', creep_b)
    s.part('tuba', 'tuba', role='bass', octave=-1, db=-3).write('a', creep_a).write('b', creep_b)
    s.part('whistle', 'whistle', role='lead', pan=.1).write('a', 'r:2 p a5:4. g#5:8').write('b', 'mp a5:8 f5:8 d5:4 c#5:2')
    s.part('celesta', 'celesta', role='perc', pan=.35, db=2).write('a', 'pp c7:16 bb6 ab6 f#6 e6 d6 c6 bb5 r:2')
    s.part('oohs', 'oohs', role='pad', pan=.3, db=-1).gen('b', pad(lo=57, hi=74, n=3, vel=56))
    s.part('strings', 'strings', role='pad', width=1.2).gen('b', pad(lo=50, hi=69, n=4, vel=46))
    # GM の打楽器：78・79 クイーカ（キュッ・キュイ）
    s.part('cuica', 'gmperc', role='perc', pan=-.3).write('b', 'r:2. mf f#5:8 g5:8')
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('a', drums(rim='....x.......x...', hhfoot='x...x...x...x...'))
    dr.gen('b', drums(kick='x...............', hhfoot='x...x...........'))
    return s


def storm():
    """大ふぶきの登場：低い弦のトレモロとティンパニのロールが pp から ff へ迫り、トロンボーン（チューバ）とホルンが
    3全音はなれたまま半音ずつせり上がる。太鼓と大太鼓が近づいて、Cm の一撃のあと減七の和音へ崩れ、
    バイオリンが吹雪のように半音で落ちる。合唱がうなる。ハ短調"""
    s = Song('storm', bpm=120, meter=4, seed=33)
    s.tail = 2.6
    s.tempo_end = (7, .9)
    s.mix = dict(hall=dict(rt=2.6, pre=.03, damp=.6, er=.3, bright=.8), keep=1.4)
    s.sec('a', 'N')
    s.sec('b', 'Cm:4 Cdim7:2.')
    s.form('a', 'b')
    s.part('trombones', 'trombones', role='lead').write('a', 'mp < c3:4 db3:4 d3:4 f eb3:4').write('b', 'ff ^c3:4 >gb3:2.')
    s.part('horns', 'horns', role='lead2', pan=-.25).write('a', 'mp < f#3:4 g3:4 g#3:4 f a3:4').write('b', 'ff ^eb4:4 >a4:2.')
    s.part('tuba', 'tuba', role='bass').write('a', 'mp < c2:4 db2:4 d2:4 f eb2:4').write('b', 'ff ^c2:4 >c2:2.')
    trem = ' '.join(['c2:16'] * 15)
    s.part('lowstr', 'strings', role='comp', pan=-.1, width=1.2).write('a', f'pp < {trem} f c2:16').write('b', f'ff > {trem} p c2:16')
    s.part('violins', 'strings', role='counter', pan=.15).write('b', 'ff g6:8 f#6:8 f6:8 e6:8 eb6:2')
    s.part('choir', 'choir', role='pad', width=1.3).gen('b', pad(lo=55, hi=75, n=4, vel=96))
    roll = ' '.join(['c3:16'] * 15)
    s.part('timpani', 'timpani', role='perc', db=2).write('a', f'pp < {roll} f c3:16').write('b', f'ff ^c3:4 > {" ".join(["c3:16"] * 11)} p c3:16')
    s.part('taiko', 'taiko', role='perc', pan=.2, db=1).write('a', 'mf c3:4 r:4 c3:4 r:8 f c3:8').write('b', 'ff c3:4 r:2.')
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('a', drums(kick='x.......x.....x.', tomlo='x...x...x.x.xxxx'))
    dr.gen('b', drums(kick='x...............', crash=True, crash2='x...............'))
    return s


def newyear():
    """新年（4月）：琴が「シャララン」とかき上げ、尺八がヨナ抜き長音階（レミファ#ラシ）で晴れやかに歌う。
    もう1面の琴が下で分散和音、和太鼓が「ドン・ドドン」。最後は琴がかき下ろして、お寺の鐘と神楽の鈴。ニ長調"""
    s = Song('newyear', bpm=120, meter=4, seed=35)
    s.tail = 2.6
    s.tempo_end = (6, .8)
    s.mix = dict(hall=dict(rt=2.2, pre=.026, damp=.5, er=.32, bright=.95), keep=1.5)
    s.sec('a', 'Bm7:2 Em7:4 A7sus4:4')
    s.sec('b', 'D69')
    s.form('a', 'b')
    s.part('shakuhachi', 'shakuhachi', role='lead').write('a', 'mf (e5)f#5:4 a5:8 b5:8 a5:4 e5:4').write('b', 'f a5:8 b5:8 d6:2.')
    s.part('koto', 'koto', role='counter', pan=-.3).write('a', 'f d4:32 e4 f#4 a4 b4 d5 e5 f#5 ^a5:4 r:8 mf b4:8 e5:8 a4:8') \
        .write('b', 'f d6:32 b5 a5 f#5 e5 d5 b4 a4 >d5:2.')
    s.part('koto2', 'koto', role='arp', pan=.35).write('a', 'mp d4:8 a4:8 d5:8 a4:8 e4:8 b4:8 a4:8 e4:8').write('b', 'mf d4:8 a4:8 d5:2.')
    s.part('strings', 'strings', role='pad', width=1.3).gen(['a', 'b'], pad(lo=50, hi=69, n=4, vel=50))
    s.part('bass', 'strings', role='bass').gen('a', bass('R---R-R-', lo=38, hi=50)).gen('b', bass('R-------', lo=38, hi=50))
    s.part('taiko', 'taiko', role='perc', pan=-.1, db=2).write('a', 'f d3:4 r:4 r:8 d3:8 d3:4').write('b', 'ff d3:4 r:2.')
    s.part('bell', 'tubular', role='perc', pan=.3).write('b', 'f d4:1')
    # GM の打楽器：83 鈴（神楽鈴のかわり）
    s.part('suzu', 'gmperc', role='perc', pan=-.35).write('a', 'r:2. mf b5:4').write('b', 'f b5:4 r:2.')
    return s


def event():
    """臨時収入：思わぬお金に、アルトサックスとビブラフォンが「ドゥビ・ドゥバ」とジャズの節。
    ウッドベースが歩き、ピアノがチャールストンで刻み、最後は金管の「ッジャ・ジャン！」と鉄琴の「チャリン」。はねる。ト長調"""
    s = Song('event', bpm=210, meter=4, swing=.6, seed=37)
    s.tail = 1.8
    s.tempo_end = (6, .85)
    s.mix = dict(hall=dict(rt=1.6, pre=.018, damp=.5, er=.35, bright=.95), keep=.9)
    s.sec('a', 'Am7:2 D7:2')
    s.sec('b', 'G6')
    s.form('a', 'b')
    mel_a, mel_b = 'mf r:8 c5:8 e5:8 g5:8 ^a5:8 g5:8 f#5:8 d5:8', 'f ^b4:8 d5:8 ^g5:4 r:2'
    s.part('sax', 'sax', role='lead').write('a', mel_a).write('b', mel_b)
    s.part('vibes', 'vibes', role='lead2', pan=.3, db=-2).write('a', mel_a).write('b', mel_b)
    s.part('brass', 'brass', role='comp', pan=.15).gen('a', comp('.......x', lo=52, hi=74, n=4, vel=96, gate=.5)) \
        .gen('b', comp('X.......', lo=52, hi=74, n=4, vel=112, gate=.6))
    s.part('piano', 'piano', role='comp', pan=-.25, width=.8).gen('a', comp('x..x....', lo=58, hi=77, n=4, vel=66, gate=.5)) \
        .gen('b', comp('X.......', lo=58, hi=77, n=4, vel=80, gate=.6))
    s.part('bass', 'upright', role='bass').gen('a', bass('R.5.R.A.', lo=31, hi=50)).gen('b', bass('R.......', lo=31, hi=50))
    s.part('glock', 'glock', role='perc', pan=.4).write('b', 'r:4 f b6:16 e7:16 r:8 r:2')
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('a', drums(kick='x.......', ride='x.xxx.xx', hhfoot='..x...x.', snare='.......x'))
    dr.gen('b', drums(kick='x.......', snare='x.......', crash=True))
    return s


def win():
    """勝利（1位が決まった）：3連符の金管の呼び声で幕を開け、トランペットの大きな旋律にバイオリン（1オクターブ上）と合唱が重なる。
    低音は Ab→G→F と下りてから Db→Eb→Ab。トロンボーンとティンパニが3連でこだまし、ハープがかけ上がり、
    最後は全員のロングトーンに鉄琴と2枚のシンバル。出発式（8分の6・弦）や一番乗り（サンバ）と分けて、ゆったり広い4拍子。変イ長調"""
    s = Song('win', bpm=112, meter=4, seed=39)
    s.tail = 3.0
    s.tempo_end = (12, .8)
    s.mix = dict(hall=dict(rt=2.8, pre=.032, damp=.5, er=.3, bright=.95), keep=1.8)
    s.sec('call', 'Ab')
    s.sec('a', 'Eb/G:2 Fm7:2')
    s.sec('b', 'Dbmaj7:2 Eb7sus4:4 Eb7:4')
    s.sec('end', 'Ab')
    s.form('call', 'a', 'b', 'end')
    mel = dict(a='ff bb5:4. g5:8 ab5:4. f5:8', b='ff f5:4 ab5:4 [bb5:8 ab5 bb5] g5:4', end='ff ab5:1')
    s.part('trumpets', 'trumpets', role='lead').write('call', 'ff [eb5:8 eb5 eb5] >ab5:2 [g5:8 ab5 bb5]') \
        .write('a', mel['a']).write('b', mel['b']).write('end', mel['end'])
    s.part('violins', 'strings', role='lead2', pan=-.15, octave=1, db=-2).write('call', 'f eb5:1') \
        .write('a', mel['a']).write('b', mel['b']).write('end', mel['end'])
    s.part('horns', 'horns', role='counter', pan=-.3).write('call', 'f ab3:4 c4:2 eb4:4').write('a', 'f eb4:2 c4:2') \
        .write('b', 'f db4:2 db4:2').write('end', 'ff c4:1')
    tb = s.part('trombones', 'trombones', role='comp', pan=.25)
    tb.gen('call', comp('X-----xxxX--', lo=46, hi=65, n=3, vel=96, gate=.8)).gen('a', comp('X-----X-----', lo=46, hi=65, n=3, vel=88)) \
        .gen('b', comp('X-----X--X--', lo=46, hi=65, n=3, vel=90)).gen('end', comp('X-----------', lo=46, hi=65, n=3, vel=106))
    s.part('tuba', 'tuba', role='bass').write('call', 'ff ab1:1').write('a', 'f g1:2 f1:2').write('b', 'f db2:2 eb2:2').write('end', 'ff ab1:1')
    s.part('strings', 'strings', role='pad', width=1.3).gen(['call', 'a', 'b', 'end'], pad(lo=43, hi=67, n=4, vel=74))
    s.part('choir', 'choir', role='pad', pan=.1, width=1.3).gen(['a', 'b', 'end'], pad(lo=55, hi=76, n=4, vel=90))
    s.part('harp', 'harp', role='arp', pan=-.4).gen('b', arp('0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15', lo=44, hi=96, vel=70, n=14))
    roll = ' '.join(['ab2:16'] * 7)
    s.part('timpani', 'timpani', role='perc', db=2).write('call', 'ff ^ab2:4 r:2 [eb3:8 eb3 eb3]').write('a', 'f g2:2 f2:2') \
        .write('b', 'f db3:2 eb3:4 eb3:8 eb3:8').write('end', f'ff {roll} ab2:16 > {roll} mf ab2:16')
    s.part('glock', 'glock', role='perc', pan=.35).write('end', 'f eb6:16 ab6 c7 eb7 ab7:2.')
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('call', drums(kick='x...............', snare='........oooxxxXX', crash=True))
    dr.gen('a', drums(kick='x.......x.......', crash=True))
    dr.gen('b', drums(kick='x.......x...x...', snare='............xxXX'))
    dr.gen('end', drums(kick='x...............', crash=True, crash2='x...............'))
    return s


SONGS = {'opening': ('jingle', opening), 'goal': ('jingle', goal), 'lucky': ('jingle', lucky), 'miss': ('jingle', miss),
         'mono': ('jingle', mono), 'impAppear': ('jingle', imp_appear), 'jingle/storm': ('jingle', storm),
         'newyear': ('jingle', newyear), 'event': ('jingle', event), 'win': ('jingle', win)}
