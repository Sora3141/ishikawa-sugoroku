// いしかわ鉄道すごろく：データと盤面のグラフ・ルールの定数
import { MAP } from './map.js';
// 盤面は tools/buildmap.py が places/*.json（石川県内の地名と名物）から作る
export const TERRAIN = MAP.terrain;
export const BOUNDS = MAP.bounds;          // [x0, y0, x1, y1]（マス目）
const S = MAP.S;                           // 50駅版の地図からの拡大率

// ================= ルールの定数（仮の値はここにまとめる） =================
export const RULE = {
  START_MONTH: 4,          // 仮：4月はじまり、1巡で1か月
  MAX_CARDS: 8,            // 仮：手札の上限
  DEST_PASS_STOPS: false,  // 目的地はちょうど止まったときだけ到着（true で通り過ぎても到着）
  DEBT_ON_ARRIVAL: 'wipe', // 到着時の借金：'wipe'＝援助金を足してもまだ赤字なら帳消し（本家）、'repay'＝援助金で返すだけ
  START_MONEY: 10000,      // 1億円（単位は万円）
  START_STATION: '金沢',
  BASE_DICE: 1,
  SELL_RATE: 0.5,          // 物件の売値は買値の半額
  CARD_SELL_RATE: 0.5,     // カードの売値
  MONO_MULT: 2,            // 独占で収益2倍
  // 援助金 = 基本 ×（1 + 年ごとの伸び ×（年−1））。本家と同じく、距離でなく年数で決まる（遠い目的地だからといって増えない）
  //   本家（スーパー桃太郎電鉄DX）の（年数＋4）× 2924万 と同じ：1年目 1億4620万、3年目 2億470万
  BONUS: { base: 14620, yearRate: 0.2 },
  // 目的地（本家と同じ）：決まった候補 16 駅からくじで選ぶ。候補は「いつもの」で 2 年ごと、「3 年決戦」で 1 年ごとに入れかわる。
  //   最初の期間は盤の端（奥能登・白山麓）を候補に入れない（本家の 1〜2 年目に北海道・九州が出ないのと同じ）。今の目的地と同じ駅は出ない
  //   短い年数のゲームでは遠い目的地を選ばない：前の目的地から「perYear × 年数」マス（最低 min マス）以内の候補だけ（その数が keep 駅に満たないときは近い順に keep 駅）。floor マスより近いところも選ばない
  DEST: { cands: 16, span: 2, spanSprint: 1, bands: 8, near: { min: 36, perYear: 12, keep: 4, floor: 10 } },
  // プラス・マイナス駅のスロット：その月の 8 つの基本値から 1 つ ×（年数＋4）、10万未満は切り捨て（本家のスーパー桃太郎電鉄DXと同じ値。
  //   w.atwiki.jp/momodx/pages/19.html の表）。プラスは夏、マイナスは冬に大きい。3月は本家の表になかったので 2月と4月のあいだ
  SLOT: {
    plus: {
      4: [24, 42, 52, 64, 76, 90, 104, 140], 5: [50, 64, 80, 96, 112, 130, 148, 208], 6: [138, 208, 276, 332, 428, 444, 472, 602],
      7: [172, 258, 306, 352, 452, 470, 534, 636], 8: [246, 344, 404, 448, 486, 572, 624, 696], 9: [82, 134, 152, 174, 192, 216, 248, 310],
      10: [72, 128, 142, 158, 174, 190, 224, 284], 11: [16, 24, 34, 46, 56, 70, 86, 116], 12: [8, 14, 18, 24, 28, 34, 44, 64],
      1: [4, 10, 14, 18, 22, 26, 34, 48], 2: [6, 12, 16, 20, 24, 30, 40, 58], 3: [15, 27, 34, 42, 50, 60, 72, 99],
    },
    minus: {
      4: [52, 76, 94, 112, 122, 134, 156, 206], 5: [36, 58, 70, 80, 92, 106, 118, 158], 6: [22, 44, 54, 62, 72, 86, 92, 120],
      7: [6, 14, 20, 26, 32, 38, 46, 66], 8: [4, 8, 12, 16, 20, 24, 28, 40], 9: [204, 258, 274, 296, 324, 348, 390, 482],
      10: [282, 376, 434, 458, 482, 520, 556, 676], 11: [448, 492, 556, 580, 608, 652, 696, 802], 12: [576, 640, 668, 690, 718, 762, 790, 882],
      1: [728, 782, 818, 844, 870, 904, 946, 1028], 2: [798, 850, 896, 934, 966, 998, 1058, 1136], 3: [425, 463, 495, 523, 544, 566, 607, 671],
    },
    yearAdd: 4,
  },
  // ときどき何倍（本家と同じ形：プラス駅は4〜9月に2・3・5倍、マイナス駅は10〜3月に2・5・8・10倍になることがある）。p＝何倍かになる確率、k＝[倍, 重み]
  SLOT_MULT: { plus: { months: [4, 5, 6, 7, 8, 9], p: 0.2, k: [[2, 60], [3, 30], [5, 10]] }, minus: { months: [10, 11, 12, 1, 2, 3], p: 0.2, k: [[2, 50], [5, 30], [8, 12], [10, 8]] } },
  CARD_UPGRADE_P: 0.3,     // 決算のたびにカード駅が上位に変わる確率（最大2段階）
  // 厄介者：付いて6か月たつと毎月25%で別の姿に変身（姿ごとの月数で戻る。game.js の IMP_KINDS）
  //   allowance：こゆき坊のおこづかい（持ち金の割合）／whirlRange：つむじ小僧が巻きこむ距離（マス）／breakP：なだれ入道が通った駅の物件をこわす確率
  //   travel・fare・travelAgain：旅がらす小僧の飛ぶ距離（マス）・1マスの運賃（万円）・もう1回飛ぶ確率／scatterRange・scatterMoney：ばらまく範囲（マス）と持ち金の割合
  IMP: { evolveAfter: 6, evolveP: 0.25, allowance: 0.02, whirlRange: 6, breakP: 0.6, travel: [18, 40], fare: 60, travelAgain: 0.3, scatterRange: 12, scatterMoney: 0.3 },
  // 神様：雪見の福の神（冬のマイナス駅で出る確率、8月のプラス駅の額の何倍か）・天女さま（最後の年の月ごとの出る確率、くれるカードの枚数）
  GODS: { fukuP: 1 / 16, fukuMin: 8, fukuMax: 15, tennyo: { 7: 0.5, 8: 0.25 }, tennyoCards: [3, 5] },
  SNOWBOUND_P: 0.35,       // 冬の豪雪で動けなくなる確率（奥能登・白山麓）
  // 福引き：[確率, 賞金(×年の伸び)]。1等は目的地の援助金より少し大きいくらい（前の3億円は1回で勝負が決まった）
  LOTTERY: [[0.06, 15000], [0.2, 3000], [0.4, 1000]],
  HOME_FEE: 0.1,           // 厄介者の本拠地：所持金の1割（最低1000万）
  // お参り所（本家の精霊教会駅にあたる）：いらないカードはただでお祓い。お賽銭（×年の伸び）を納めると上カード駅のカードを1枚さずかる
  SHRINE: { fee: 2000, yearRate: 0.2, cardLv: 1 },
  // 目的地に近づくカードの決まり：白山おろし＝目的地から oroshi[0]〜oroshi[1] マスのどこかへ／北へ・南へ＝今より dirMin 以上（gy の差）北または南にある駅から dirShown 駅がくじで出る
  JUMP: { oroshi: [1, 9], dirMin: 10, dirShown: 4 },
  SPEED_FF: 0.18,          // CPU早送りの速さ
};
export const SEASON_OF = m => m >= 3 && m <= 5 ? '春' : m >= 6 && m <= 8 ? '夏' : m >= 9 && m <= 11 ? '秋' : '冬';

