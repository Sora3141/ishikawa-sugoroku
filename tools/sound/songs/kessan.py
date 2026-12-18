"""決算：年度末の3月。1年の物件の収益を、ひと駅ずつ数えあげる晴れやかな行進。変ホ長調・112。
前奏2小節（金管のファンファーレと小太鼓のロール。本編より少しだけ控えめに）→ A（トランペット。ホルンが後打ち、チューバがブン・パッ）
→ B（トロンボーンが歌い、トランペットと鉄琴が「チャリン」と合いの手）→ A'（全員。鉄琴が重なり、ホルンが対旋律）
→ C（トリオ：変イ長調に移って、ホルンがやわらかく歌う。クラリネットが答える）
→ D（ヘ短調のブレイク。低い金管・ティンパニ・小太鼓がそろって打ち、ホルンが下からせり上がる）
→ C'（トリオを全員で大きく。フルートが上で飾り、最後は変ホ長調の属七へ戻って）→ A へ輪"""
from score import Song, comp, pad

V = {'X': 120, 'x': 98, 'o': 78, 'g': 46}


def kit(*bars, last=None, crash=False):
    """ドラムを1小節ずつの型で並べる（区間が長ければくり返す）。last は最後の小節（フィル）、crash は区間の頭のシンバル"""
    def fn(ctx):
        n = int(round(ctx['beats'] / ctx['meter']))
        out = []
        for k in range(n):
            src = last if (last and k == n - 1) else bars[k % len(bars)]
            for piece, pat in src.items():
                pat = pat.replace(' ', '')
                unit = ctx['meter'] / len(pat)
                out += [dict(b=k * ctx['meter'] + i * unit, piece=piece, v=V[ch]) for i, ch in enumerate(pat) if ch != '.']
        if crash:
            out = [o for o in out if not (o['b'] == 0 and o['piece'] in ('hh', 'hhfoot', 'ride'))] + [dict(b=0, piece='crash', v=112)]
        return out
    return fn


