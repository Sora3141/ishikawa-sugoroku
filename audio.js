// いしかわ鉄道すごろく：音（BGM・ジングル・効果音）
// 曲はすべてこのゲームのオリジナル。ふだんは tools/sound/ で作った音のファイル（audio/、一覧は audio/manifest.json）を鳴らす。
// 下の SONGS・JINGLES・SFX は、音のファイルが無い・読めないときに Web Audio の合成音で鳴らすための、前の版の楽譜。
// 曲を直すときは tools/sound/songs/ の楽譜を直して python3 tools/sound/build.py で書き出す（README の「音」）。
//
// 楽譜の書き方（1文字の区切りが8分音符1つ）
//   e5 = ミ（5オクターブ目）、f#5・bb4 のように #・b も書ける。 - = 前の音をのばす  . = 休み  | = 小節線（読み飛ばす）
//   和音は小節ごと（C Am G7 Bb F#m など）。「Dm:4」のように :数 で長さ（8分音符の数）を変えられる
//   ベースの型：R=根音 5=5度 3=3度 O=1オクターブ上 -=のばす .=休み（1小節ぶんを書くと毎小節くり返す）
//   伴奏の型：x=和音を鳴らす -=のばす .=休み
//   打楽器：k=バスドラム s=スネア h=ハイハット o=シンバル t=太鼓 w=木魚 j=鈴