// ================= 物件の種類 =================
export const CATS = { 農林: '#5e8f32', 水産: '#2c6fb3', 食品: '#d07a1e', 工業: '#6b6f78', 観光: '#c0396b', 商業: '#8a5a2b' };
const CAT_RULES = [
  ['観光', /旅館|民宿|宿$|ロッジ|スキー場|遊覧|水族館/],
  ['工業', /工場|発電|建機|工房|窯元|漆器|仏壇|ガラス|輪島塗|金箔|友禅|トラックターミナル|織物/],
  ['水産', /漁|魚|かに|いか|牡蠣|寿司|鮮魚|海鮮|ふぐ|干物|はまぐり|鮎|海女|塩田/],
  ['農林', /農|園$|梨|ぶどう|ブルーベリー|いちじく|トマト|炭焼|ころ柿|千枚田カフェ|棚田/],
  ['食品', /菓子|まんじゅう|ゆべし|餅|酒|蔵|どぶろく|ラーメン|そば|うどん|パン|ジェラート|料亭|料理|食堂|たまご|おにぎり|葛|塩焼/],
  ['商業', /売店|みやげ|グッズ|書店|レンタカー|レストラン|ショップ|貝細工|の店$/],
  ['観光', /温泉|展望|資料館|館|カフェ|茶屋|キャンプ|海の家|サーフ|ドライブ|みやげ|ホール|公園|鐘|苔庭|グッズ|体験|ギャラリー|やぐら|道の駅/],
];
export const catOf = name => (CAT_RULES.find(([, re]) => re.test(name)) || ['商業'])[0];