def make():
    s = Song('kessan', bpm=112, meter=4, seed=21)
    s.mix = dict(hall=dict(rt=2.0, pre=.022, damp=.5, er=.32, bright=.95))
    s.sec('intro', 'Eb | Bb7')
    s.sec('A', 'Eb | Eb/G | Ab:2 F7:2 | Bb7 | Eb | C7 | Fm7:2 Bb7:2 | Eb')
    s.sec('B', 'Ab | Eb/G | Fm7:2 Bb7:2 | Eb:2 Eb7:2 | Ab | Adim7 | Eb/Bb:2 C7:2 | F7:2 Bb7:2')
    s.sec('C', 'Ab | Ab/C | Db | Ab/Eb:2 Eb7:2 | Ab | Fm7 | Bbm7:2 Eb7:2 | Ab:2 Eb7:2')
    s.sec('D', 'Fm:2 C7:2 | Fm:2 Db:2 | Bbm7:2 C7:2 | Db:2 Eb7:2')
    s.sec('C2', 'Ab | Ab/C | Db | Ab/Eb:2 Eb7:2 | Ab | Fm7 | Bbm7:2 Eb7:2 | Ab:2 Bb7:2')
    s.form('intro', 'A', 'B', 'A#2', 'C', 'D', 'C2', loop='A')

    # A の旋律：音階をかけ上がって、同じ音を「チャリン・チャリン」と刻む（お金を数える手つき）
    A = ("^eb5:4. d5:8 eb5:8 f5:8 g5:8 ab5:8 | ^bb5:4 bb5:8' bb5:8' ^bb5:4 g5:4 | ab5:4. g5:8 f5:8 eb5:8 d5:8 c5:8 | "
         "bb4:4 d5:8' f5:8' ^bb5:4 r:4 | ^eb5:4. d5:8 eb5:8 f5:8 g5:8 a5:8 | ^bb5:4 bb5:8' bb5:8' ^bb5:4 e5:4 | "
         "f5:4. eb5:8 d5:8 c5:8 bb4:8 d5:8 | ^eb5:4 bb4:8' bb4:8' ^eb5:4 r:4")
    # トリオの旋律（変イ長調。トランペットの高さで書く。ホルンは1オクターブ下で吹く）
    T = ['c5:2. bb4:8 ab4:8', 'eb5:2 c5:4 ab4:4', 'bb4:4. ab4:8 f4:4 ab4:4', 'c5:2 bb4:2',
         'c5:4. db5:8 c5:4 ab4:4', 'ab4:4 c5:4 f5:4. eb5:8', 'db5:4. c5:8 bb4:4 g4:4']
    trio = ' | '.join(T)
    # B の合いの手（トランペットと鉄琴）
    ans = ("r:1 | r:2 g5:8' f5:8' g5:8' bb5:8' | r:1 | r:2 ^bb5:8 g5:8' eb5:8' db5:8' | "
           "r:1 | r:2 c5:8' eb5:8' gb5:8' a5:8' | r:1 | r:2 d5:8' f5:8' ab5:8' bb5:8'")

    tp = s.part('trumpets', 'trumpets', role='lead')
    tp.write('intro', 'mf ^bb4:8. bb4:16 eb5:8. eb5:16 g5:8. g5:16 ^bb5:4 | ^d5:8. d5:16 f5:8. f5:16 ^ab5:4 bb4:8 d5:8')
    tp.write('A', 'mf ' + A).write('A#2', 'f ' + A)
    tp.write('C2', 'f ' + trio + ' | ab4:2 r:4 bb4:8 d5:8')   # 最後に A の頭へ「タ・タ」と上がる

    s.part('tp_answer', 'trumpets', role='counter', pan=.3).write('B', 'mf ' + ans)
    s.part('tp_stab', 'trumpets', role='comp', pan=.2).gen('D', comp('..X...X.', lo=62, hi=79, n=3, vel=100, art='stac', gate=.5))

    # ホルン：A は後打ち、B は和音をのばす、A' と D は対旋律、トリオは主役
    s.part('horns_ab', 'horns', role='comp', pan=-.25).gen('A', comp('..x...x.', lo=55, hi=72, n=3, vel=76, art='stac', gate=.5))
    s.part('horns_pad', 'horns', role='pad', pan=-.2, width=1.2).gen('B', pad(lo=53, hi=70, n=3, vel=62))
    hn = s.part('horns', 'horns', role='counter', pan=-.28)
    hn.write('intro', 'mp g4:1 | f4:2 ab4:4 r:4')
    hn.write('A#2', 'mf g4:2 bb4:2 | g4:4 ab4:8 g4:8 f4:4 eb4:4 | c4:2 a3:2 | d4:2. f4:8 ab4:8 | '
                    'g4:2 eb4:2 | e4:4 f4:8 e4:8 g4:4 bb4:4 | ab4:2 f4:4 d4:4 | g4:2 r:2')
    hn.write('D', 'mf c4:2 c4:2 | c4:2 db4:2 | < db4:2 e4:2 | f4:2 g4:2 ff')
    ht = s.part('horns_trio', 'horns', role='lead', pan=-.15, octave=-1)
    ht.write('C', 'mp ' + trio + ' | ab4:2 r:2').write('C2', 'f ' + trio + ' | ab4:2 bb4:2')

    # トロンボーン：B の歌、D の打ち込み、A' と トリオの後打ち、前奏の和音
    tb = s.part('trombones', 'trombones', role='lead', pan=.2)
    tb.write('B', 'mf c4:2 eb4:4. c4:8 | bb3:2. g3:4 | ab3:4. c4:8 f4:4 d4:4 | eb4:2. db4:4 | '
                  'c4:2 eb4:4. c4:8 | eb4:4. c4:8 a3:4 c4:4 | bb3:4. eb4:8 e4:4 g4:4 | f4:4 eb4:4 d4:4 ab3:4')
    D_low = ('^f3:8. f3:16 ^ab3:8. ab3:16 ^c4:4 e3:4 | ^f3:8. f3:16 ^ab3:8. ab3:16 ^db4:4 f3:4 | '
             '^bb3:8. bb3:16 ^db4:8. db4:16 ^c4:8 bb3:8 ^g3:8 e3:8 | ^db4:4 ^ab3:4 g3:8 ab3:8 bb3:8 db4:8')
    tb.write('D', 'f ' + D_low)
    tbc = s.part('tb_comp', 'trombones', role='comp', pan=.28)
    tbc.gen('intro', comp('x-----.o', lo=46, hi=65, n=3, vel=80))
    tbc.gen(['A#2', 'C2'], comp('..x...x.', lo=46, hi=65, n=3, vel=80, art='stac', gate=.5))
    tbc.gen('C', comp('..o...o.', lo=46, hi=65, n=3, vel=70, art='stac', gate=.5))

    # チューバ：1・3拍目の「ブン」。和音が変わるところで根音、区間の終わりは次へ歩く
    tu = s.part('tuba', 'tuba', role='bass', gate=.72, eq=[('low', 100, .7, 6.0)])
    tu.write('intro', 'mf eb2:4 r:4 bb1:4 r:4 | bb1:2. r:4')
    tuA = ('eb2:4 r:4 bb1:4 r:4 | g2:4 r:4 bb1:4 r:4 | ab2:4 r:4 f2:4 r:4 | bb1:4 r:4 f2:4 r:4 | '
           'eb2:4 r:4 bb1:4 r:4 | c2:4 r:4 g2:4 r:4 | f2:4 r:4 bb1:4 r:4 | eb2:4 r:4 f2:4 g2:4')
    tu.write('A', 'mf ' + tuA).write('A#2', 'f ' + tuA)
    tu.write('B', 'mf ab2:4 r:4 eb2:4 r:4 | g2:4 r:4 eb2:4 r:4 | f2:4 r:4 bb1:4 r:4 | eb2:4 r:4 db2:4 r:4 | '
                  'c2:4 r:4 ab1:4 r:4 | a1:4 r:4 c2:4 r:4 | bb1:4 r:4 c2:4 r:4 | f2:4 r:4 bb1:4 r:4')
    tuC = ('ab1:4 r:4 eb2:4 r:4 | c2:4 r:4 eb2:4 r:4 | db2:4 r:4 ab1:4 r:4 | eb2:4 r:4 bb1:4 r:4 | '
           'ab1:4 r:4 eb2:4 r:4 | f2:4 r:4 c2:4 r:4 | bb1:4 r:4 eb2:4 r:4 | ')
    tu.write('C', 'mp ' + tuC + 'ab1:4 r:4 eb2:4 r:4').write('C2', 'f ' + tuC + 'ab1:4 c2:4 bb1:4 d2:4')
    tu.write('D', 'f ' + D_low.replace('3', '2').replace('c4', 'c3').replace('db4', 'db3'))

    # クラリネット：トリオでホルンに答える
    s.part('clar', 'clarinet', role='counter', pan=.3).write(
        'C', 'mp r:1 | r:2 eb5:8 f5:8 eb5:8 c5:8 | f4:2 ab4:2 | r:2 g4:8 ab4:8 bb4:8 db5:8 | '
             'r:1 | r:2 c5:8 eb5:8 f5:8 ab5:8 | f5:2 eb5:4 db5:4 | r:2 eb5:8 db5:8 c5:8 bb4:8')

    # フルート：トリオ（全員）の上で飾る
    s.part('flute', 'flute', role='counter', pan=.18, send=(.22, 0)).write(
        'C2', 'mf r:4 c6:8 eb6:8 ab6:4 eb6:8 c6:8 | eb6:4 c6:8 ab5:8 eb6:8 c6:8 ab5:8 eb5:8 | '
              'f6:4. db6:8 bb5:8 db6:8 f6:8 ab6:8 | ab6:4 eb6:8 c6:8 bb5:8 db6:8 g6:8 bb6:8 | '
              'ab6:2 eb6:8 c6:8 ab5:8 c6:8 | f6:4 c6:8 ab5:8 f5:8 ab5:8 c6:8 eb6:8 | '
              'f6:4 db6:8 bb5:8 g5:8 bb5:8 db6:8 eb6:8 | c6:4 ab5:4 bb5:8 d6:8 f6:8 ab6:8')

    # 鉄琴（1オクターブ上で鳴る）：B は合いの手、A' と C' は旋律に重ね、トリオは小銭のようにこぼす
    gl = s.part('glock', 'glock', role='perc', pan=.38, octave=1, db=-1)
    gl.write('B', 'mf ' + ans).write('A#2', 'mf ' + A).write('C2', 'mf ' + trio + ' | ab4:2 r:4 bb4:8 d5:8')
    gl.write('C', 'mp r:1 | r:2 ab5:8 c6:8 eb6:4 | r:1 | r:2 g5:8 bb5:8 db6:4 | r:1 | r:2 c6:8 ab5:8 f5:4 | r:1 | r:2 eb6:8 db6:8 c6:4')

    tim = s.part('timpani', 'timpani', role='perc', db=2)
    tim.write('intro', 'mf eb3:4 r:4 bb2:4 r:4 | p < bb2:16 bb2 bb2 bb2 bb2 bb2 bb2 bb2 bb2 bb2 bb2 bb2 mf ^bb2:4')
    tim.write('A#2', 'f eb3:4 r:2. | r:1 | r:1 | bb2:4 r:4 bb2:4 r:4 | eb3:4 r:2. | r:1 | r:1 | eb3:4 r:4 bb2:4 r:4')
    tim.write('D', 'f f2:4 r:4 c3:4 r:4 | f2:4 r:4 db3:4 r:4 | bb2:4 r:4 c3:4 r:4 | db3:4 r:4 eb3:8 eb3:16 eb3 eb3:4')
    tim.write('C2', 'f ab2:4 r:2. | r:1 | r:1 | eb3:4 r:4 eb3:4 r:4 | ab2:4 r:2. | r:1 | r:1 | ab2:4 r:4 mp < bb2:16 bb2 bb2 bb2 bb2 bb2 bb2 f bb2')

    # 小太鼓の行進（1拍ずつ打ち、16分で引っかける）。大太鼓は1・3拍目
    M = dict(kick='x.......x.......', snare='x..gx.g.x..gx.xx', hhfoot='....o.......o...')
    Mt = dict(M, tamb='....x.......x...')   # 全員のところはタンブリンを後打ちに
    Mc = dict(Mt, crash2='o...............')
    dr = s.part('drums', 'kit', role='drums')
    dr.gen('intro', kit(dict(kick='o.......o.......', snare='x..ox..ox..ox...'),
                        dict(kick='o...............', snare='gggggggoooooxxxx')))
    dr.gen('A', kit(M, last=dict(kick='x.......x.......', snare='x..gx.g.x...xoxx'), crash=True))
    dr.gen('B', kit(dict(kick='x.......x.......', side='....x.......x...', ride='o.o.o.o.o.o.o.o.'),
                    last=dict(kick='x.......x.......', snare='....x...xoxoxxXX'), crash=True))
    dr.gen('A#2', kit(Mt, Mt, Mt, Mt, Mc, Mt, Mt, last=dict(kick='x.......x.......', snare='x..gx.g.x...xoxx'), crash=True))
    dr.gen('C', kit(dict(kick='o.......o.......', side='....o.......o...', hh='o.g.o.g.o.g.o.g.'),
                    last=dict(kick='x.......x.......', snare='........xxxxXXXX')))
    dr.gen('D', kit(dict(kick='X..xX..xX...X...', snare='X..xX..xX...X...'), dict(kick='X..xX..xX...X...', snare='X..xX..xX...X...'),
                    dict(kick='X..xX..xX.x.X.x.', snare='X..xX..xX.x.X.x.'),
                    dict(kick='x...x...x.......', snare='x...x...xoxoxxXX'), crash=True))
    dr.gen('C2', kit(Mc, Mt, Mt, Mt, Mc, Mt, Mt, last=dict(kick='x.......x.......', snare='x..gx.g.xxxxXXXX'), crash=True))
    return s


SONGS = {'kessan': ('bgm', make)}