const NOTE = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 };
const midi = s => { const m = /^([a-g])([#b]?)(-?\d)$/.exec(s); return m ? 12 * (+m[3] + 1) + NOTE[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) : null; };
const hz = m => 440 * 2 ** ((m - 69) / 12);
const QUAL = { '': [0, 4, 7], m: [0, 3, 7], 7: [0, 4, 7, 10], m7: [0, 3, 7, 10], M7: [0, 4, 7, 11], dim: [0, 3, 6], sus4: [0, 5, 7], 6: [0, 4, 7, 9] };

// ---------- 音色 ----------
// w=波形 a/d/s/r=立ち上がり・減衰・持続・余韻 v=音量 lp=こもらせる周波数 det=2本目をずらす（セント）
// vib=[速さ, 深さ（セント）, 始まるまで] bell=鐘のような倍音 oct=オクターブずらし
const INST = {
  pulse: { w: 'square', a: .005, d: .12, s: .45, r: .06, v: .06, lp: 3400 },
  flute: { w: 'triangle', a: .03, d: .25, s: .8, r: .12, v: .2, vib: [5.5, 14, .18] },
  fue: { w: 'sine', a: .025, d: .2, s: .85, r: .08, v: .17, vib: [6.5, 22, .12] },
  koto: { w: 'sawtooth', a: .002, d: .45, s: 0, r: .25, v: .1, lp: 2600 },
  bell: { w: 'sine', a: .002, d: .9, s: 0, r: .5, v: .16, bell: true },
  celesta: { w: 'triangle', a: .002, d: .5, s: 0, r: .3, v: .17, bell: true, oct: 1 },
  brass: { w: 'sawtooth', a: .03, d: .18, s: .7, r: .08, v: .06, lp: 2000, det: 8 },
  strings: { w: 'sawtooth', a: .14, d: .4, s: .85, r: .35, v: .045, lp: 2400, det: 12, vib: [5, 9, .25] },
  stacc: { w: 'square', a: .003, d: .08, s: 0, r: .04, v: .08, lp: 2200 },
  saw: { w: 'sawtooth', a: .01, d: .25, s: .6, r: .12, v: .055, lp: 1500, det: 14 },
  bassTri: { w: 'triangle', a: .005, d: .18, s: .7, r: .05, v: .26 },
  bassSq: { w: 'square', a: .005, d: .12, s: .5, r: .04, v: .07, lp: 650 },
  bassSaw: { w: 'sawtooth', a: .005, d: .12, s: .6, r: .04, v: .08, lp: 480 },
  pad: { w: 'triangle', a: .25, d: .5, s: .75, r: .45, v: .035 },
  organ: { w: 'sine', a: .02, d: .3, s: .9, r: .2, v: .05 },
  comp: { w: 'square', a: .003, d: .07, s: 0, r: .04, v: .022, lp: 2600 },
  pluck: { w: 'triangle', a: .002, d: .16, s: 0, r: .08, v: .07 },
};

// ---------- 曲（すべてオリジナル） ----------
const SONGS = {
  // タイトル：明るい旅立ち
  title: { bpm: 128, lead: 'pulse', lead2: 'flute', bass: 'bassTri', comp: 'comp',
    mel: 'e5 - g5 - c6 - b5 a5 | g5 - e5 - - - c5 d5 | e5 - f5 - a5 - g5 f5 | e5 - d5 - - - g4 . | e5 - g5 - c6 - d6 e6 | d6 - c6 - a5 - - . | f5 a5 d6 - b5 - g5 a5 | c6 - - - - - . .',
    mel2: 'c5 - - - e5 - - - | e5 - - - c5 - - - | c5 - - - f5 - - - | d5 - - - b4 - - - | c5 - - - e5 - - - | f5 - - - e5 - - - | d5 - - - d5 - - - | e5 - - - - - . .',
    chords: 'C Am F G C Am Dm:4 G:4 C', bassPat: 'R.5.O.5.', compPat: '.x.x.x.x',
    drums: { k: 'x...x...', s: '..x...x.', h: 'xxxxxxxx' }, fill: { k: 'x...x...', s: '..x.xxxx', h: 'xxxx....' } },
  // 春：桜と田んぼの道を、のんびり
  spring: { vol: 1.2, bpm: 104, lead: 'flute', bass: 'bassTri', comp: 'pad',
    mel: 'd5 - b4 - d5 e5 g5 - | e5 - d5 - b4 - - . | c5 - e5 - g5 - e5 d5 | d5 - - - a4 b4 c5 - | d5 - g5 - a5 - b5 a5 | g5 - e5 - - - d5 e5 | e5 - g5 - a5 - f#5 - | g5 - - - - - . .',
    chords: 'G Em C D G Em C:4 D:4 G', bassPat: 'R...5...', compPat: 'x-------',
    drums: { k: 'x.......', h: '..x...x.', j: '....x...' } },
  // 夏：祭りばやし風。太鼓と笛
  summer: { vol: 0.7, bpm: 138, lead: 'fue', lead2: 'pluck', bass: 'bassSq', comp: 'comp',
    mel: 'a5 - f#5 a5 b5 - a5 f#5 | e5 f#5 d5 - - - . . | d5 - e5 - g5 - b5 - | a5 - - - e5 - f#5 e5 | d5 - f#5 - a5 - d6 - | b5 - a5 f#5 - - d5 e5 | g5 - b5 - a5 - c#6 - | d6 - - - a5 - d6 .',
    mel2: 'd4 . a4 . d4 . a4 . | d4 . a4 . d4 . a4 . | g4 . b4 . g4 . b4 . | a4 . c#5 . a4 . c#5 . | d4 . a4 . d4 . a4 . | b4 . f#4 . b4 . f#4 . | g4 . b4 . a4 . c#5 . | d5 . a4 . d5 . . .',
    chords: 'D D G A D Bm G:4 A:4 D', bassPat: 'R.R.5.R.', compPat: '..x...x.',
    drums: { t: 'x..x.x..', w: '..x...x.', s: '....x...', h: 'x.x.x.x.' }, fill: { t: 'x.x.xxxx', s: '....x.x.', h: 'x.x.x.x.' } },
  // 秋：しっとり。琴のような音
  autumn: { vol: 1.3, bpm: 96, lead: 'koto', lead2: 'flute', bass: 'bassTri', comp: 'pad',
    mel: 'e5 - a5 - c6 - b5 a5 | a5 - - - c5 - f5 - | g5 - d5 - b4 - d5 g5 | e5 - - - - - b4 - | c5 - e5 - a5 - g5 a5 | f5 - a5 - c6 - a5 - | f5 - d5 - g#5 - b5 - | a5 - - - - - . .',
    mel2: '. . . . . . . . | . . . . a4 - - - | . . . . g4 - - - | . . . . . . e4 - | . . . . . . . . | . . . . c5 - - - | . . . . e5 - - - | . . . . . . . .',
    chords: 'Am F G Em Am F Dm:4 E7:4 Am', bassPat: 'R...R.5.', compPat: 'x---x---',
    drums: { k: 'x.....x.', s: '....x...', h: '.x.x.x.x' } },
  // 冬：雪のワルツ（3拍子）。鈴と鐘
  winter: { vol: 1, bpm: 112, bar: 6, lead: 'bell', bass: 'bassTri', comp: 'pad',
    mel: 'b5 - - g5 - e5 | g5 - - e5 - c5 | d5 - - g5 - b5 | a5 - - f#5 - d5 | e5 - g5 b5 - e6 | c6 - - b5 - g5 | a5 - c6 b5 - a5 | e5 - - - - .',
    chords: 'Em C G D Em C Am:3 B7:3 Em', bassPat: 'R.5.5.', compPat: 'x-----',
    drums: { k: 'x.....', j: '..x.x.', h: 'x.x.x.' } },
  // ふぶき小僧が付いているとき：おどけて、こそこそ
  imp: { vol: 0.7, bpm: 132, lead: 'stacc', bass: 'bassSq', comp: 'comp',
    mel: 'c5 . eb5 . g5 f#5 g5 . | c5 . eb5 . g5 . ab5 g5 | ab5 . c6 . ab5 g5 f5 . | g5 . b4 . d5 . f5 . | c5 c5 eb5 . c5 c5 g5 . | f#5 g5 . eb5 . c5 . . | ab4 . c5 eb5 g4 . b4 d5 | c5 . g4 . c4 . . .',
    chords: 'Cm Cm Ab G7 Cm Cm Ab:4 G7:4 Cm', bassPat: 'R.O.R.O.', compPat: '.x...x..',
    drums: { k: 'x...x...', w: '..x...x.', h: '.x.x.x.x' } },
  // 大ふぶき：不気味で速い
  storm: { vol: 0.65, bpm: 150, lead: 'saw', bass: 'bassSaw', comp: 'organ', wind: true,
    mel: 'd5 - - - a5 - g#5 - | a5 - f5 - d5 - - - | bb5 - - - a5 - f5 - | e5 - - - c#5 - e5 - | d6 - - - a5 - bb5 - | a5 - f5 - d5 - e5 f5 | g5 - bb5 - a5 - c#6 - | d6 - - - - - . .',
    chords: 'Dm Dm Bb A Dm Dm Gm:4 A:4 Dm', bassPat: 'RRRRRRRR', compPat: 'x---x---',
    drums: { k: 'x..x..x.', s: '....x...', h: 'xxxxxxxx' }, fill: { k: 'x..x..x.', s: '....xxxx', h: 'xxxx....' } },
  // 目的地ルーレット：わくわくの回転
  roulette: { bpm: 168, lead: 'pulse', bass: 'bassSq',
    mel: 'f5 a5 c6 a5 f5 a5 c6 a5 | g5 b5 d6 b5 g5 b5 d6 b5 | a5 c6 e6 c6 a5 c6 e6 c6 | g5 b5 d6 f6 d6 b5 g5 b5',
    chords: 'F G Am G7', bassPat: 'R.R.R.R.',
    drums: { k: 'x.x.x.x.', h: 'xxxxxxxx', s: '..x...x.' } },
  // 決算：晴れやかな行進
  kessan: { bpm: 112, lead: 'brass', lead2: 'celesta', bass: 'bassTri', comp: 'comp',
    mel: 'f5 - d5 f5 bb5 - - f5 | g5 - eb5 g5 bb5 - - g5 | f5 - d5 - bb4 - d5 f5 | c6 - - - a5 - f5 - | bb5 - - f5 d6 - - bb5 | c6 - bb5 - g5 - eb5 - | eb5 - g5 - f5 - a5 - | bb5 - - - - - . .',
    mel2: '. . . . . . . . | . . . . . . . . | . . . . . . . . | . . . . . . . . | d5 . f5 . bb5 . d6 . | eb6 . . . . . . . | . . . . . . . . | f5 . bb5 . d6 . . .',
    chords: 'Bb Eb Bb F Bb Eb Cm:4 F:4 Bb', bassPat: 'R.5.R.5.', compPat: '.x.x.x.x',
    drums: { k: 'x...x...', s: '..x...xx', h: '.x.x.x.x' }, fill: { k: 'x...x...', s: '..x.xxxx', o: 'x.......' } },
  // 最終結果：旅の終わり、ゆったり壮大に
  final: { vol: 1.3, bpm: 84, lead: 'strings', lead2: 'brass', bass: 'bassTri', comp: 'pad',
    mel: 'g5 - - - e5 - g5 - | d6 - - - b5 - g5 - | c6 - - - a5 - e5 - | g5 - - - - - e5 g5 | a5 - - - c6 - a5 - | g5 - - - e5 - c5 - | d5 - f5 - a5 - b5 - | c6 - - - - - . .',
    mel2: 'e4 - - - - - - - | d4 - - - - - - - | e4 - - - - - - - | e4 - - - - - - - | f4 - - - - - - - | e4 - - - - - - - | f4 - - - g4 - - - | e4 - - - - - . .',
    chords: 'C G Am Em F C Dm:4 G:4 C', bassPat: 'R---5---', compPat: 'x-------',
    drums: { k: 'x.......', h: '....x...' }, fill: { k: 'x...x.x.', o: 'x.......' } },
  // 乗り物の曲（本家は急行の組・リニアの組・船で曲が分かれている。名前と旋律はオリジナル）
  // 急行の旅：のと急行・かが特急・白山号で走るあいだ。ギターの裏打ちとハイハットで「ガタンゴトン」
  express: { bpm: 152, lead: 'brass', lead2: 'flute', bass: 'bassSq', comp: 'comp',
    mel: 'c5 - f5 g5 a5 - f5 - | g5 - e5 c5 - - . . | d5 - f5 g5 a5 - c6 - | bb5 a5 g5 - - - . . | c6 - a5 f5 c6 - a5 f5 | d6 - bb5 g5 - - g5 a5 | bb5 - a5 - g5 - e5 - | f5 - - - - - . .',
    mel2: 'a4 - - - c5 - - - | c5 - - - g4 - - - | f4 - - - a4 - - - | d5 - - - e5 - - - | a4 - - - f5 - - - | bb4 - - - d5 - - - | g4 - - - c5 - - - | a4 - - - - - . .',
    chords: 'F C Dm Bb:4 C:4 F Gm C7 F', bassPat: 'R.5.O.5.', compPat: '.x.x.x.x',
    drums: { k: 'x...x...', s: '..x...x.', h: 'xxxxxxxx' }, fill: { k: 'x...x...', s: '..x.xxxx', h: 'xxxx....' } },
  // 流星の旅：金箔ライナー・九谷流星号で走るあいだ。金管が高くのび、チェレスタが流れ星のようにきらめく
  liner: { bpm: 164, lead: 'saw', lead2: 'celesta', bass: 'bassSq', comp: 'pad',
    mel: 'e5 - - - a5 - - - | c#6 - - - b5 - a5 - | c6 - - - a5 - f5 - | d6 - - - b5 - g5 - | e6 - - - c#6 - a5 - | f#6 - - - e6 - d6 - | c6 - d6 - e6 - g6 - | a6 - - - - - . .',
    mel2: 'a4 c#5 e5 a5 c#6 a5 e5 c#5 | a4 e5 a5 c#6 e6 c#6 a5 e5 | f4 a4 c5 f5 a5 f5 c5 a4 | g4 b4 d5 g5 b5 g5 d5 b4 | a4 c#5 e5 a5 c#6 a5 e5 c#5 | d5 f#5 a5 d6 f#6 d6 a5 f#5 | f5 a5 c6 a5 g5 b5 d6 b5 | a5 e5 c#5 a4 . . . .',
    chords: 'A A F G A D F:4 G:4 A', bassPat: 'RRRRRRRR', compPat: 'x-------',
    drums: { k: 'x..x..x.', s: '..x...x.', h: 'xxxxxxxx' }, fill: { k: 'x..x..x.', s: '....xxxx', o: 'x.......' } },
  // 船の航路：海風にゆられる3拍子。フルートの旋律、弦の長い音、ハープの「ズン・チャッ・チャッ」
  sea: { bpm: 120, bar: 6, lead: 'flute', lead2: 'strings', bass: 'bassTri', comp: 'pluck',
    mel: 'a4 - - d5 - f#5 | a5 - - - g5 f#5 | g5 - - b4 - d5 | e5 - - - - . | d5 - - f#5 - b5 | b5 - - a5 - g5 | e5 - - c#5 - e5 | d5 - - - - . | a5 - - f#5 - a5 | b5 - - g5 - e5 | c#6 - - a5 - e5 | c#6 - - a5 - f#5 | g5 - - b5 - d6 | a5 - - f#5 - d5 | e5 - - g5 - c#6 | d6 - - - - .',
    mel2: 'f#4 - - - - - | a4 - - - - - | b4 - - - - - | c#5 - - - - - | b4 - - - - - | d5 - - - - - | c#5 - - - - - | a4 - - - - - | f#4 - - - - - | g4 - - - - - | a4 - - - - - | a4 - - - - - | b4 - - - - - | a4 - - - - - | g4 - - - - - | f#4 - - - - .',
    chords: 'D D G A Bm G A7 D D Em A F#m G D A7 D', bassPat: 'R.....', compPat: '..x.x.',
    drums: { k: 'x.....', h: '..x.x.' } },
};

// ジングル（1回だけ鳴る短い曲）。鳴っているあいだ BGM を小さくする
const JINGLES = {
  opening: { bpm: 140, lead: 'brass', lead2: 'celesta', bass: 'bassTri',
    mel: 'c5 e5 g5 c6 - - g5 c6 | e6 - - - - - - - ', mel2: '. . . . . . . . | c6 - e6 - g6 - - -', chords: 'C:8 C', bassPat: 'R.R.R.R.',
    drums: { k: 'x.x.x.x.', s: '......xx' }, end: { o: 1 } },
  dest: { bpm: 150, lead: 'brass', lead2: 'bell', mel: 'g5 c6 e6 g6 - - - - ', mel2: 'c6 - - - e6 - - -', chords: 'C', bassPat: 'R-------', bass: 'bassTri', end: { o: 1 } },
  goal: { bpm: 176, lead: 'brass', lead2: 'celesta', bass: 'bassTri', comp: 'comp',
    mel: 'c5 e5 g5 c6 - b5 c6 - | a5 c6 f6 - g6 - b5 d6 | c6 - - - - - - - ',
    mel2: 'e5 - - - g5 - - - | f5 - - - d6 - - - | e6 - - - - - - - ',
    chords: 'C F:4 G:4 C', bassPat: 'R.5.R.5.', compPat: '.x.x.x.x', drums: { k: 'x...x...', s: '..x...x.', h: 'xxxxxxxx' }, end: { o: 1 } },
  plus: { bpm: 200, lead: 'celesta', mel: 'c6 e6 g6 c7 - - ', mel2: '', chords: 'C', bassPat: 'R-----', bass: 'bassTri' },
  minus: { vol: 2.2, bpm: 110, lead: 'brass', mel: 'g4 f#4 f4 e4 - - - ', bend: -3 },
  lucky: { bpm: 180, lead: 'celesta', lead2: 'brass', mel: 'c6 g5 c6 e6 g6 - - - ', mel2: 'e5 - - - c6 - - -', chords: 'C', bassPat: 'R-------', bass: 'bassTri', end: { o: 1 } },
  miss: { bpm: 120, lead: 'stacc', mel: 'e4 . c4 - - ' },
  mono: { bpm: 170, lead: 'celesta', lead2: 'brass', mel: 'g5 a5 b5 d6 e6 g6 - - ', mel2: 'g4 - - - b4 - d5 -', chords: 'G', bassPat: 'R---5---', bass: 'bassTri', end: { o: 1 } },
  impAppear: { bpm: 140, lead: 'stacc', bass: 'bassSq', mel: 'c5 . c#5 . d5 . g4 - - - ', chords: 'G7:10', bassPat: 'R.R.R.R.R.', bar: 10, drums: { w: 'x.x.x.x...' } },
  storm: { vol: 1.6, bpm: 100, lead: 'saw', bass: 'bassSaw', comp: 'organ', mel: 'c4 eb4 f#4 a4 c5 - - - ', chords: 'Cdim', bassPat: 'R-------', compPat: 'x-------', wind: true, end: { o: 1 } },
  newyear: { bpm: 150, lead: 'fue', lead2: 'celesta', mel: 'g5 a5 b5 d6 e6 - d6 - g6 - - - ', mel2: 'g4 - - - b4 - - - d5 - - - ', chords: 'G:12', bassPat: 'R---5---R---', bar: 12, bass: 'bassTri', drums: { j: 'x.x.x.x.x...' } },
  event: { bpm: 160, lead: 'bell', mel: 'e6 g6 a6 - - - ', chords: '' },
  win: { bpm: 132, lead: 'brass', lead2: 'celesta', bass: 'bassTri', comp: 'comp',
    mel: 'g4 c5 e5 g5 - e5 g5 c6 | - - - - d6 - e6 - | f6 - e6 - d6 - b5 - | c6 - - - - - - - ',
    mel2: 'e4 - - - - - - - | g5 - - - b5 - c6 - | a5 - - - g5 - - - | e5 - - - - - - - ',
    chords: 'C C:4 G:4 F:4 G:4 C', bassPat: 'R.5.R.5.', compPat: '.x.x.x.x', drums: { k: 'x...x...', s: '..x...xx', h: 'xxxxxxxx' }, end: { o: 1 } },
};

// ---------- 楽譜を読む ----------
function parseMel(src, bend) {
  const out = []; let step = 0, last = null;
  for (const tok of (src || '').replace(/\|/g, ' ').trim().split(/\s+/).filter(Boolean)) {
    if (tok === '-') { if (last) last.len++; } else if (tok === '.') last = null;
    else { last = { step, m: midi(tok), len: 1 }; out.push(last); }
    step++;
  }
  if (bend && out.length) out.at(-1).bend = bend;
  return { notes: out, len: step };
}
function parseChords(src, bar) {
  const out = []; let step = 0;
  for (const tok of (src || '').trim().split(/\s+/).filter(Boolean)) {
    const [name, n] = tok.split(':'), m = /^([A-G])([#b]?)(.*)$/.exec(name);
    const root = NOTE[m[1].toLowerCase()] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0);
    const iv = QUAL[m[3]] || QUAL[''];
    const len = +n || bar;
    for (let k = 0; k < len; k++) out[step + k] = { root, iv };
    step += len;
  }
  return out;
}
function compile(def) {
  const bar = def.bar || 8;
  const m1 = parseMel(def.mel, def.bend), m2 = parseMel(def.mel2);
  const chords = parseChords(def.chords, bar);
  const len = Math.max(m1.len, m2.len, chords.length) || bar;
  const ev = Array.from({ length: len }, () => []);
  m1.notes.forEach(n => ev[n.step].push({ i: def.lead, m: n.m, len: n.len, bend: n.bend }));
  m2.notes.forEach(n => ev[n.step].push({ i: def.lead2 || def.lead, m: n.m, len: n.len, soft: .7 }));
  const hold = (pat, s0) => { let n = 1; while (pat[(s0 + n) % bar] === '-' && (s0 % bar) + n < bar) n++; return n; };
  for (let s = 0; s < len; s++) {
    const c = chords[s], pos = s % bar;
    if (c && def.bassPat && def.bass) {
      const ch = def.bassPat[pos], off = { R: 0, 5: 7, 3: c.iv[1], O: 12 }[ch];
      if (off !== undefined) ev[s].push({ i: def.bass, m: 36 + c.root + off, len: hold(def.bassPat, s) });
    }
    if (c && def.compPat && def.comp && def.compPat[pos] === 'x') {
      const l = hold(def.compPat, s);
      c.iv.forEach(v => { let m = 60 + c.root + v; while (m > 71) m -= 12; while (m < 55) m += 12; ev[s].push({ i: def.comp, m, len: l }); });
    }
    const last = s >= len - bar, d = (last && def.fill) || def.drums;
    if (d) for (const [k, pat] of Object.entries(d)) if (pat[pos] === 'x') ev[s].push({ d: k });
    if (def.wind && pos === 0) ev[s].push({ wind: bar });
  }
  if (def.end) for (const k of Object.keys(def.end)) ev[0].push({ d: k, at: len });
  return { ev, len, dt: 60 / def.bpm / 2, bar, vol: def.vol || 1 };
}

// ---------- 鳴らす仕組み ----------
export function createAudio(store) {
  const conf = { on: true, bgm: .6, sfx: .8, ...store.get('audio', {}) };
  if (store.get('sound', true) === false && !store.get('audio', null)) conf.on = false; // 前の「音」ボタンの設定を引きつぐ
  let ctx = null, meter, master, bgmBus, duck, jglBus, sfxBus, noiseBuf;
  let want = null, cur = null, timer = null, jEnd = 0, jGain = null;
  const compiled = {};
  // 音のファイル（audio/manifest.json）。man: undefined=読み込み中 / null=無い・読めない（合成音で鳴らす）
  const BASE = new URL('./audio/', import.meta.url);
  let man;
  const bufs = {}, loading = {};   // 'bgm/title' → AudioBuffer | 'loading' | 'fail'（loading は読み込みの Promise）
  // 曲は長い（1曲1〜2分。ほどくと1曲40MBほど）ので、ほどいたものは新しい2曲ぶんだけ持つ。ほかは要るときに読みなおす（スマホのメモリ）
  const bgmKept = [];
  function keepBgm(name) {
    const i = bgmKept.indexOf(name); if (i >= 0) bgmKept.splice(i, 1);
    bgmKept.unshift(name);
    for (const n of bgmKept.splice(2)) {
      if (n === want || n === cur?.name) bgmKept.push(n);
      else { delete bufs['bgm/' + n]; delete loading['bgm/' + n]; }
    }
  }
  const song = (table, name) => (compiled[(table === JINGLES ? 'j:' : '') + name] ??= compile(table[name]));
  const ready = () => ctx && ctx.state === 'running' && conf.on;

  function init() {
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -14; comp.ratio.value = 4;
    master = ctx.createGain(); master.connect(comp).connect(ctx.destination);
    meter = ctx.createAnalyser(); meter.fftSize = 2048; comp.connect(meter);   // 確認用：いま鳴っている音の大きさ
    bgmBus = ctx.createGain(); duck = ctx.createGain(); bgmBus.connect(duck).connect(master);
    jglBus = ctx.createGain(); jglBus.connect(master);
    sfxBus = ctx.createGain(); sfxBus.connect(master);
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = noiseBuf.getChannelData(0); for (let k = 0; k < d.length; k++) d[k] = Math.random() * 2 - 1;
    applyVol();
    document.addEventListener('visibilitychange', () => { if (document.hidden) ctx.suspend(); else if (conf.on) ctx.resume().then(sync); });
    loadManifest();
  }
  // ---- 音のファイル ----
  function loadManifest() {
    fetch(new URL('manifest.json', BASE), { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).catch(() => null).then(async m => {
      man = m && typeof m === 'object' ? m : null;
      if (ctx && ctx.state === 'running') sync();
      if (!man) return;
      // いま鳴らしたい曲と、効果音・ジングル（小さい）を、6つずつ同時に読んでおく。ほかの曲は鳴らすときに読む
      // （1つずつ順に読むと、開いてすぐの数秒は読めていない音が前の合成音で鳴ってしまう）
      const order = [...[want].filter(n => n && man.bgm?.[n]).map(n => ['bgm', n]),
        ...Object.keys(man.sfx || {}).map(n => ['sfx', n]), ...Object.keys(man.jingle || {}).map(n => ['jingle', n])];
      let next = 0;
      const worker = async () => { while (next < order.length) { const [kind, name] = order[next++]; loadFile(kind, name); await loading[kind + '/' + name]; } };
      await Promise.all(Array.from({ length: 6 }, worker));
    });
  }
  // 読み込み済みなら AudioBuffer を返す。まだなら読みはじめて null（曲は、読み終わると鳴らしなおす）
  function loadFile(kind, name) {
    const e = man?.[kind]?.[name], key = kind + '/' + name;
    if (!e || !ctx) return null;
    const b = bufs[key];
    if (b instanceof AudioBuffer) return b;
    if (b === undefined) {
      bufs[key] = 'loading';
      // ?v= はファイルの中身の印。作り直したファイルを、ブラウザが覚えている前のファイルとまちがえない
      loading[key] = fetch(new URL(e.file.replace(/^audio\//, '') + (e.v ? '?v=' + e.v : ''), BASE)).then(r => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); })
        .then(a => ctx.decodeAudioData(a)).then(buf => { bufs[key] = buf; if (kind === 'bgm') keepBgm(name); }).catch(() => { bufs[key] = 'fail'; })
        .then(() => { if (kind === 'bgm' && want === name && cur?.name !== name && ctx.state === 'running') sync(); });
    }
    return null;
  }
  function applyVol() {
    if (!ctx) return;
    const t = ctx.currentTime;
    master.gain.setTargetAtTime(conf.on ? 1 : 0, t, .03);
    bgmBus.gain.setTargetAtTime(conf.bgm * .55, t, .05);
    jglBus.gain.setTargetAtTime(conf.bgm * .6, t, .05);
    sfxBus.gain.setTargetAtTime(conf.sfx * .9, t, .03);
  }
  // ブラウザは最初の操作のあとでないと音を出させないので、操作のたびに起こす
  function unlock() {
    try {
      if (!ctx) init();
      if (ctx.state !== 'running' && conf.on && !document.hidden) ctx.resume().then(() => sync());
      else sync();
    } catch { /* 音が出せない環境 */ }
  }
  ['pointerdown', 'keydown', 'touchend'].forEach(e => document.addEventListener(e, unlock, true));

  // ---- 音の部品 ----
  function tone(dest, t, f, dur, o, vel = 1, bend = 0) {
    const g = ctx.createGain(), v = o.v * vel, a = o.a, end = t + Math.max(dur, a + .02);
    let out = g;
    if (o.lp) { const fl = ctx.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = o.lp; g.connect(fl); out = fl; }
    out.connect(dest);
    const freqs = o.bell ? [[f, 1], [f * 2, .35], [f * 3.01, .18], [f * 4.2, .08]] : o.det ? [[f, 1], [f, 1]] : [[f, 1]];
    const oscs = freqs.map(([fr, lv], k) => {
      const os = ctx.createOscillator(); os.type = o.bell && k ? 'sine' : o.w; os.frequency.value = fr;
      if (o.det && k === 1) os.detune.value = o.det;
      if (bend) os.frequency.setTargetAtTime(fr * 2 ** (bend / 12), t + dur * .3, dur * .4);
      if (lv === 1) os.connect(g); else { const gg = ctx.createGain(); gg.gain.value = lv; gg.gain.setTargetAtTime(0, t, .08 + .1 / k); os.connect(gg).connect(g); }
      return os;
    });
    if (o.vib) {
      const l = ctx.createOscillator(), lg = ctx.createGain(); l.frequency.value = o.vib[0];
      lg.gain.setValueAtTime(0, t); lg.gain.linearRampToValueAtTime(o.vib[1], t + o.vib[2] + .1);
      l.connect(lg); oscs.forEach(os => lg.connect(os.detune)); l.start(t); l.stop(end + o.r * 3);
    }
    g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + a);
    g.gain.setTargetAtTime(Math.max(v * o.s, .0001), t + a, o.d / 3);
    if (o.s > 0) g.gain.setTargetAtTime(.0001, end, o.r / 3);
    oscs.forEach(os => { os.start(t); os.stop(end + o.r * 3 + (o.s ? 0 : o.d)); });
  }
  function noise(dest, t, dur, { type = 'bandpass', f = 2000, q = 1, v = .3, f2 } = {}) {
    const s = ctx.createBufferSource(), fl = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noiseBuf; s.loop = true; fl.type = type; fl.frequency.value = f; fl.Q.value = q;
    if (f2) fl.frequency.exponentialRampToValueAtTime(f2, t + dur);
    g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0005, t + dur);
    s.connect(fl).connect(g).connect(dest); s.start(t, Math.random() * .5); s.stop(t + dur + .05);
  }
  function sweep(dest, t, f1, f2, dur, v, w = 'sine') {
    const o = ctx.createOscillator(), g = ctx.createGain(); o.type = w;
    o.frequency.setValueAtTime(f1, t); o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0005, t + dur);
    o.connect(g).connect(dest); o.start(t); o.stop(t + dur + .05);
  }
  function wind(dest, t, dur, v = .12) {
    const s = ctx.createBufferSource(), fl = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noiseBuf; s.loop = true; fl.type = 'bandpass'; fl.Q.value = 3;
    fl.frequency.setValueAtTime(500, t); fl.frequency.linearRampToValueAtTime(1300, t + dur * .5); fl.frequency.linearRampToValueAtTime(600, t + dur);
    g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(v, t + dur * .4); g.gain.linearRampToValueAtTime(.0001, t + dur);
    s.connect(fl).connect(g).connect(dest); s.start(t); s.stop(t + dur + .05);
  }
  const DRUM = {
    k: (d, t) => sweep(d, t, 150, 42, .22, .6),
    s: (d, t) => { noise(d, t, .13, { f: 1900, q: .8, v: .32 }); sweep(d, t, 220, 160, .07, .2, 'triangle'); },
    h: (d, t) => noise(d, t, .035, { type: 'highpass', f: 7500, v: .13 }),
    o: (d, t) => noise(d, t, 1.1, { type: 'highpass', f: 5200, v: .2 }),
    t: (d, t) => { sweep(d, t, 120, 62, .45, .6); noise(d, t, .08, { type: 'lowpass', f: 600, v: .25 }); },
    w: (d, t) => { sweep(d, t, 1250, 1100, .06, .22); },
    j: (d, t) => { noise(d, t, .09, { f: 9000, q: 2, v: .16 }); tone(d, t, 2637, .04, INST.bell, .25); },
  };
  function playEv(e, t, dt, dest) {
    if (e.d) DRUM[e.d](dest, t + (e.at || 0) * dt);
    else if (e.wind) wind(dest, t, e.wind * dt, .1);
    else tone(dest, t, hz(e.m + 12 * (INST[e.i].oct || 0)), e.len * dt * .92, INST[e.i], e.soft || 1, e.bend);
  }

  // ---- BGM（少し先まで予約しながら、くり返し鳴らす） ----
  function startSong(name) {
    stopSong();
    if (!name || !ready() || conf.bgm <= 0 || !SONGS[name]) return;
    if (man === undefined) return;   // ファイルの一覧を読んでいる最中。読み終わると sync() が呼ばれる
    const e = man?.bgm?.[name], g = ctx.createGain(), t = Math.max(ctx.currentTime + .08, jEnd - .15);   // ジングルの最中なら終わってから
    if (e) {
      const b = loadFile('bgm', name);
      if (!b && bufs['bgm/' + name] !== 'fail') return;   // 読み込み中。読み終わったら鳴らす
      if (b) {   // 音のファイルを輪にして鳴らす（前奏は1回だけ。loopStart から終わりまでがぴったり1周ぶん）
        keepBgm(name);
        g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(1, t + .4); g.connect(bgmBus);
        const src = ctx.createBufferSource(); src.buffer = b; src.loop = true; src.loopStart = Math.min(e.loopStart || 0, b.duration - .1); src.loopEnd = b.duration; src.connect(g); src.start(t);
        cur = { name, g, src, file: true };
        return;
      }
    }
    const s = song(SONGS, name);   // 合成音
    g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(s.vol, t + .4); g.connect(bgmBus);
    cur = { name, s, g, step: 0, t };
    timer = setInterval(pump, 30); pump();
  }
  function stopSong() {
    clearInterval(timer); timer = null;
    if (!cur) return;
    const { g, src } = cur, t = ctx.currentTime;
    g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.linearRampToValueAtTime(.0001, t + .45);
    try { src?.stop(t + .5); } catch { /* もう止まっている */ }
    setTimeout(() => g.disconnect(), 700);
    cur = null;
  }
  function pump() {
    if (!cur || cur.file || ctx.state !== 'running') return;
    const { s } = cur, now = ctx.currentTime;
    if (cur.t < now - .05) cur.t = now + .03; // 止まっていたあとは、まとめて鳴らさずに今から
    while (cur.t < now + .15) {
      for (const e of s.ev[cur.step]) playEv(e, cur.t, s.dt, cur.g);
      cur.step = (cur.step + 1) % s.len; cur.t += s.dt;
    }
  }
  function sync() {
    if (!conf.on || conf.bgm <= 0) return stopSong();
    if (ctx.state === 'running' && cur?.name !== want) startSong(want);
  }

  // ---- 効果音 ----
  function notes(d, t, list, o, step, vel = 1) { list.forEach((m, k) => tone(d, t + k * step, hz(m), step * 1.4, o, vel)); }
  const SFX = {
    ui: (d, t) => tone(d, t, 1320, .03, INST.pluck, .6),
    tick: (d, t) => noise(d, t, .025, { type: 'highpass', f: 4200, v: .18 }),
    // 発車標がめくれる「パタ」
    flap: (d, t) => { noise(d, t, .03, { f: 2600, q: 1.5, v: .3 }); noise(d, t + .028, .02, { f: 1800, q: 1.5, v: .16 }); },
    // サイコロが転がる「カラ」
    dice: (d, t) => { noise(d, t, .03, { f: 1400 + Math.random() * 1600, q: 6, v: .4 }); },
    diceStop: (d, t) => { sweep(d, t, 260, 90, .12, .5); noise(d, t, .05, { f: 900, q: 2, v: .3 }); notes(d, t + .08, [79, 84], INST.pluck, .06, 1.4); },
    // 線路のつなぎ目「タタン」
    step: (d, t) => { noise(d, t, .04, { type: 'lowpass', f: 900, v: .35 }); noise(d, t + .07, .04, { type: 'lowpass', f: 700, v: .28 }); },
    coin: (d, t) => { tone(d, t, hz(83), .06, INST.pulse, 1.6); tone(d, t + .06, hz(88), .22, INST.pulse, 1.6); },
    lose: (d, t) => notes(d, t, [67, 63, 60], INST.saw, .1, 1.4),
    card: (d, t) => notes(d, t, [76, 79, 83, 88], INST.celesta, .05),
    // レジの「チーン」
    buy: (d, t) => { noise(d, t, .05, { f: 3000, q: 2, v: .25 }); tone(d, t + .04, hz(93), .5, INST.bell, 1.2); tone(d, t + .04, hz(100), .5, INST.bell, .6); },
    snow: (d, t) => { wind(d, t, 1, .2); notes(d, t + .1, [91, 86, 88, 84], INST.bell, .09, .6); },
    wind: (d, t) => wind(d, t, 1.6, .28),
    whoosh: (d, t) => noise(d, t, .5, { f: 400, f2: 3000, q: 2, v: .35 }),
    roll: (d, t) => noise(d, t, .07, { f: 1700, q: .8, v: .14 + Math.random() * .06 }),
    cymbal: (d, t) => DRUM.o(d, t),
    pop: (d, t) => { sweep(d, t, 500, 1100, .08, .3, 'triangle'); },
    start: (d, t) => notes(d, t, [72, 79, 84], INST.celesta, .08),
  };

  return {
    get conf() { return { ...conf }; },
    get playing() { return cur?.name || null; },
    get state() { return ctx?.state || 'none'; },
    level() { if (!meter) return 0; const d = new Float32Array(meter.fftSize); meter.getFloatTimeDomainData(d); return Math.sqrt(d.reduce((a, x) => a + x * x, 0) / d.length); },
    // 場面の曲にする（同じ曲ならそのまま。null で止める）
    bgm(name) { want = name; if (ctx) sync(); },
    jingle(name) {
      if (!ready() || conf.bgm <= 0 || !JINGLES[name]) return 0;
      const b = loadFile('jingle', name), t = ctx.currentTime + .03;   // ファイルがまだ読めていなければ合成音で
      // len：BGM を下げておく長さ。ファイルは曲の終わりまで（そのあとの残響のあいだに BGM を戻しはじめる）
      const s = b ? null : song(JINGLES, name), len = b ? Math.min(b.duration, man.jingle[name].duck || b.duration) : s.len * s.dt;
      // 前のジングルが残っていたら、すぐ消して重ねない
      if (jGain && t < jEnd) { const old = jGain; old.gain.setTargetAtTime(.0001, t, .04); setTimeout(() => old.disconnect(), 400); }
      jGain = ctx.createGain(); jGain.gain.value = s ? s.vol : 1; jGain.connect(jglBus); jEnd = t + len + .3;
      if (b) { const src = ctx.createBufferSource(); src.buffer = b; src.connect(jGain); src.start(t); }
      else for (let k = 0; k < s.len; k++) for (const e of s.ev[k]) playEv(e, t + k * s.dt, s.dt, jGain);
      duck.gain.cancelScheduledValues(t); duck.gain.setTargetAtTime(.18, t, .04); duck.gain.setTargetAtTime(1, t + len + .2, .35);
      return len;
    },
    sfx(name) {
      if (!ready() || conf.sfx <= 0) return;
      try {
        // alt がある音（サイコロ）は、いくつかの鳴り方からくじで選ぶ
        const alt = man?.sfx?.[name]?.alt, k = alt?.length ? Math.floor(Math.random() * (alt.length + 1)) : 0, file = k ? alt[k - 1] : name;
        const b = loadFile('sfx', file);
        if (b) {   // 音のファイル。同じ音のくり返しが単調にならないよう、少しだけ高さを変える
          const src = ctx.createBufferSource(), r = man.sfx[file].rate;
          src.buffer = b; if (r) src.playbackRate.value = r[0] + Math.random() * (r[1] - r[0]);
          src.connect(sfxBus); src.start(ctx.currentTime + .005);
        } else SFX[name]?.(sfxBus, ctx.currentTime + .005);
      } catch { /* 鳴らせなくても進める */ }
    },
    set(k, v) { conf[k] = v; store.set('audio', conf); applyVol(); if (ctx) { if (k === 'on' && v) unlock(); sync(); } },
  };

}