// ================= カード（名前はすべてオリジナル） =================
// kind: move=燃料タンク式の移動、one=使い切り、junk=使えない（厄介者に押し付けられる）
// price：本家（桃鉄 令和）の売り場の 1〜16年目の値段に合わせた（2026-12-19。gamepedia.jp/momotetsu-reiwa/archives/7266）。
//   移動カードは給油駅で満タンに戻り何度も使えるので、本家の周遊カードの値段：のと急行＝急行周遊 8000万、かが特急＝特急周遊 3億、白山号＝新幹線周遊 5億、
//   金箔ライナー（サイコロ6個を2回）＝リニア 4億×2、九谷流星号（8個を1回）＝リニア 4億。
//   ほかは本家の近いカード：天狗のうちわ＝ぶっとび 4000万、北へ・南へ＝北へ！ 6000万、のろのろ牛車＝牛歩 2億、起上りの六＝オール6 4億、独占めぐり便＝物件飛び 4億、
//   雪つぶて＝刀狩り 4億、写し絵札＝ダビング 4000万、ふぶき払い＝おはらい 4000万、城取り札＝強奪飛び 8億、雪だるま足止め（ほかの全員）＝孤軍奮闘 4億。
//   お救い札（徳政令）は本家では 0円だが、0円だと売り場でいくらでも買えてしまうので 1000万。
//   本家の売り場にないもの（白山おろし＝千載一遇、値切りそろばん＝シルバー、殿さまの口利き＝ゴールド、行き先替え札＝目的地変更 など）は、効き目の近いカードとの釣り合いで決めた
export const CARDS = {
  noto:    { name: 'のと急行', kind: 'move', dice: 2, tank: 5, price: 8000, tier: 0, art: 'card_exp', desc: 'サイコロ2個。5回使える（給油駅で満タン）' },
  kaga:    { name: 'かが特急', kind: 'move', dice: 3, tank: 4, price: 30000, tier: 0, art: 'card_ltd', desc: 'サイコロ3個。4回使える（給油駅で満タン）' },
  hakusan: { name: '白山号', kind: 'move', dice: 4, tank: 3, price: 50000, tier: 1, art: 'card_hakusan', desc: 'サイコロ4個。3回使える（給油駅で満タン）' },
  kinpaku: { name: '金箔ライナー', kind: 'move', dice: 6, tank: 2, price: 80000, tier: 2, art: 'card_kinpaku', desc: 'サイコロ6個。2回使える（給油駅で満タン）' },
  ryusei:  { name: '九谷流星号', kind: 'move', dice: 8, tank: 1, oneShot: true, price: 40000, tier: 2, art: 'card_ryusei', desc: 'サイコロ8個。1回で使い切り' },
  tengu:   { name: '天狗のうちわ', kind: 'one', price: 4000, tier: 0, art: 'card_jump', desc: 'どこかの駅へ吹き飛ぶ（行き先はランダム）' },
  // 目的地に近づくカード（本家の「目的地の近くへ飛ぶ」「方角へ飛ぶ」にあたる。名前はオリジナル）。direction＝北なら gy の小さいほう（能登）、南なら大きいほう（加賀）
  oroshi:  { name: '白山おろし', kind: 'one', price: 20000, tier: 1, art: 'card_oroshi', desc: '目的地から1〜9マスのどこかへ吹き飛ぶ' },
  kita:    { name: '北へ吹く風', kind: 'one', price: 6000, tier: 0, dir: -1, art: 'card_kita', desc: '今より北（能登のほう）の駅からくじで4つ選ばれ、1つえらんで飛ぶ' },
  minami:  { name: '南へ吹く風', kind: 'one', price: 6000, tier: 0, dir: 1, art: 'card_minami', desc: '今より南（加賀のほう）の駅からくじで4つ選ばれ、1つえらんで飛ぶ' },
  nerai:   { name: 'ねらい撃ち札', kind: 'one', price: 10000, tier: 1, art: 'card_nerai', desc: 'サイコロ1個の目を1〜6から自分で決める' },
  yuki:    { name: '雪だるま足止め', kind: 'one', price: 40000, tier: 1, art: 'card_yuki', desc: 'ほかの全員が3か月のあいだ1マスずつしか進めない' },
  osukui:  { name: 'お救い札', kind: 'one', price: 1000, tier: 1, art: 'card_osukui', desc: '全員の借金を帳消しにする' },
  harai:   { name: 'ふぶき払い', kind: 'one', price: 4000, tier: 1, art: 'card_shoo', desc: '自分に付いている厄介者をいちばん近い人へ追いはらう' },
  koban:   { name: '加賀の小判', kind: 'one', price: 6000, tier: 2, shop: false, art: 'card_koban', desc: '使うと 6000万円 になる（売り場では売っていない）' },
  // ---- 本家の107種類から、このゲームの仕組みで動くものを足した（効果は本家に近く、名前はオリジナル） ----
  ushi:      { name: 'のろのろ牛車', kind: 'one', price: 20000, tier: 1, art: 'card_ushi', desc: '1人をえらぶ。4か月のあいだ1マスずつしか進めない' },
  roku:      { name: '起上りの六', kind: 'one', free: true, price: 40000, tier: 1, art: 'card_roku', desc: '次にふるサイコロの目が全部6になる。使ったあと移動カードも使える' },
  yorimichi: { name: '寄り道きっぷ', kind: 'one', price: 4000, tier: 0, art: 'card_yorimichi', desc: 'サイコロをふり、出た数までのマスならどこでも止まれる' },
  toji:      { name: '湯治のひと休み', kind: 'one', price: 2000, tier: 0, art: 'card_toji', desc: '動かずに、今いるマスの効果をもう一度受ける' },
  monotobi:  { name: '独占めぐり便', kind: 'one', price: 40000, tier: 1, art: 'card_monotobi', desc: '独占できる駅を4つの中からえらんで飛び、物件を買える' },
  fudasho:   { name: '札所めぐり', kind: 'one', price: 5000, tier: 0, art: 'card_fudasho', desc: 'カード売り場を4つの中からえらんで飛び、カードを売り買いできる' },
  tonari:    { name: 'となり駅きっぷ', kind: 'one', price: 5000, tier: 0, art: 'card_tonari', desc: 'いちばん近い、売り出し中の物件がある駅へ行って物件を買える' },
  tairyo:    { name: '大漁旗', kind: 'one', free: true, price: 20000, tier: 1, art: 'card_tairyo', desc: '次に目的地に着いたとき、援助金が2倍になる' },
  negiri:    { name: '値切りそろばん', kind: 'one', free: true, price: 10000, tier: 1, art: 'card_negiri', desc: '物件駅の買う画面で使う。売り出し中の物件を1件、半額で買える' },
  kuchiki:   { name: '殿さまの口利き', kind: 'one', free: true, price: 40000, tier: 2, art: 'card_kuchiki', desc: '物件駅の買う画面で使う。売り出し中の物件を1件、10分の1の値段で買える' },
  shirotori: { name: '城取り札', kind: 'one', free: true, price: 80000, tier: 2, art: 'card_shirotori', desc: '物件駅で使う。ほかの人の物件を1件、ただで自分のものにする' },
  meshiage:  { name: '召し上げ札', kind: 'one', free: true, price: 20000, tier: 1, art: 'card_meshiage', desc: '1人をえらび、カードを1枚うばう（ときどき2枚）' },
  tsubute:   { name: '雪つぶて', kind: 'one', free: true, price: 40000, tier: 1, art: 'card_tsubute', desc: 'ほかの全員のカードを、それぞれ1〜2枚こわす' },
  yoriai:    { name: '寄り合い太鼓', kind: 'one', free: true, price: 20000, tier: 1, art: 'card_yoriai', desc: 'ほかの全員を、自分のいるマスに呼び寄せる' },
  utsushi:   { name: '写し絵札', kind: 'one', free: true, price: 4000, tier: 1, art: 'card_utsushi', desc: '手持ちのカードを1枚えらび、同じカードをもう1枚もらう' },
  ikisaki:   { name: '行き先替え札', kind: 'one', free: true, price: 10000, tier: 1, art: 'card_ikisaki', desc: '目的地をルーレットで決め直す' },
  // 厄介者が押し付けるカード（本家のデビル系）：持っている間、自分の番のはじめにお金を取られ、決まった月数で消える。捨てられない（売り場では引き取ってもらえる）
  geta:    { name: '重たい雪下駄', kind: 'junk', drain: 500, months: 3, price: 10, tier: 9, shop: false, art: 'card_geta', desc: '使えない・捨てられない。3か月のあいだ毎月 500万円 取られる（売り場で引き取ってもらえる）' },
  shakuyo: { name: '借用証文', kind: 'junk', drain: 1500, months: 4, price: 10, tier: 9, shop: false, art: 'card_shakuyo', desc: '使えない・捨てられない。4か月のあいだ毎月 1500万円 取られる（売り場で引き取ってもらえる）' },
};
// カード駅の段階ごとの出やすさ
export const CARD_TABLE = [
  { name: 'カード駅', color: '#f1c232', w: { noto: 30, kaga: 20, tengu: 18, harai: 12, yorimichi: 12, toji: 8, fudasho: 8, tonari: 12, kita: 10, minami: 10 } },
  { name: '上カード駅', color: '#ef8a26', w: { kaga: 18, hakusan: 18, nerai: 10, tengu: 6, yuki: 7, osukui: 7, harai: 4, ushi: 7, roku: 7, monotobi: 6, tairyo: 6,
    negiri: 7, meshiage: 6, tsubute: 5, yoriai: 5, utsushi: 5, ikisaki: 5, oroshi: 8, kita: 6, minami: 6 } },
  { name: '特上カード駅', color: '#d6a019', w: { hakusan: 14, kinpaku: 18, ryusei: 8, yuki: 8, osukui: 8, koban: 10, kuchiki: 8, shirotori: 8, monotobi: 6, tairyo: 6, roku: 6, oroshi: 10 } },
];
const STN = new Set(MAP.stations.map(st => st[0]));
const has = n => STN.has(n);
// カード売り場（近くの駅の名前で置く）
export const SHOPS = ['金沢', '近江町', '小松', '七尾', '輪島', '珠洲', '羽咋', '松任', '大聖寺', '山代温泉', '宇出津', '穴水', '津幡', '野々市', '鶴来', '根上', '白峰', '富来', '和倉温泉', '片山津温泉']
  .filter(has).map(n => ({ name: `${n}の売り場`, near: n }));
// 特別なマス：近くの駅を目印にして、そばの普通マスを置きかえる
export const SPECIALS = [
  ...['珠洲', '門前', '羽咋', '能登島', '鶴来', '片山津温泉', '一里野温泉', '内灘'].filter(has).map(n => ['warp', n]),
  ...['和倉温泉', '小松空港', '金沢', '山中温泉', '輪島'].filter(has).map(n => ['lot', n]),
  ...['野々市', '穴水', '七尾', '大聖寺', '宇ノ気'].filter(has).map(n => ['dup', n]),
  ['home', has('尾小屋') ? '尾小屋' : MAP.stations[0][0]],
  // 2026-12-17 に足した分（前からあるマスの場所が動かないよう、うしろに足す）：福引き所・写し所を5か所ずつ、お参り所（本家の精霊教会駅にあたる）を6か所
  ...['宇出津', '志賀', '中能登', '松任', '粟津温泉'].filter(has).map(n => ['lot', n]),
  ...['町野', '押水', '森本', '寺井', '小松'].filter(has).map(n => ['dup', n]),
  ...[['三宮', '白山比咩神社'], ['気多', '気多大社'], ['那谷寺', '那谷寺'], ['門前', '總持寺祖院'], ['寺家', '須須神社'], ['香林坊', '尾山神社']].filter(([n]) => has(n)).map(([n, label]) => ['jinja', n, label]),
];
export const SQ = {
  plus: { name: 'プラス駅', color: '#2a6fd6', sym: '＋' }, minus: { name: 'マイナス駅', color: '#d23a35', sym: '−' },
  card: { name: 'カード駅', color: '#f1c232', sym: '札' }, shop: { name: 'カード売り場', color: '#2f9a5a', sym: '店' },
  warp: { name: 'かくれ道', color: '#7b4bb5', sym: '渦' }, lot: { name: '福引き所', color: '#e2558f', sym: '福' },
  dup: { name: '写し所', color: '#1aa3a8', sym: '写' }, home: { name: 'ふぶき谷', color: '#2b2f45', sym: '谷' },
  jinja: { name: 'お参り所', color: '#f4ead6', sym: '参', fg: '#c8372d' },
  st: { name: '駅', color: '#fffaf0', sym: '' },
};
// 給油できる駅（移動カードが満タンに戻る）
// 給油できる駅＝市町の中心の駅（移動カードが満タンに戻る）
export const REFUEL = ['金沢', '小松', '大聖寺', '松任', '根上', '野々市', '鶴来', '白峰', '津幡', '内灘', '宇ノ気', '羽咋', '押水', '富来', '中能登', '七尾', '穴水', '宇出津', '輪島', '珠洲', '門前'].filter(has);
export const BIG = REFUEL;

// 季節のイベント（月のはじめ）。cats の物件を持つ人に臨時収入（物件1件ごとに、確率 p で 年の収益×rate）。area で地域をしぼる
// どの種類にも1年に同じくらいの臨時収入が入るようにそろえてある（ならすと年の収益の約半分）。
// 水産は2回（6月・11月）あるぶん収益率がひかえめ、農林は借金でも手放さなくてよいぶん少しひかえめ（tools/rerate.py）。8月の能登は地域のおまけ
export const EVENTS = {
  4: { title: '兼六園の桜まつり', body: '花見客でにぎわい、観光の物件に臨時収入', cats: ['観光'], rate: 0.5, art: 'evSakura' },
  6: { title: '能登の定置網が大漁', body: '水産の物件に臨時収入', cats: ['水産'], rate: 0.8, p: 0.6, art: 'evTeichi' },
  7: { title: '城下町の夏の大売り出し', body: 'お中元の買い物客でにぎわい、商業の物件に臨時収入', cats: ['商業'], rate: 0.6, p: 0.8, art: 'evBuy' },
  8: { title: '能登のキリコ祭り', body: '能登の観光・食品の物件に臨時収入', cats: ['観光', '食品'], area: 'noto', rate: 0.8, art: 'evKiriko' },
  9: { title: '加賀平野の稲刈り', body: '農林の物件に臨時収入', cats: ['農林'], rate: 0.8, p: 0.7, art: 'evInekari' },
  10: { title: '伝統工芸の見本市', body: '九谷焼・輪島塗・金箔に注文が集まり、工業の物件に臨時収入', cats: ['工業'], rate: 0.6, p: 0.8, art: 'crafts' },
  11: { title: 'かに漁の解禁', body: '水産の物件に臨時収入', cats: ['水産'], rate: 0.6, art: 'evKani' },
  12: { title: '豪雪シーズン到来', body: '2月まで、奥能登と白山麓では雪で列車が止まることがある', snow: true, art: 'evGosetsu' },
  1: { title: '酒蔵の寒仕込み', body: '食品の物件に臨時収入', cats: ['食品'], rate: 0.7, p: 0.7, art: 'evKanjikomi' },
};
// 地域の境目は駅の位置で決める（盤面を作り直しても合うように）：能登＝押水から北、奥能登＝穴水・富来から北、白山麓＝尾小屋より南東
let NOTO_Y = 0, OKU_Y = 0, HAKU = { gx: 0, gy: 0 };
export const inNoto = n => n.gy <= NOTO_Y;
export const snowZone = n => n.gy <= OKU_Y || (n.gy >= HAKU.gy && n.gx >= HAKU.gx);

// ================= 盤面のグラフ =================
export const nodes = [], adj = [], props = [], byName = {};
const cellId = {};
function nodeAt(gx, gy, extra) {
  const k = gx + ',' + gy;
  if (k in cellId) return cellId[k];
  const id = cellId[k] = nodes.length;
  nodes.push({ id, gx, gy, type: ['plus', 'plus', 'minus', 'card', 'plus', 'minus', 'plus', 'card', 'minus'][(gx * 7 + gy * 5) % 9], lv: 0, ...extra });
  adj.push([]);
  return id;
}
function link(a, b) { if (!adj[a].includes(b)) { adj[a].push(b); adj[b].push(a); } }
MAP.stations.forEach(([name, gx, gy, kana, city, basis, ps]) => {
  const id = byName[name] = nodeAt(gx, gy, { type: 'st', name, kana, city, basis, refuel: REFUEL.includes(name) });
  ps.forEach(([n, cat, price, rate]) => props.push({ st: id, name: n, price, rate, cat: CATS[cat] ? cat : catOf(n), owner: -1 }));
});
MAP.cells.forEach(([gx, gy]) => nodeAt(gx, gy));
MAP.links.forEach(([a, b]) => link(a, b));
// 船の航路（本家の港駅と航路）：海の上のマスに sea＝航路の名前、両はしの駅に port
export const SEA_ROUTES = (MAP.sea || []).map(([title, a, b, ids]) => ({ title, a: byName[a], b: byName[b], ids }));
SEA_ROUTES.forEach(r => { r.ids.forEach(id => { nodes[id].sea = r.title; }); [r.a, r.b].forEach(id => { (nodes[id].port ??= []).push(r.title); }); });
{ const at = n => nodes[byName[n]]; NOTO_Y = at('押水').gy; OKU_Y = Math.max(at('穴水').gy, at('富来').gy); HAKU = at('尾小屋'); }
export const STATION_IDS = nodes.filter(n => n.type === 'st').map(n => n.id);
export function distFrom(s) {
  const d = Array(nodes.length).fill(Infinity); d[s] = 0;
  const q = [s];
  for (const u of q) for (const v of adj[u]) if (d[v] === Infinity) { d[v] = d[u] + 1; q.push(v); }
  return d;
}
// 特別なマスを置く（目印の駅からいちばん近い普通マス）
const used = new Set();
const nearPlain = st => {
  const d = distFrom(byName[st]);
  return nodes.filter(n => n.type !== 'st' && !n.sea && !used.has(n.id) && d[n.id] >= 2).sort((a, b) => d[a.id] - d[b.id])[0].id;
};
SHOPS.forEach((s, i) => { const id = nearPlain(s.near); used.add(id); Object.assign(nodes[id], { type: 'shop', shop: i }); s.node = id; });
SPECIALS.forEach(([t, st, label]) => { const id = nearPlain(st); used.add(id); nodes[id].type = t; if (label) nodes[id].label = label; });
export const WARPS = nodes.filter(n => n.type === 'warp').map(n => n.id);
export const HOME = nodes.find(n => n.type === 'home').id;

// ちょうど n 歩で行けるマス → 終点ごとの経路。直前のマスには戻らない。
// 本家と同じく、来た道を戻るのはその歩の取り消しなので、行き止まりで折り返して歩数を使うことはできない
// （歩数が余ったまま行き止まりに着く経路は捨てる。どこにも行けないときだけ、念のため折り返しを許す）。
// passStops のときは目的地を通ったらそこで止まる。状態（いるマス, 来たマス）ごとに1歩ずつ広げるので、サイコロ8個でも重くならない。
export function reach(start, n, dest, passStops, bounce = false) {
  const res = new Map(), K = (u, p) => u * 16384 + p + 1;
  const layers = [new Map([[K(start, -1), -1]])];
  const path = (k, key) => { const out = []; for (; k >= 0; k--) { out.push(Math.floor(key / 16384)); key = layers[k].get(key); } return out.reverse(); };
  for (let k = 1; k <= n; k++) {
    const next = new Map();
    layers.push(next);
    for (const key of layers[k - 1].keys()) {
      const u = Math.floor(key / 16384), prev = key % 16384 - 1;
      let nb = adj[u].filter(v => v !== prev);
      if (!nb.length && bounce) nb = adj[u];
      for (const v of nb) {
        const nk = K(v, u);
        if (next.has(nk)) continue;
        next.set(nk, key);
        if (passStops && v === dest) { if (!res.has(v)) res.set(v, path(k, nk)); next.delete(nk); }
      }
    }
  }
  for (const key of layers[n].keys()) { const u = Math.floor(key / 16384); if (!res.has(u)) res.set(u, path(n, key)); }
  return res.size || bounce ? res : reach(start, n, dest, passStops, true);
}
