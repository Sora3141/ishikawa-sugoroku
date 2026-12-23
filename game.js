// いしかわ鉄道すごろく：ゲームの進行と画面
import { RULE, SEASON_OF, CATS, CARDS, CARD_TABLE, SHOPS, SQ, EVENTS, inNoto, snowZone, nodes, adj, props, byName, STATION_IDS, distFrom, reach, WARPS, HOME } from './data.js';
import { createBoard } from './board3d.js';
import { applyModels } from './models3d.js';
import { createAudio } from './audio.js';

const $ = s => document.querySelector(s);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const rnd = n => Math.floor(Math.random() * n);
const pick = a => a[rnd(a.length)];
const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const COLORS = ['#b8343b', '#1e4f9a', '#2f7d4a', '#6a3f9c'];  // 九谷五彩の赤・紺青・緑・紫
const LM = { 金沢: 'kanazawa', 輪島: 'wajima', 珠洲: 'suzu', 狼煙: 'noroshi', 千枚田: 'senmaida', 和倉温泉: 'wakura', 能登島: 'notojima', 羽咋: 'hakui', 押水: 'oshimizu',
  白峰: 'shiramine', 小松: 'komatsu', 小松空港: 'komatsu', 山中温泉: 'yamanaka', 大聖寺: 'daishoji', 那谷寺: 'natadera', 金沢港: 'kanazawako', 七尾: 'nanao' };
const ART = {
  train0: 'img/train0.webp', train1: 'img/train1.webp', train2: 'img/train2.webp', train3: 'img/train3.webp',
  imp: 'img/imp.webp', impSly: 'img/impSly.webp', impSleep: 'img/impSleep.webp', impFly: 'img/impFly.webp',
  imp_mini: 'img/imp-mini.webp', imp_king: 'img/imp-king.webp', imp_tsumuji: 'img/imp-tsumuji.webp', imp_nadare: 'img/imp-nadare.webp',
  imp_tabi: 'img/imp-tabi.webp', imp_baramaki: 'img/imp-baramaki.webp', godFuku: 'img/god-fuku.webp', godTennyo: 'img/god-tennyo.webp',
  title: 'img/title.jpg', crafts: 'img/crafts.jpg',
  evGoal: 'img/ev-goal.webp', evSettle: 'img/ev-settle.webp', evDebt: 'img/ev-debt.webp', evMono: 'img/ev-trophy.webp',
  evBuy: 'img/ev-buy.webp', evCard: 'img/ev-card.webp', evBlue: 'img/ev-blue.webp', evRed: 'img/ev-red.webp',
  card_exp: 'img/card-exp.webp', card_ltd: 'img/card-ltd.webp', card_jump: 'img/card-jump.webp', card_shoo: 'img/card-shoo.webp',
  card_hakusan: 'img/card-hakusan.webp', card_kinpaku: 'img/card-kinpaku.webp', card_ryusei: 'img/card-ryusei.webp', card_nerai: 'img/card-nerai.webp',
  card_yuki: 'img/card-yuki.webp', card_osukui: 'img/card-osukui.webp', card_koban: 'img/card-koban.webp', card_geta: 'img/card-geta.webp', card_shakuyo: 'img/card-shakuyo.webp',
  card_ushi: 'img/card-ushi.webp', card_roku: 'img/card-roku.webp', card_yorimichi: 'img/card-yorimichi.webp', card_toji: 'img/card-toji.webp',
  card_monotobi: 'img/card-monotobi.webp', card_fudasho: 'img/card-fudasho.webp', card_tonari: 'img/card-tonari.webp', card_tairyo: 'img/card-tairyo.webp',
  card_negiri: 'img/card-negiri.webp', card_kuchiki: 'img/card-kuchiki.webp', card_shirotori: 'img/card-shirotori.webp', card_meshiage: 'img/card-meshiage.webp',
  card_tsubute: 'img/card-tsubute.webp', card_yoriai: 'img/card-yoriai.webp', card_utsushi: 'img/card-utsushi.webp', card_ikisaki: 'img/card-ikisaki.webp',
  card_oroshi: 'img/card-oroshi.webp', card_kita: 'img/card-kita.webp', card_minami: 'img/card-minami.webp',
  evSakura: 'img/ev-sakura.webp', evTeichi: 'img/ev-teichi.webp', evKiriko: 'img/ev-kiriko.webp', evInekari: 'img/ev-inekari.webp',
  bgKessan: 'img/bg-kessan.webp',
  evKani: 'img/ev-kani.webp', evGosetsu: 'img/ev-gosetsu.webp', evKanjikomi: 'img/ev-kanjikomi.webp',
  lmDefault: 'img/lm-default.webp',
  ...Object.fromEntries(Object.entries(LM).map(([k, v]) => ['lm:' + k, `img/lm-${v}.webp`])),
};
const img = (k, alt = '') => ART[k] ? `<img src="${ART[k]}" alt="${alt}">` : '';
const art = (k, fallback) => img(k) || fallback;
// 駅の絵：名所の絵がない駅は共通の駅舎の絵
const lmArt = name => img('lm:' + name) || img('lmDefault');
const CARD_ICON = { move: '🚃', tengu: '🍃', nerai: '🎯', yuki: '⛄', osukui: '📜', harai: '💨', koban: '🪙', geta: '🥾', shakuyo: '📃',
  ushi: '🐂', roku: '🎲', yorimichi: '🚏', toji: '♨️', monotobi: '🏯', fudasho: '🏪', tonari: '🚉', tairyo: '🎏', negiri: '🧮', kuchiki: '🏮',
  shirotori: '🏰', meshiage: '✋', tsubute: '❄️', yoriai: '🥁', utsushi: '🖼️', ikisaki: '🔄', oroshi: '🌬️', kita: '🧭', minami: '🧭' };
const cardIcon = id => CARDS[id].art && ART[CARDS[id].art] ? img(CARDS[id].art) : `<span class="ic">${CARD_ICON[CARDS[id].kind === 'move' ? 'move' : id]}</span>`;

// ---------- 状態 ----------
const G = { players: [], cur: 0, year: 1, month: RULE.START_MONTH, years: 3, dest: -1, from: -1, bonus: 0, dist: null, imp: -1, impKind: 'normal', impAge: 0, impStrong: 0, drops: [], tennyo: false,
  hist: [], ff: false, cpuLv: 1, follow: true, onKey: null, choosing: null, onPickHook: null };
let SPEED = 1, board;
const speedNow = () => SPEED * (G.ff && G.players[G.cur]?.cpu ? RULE.SPEED_FF : 1);
const wait = ms => sleep(ms * speedNow());
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem('ishitetsu2:' + k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem('ishitetsu2:' + k, JSON.stringify(v)); return true; } catch { return false; /* 保存できなくても遊べる */ } },
};
const season = () => SEASON_OF(G.month);
const TD = () => innerWidth < 700 ? 21 : 15; // 追いかけるときのカメラの距離（スマホは少し引く）
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;   // 端末の「動きを減らす」設定
const hasHuman = () => G.players.some(p => !p.cpu);
function fmt(m) {
  const neg = m < 0; m = Math.abs(Math.round(m));
  const oku = Math.floor(m / 10000), man = m % 10000;
  return (neg ? '-' : '') + (oku ? oku + '億' : '') + (man || !oku ? man + '万' : '') + '円';
}
const round10 = v => Math.round(v / 10) * 10;
const mine = i => props.filter(q => q.owner === i);
const assets = i => G.players[i].money + mine(i).reduce((a, q) => a + q.price, 0);
const pname = i => `<b style="color:${G.players[i].color}">${esc(G.players[i].name)}</b>`;
const plain = i => `<b>${esc(G.players[i].name)}</b>`;
const avatar = (i, size = 40) => `<span class="ava" style="background:${G.players[i].color};width:${size}px;height:${size}px">${img('train' + G.players[i].art) || esc(G.players[i].name[0])}</span>`;
const idx = p => G.players.indexOf(p);
const sqName = n => n.type === 'st' ? n.name + '駅' : n.type === 'card' ? CARD_TABLE[n.lv].name : n.type === 'shop' ? SHOPS[n.shop].name : n.label ? `${SQ[n.type].name}（${n.label}）` : SQ[n.type].name;
const sqColor = n => n.type === 'card' ? CARD_TABLE[n.lv].color : SQ[n.type].color;

// ---------- 音（audio.js：Web Audio で鳴らすオリジナルの BGM・ジングル・効果音） ----------
const Audio = createAudio(store);
const SFX = new Proxy({}, { get: (_, k) => () => Audio.sfx(k) });   // SFX.coin() のように鳴らす
const jingle = name => Audio.jingle(name);
// 場面の BGM：船の航路の上なら船の曲、急行カードで走っているあいだは乗り物の曲、
// ふぶき小僧が付いている人の番はその曲、ほかは季節の曲
const SEASON_BGM = { 春: 'spring', 夏: 'summer', 秋: 'autumn', 冬: 'winter' };
const RIDE_BGM = { noto: 'express', kaga: 'express', hakusan: 'express', kinpaku: 'liner', ryusei: 'liner' };
let ride = null;   // いま乗っている急行カードの曲（走り終わると null）
function fieldMusic() {
  const p = G.players?.[G.cur];
  Audio.bgm(p && nodes[p.pos]?.sea ? 'sea' : ride || (G.imp >= 0 && G.imp === G.cur ? (IMP_KINDS[G.impKind].strong ? 'storm' : 'imp') : SEASON_BGM[season()]));
}
function log(s) {
  const li = document.createElement('li'); li.innerHTML = s;
  $('#log').prepend(li);
  while ($('#log').children.length > 200) $('#log').lastChild.remove();
}
function toast(s, k) {
  const d = document.createElement('div'); d.innerHTML = img(k) + s;
  const t = $('#toast'); t.append(d); setTimeout(() => d.remove(), 2300);
  while (t.children.length > 4) t.firstElementChild.remove();   // 4つまで（まとめ買いで画面がうまらないように）
}

// ---------- 画面部品 ----------
// 画面の大きさに合わせて、上のパネル・コマンド窓・メッセージ・買う画面などを拡大する（1280×720 を 1 倍とする。CSS の --ui）
function fitUI() { document.documentElement.style.setProperty('--ui', Math.min(2.5, Math.max(.75, Math.min(innerWidth / 1280, innerHeight / 720))).toFixed(3)); }
fitUI(); addEventListener('resize', fitUI);
function viewArea() {
  const W = innerWidth;
  const top = $('#boss').getBoundingClientRect().bottom + 8;
  const dk = $('#dock'), gd = $('#guide').getBoundingClientRect();
  const bottom = dk.classList.contains('wide') && dk.offsetHeight ? dk.getBoundingClientRect().top - 8 : gd.top - 8;
  const right = W;
  return { l: 0, t: top, r: right, b: Math.max(bottom, top + 120) };
}
function modal(html, btns = [['OK', true, 'primary']], bind, escVal, cls = '') {
  return new Promise(res => {
    const m = $('#modal'), body = $('#modalBody'), box = $('#modalBtns');
    // 窓が出ている間は、うしろを操作できないようにする。下の案内から開いた窓は、閉じたら元のボタンにもどす
    let closed = false; const from = document.activeElement?.closest('#guide, #destBox') && document.activeElement;
    m.className = cls; $('#game').inert = true;
    const close = v => { if (closed) return; closed = true; m.hidden = true; $('#game').inert = false; if (from?.isConnected) from.focus({ preventScroll: true }); G.modalEsc = null; G.modalKey = null; res(v); };
    body.innerHTML = html; box.innerHTML = '';
    btns.forEach(([label, val, cls = 'ghost']) => {
      const b = document.createElement('button');
      b.textContent = label; b.className = cls; b.onclick = () => { SFX.ui(); close(val); };
      box.append(b);
    });
    G.modalEsc = escVal !== undefined ? () => close(escVal) : null;
    m.hidden = false; body.parentElement.scrollTop = 0;
    bind?.(body, close);
    m.setAttribute('aria-label', body.querySelector('h2')?.textContent || '駅の物件を買う');
    // 下にボタンのない窓（売る・捨てる など）は、押しまちがえないよう中のボタンでなく窓そのものに合わせる
    (box.querySelector('.primary') || box.lastChild || body.parentElement).focus({ preventScroll: true });
  });
}
const mHead = (title, sub, artHTML, color) => `<div class="m-head" style="--head:${color}"><div class="art">${artHTML}</div><div><h2>${title}</h2><p>${sub}</p></div></div>`;
// 演出：数秒で自動で閉じ、タップで飛ばせる
function cutin({ tone = '', artHTML = '', title, body = '', ms = 1900 }) {
  return new Promise(res => {
    const c = $('#cutin');
    c.className = tone;
    c.innerHTML = `${artHTML ? `<div class="ci-art">${artHTML}</div>` : ''}<div class="ci-main">${body ? `<div class="ci-title">${title}</div>` : ''}<div class="ci-body">${body || title}</div></div><span class="ci-next" aria-label="次へ">▼</span>`;
    c.hidden = false; c.style.animation = 'none'; void c.offsetWidth; c.style.animation = '';
    let t;
    const done = () => { clearTimeout(t); c.hidden = true; c.onclick = null; res(); };
    c.onclick = done;
    t = setTimeout(done, ms * speedNow() + 250);
    log(`${title}${body ? '　' + body.replace(/<br>/g, ' ') : ''}`);
  });
}
// 数字が回って止まるスロット。sign は + か −
// mult が 2 以上なら、止まったあとに「N倍！」の札が出て、数字が N 倍までのびる
function slot({ title, value, tone = '', artHTML = '', sign = '+', mult = 1 }) {
  return new Promise(res => {
    const c = $('#slot');
    c.className = tone; c.hidden = false;
    c.innerHTML = `<div class="sl-art">${artHTML}</div><div class="sl-title">${title}</div><div class="sl-num">${sign}${fmt(0)}</div><span class="ci-skip">タップでとばす</span>`;
    const num = c.querySelector('.sl-num'), t0 = performance.now(), dur = 900 * speedNow();
    let done = false, timer;
    let multDone = mult <= 1;
    const finish = () => { if (done) return; done = true; num.textContent = sign + fmt(value); num.classList.add('stop'); SFX[sign === '+' ? 'coin' : 'lose'](); timer = setTimeout(multDone ? close : boost, (multDone ? 900 : 600) * speedNow() + 150); };
    // 倍の段：札を出して数字をのばす
    const boost = () => {
      if (multDone) return; multDone = true; clearTimeout(timer);
      const tag = document.createElement('div');
      tag.className = 'sl-mult'; tag.textContent = `${mult}倍！`;
      num.before(tag); num.classList.remove('stop'); void num.offsetWidth; num.classList.add('stop');
      jingle(sign === '+' ? 'lucky' : 'miss');
      const t1 = performance.now(), ms = 700 * speedNow();
      const grow = now => { const e = 1 - (1 - Math.min(1, (now - t1) / ms)) ** 3; num.textContent = sign + fmt(round10(value + (value * mult - value) * e)); if (e < 1 && c.contains(num)) requestAnimationFrame(grow); };
      requestAnimationFrame(grow);
      setTimeout(() => { num.textContent = sign + fmt(value * mult); }, ms + 30);
      timer = setTimeout(close, 1500 * speedNow() + 250);
    };
    const close = () => { clearTimeout(timer); c.hidden = true; c.onclick = null; res(); };
    log(`${title}　${sign}${fmt(value)}${mult > 1 ? `×${mult}＝${sign}${fmt(value * mult)}` : ''}`);
    c.onclick = () => (!done ? finish() : multDone ? close() : boost());
    if (calm()) return finish();
    const tick = now => {
      if (done) return;
      if (now - t0 >= dur) return finish();
      num.textContent = sign + fmt(round10(Math.random() * value * 2)); SFX.tick();
      setTimeout(() => requestAnimationFrame(tick), 55);
    };
    requestAnimationFrame(tick);
  });
}
// 同じ場所に新しい数字が来たら、前の演出はそこでやめる（el.count がいまの演出の印。手番が替わったら render が消す）
function countUp(el, from, to, ms = 900) {
  if (calm()) { el.count = null; el.textContent = fmt(to); return; }
  const t0 = performance.now(), id = el.count = {};
  const tick = now => { if (el.count !== id) return; const k = Math.min(1, (now - t0) / ms), e = 1 - (1 - k) ** 3; el.textContent = fmt(from + (to - from) * e); if (k < 1) requestAnimationFrame(tick); else el.count = null; };
  requestAnimationFrame(tick);
}
// 操作パネル。cls：cmd＝左下のコマンド窓、wide＝下の真ん中の横長の窓
function dock(html, p, cls = 'cmd') {
  const d = $('#dock');
  d.className = html ? cls : '';
  d.style.setProperty('--pc', p ? p.color : 'var(--ink)');
  d.innerHTML = html;
  return d;
}
const dockHead = (p, hint = '') => `<div class="dock-head"><span class="who">${esc(p.name)}<small>社長</small></span><span class="hint">${hint}</span></div>`;
const busy = (p, text) => dock(dockHead(p) + `<div class="thinking"><span class="spinner"></span>${text}</div>`, p);
// 残りマス：下の案内の上、真ん中に大きく
const steps = n => {
  const s = $('#steps'); s.hidden = n == null;
  if (n == null) return;
  s.innerHTML = `のこり<b>${n}</b>マス`;
};

// ---------- HUD ----------
function render() {
  const me = G.players[G.cur], d = nodes[G.dest];
  // ：左に社長の印、1段目に名前と持ち金、2段目に目的地までのマスと年目、右に大きく月
  $('#boss').style.setProperty('--pc', me.color);
  $('#bossEmblem').innerHTML = avatar(G.cur, 66);
  $('#bossName').innerHTML = `${esc(me.name)}<small>社長</small>${me.cpu ? '<span class="tag">CPU</span>' : ''}${G.imp === G.cur ? `<span class="tag imp">⛄${impName()}</span>` : ''}`;
  const bm = $('#bossMoney'); if (bm.dataset.money !== String(G.cur)) bm.count = null;
  bm.classList.toggle('debt', me.money < 0); bm.dataset.money = G.cur;
  if (!bm.count && (me.shown === undefined || me.shown === me.money)) bm.textContent = fmt(me.money);
  $('#destBox').title = G.picking ? '目的地を決めている' : `目的地：${d.name}駅（援助金 ${fmt(G.bonus)}）。押すと地図で見られる`;
  $('#destBox').innerHTML = (G.picking ? `<span class="dname"><span class="flag">🚩</span><b>抽選中</b></span>`
    : `<span class="dname"><span class="flag">🚩</span><b>${d.name}</b><small>まで</small><b class="n">${G.dist[me.pos]}</b><small>マス</small></span>`)
    + `<span class="yr">${G.year}<small>年目</small></span>`;
  $('#cal').innerHTML = `<div class="mo">${G.month}<small>月</small></div><span class="season s-${season()}">${season()}</span>`;
  // ほかの社長の順位は常には出さない（下の「順位」かコマンドの「その他」から見る）
  // 所持金の数字が動いて見えるように
  const mEl = $('[data-money]');
  if (me.shown !== undefined && me.shown !== me.money) countUp(mEl, me.shown, me.money, 700);
  G.players.forEach(p => { p.shown = p.money; });
  STATION_IDS.forEach(id => {
    const ps = props.filter(q => q.st === id), o = ps[0].owner, mono = o >= 0 && ps.every(q => q.owner === o);
    board.setStation(id, { pips: ps.map(q => q.owner >= 0 ? G.players[q.owner].color : ''), mono: mono ? G.players[o].color : null });
  });
  board.setImp(G.imp, G.impKind);
  board.setDrops(G.drops.map(d => ({ st: d.st, kind: d.money != null ? 'money' : d.card ? 'card' : 'prop' })));
  buyMarks();
}

// ---------- 物件 ----------
const catChip = c => `<span class="cat" style="background:${CATS[c]}">${c}</span>`;
// まとめ買い：売り出し中の物件を安い順に、お金が続くかぎり買う
function bulkPlan(p, st) {
  let left = p.money; const out = [];
  props.filter(q => q.st === st && q.owner < 0).sort((a, b) => a.price - b.price)
    .forEach(q => { if (q.price <= left) { left -= q.price; out.push(q); } });
  return out;
}
// 買い足すと独占になるか（売り出し中を全部買えば独占できる駅）
const canMono = (st, i) => props.filter(q => q.st === st).every(q => q.owner < 0 || q.owner === i) && hasFree(st);
// 駅の物件の表。p＝見ている人（色分けに使う）。mode: 'buy'＝買う画面、'view'＝見るだけ。sel＝えらんだ物件の番号
function propsHTML(st, p, mode, sel = new Set()) {
  const list = props.filter(q => q.st === st), me = p ? idx(p) : -1;
  const picked = [...sel].reduce((a, k) => a + list[k].price, 0);
  const items = list.map((q, i) => {
    let right;
    const poor = q.owner < 0 && p && p.money < q.price;
    if (q.owner >= 0) right = `<span class="owner" style="background:${G.players[q.owner].color}">${q.owner === me ? '自分' : esc(G.players[q.owner].name)}</span>`;
    else if (mode === 'buy') {
      const on = sel.has(i), room = on || picked + q.price <= p.money;
      right = poor ? `<button class="ghost" disabled>お金が足りない</button>`
        : `<span class="buy-ctl"><label class="pick ${room ? '' : 'off'}" title="${room ? 'えらんでまとめて買う' : 'これ以上はお金が足りない'}"><input type="checkbox" data-pick="${i}" aria-label="${esc(q.name)}をえらぶ" ${on ? 'checked' : ''} ${room ? '' : 'disabled'}><span>えらぶ</span></label><button class="gold-btn" data-buy="${i}">買う</button></span>`;
    } else right = `<span class="owner free">${poor ? 'お金が足りない' : '売り出し中'}</span>`;
    // 色分け：お金が足りない＝赤、自分の物件＝緑、ほかの人の物件＝青
    const tone = q.owner === me && me >= 0 ? 'mine' : q.owner >= 0 ? 'other' : poor ? 'poor' : '';
    return `<li class="prop ${q.owner >= 0 ? 'owned' : ''} ${tone} ${sel.has(i) ? 'picked' : ''}"><div><div class="pn">${catChip(q.cat)}${q.name}</div>
      <div class="pm">${fmt(q.price)}・収益率 ${q.rate}%（年 ${fmt(q.price * q.rate / 100)}）</div></div>${right}</li>`;
  }).join('');
  const owners = new Set(list.map(q => q.owner)), have = list.filter(q => q.owner === me).length;
  const meter = owners.size === 1 && list[0].owner >= 0 ? `${list[0].owner === me ? '自分' : esc(G.players[list[0].owner].name)}が独占中（収益${RULE.MONO_MULT}倍）`
    : me >= 0 && have ? `独占まであと${list.length - have}件` : `全${list.length}件そろえると独占で収益${RULE.MONO_MULT}倍`;
  const dots = `<span class="dots">${list.map(q => `<i style="${q.owner >= 0 ? `background:${G.players[q.owner].color}` : ''}"></i>`).join('')}</span>`;
  let plan = '';
  if (p && hasFree(st)) {
    const b = bulkPlan(p, st), sum = b.reduce((a, q) => a + q.price, 0), free = list.filter(q => q.owner < 0).length;
    plan = !b.length ? `<p class="bulk-note">いまの所持金で買える物件はない</p>`
      : `<p class="bulk-note">まとめ買いなら ${b.length}件・${fmt(sum)}${b.length === free && canMono(st, me) ? '<b>　→ 独占できる！</b>' : ''}</p>`;
  }
  return `<ul class="props">${items}</ul><p class="mono-meter">${meter}${dots}</p>${plan}`;
}
const stationHead = (st, sub) => {
  const n = nodes[st], info = [n.city, n.basis].filter(Boolean).map(esc).join('・');
  return mHead(`${n.name}駅`, info ? `${info}<br>${sub}` : sub, lmArt(n.name), 'var(--kon)');
};
// 元が取れるまでの目安と、その種類に臨時収入が入る月（季節のイベント）
const payback = q => { const y = 100 / q.rate; return y < 1.5 ? '1年ほどで元が取れる' : `約${Math.round(y)}年で元が取れる`; };
const peakMonths = q => Object.entries(EVENTS).filter(([, e]) => e.cats?.includes(q.cat) && (e.area !== 'noto' || inNoto(nodes[q.st]))).map(([m]) => +m)
  .sort((a, b) => (a + 8) % 12 - (b + 8) % 12).map(m => `${m}月`).join('・');
function buyProp(p, q, price = q.price) {
  p.money -= price; q.owner = idx(p); SFX.buy();
  log(`🏠${pname(idx(p))}が${nodes[q.st].name}の${q.name}を${fmt(price)}で買った`);
  if (props.filter(x => x.st === q.st).every(x => x.owner === idx(p))) {
    jingle('mono'); toast(`✨ ${esc(p.name)}が${nodes[q.st].name}を独占！ 収益${RULE.MONO_MULT}倍`, 'evMono'); log(`✨${pname(idx(p))}が${nodes[q.st].name}を独占！`);
  }
}
function sellProp(p, q, rate = RULE.SELL_RATE) {
  const v = round10(q.price * rate);
  p.money += v; q.owner = -1;
  log(`💴${pname(idx(p))}は${nodes[q.st].name}の${q.name}を${fmt(v)}で手放した`);
  return v;
}
// 物件駅の買う画面（大きなパネル：上に社長と持ち金、まん中に物件の表、下に選んだ物件の説明、いちばん下にボタン）
// ↑↓でえらぶ・Enter＝買う（えらんだ物件があればそれを全部）・Space＝えらぶ（まとめて買う用）・M＝まとめ買い（買えるだけえらぶ。もう一度で外す）・N＝値切りそろばん・K＝殿さまの口利き・Esc＝やめる
async function stationShop(p, st) {
  const list = props.filter(q => q.st === st);
  if (list.every(q => q.owner >= 0) && !hasFree(st)) return;
  const sel = new Set(), me = idx(p), n = nodes[st];
  let cur = list.findIndex(q => q.owner < 0 && q.price <= p.money), close, done = '';
  if (cur < 0) cur = Math.max(0, list.findIndex(q => q.owner < 0));   // 定価で買えなくても、値引きのカードで買えるかもしれない
  const canBuy = q => q.owner < 0 && q.price <= p.money;
  const buyNow = qs => { qs.forEach(q => buyProp(p, q)); sel.clear(); done = `${qs.length > 1 ? `${qs.length}件` : esc(qs[0].name)}を ${fmt(qs.reduce((a, q) => a + q.price, 0))} で買った`; render(); draw(); };
  const buyPicked = () => { if (sel.size) buyNow([...sel].sort((a, c) => list[a].price - list[c].price).map(k => list[k])); };
  // まとめ買い：安い順に買えるだけを「えらんだ」状態にする（買うのは購入ボタン）。もう全部えらんであれば外す
  const bulkKeys = () => bulkPlan(p, st).map(q => list.indexOf(q));
  const bulkAll = () => { const ks = bulkKeys(); return ks.length > 0 && ks.length === sel.size && ks.every(k => sel.has(k)); };
  const pickBulk = () => {
    const ks = bulkKeys(); if (!ks.length) return;
    const all = bulkAll(); sel.clear(); if (!all) ks.forEach(k => sel.add(k));
    SFX.ui(); draw();
  };
  // 値切りそろばん・殿さまの口利き：止まったその場で、えらんでいる物件を安く買う
  const DISC_KEY = { negiri: 'N', kuchiki: 'K' };
  const discPrice = (q, id) => round10(q.price * DISC[id]);
  const canDisc = (q, id) => q.owner < 0 && discPrice(q, id) <= p.money && p.cards.some(c => c.id === id);
  const useDisc = id => {
    const q = list[cur]; if (!canDisc(q, id)) return;
    const v = discPrice(q, id);
    p.cards.splice(p.cards.findIndex(c => c.id === id), 1); log(`${pname(me)}は${CARDS[id].name}を使った`);
    buyProp(p, q, v); board.fx(st, q.name, 'plus');
    sel.clear(); done = `${CARDS[id].name}で ${esc(q.name)}を ${fmt(v)} で買った（もとは ${fmt(q.price)}）`; render(); draw();
  };
  const body = () => $('#modalBody');
  function draw() {
    [...sel].forEach(k => { if (list[k].owner >= 0) sel.delete(k); });
    const picked = [...sel].reduce((a, k) => a + list[k].price, 0), bulk = bulkPlan(p, st), bulkSum = bulk.reduce((a, q) => a + q.price, 0);
    const q = list[cur], have = list.filter(x => x.owner === me).length, free = list.filter(x => x.owner < 0).length;
    const rows = list.map((x, k) => {
      const tone = x.owner === me ? 'mine' : x.owner >= 0 ? 'other' : x.price > p.money ? 'poor' : '';
      const room = sel.has(k) || (x.owner < 0 && picked + x.price <= p.money);
      return `<li class="srow ${tone} ${k === cur ? 'cur' : ''} ${sel.has(k) ? 'picked' : ''}" data-k="${k}">
        <span class="cur" aria-hidden="true"></span>
        <button class="chk" data-pick="${k}" ${x.owner < 0 && room ? '' : 'disabled'} aria-pressed="${sel.has(k)}" title="えらんでまとめて買う（Space）">${sel.has(k) ? '✓' : ''}</button>
        ${catChip(x.cat)}<span class="nm">${esc(x.name)}</span>
        <span class="own">${x.owner >= 0 ? `<i style="background:${G.players[x.owner].color}"></i>${x.owner === me ? '自分' : esc(G.players[x.owner].name)}` : tone === 'poor' ? 'お金が足りない' : ''}</span>
        <span class="pr">${fmt(x.price)}</span><span class="rt">${x.rate}%</span></li>`;
    }).join('');
    const meter = new Set(list.map(x => x.owner)).size === 1 && list[0].owner >= 0 ? `${list[0].owner === me ? '自分' : esc(G.players[list[0].owner].name)}が独占中（収益${RULE.MONO_MULT}倍）`
      : have ? `独占まであと${list.length - have}件` : `全${list.length}件そろえると独占で収益${RULE.MONO_MULT}倍`;
    const status = q.owner === me ? '自分の物件' : q.owner >= 0 ? `${esc(G.players[q.owner].name)}社長の物件` : q.price > p.money ? 'お金が足りない' : '売り出し中';
    const discs = Object.keys(DISC).filter(id => p.cards.some(c => c.id === id));
    const discRow = discs.length ? `<div class="si-cards"><span>手持ちのカードで買う</span>${discs.map(id => {
      const why = q.owner >= 0 ? '売り出し中の物件をえらぶと使える' : discPrice(q, id) > p.money ? 'お金が足りない' : '';
      return `<button class="gbtn disc" data-disc="${id}" ${why ? `disabled title="${why}"` : ''}><kbd>${DISC_KEY[id]}</kbd>${cardIcon(id)}${CARDS[id].name}<b>${q.owner < 0 ? `${DISC[id] === .5 ? '半額' : '10分の1'} ${fmt(discPrice(q, id))}` : ''}</b></button>`;
    }).join('')}</div>` : '';
    body().innerHTML = `<div class="shop" style="--pc:${p.color}">
      <div class="shop-head"><span class="sh-st">${lmArt(n.name)}<span><b>${n.name}駅</b><small>${esc([n.city, n.basis].filter(Boolean).join('・'))}</small></span></span>
        <span class="sh-boss">${esc(p.name)}<small>社長</small></span><span class="sh-lbl">持ち金</span><strong class="sh-money ${p.money < 0 ? 'debt' : ''}">${fmt(p.money)}</strong></div>
      <ul class="shop-list">${rows}</ul>
      <div class="shop-info">
        <div class="si-name"><b>${esc(q.name)}</b><span>${catChip(q.cat)}${q.cat}物件${peakMonths(q) ? `（稼ぎどき ${peakMonths(q)}）` : ''}・${status}</span></div>
        <div class="si-yield">予想収益<span class="dots-line"></span><b>${fmt(q.price * q.rate / 100)}</b>！<small>（毎年3月の決算・${payback(q)}。独占なら${RULE.MONO_MULT}倍）</small></div>
        <div class="si-meta">${meter}　${free ? (bulk.length ? `いまの持ち金で ${bulk.length}件まで買える（${fmt(bulkSum)}）${bulk.length === free && canMono(st, me) ? '<b>→ 独占できる！</b>' : ''}` : 'いまの所持金で買える物件はない') : '売り出し中の物件はない'}
          ${sel.size ? `<br><b>えらんだ ${sel.size}件・${fmt(picked)}</b>（買ったあと ${fmt(p.money - picked)}）` : ''}${done ? `<br><b>${done}</b>` : ''}</div>
        ${discRow}
      </div>
      <div class="shop-btns">
        <button class="gbtn" data-act="close"><kbd>Esc</kbd>やめる</button><span class="sp"></span>
        <button class="gbtn" data-act="bulk" ${bulk.length ? '' : 'disabled'} title="${bulk.length ? '安い順に買えるだけえらぶ（買うのは右のボタン）' : 'いまの所持金で買える物件はない'}"><kbd>M</kbd>${bulkAll() ? 'えらんだのを外す' : '買えるだけえらぶ'}</button>
        ${sel.size ? `<button class="gbtn primary" data-act="picked"><kbd>Enter</kbd>${sel.size}件を買う（${fmt(picked)}）</button>`
          : `<button class="gbtn primary" data-act="buy" ${canBuy(q) ? '' : 'disabled'}><kbd>Enter</kbd>買う${canBuy(q) ? `（${fmt(q.price)}）` : ''}</button>`}
      </div></div>`;
    const b = body();
    // えらんだ物件があるあいだは、行をもう一度押すと（1件だけ買わずに）えらぶ・外す
    b.querySelectorAll('.srow').forEach(r => { r.onclick = e => { if (e.target.closest('.chk')) return; const k = +r.dataset.k; if (k !== cur) { cur = k; draw(); } else if (sel.size) togglePick(k); else if (canBuy(list[k])) buyNow([list[k]]); }; });
    b.querySelectorAll('[data-pick]').forEach(c => { c.onclick = () => togglePick(+c.dataset.pick); });
    b.querySelector('[data-act="close"]').onclick = () => close('x');
    const by = b.querySelector('[data-act="buy"]'); if (by) by.onclick = () => { if (canBuy(list[cur])) buyNow([list[cur]]); };
    b.querySelector('[data-act="bulk"]').onclick = pickBulk;
    const pk = b.querySelector('[data-act="picked"]'); if (pk) pk.onclick = buyPicked;
    b.querySelectorAll('[data-disc]').forEach(x => { x.onclick = () => useDisc(x.dataset.disc); });
    b.querySelector('.srow.cur')?.scrollIntoView({ block: 'nearest' });
  }
  function togglePick(k) {
    const picked = [...sel].reduce((a, j) => a + list[j].price, 0);
    if (sel.has(k)) sel.delete(k); else if (list[k].owner < 0 && picked + list[k].price <= p.money) sel.add(k); else return;
    SFX.ui(); draw();
  }
  await modal('', [], (_, c) => {
    close = c;
    G.modalKey = e => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); cur = (cur + (e.key === 'ArrowDown' ? 1 : -1) + list.length) % list.length; SFX.ui(); draw(); return true; }
      if (e.key === 'Enter') { e.preventDefault(); if (sel.size) buyPicked(); else if (canBuy(list[cur])) buyNow([list[cur]]); return true; }
      if (e.code === 'Space') { e.preventDefault(); togglePick(cur); return true; }
      if (e.key === 'm') { pickBulk(); return true; }
      if (e.key === 'p' && sel.size) { buyPicked(); return true; }
      const dk = Object.keys(DISC_KEY).find(id => DISC_KEY[id].toLowerCase() === e.key);
      if (dk && p.cards.some(c => c.id === dk)) { useDisc(dk); return true; }
      return false;
    };
    draw();
  }, 'x', 'shop');
}
const hasFree = st => props.some(q => q.st === st && q.owner < 0);
function cpuBuyProps(p, st) {
  const reserve = [500, 2000, 4000][G.cpuLv], i = idx(p);
  const list = props.filter(q => q.st === st && q.owner < 0);
  const mono = props.filter(q => q.st === st).every(q => q.owner < 0 || q.owner === i);
  const order = G.cpuLv === 0 ? list.sort(() => Math.random() - .5) : list.sort((a, b) => (G.cpuLv === 2 && mono ? a.price - b.price : b.rate - a.rate));
  for (const q of order) {
    if (G.cpuLv === 0 && Math.random() < .4) continue;
    if (p.money - q.price >= reserve) { buyProp(p, q); board.fx(st, q.name, 'info'); toast(`${esc(p.name)}が${q.name}を購入`, 'evBuy'); }
  }
}
function income(i) {
  let sum = 0;
  STATION_IDS.forEach(st => {
    const ps = props.filter(q => q.st === st), my = ps.filter(q => q.owner === i);
    if (my.length) sum += my.reduce((a, q) => a + q.price * q.rate / 100, 0) * (my.length === ps.length ? RULE.MONO_MULT : 1);
  });
  return Math.round(sum);
}

// ---------- カード ----------
const newCard = id => ({ id, fuel: CARDS[id].tank, ...(CARDS[id].months ? { left: CARDS[id].months } : {}) });
const fuelPips = c => CARDS[c.id].kind === 'move' && !CARDS[c.id].oneShot ? `<span class="fuel">${'●'.repeat(c.fuel)}${'○'.repeat(CARDS[c.id].tank - c.fuel)}</span>` : '';
function canUse(p, c) {
  const d = CARDS[c.id];
  if (d.kind === 'junk') return '使えないカード';
  if (d.kind === 'move' && c.fuel <= 0) return '燃料切れ（給油駅で満タンになる）';
  if (c.id === 'harai' && G.imp !== idx(p)) return 'ふぶき小僧が付いているときだけ使える';
  const i = idx(p), others = G.players.filter((_, j) => j !== i);
  if (c.id === 'negiri' || c.id === 'kuchiki') return discountList(p, DISC[c.id]).length ? '' : '物件駅に止まると、買う画面で使える';
  if (c.id === 'shirotori') return props.some(q => q.st === p.pos && q.owner >= 0 && q.owner !== i) ? '' : 'ほかの人の物件がある駅で使う';
  if (c.id === 'meshiage' || c.id === 'tsubute') return others.some(q => q.cards.some(x => CARDS[x.id].kind !== 'junk')) ? '' : 'ほかの人がカードを持っていない';
  if (c.id === 'utsushi') return p.cards.some(x => x !== c && CARDS[x.id].kind !== 'junk') ? '' : '写せるカードを持っていない';
  if (c.id === 'tairyo' && p.fx.tora) return 'もう使っている（目的地に着くまで有効）';
  if (c.id === 'roku' && p.fx.six) return 'もう使っている（次のサイコロで6が出る）';
  if (c.id === 'monotobi' && !monoSpots(p).length) return '独占できる駅がない';
  if (c.id === 'tonari' && !nearestFree(p)) return '売り出し中の物件がある駅がない';
  if (c.id === 'ikisaki' && G.picking) return '目的地を決めている';
  if (c.id === 'oroshi' && G.dist[p.pos] <= RULE.JUMP.oroshi[1]) return `目的地まで ${RULE.JUMP.oroshi[1]}マス以内のときは使えない`;
  if (d.dir && !dirSpots(p, d.dir).length) return `${d.dir < 0 ? '北' : '南'}に飛べる駅がない`;
  return '';
}
// 北（dir=-1）・南（dir=1）の駅。今のマスから gy で dirMin 以上はなれたところ
function dirSpots(p, dir) { const y = nodes[p.pos].gy; return STATION_IDS.filter(s => (nodes[s].gy - y) * dir >= RULE.JUMP.dirMin); }
// CPU が方角のカードを使うかの見こみ：くじで出る駅のうち、目的地に近いほうの上位2割あたりの距離
function dirBest(p, dir) { const l = dirSpots(p, dir).map(s => G.dist[s]).sort((a, b) => a - b); return l.length ? l[Math.floor(l.length * .2)] : Infinity; }
// 白山おろしで飛べるマス：目的地から1〜9マス（船の上・かくれ道・ふぶき谷は除く）
function oroshiSpots() { const [lo, hi] = RULE.JUMP.oroshi; return nodes.filter(n => G.dist[n.id] >= lo && G.dist[n.id] <= hi && !n.sea && n.type !== 'warp' && n.type !== 'home').map(n => n.id); }
// 値引きで買えるカードの割合と、その場で買える物件
const DISC = { negiri: .5, kuchiki: .1 };
const discountList = (p, f) => nodes[p.pos].type === 'st' ? props.filter(q => q.st === p.pos && q.owner < 0 && round10(q.price * f) <= p.money) : [];
// 独占できる駅（自分以外が1件も持っていない駅）。お金で全部買えるところを優先
function monoSpots(p) {
  const i = idx(p), free = st => props.filter(q => q.st === st && q.owner < 0).reduce((a, q) => a + q.price, 0);
  const ok = STATION_IDS.filter(st => st !== p.pos && canMono(st, i));
  const rich = ok.filter(st => free(st) <= p.money);
  return (rich.length >= 2 ? rich : ok).sort(() => Math.random() - .5).slice(0, 4);
}
function nearestFree(p) {
  const dd = distFrom(p.pos), list = STATION_IDS.filter(st => st !== p.pos && hasFree(st));
  return list.length ? list.reduce((a, b) => (dd[b] < dd[a] ? b : a)) : null;
}
const cardFace = (c, attrs = '', extra = '') => `<button class="gcard k-${CARDS[c.id].kind}" ${attrs}>${cardIcon(c.id)}<span class="cn">${CARDS[c.id].name}</span>${fuelPips(c)}<small>${CARDS[c.id].desc}</small>${extra}</button>`;
async function giveCard(p, id, silent) {
  const c = newCard(id);
  if (p.cards.length >= RULE.MAX_CARDS) {
    let drop;
    // いらないカード（デビル）は捨てられない。全部いらないカードなら、新しいカードをあきらめる
    const can = [...p.cards, c].map((x, k) => [x, k]).filter(([x]) => CARDS[x.id].kind !== 'junk');
    if (!can.length) { log(`${pname(idx(p))}は手札がいっぱいで${CARDS[id].name}を受け取れなかった`); return; }
    if (p.cpu || can.length === 1) drop = can.reduce((b, x) => (CARDS[x[0].id].price < CARDS[b[0].id].price ? x : b))[1];
    else drop = await modal(mHead('手札がいっぱい', `${RULE.MAX_CARDS}枚まで。捨てるカードを1枚えらぶ（いらないカードは捨てられない）`, '🃏', 'var(--murasaki)')
      + `<div class="hand-grid">${[...p.cards, c].map((x, k) => cardFace(x, `data-drop="${k}" ${CARDS[x.id].kind === 'junk' ? 'disabled' : ''}`, k === p.cards.length ? '<em>新しいカード</em>' : '')).join('')}</div>`, [], (b, close) => {
      b.querySelectorAll('[data-drop]').forEach(btn => { btn.onclick = () => close(+btn.dataset.drop); });
    });
    if (drop === p.cards.length) { log(`${pname(idx(p))}は${CARDS[id].name}を捨てた`); return; }
    log(`${pname(idx(p))}は${CARDS[p.cards[drop].id].name}を捨てた`);
    p.cards.splice(drop, 1);
  }
  p.cards.push(c); SFX.card();
  if (silent === 'msg') { board.fx(p.pos, CARDS[id].name, 'card'); await cutin({ tone: 'card', artHTML: cardIcon(id), title: CARDS[id].name, body: `${plain(idx(p))}社長は<b class="hl">${CARDS[id].name}</b>を手に入れた！`, ms: 1500 }); }
  else if (!silent) { board.fx(p.pos, CARDS[id].name, 'card'); toast(`${esc(p.name)}が${CARDS[id].name}を手に入れた`, 'evCard'); }
  log(`🃏${pname(idx(p))}は${CARDS[id].name}を手に入れた`);
}
// 画面のまん中の黄色いカプセルの窓でカード名が回って、手に入るカードで止まる
async function cardRoulette(id) {
  const box = $('#capsule'), names = Object.keys(CARDS).filter(k => CARDS[k].kind !== 'junk').map(k => CARDS[k].name);
  box.innerHTML = `<div class="cap"><div class="cap-win"><div class="cap-reel"></div></div></div>`; box.hidden = false;
  const reel = box.querySelector('.cap-reel'), rnd3 = () => pick(names);
  const show = (mid, last) => { reel.innerHTML = `<span>${rnd3()}</span><b>${mid}</b><span>${last ? rnd3() : rnd3()}</span>`; reel.classList.remove('roll'); void reel.offsetWidth; reel.classList.add('roll'); };
  const n = G.ff ? 6 : 16;
  for (let k = 0; k < n; k++) { show(k === n - 1 ? CARDS[id].name : rnd3(), k === n - 1); SFX.flap(); await sleep(Math.max(25, (45 + 260 * (k / n) ** 3) * speedNow())); }
  box.querySelector('.cap').classList.add('hit'); SFX.card();
  await wait(650);
  box.hidden = true;
}
function drawCard(lv) {
  const w = CARD_TABLE[lv].w, tot = Object.values(w).reduce((a, b) => a + b, 0);
  let r = Math.random() * tot;
  for (const k in w) { if ((r -= w[k]) < 0) return k; }
  return Object.keys(w)[0];
}
function refuel(p) {
  let n = 0;
  p.cards.forEach(c => { const d = CARDS[c.id]; if (d.kind === 'move' && !d.oneShot && c.fuel < d.tank) { c.fuel = d.tank; n++; } });
  if (n) { toast(`⛽ ${esc(p.name)}の移動カードが満タンになった`); log(`⛽${pname(idx(p))}の移動カードを給油`); }
}
// カード売り場の品ぞろえ：年と総資産で上のランクが並ぶ。売り場ごとに違う
function shopStock(k) {
  const top = Math.max(...G.players.map((_, i) => assets(i)));
  const tier = Math.min(2, Math.floor((G.year - 1) / 2) + (top >= 30000 ? 1 : 0));
  let s = k * 977 + tier * 131 + G.year * 17;
  const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  return Object.keys(CARDS).filter(id => CARDS[id].shop !== false && CARDS[id].tier <= tier)
    .map(id => [id, r() + (CARDS[id].tier === tier ? -.3 : 0)]).sort((a, b) => a[1] - b[1]).slice(0, 5).map(x => x[0]).sort((a, b) => CARDS[a].price - CARDS[b].price);
}
async function cardShop(p, k) {
  const stock = shopStock(k);
  if (p.cpu) {
    p.cards.filter(c => CARDS[c.id].kind === 'junk').forEach(c => { p.cards.splice(p.cards.indexOf(c), 1); p.money += 5; log(`${pname(idx(p))}は${CARDS[c.id].name}を引き取ってもらった`); });
    if (G.cpuLv > 0) {
      const want = stock.filter(id => CARDS[id].kind === 'move' && !p.cards.some(c => c.id === id)).pop();
      if (want && p.money > CARDS[want].price * (G.cpuLv === 2 ? 2 : 4) && p.cards.length < RULE.MAX_CARDS - 1) {
        p.money -= CARDS[want].price; await giveCard(p, want, true); toast(`${esc(p.name)}が${CARDS[want].name}を購入`, 'evCard');
      }
    }
    render(); return;
  }
  await modal('', [['売り場を出る', 'x', 'primary']], body => {
    const draw = () => {
      body.innerHTML = mHead(SHOPS[k].name, '年が進んだり資産が増えたりすると品ぞろえが変わる', '🏪', 'var(--kusa)')
        + `<div class="wallet"><span>所持金</span><strong class="${p.money < 0 ? 'debt' : ''}">${fmt(p.money)}</strong><span>手札 ${p.cards.length}/${RULE.MAX_CARDS}</span></div>
        <h3>買う</h3><ul class="props">${stock.map(id => `<li class="prop"><div><div class="pn">${CARDS[id].name}</div><div class="pm">${CARDS[id].desc}</div></div>
          <button class="gold-btn" data-buy="${id}" ${p.money < CARDS[id].price || p.cards.length >= RULE.MAX_CARDS ? 'disabled' : ''}>${fmt(CARDS[id].price)}</button></li>`).join('')}</ul>
        <h3>売る（${RULE.CARD_SELL_RATE * 10}割で引き取り）</h3><ul class="props">${p.cards.map((c, i) => `<li class="prop"><div><div class="pn">${CARDS[c.id].name}${fuelPips(c)}</div></div>
          <button class="ghost" data-sell="${i}">${fmt(round10(CARDS[c.id].price * RULE.CARD_SELL_RATE) || 5)}</button></li>`).join('') || '<li class="prop"><div class="pm">カードを持っていない</div></li>'}</ul>`;
      body.querySelectorAll('[data-buy]').forEach(b => { b.onclick = async () => { const id = b.dataset.buy; p.money -= CARDS[id].price; await giveCard(p, id, true); render(); draw(); }; });
      body.querySelectorAll('[data-sell]').forEach(b => { b.onclick = () => { const c = p.cards.splice(+b.dataset.sell, 1)[0]; p.money += round10(CARDS[c.id].price * RULE.CARD_SELL_RATE) || 5; SFX.coin(); log(`${pname(idx(p))}は${CARDS[c.id].name}を売った`); render(); draw(); }; });
    };
    draw();
  }, 'x');
}

// ---------- 行き先えらび ----------
function choose(ends, p) {
  return new Promise(res => {
    const list = [...ends.keys()].sort((a, b) => G.dist[a] - G.dist[b]);
    const stInfo = id => {
      if (nodes[id].type !== 'st') return '';
      const free = props.filter(q => q.st === id && q.owner < 0), ok = free.filter(q => q.price <= p.money).length;
      return !free.length ? '・物件は売り切れ' : `・売出${free.length}件${ok ? `<b class="yen" title="買える物件がある">￥</b>` : ''}`;
    };
    const d = dock(dockHead(p, '地図のマスか下のボタンでえらぶ（←→・Enter）') + `<div class="chips">${list.map(id => {
      const n = nodes[id], goal = id === G.dest;
      return `<button class="chip ${goal ? 'goal' : ''}" data-id="${id}"><span class="sw" style="background:${sqColor(n)}"></span>
        <span>${goal ? '🚩 ' : ''}${sqName(n)}<small>${goal ? '目的地に到着！' : '目的地まで ' + G.dist[id] + 'マス'}${stInfo(id)}</small></span></button>`;
    }).join('')}</div><div class="go-row"><button class="ghost" id="peek">🔍 この駅の物件を見る</button><button class="primary main" id="go">ここに進む</button></div>`, p, 'wide');
    const C = G.choosing = { ends, sel: null };
    d.querySelector('#peek').onclick = () => { if (nodes[C.sel].type === 'st') stationInfo(C.sel); };
    C.set = id => {
      C.sel = id;
      const pk = d.querySelector('#peek'); pk.hidden = nodes[id].type !== 'st'; pk.textContent = `🔍 ${nodes[id].name}駅の物件を見る`;   // 駅でないマスでは出さない
      d.querySelectorAll('.chip').forEach(c => c.classList.toggle('sel', +c.dataset.id === id));
      d.querySelector(`.chip[data-id="${id}"]`)?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      board.setCandidates(list, id, ends.get(id));
    };
    C.pick = () => { board.clearCandidates(); G.choosing = null; G.onKey = null; res(C.sel); };
    d.querySelectorAll('.chip').forEach(c => c.onclick = () => (C.sel === +c.dataset.id ? C.pick() : C.set(+c.dataset.id)));
    d.querySelector('#go').onclick = C.pick;
    G.onKey = e => {
      const k = list.indexOf(C.sel);
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { e.preventDefault(); C.set(list[(k + 1) % list.length]); }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { e.preventDefault(); C.set(list[(k - 1 + list.length) % list.length]); }
      if (e.key === 'Enter' || e.code === 'Space') { e.preventDefault(); C.pick(); }
    };
    C.set(list[0]);
    if (G.follow) board.fitNodes([p.pos, ...list], 2);
  });
}
// 駅のデータを見る。止まる前でも、遠くの駅でも見られる
const viewer = () => { const p = G.players[G.cur]; return p.cpu ? G.players.find(q => !q.cpu) || p : p; };
function stationInfo(id) {
  const v = viewer(), d = distFrom(v.pos)[id];
  return modal(stationHead(id, `${id === G.dest ? '🚩いまの目的地・' : ''}${nodes[id].refuel ? '⛽給油駅・' : ''}${esc(v.name)}から最短${d}マス・目的地まで${G.dist[id]}マス`)
    + `<div class="wallet"><span>${esc(v.name)}の所持金</span><strong class="${v.money < 0 ? 'debt' : ''}">${fmt(v.money)}</strong></div>` + propsHTML(id, v, 'view'), [['閉じる', 0, 'primary']], null, 0);
}
function onPick(id) {
  const C = G.choosing;
  if (C && C.ends.has(id)) { C.sel === id ? C.pick() : C.set(id); return; }
  if (!$('#modal').hidden) return;
  if (nodes[id].type === 'st') stationInfo(id);
  else toast(`${sqName(nodes[id])}`);
}
// 買えるかな：買える物件がある駅に￥、全部買えば独占できる駅は￥が回る
const propsAt = {}; props.forEach(q => (propsAt[q.st] ??= []).push(q));
function buyMarks() {
  const v = viewer(), i = idx(v);
  STATION_IDS.forEach(id => {
    let mark = 0;
    if (G.yen) {
      const ps = propsAt[id], free = ps.filter(q => q.owner < 0).sort((a, b) => a.price - b.price);
      if (free.length && free[0].price <= v.money)
        mark = ps.every(q => q.owner < 0 || q.owner === i) && free.reduce((a, q) => a + q.price, 0) <= v.money ? 2 : 1;
    }
    board.setBuyMark(id, mark);
  });
}
function onHover(id) { const C = G.choosing; if (C && C.ends.has(id) && C.sel !== id) C.set(id); }

// ---------- サイコロ ----------
const PIPS = { 1: [4], 2: [0, 8], 3: [0, 4, 8], 4: [0, 2, 6, 8], 5: [0, 2, 4, 6, 8], 6: [0, 2, 3, 5, 6, 8] };
const face = v => Array.from({ length: 9 }, (_, i) => PIPS[v].includes(i) ? `<i class="${v === 1 ? 'red' : ''}"></i>` : '<span></span>').join('');
async function rollDice(k, max = 6, fixed) {
  const box = $('#dice');
  box.innerHTML = `<div><div class="dice-row">${'<div class="die rolling"></div>'.repeat(k)}</div><div class="dice-sum"></div></div>`;
  box.hidden = false;
  const dies = [...box.querySelectorAll('.die')];
  let vals;
  for (let t = 0; t < 10; t++) {
    vals = dies.map(() => 1 + rnd(max));
    dies.forEach((d, i) => { d.innerHTML = face(vals[i]); });
    // 転がる「カチャ」：めくれるたびに毎回は鳴らさず、サイコロの数（3つまで）だけ少しずらして重ねる。同じ間で刻むと拍子木のように聞こえる
    for (let d = 0; d < Math.min(k, 3); d++) if (t === 0 || Math.random() < .7) setTimeout(SFX.dice, d ? Math.random() * 30 : 0);
    await wait(55);
  }
  if (fixed === 'six') { vals = dies.map(() => 6); dies.forEach(d => { d.innerHTML = face(6); }); }
  else if (fixed) { vals = [fixed]; dies[0].innerHTML = face(fixed); }
  dies.forEach(d => { d.classList.remove('rolling'); d.classList.add('done'); });
  const n = vals.reduce((a, v) => a + v, 0);
  box.querySelector('.dice-sum').textContent = `${n} マス`;
  SFX.diceStop();
  log(`${pname(G.cur)}は🎲${vals.join('+')}＝${n}`);
  await wait(750);
  box.hidden = true;
  return n;
}

// ---------- 移動 ----------
async function move(p, ndice, fixed, anyStop) {
  const i = idx(p);
  busy(p, `サイコロ${ndice}個をふっている…`);
  let n;
  if (p.fx.slow > 0) { toast('🐂 足止め中：1マスしか進めない'); n = 1; await wait(500); }
  else {
    const six = !fixed && p.fx.six; if (six) { p.fx.six = false; toast('🎲 起上りの六：全部6！'); }
    n = await rollDice(fixed ? 1 : ndice, p.fx.low > 0 ? 2 : 6, six ? 'six' : fixed);
  }
  let ends = reach(p.pos, n, G.dest, RULE.DEST_PASS_STOPS);
  // 寄り道きっぷ：出た数までのマスならどこでも止まれる
  if (anyStop) {
    const all = new Map();
    for (let k = 1; k <= n; k++) reach(p.pos, k, G.dest, RULE.DEST_PASS_STOPS).forEach((path, id) => { if (id !== p.pos && !all.has(id)) all.set(id, path); });
    if (all.size) ends = all;
  }
  const target = p.cpu ? cpuTarget(p, ends) : await choose(ends, p);
  await walk(p, ends.get(target).slice(1));
}
async function walk(p, path) {
  const i = idx(p);
  busy(p, '進行中…');
  if (G.follow) board.track(i, TD());
  steps(path.length);
  await board.runPath(i, path, 230 * speedNow(), k => {
    if (k < path.length - 1) steps(path.length - k - 1);
    p.pos = path[k]; SFX.step();
    fieldMusic();   // 航路に出たら船の曲、港にもどったら元の曲（同じ曲ならそのまま）
    passImp(p); pickDrops(p);
  });
  steps(null); render();
}
// 追い越し・同じマス：付いている人とすれ違うと厄介者が移る
function passImp(p) {
  const i = idx(p);
  if (G.imp < 0) return;
  if (G.imp === i) {
    const o = G.players.findIndex((q, k) => k !== i && q.pos === p.pos);
    if (o >= 0) moveImp(o, 'すれ違った');
  } else if (G.players[G.imp].pos === p.pos) moveImp(i, '追いついた');
}
function moveImp(to, why) {
  G.imp = to; G.impAge = 0; SFX.snow(); render();
  toast(`⛄ ${why}ので、${impName()}が${esc(G.players[to].name)}に乗りうつった！`);
  log(`⛄${impName()}が${pname(to)}に乗りうつった（${why}）`);
}
async function teleport(p, to, text) {
  board.fx(p.pos, text, 'info'); SFX.whoosh();
  await wait(350);
  p.pos = to; board.placeToken(idx(p), to); if (G.follow) board.track(idx(p), TD());
  pickDrops(p); render(); await wait(500);
}

// ---------- 手番の操作（同じ場所の大きなボタンを押していけば進む） ----------
// 左下の小さな窓に「サイコロ・カード・その他」。↑↓でえらんで Enter（Space はいつでもサイコロ）
let lastCmd = 0;
function commandMenu(p) {
  return new Promise(res => {
    const usable = p.cards.filter(c => !canUse(p, c)).length;
    const MAIN = [['roll', 'サイコロ', `${RULE.BASE_DICE}個`], ['cards', 'カード', `${usable}/${p.cards.length}枚`, !p.cards.length], ['other', 'その他', '▸']];
    const OTHER = [['sell', '物件を売る', '', !mine(idx(p)).length], ['list', '物件一覧'], ['assets', 'いまの順位'], ['co', '会社情報'], ['back', 'もどる', '◂']];
    let items = MAIN, cur = lastCmd;
    const done = v => { if (v === 'roll') store.set('rolled', true); G.onKey = null; lastCmd = items === MAIN ? cur : 0; res(v); };
    const act = v => {
      if (v === 'other') { items = OTHER; cur = 0; return draw(); }
      if (v === 'back') { items = MAIN; cur = 2; return draw(); }
      SFX.ui(); done(v);
    };
    const step = dir => { let k = cur; do k = (k + dir + items.length) % items.length; while (items[k][3] && k !== cur); cur = k; draw(); };
    function draw() {
      const d = dock(dockHead(p, items === MAIN ? 'Space：サイコロ' : 'Esc：もどる') + `<ul class="cmd">${items.map(([v, l, sub, off], k) =>
        `<li><button data-v="${v}" data-k="${k}" class="${k === cur ? 'on' : ''}" ${off ? 'disabled' : ''}><span class="cur" aria-hidden="true"></span>${l}<small>${sub || ''}</small></button></li>`).join('')}</ul>`, p);
      d.classList.toggle('first', items === MAIN && !store.get('rolled', false));   // 一度もふったことがない人には「まずはここ」の札
      d.querySelectorAll('[data-v]').forEach(b => { b.onclick = () => act(b.dataset.v); b.onmouseenter = () => { if (cur !== +b.dataset.k) { cur = +b.dataset.k; d.querySelectorAll('.cmd button').forEach(x => x.classList.toggle('on', x === b)); } }; });
    }
    if (MAIN[cur]?.[3]) cur = 0;
    draw();
    G.onKey = e => {
      if (e.key === 'ArrowDown') { e.preventDefault(); step(1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); step(-1); }
      else if (e.key === 'Enter') { e.preventDefault(); act(items[cur][0]); }
      else if (e.code === 'Space') { e.preventDefault(); items = MAIN; cur = 0; act('roll'); }
      else if (e.key === 'c' && p.cards.length) { items = MAIN; cur = 1; act('cards'); }
      else if (e.key === 'x') { act(items === MAIN ? 'other' : 'back'); }
      else if ((e.key === 'Escape' || e.key === 'Backspace') && items === OTHER) act('back');
    };
  });
}
async function cardMenu(p) {
  return modal(mHead('カードを使う', `${p.cards.length}/${RULE.MAX_CARDS}枚。移動カードは燃料（●）がある間なんども使える`, '🃏', 'var(--kon)')
    + `<div class="hand-grid">${p.cards.map((c, k) => { const why = canUse(p, c); return cardFace(c, `data-use="${k}" ${why ? `disabled title="${why}"` : ''}`, why ? `<em>${why}</em>` : ''); }).join('')}</div>`,
  [['カードを捨てる', 'drop', 'ghost'], ['やめる', -1, 'ghost']], (b, close) => { b.querySelectorAll('[data-use]').forEach(btn => { btn.onclick = () => close(+btn.dataset.use); }); }, -1);
}
// いらないカードを捨てる（確かめてから）
async function dropMenu(p) {
  const k = await modal(mHead('カードを捨てる', '捨てるカードをえらぶ。捨てたカードはもどらない', '🗑', 'var(--murasaki)')
    + `<div class="hand-grid">${p.cards.map((c, j) => cardFace(c, `data-k="${j}" ${CARDS[c.id].kind === 'junk' ? 'disabled title="いらないカードは捨てられない（売り場で引き取ってもらう）"' : ''}`)).join('')}</div>`, [['やめる', -1]], (b, close) => b.querySelectorAll('[data-k]').forEach(x => { x.onclick = () => close(+x.dataset.k); }), -1);
  if (k < 0) return;
  const c = p.cards[k];
  if (await modal(mHead(`${CARDS[c.id].name}を捨てる？`, CARDS[c.id].desc, cardIcon(c.id), 'var(--murasaki)'), [['やめる', false], ['捨てる', true, 'primary']], null, false) !== true) return;
  p.cards.splice(k, 1); log(`🗑${pname(idx(p))}は${CARDS[c.id].name}を捨てた`); render();
}
async function humanTurn(p) {
  for (;;) {
    const v = await commandMenu(p);
    if (v === 'roll') { await move(p, RULE.BASE_DICE); return true; }
    if (v === 'sell') { await sellMenu(p, false); continue; }
    if (v === 'list') { await propList(); continue; }
    if (v === 'assets') { await assetView('いまの順位'); continue; }
    if (v === 'co') { await companyView(idx(p)); continue; }
    if (v === 'cards') { const k = await cardMenu(p); if (k === 'drop') { await dropMenu(p); continue; } if (k >= 0 && await useCard(p, k)) return true; }
  }
}
// カードを使う。移動したら true
async function useCard(p, k) {
  const c = p.cards[k], d = CARDS[c.id], i = idx(p);
  SFX.card(); log(`${pname(i)}は${d.name}を使った`);
  await cutin({ tone: 'card', artHTML: cardIcon(c.id), title: d.name, body: `${plain(i)}が使った`, ms: 1100 });
  if (d.kind === 'move') {
    c.fuel--; if (d.oneShot) p.cards.splice(k, 1);
    board.setVehicle(i, c.id);   // その急行の列車に乗りかえて走る（手番の終わりにもどる）
    ride = RIDE_BGM[c.id] || null; fieldMusic();   // 走るあいだは乗り物の曲。止まったらいつもの曲へ
    try { await move(p, d.dice); } finally { ride = null; fieldMusic(); }
    return true;
  }
  p.cards.splice(k, 1);
  if (c.id === 'tengu') { let to; do to = pick(STATION_IDS); while (to === p.pos); await teleport(p, to, 'びゅーん！'); return true; }
  if (c.id === 'nerai') {
    const v = p.cpu ? Math.min(6, Math.max(1, G.dist[p.pos])) : await modal(mHead('ねらい撃ち札', '出す目をえらぶ', '🎯', 'var(--aka)') + `<div class="pick6">${[1, 2, 3, 4, 5, 6].map(n => `<button class="die-btn" data-n="${n}">${n}</button>`).join('')}</div>`, [], (b, close) => b.querySelectorAll('[data-n]').forEach(x => { x.onclick = () => close(+x.dataset.n); }));
    await move(p, 1, v); return true;
  }
  if (c.id === 'yuki') { G.players.forEach((q, j) => { if (j !== i) q.fx.slow = 3; }); toast('⛄ ほかの全員が3か月、1マスずつしか進めない'); }
  if (c.id === 'osukui') { G.players.forEach(q => { if (q.money < 0) q.money = 0; }); toast('📜 全員の借金が帳消しになった'); }
  if (c.id === 'harai') {
    const dd = distFrom(p.pos), others = G.players.map((_, j) => j).filter(j => j !== i).sort((a, b) => dd[G.players[a].pos] - dd[G.players[b].pos]);
    G.imp = others[0]; G.impAge = 0; render(); SFX.snow();
    await cutin({ tone: 'snow', artHTML: art('impFly', '💨'), title: 'ふぶき払い！', body: `${impName()}は ${plain(G.imp)} のところへ飛んでいった` });
  }
  if (c.id === 'koban') { p.money += 6000; board.fx(p.pos, '+' + fmt(6000), 'plus'); SFX.coin(); }
  const moved = await useMore(p, c.id);
  render(); return moved;
}
// 足したカードの効果。移動したら true（そのあと止まったマスの効果を受ける）
async function useMore(p, id) {
  const i = idx(p), say = (body, a = cardIcon(id)) => cutin({ tone: 'card', artHTML: a, title: CARDS[id].name, body, ms: 1500 });
  const others = G.players.map((_, j) => j).filter(j => j !== i);
  const stCards = j => G.players[j].cards.filter(x => CARDS[x.id].kind !== 'junk');
  if (id === 'ushi') {
    const t = await pickPlayer(p, 'だれを足止めする？', others, j => -G.dist[G.players[j].pos]);
    G.players[t].fx.slow = Math.max(G.players[t].fx.slow, 4); render();
    await say(`${plain(t)}は4か月のあいだ1マスずつしか進めない`);
  }
  if (id === 'roku') { p.fx.six = true; await say('次にふるサイコロは全部6！ このあと移動カードも使える'); }
  if (id === 'yorimichi') { await move(p, RULE.BASE_DICE, undefined, true); return true; }
  if (id === 'toji') { await say(`${sqName(nodes[p.pos])}にとどまって、もう一度このマスの効果を受ける`); return true; }
  if (id === 'monotobi' || id === 'fudasho') {
    const list = id === 'monotobi' ? monoSpots(p) : nodes.map((n, k) => (n.type === 'shop' && k !== p.pos ? k : -1)).filter(k => k >= 0).sort(() => Math.random() - .5).slice(0, 4);
    const to = await pickStation(p, id === 'monotobi' ? '独占しに行く駅をえらぶ' : '行くカード売り場をえらぶ', list);
    await teleport(p, to, 'びゅーん！'); return true;
  }
  if (id === 'tonari') { const to = nearestFree(p); await teleport(p, to, 'となり駅へ'); return true; }
  if (id === 'oroshi') { await teleport(p, pick(oroshiSpots()), '白山おろし！'); return true; }
  if (id === 'kita' || id === 'minami') {
    const dir = CARDS[id].dir, all = dirSpots(p, dir).slice();
    for (let a = all.length - 1; a > 0; a--) { const b = rnd(a + 1); [all[a], all[b]] = [all[b], all[a]]; }   // くじで dirShown 駅
    const to = await pickStation(p, `${dir < 0 ? '北' : '南'}へ飛ぶ駅をえらぶ`, all.slice(0, RULE.JUMP.dirShown));
    await teleport(p, to, dir < 0 ? '北へ！' : '南へ！'); return true;
  }
  if (id === 'tairyo') { p.fx.tora = true; render(); await say('次に目的地に着いたとき、援助金が2倍になる'); }
  if (id === 'negiri' || id === 'kuchiki') {
    const f = DISC[id], list = discountList(p, f).sort((a, b) => b.price - a.price);
    const q = await pickProp(p, `${f === .5 ? '半額' : '10分の1'}で買う物件をえらぶ`, list, x => fmt(round10(x.price * f)) + `<small>（もとは ${fmt(x.price)}）</small>`);
    buyProp(p, q, round10(q.price * f)); board.fx(p.pos, q.name, 'plus');
    await say(`${esc(q.name)}を <b class="hl">${fmt(round10(q.price * f))}</b> で買った`);
  }
  if (id === 'shirotori') {
    const list = props.filter(q => q.st === p.pos && q.owner >= 0 && q.owner !== i).sort((a, b) => b.price - a.price);
    const q = await pickProp(p, '自分のものにする物件をえらぶ', list, x => `${esc(G.players[x.owner].name)}の物件・${fmt(x.price)}`);
    const was = q.owner; q.owner = i; SFX.buy(); log(`🏰${pname(i)}は${pname(was)}の${q.name}を自分のものにした`);
    if (props.filter(x => x.st === q.st).every(x => x.owner === i)) { jingle('mono'); toast(`✨ ${esc(p.name)}が${nodes[q.st].name}を独占！`, 'evMono'); }
    await say(`${plain(was)}の<b class="hl">${esc(q.name)}</b>を自分のものにした！`);
  }
  if (id === 'meshiage') {
    const t = await pickPlayer(p, 'だれのカードをうばう？', others.filter(j => stCards(j).length), j => stCards(j).reduce((a, x) => a + CARDS[x.id].price, 0));
    const n = Math.random() < .3 ? 2 : 1, got = [];
    for (let k = 0; k < n && stCards(t).length; k++) { const x = pick(stCards(t)); G.players[t].cards.splice(G.players[t].cards.indexOf(x), 1); got.push(x.id); }
    await say(`${plain(t)}から ${got.map(g => CARDS[g].name).join('・')} をうばった！`);
    for (const g of got) await giveCard(p, g, true);
  }
  if (id === 'tsubute') {
    const lines = [];
    others.forEach(j => { const n = 1 + rnd(2), lost = []; for (let k = 0; k < n && stCards(j).length; k++) { const x = pick(stCards(j)); G.players[j].cards.splice(G.players[j].cards.indexOf(x), 1); lost.push(CARDS[x.id].name); } if (lost.length) lines.push(`${plain(j)}：${lost.join('・')}`); });
    SFX.snow(); render();
    await say(`雪玉がカードをこわした<br>${lines.join('<br>') || 'こわれたカードはなかった'}`);
  }
  if (id === 'yoriai') {
    SFX.whoosh();
    others.forEach(j => { G.players[j].pos = p.pos; board.placeToken(j, p.pos); });
    render(); if (G.follow) board.track(i, TD());
    await say(`ドンドン！ みんなが${sqName(nodes[p.pos])}に集まった`);
  }
  if (id === 'utsushi') {
    const ok = p.cards.filter(x => CARDS[x.id].kind !== 'junk');
    let k;
    if (p.cpu) k = p.cards.indexOf(ok.reduce((a, b) => (CARDS[b.id].price > CARDS[a.id].price ? b : a)));
    else k = await modal(mHead('写し絵札', '写すカードをえらぶ。同じカードがもう1枚もらえる', cardIcon(id), 'var(--sora)') + `<div class="hand-grid">${p.cards.map((x, j) => cardFace(x, `data-k="${j}" ${CARDS[x.id].kind === 'junk' ? 'disabled' : ''}`)).join('')}</div>`, [], (b, close) => b.querySelectorAll('[data-k]').forEach(x => { x.onclick = () => close(+x.dataset.k); }));
    await giveCard(p, p.cards[k].id, 'msg');
  }
  if (id === 'ikisaki') {
    const old = G.dest; let t = 0;
    do newDest(G.from); while (G.dest === old && ++t < 8);
    await announceDest(false);
  }
  return false;
}
// だれかをえらぶ（CPU は score の高い人）
function pickPlayer(p, title, list, score) {
  if (p.cpu || list.length === 1) return Promise.resolve(list.reduce((a, b) => (score(b) > score(a) ? b : a)));
  return modal(mHead(title, '社長をえらぶ', '👤', 'var(--kon)') + `<div class="pick-list">${list.map(j => { const q = G.players[j];
    return `<button class="pick-row" data-j="${j}" style="--pc:${q.color}">${avatar(j, 40)}<b>${esc(q.name)}</b><span>持ち金 ${fmt(q.money)}・目的地まで ${G.dist[q.pos]}マス・カード ${q.cards.length}枚</span></button>`; }).join('')}</div>`,
  [], (b, close) => b.querySelectorAll('[data-j]').forEach(x => { x.onclick = () => close(+x.dataset.j); }));
}
// 飛ぶ先の駅をえらぶ（CPU は目的地にいちばん近いところ）。地図にも出す
function pickStation(p, title, list) {
  if (p.cpu || list.length === 1) return Promise.resolve(list.reduce((a, b) => (G.dist[b] < G.dist[a] ? b : a)));
  const info = st => { const n = nodes[st]; if (n.type !== 'st') return '';
    const free = props.filter(q => q.st === st && q.owner < 0); return `・売り出し${free.length}件（全部で ${fmt(free.reduce((a, q) => a + q.price, 0))}）`; };
  return modal(mHead(title, 'えらぶと地図でも見られる', '🗺️', 'var(--kon)') + `<div class="pick-list">${list.map(st => `<button class="pick-row" data-s="${st}"><span class="sw" style="background:${sqColor(nodes[st])}"></span><b>${sqName(nodes[st])}</b><span>目的地まで ${G.dist[st]}マス${info(st)}</span></button>`).join('')}</div>`,
  [], (b, close) => b.querySelectorAll('[data-s]').forEach(x => { x.onclick = () => close(+x.dataset.s); x.onmouseenter = () => board.focusNode(+x.dataset.s, 16); }));
}
// 物件をえらぶ（CPU はいちばん高いもの）
function pickProp(p, title, list, sub) {
  if (p.cpu || list.length === 1) return Promise.resolve(list[0]);
  return modal(stationHead(p.pos, title) + `<div class="pick-list">${list.map((q, k) => `<button class="pick-row" data-k="${k}">${catChip(q.cat)}<b>${esc(q.name)}</b><span>${sub(q)}</span></button>`).join('')}</div>`,
  [], (b, close) => b.querySelectorAll('[data-k]').forEach(x => { x.onclick = () => close(list[+x.dataset.k]); }));
}

// ---------- CPU ----------
function cpuTarget(p, ends) {
  const keys = [...ends.keys()];
  if (G.cpuLv === 0 && Math.random() < .35) return pick(keys);
  const val = id => { const n = nodes[id]; return id === G.dest ? -100 : { plus: -2, card: -2, shop: -1, st: -1, lot: -1, dup: -1, jinja: p.cards.some(c => CARDS[c.id].kind === 'junk') ? -4 : -1, warp: 0, minus: 2, home: 6 }[n.type]; };
  return keys.sort((a, b) => G.dist[a] - G.dist[b] + (val(a) - val(b)) * (G.cpuLv === 2 ? 1.5 : 1))[0];
}
async function cpuTurn(p) {
  busy(p, `${esc(p.name)}が考え中…`);
  await wait(550);
  const i = idx(p), has = id => p.cards.findIndex(c => c.id === id && !canUse(p, c));
  if (G.imp === i && has('harai') >= 0 && (G.cpuLv > 0 || Math.random() < .5)) await useCard(p, has('harai'));
  if (p.money < 0 && has('osukui') >= 0) await useCard(p, has('osukui'));
  if (has('koban') >= 0) await useCard(p, has('koban'));
  const d = G.dist[p.pos];
  if (G.cpuLv > 0 && has('yuki') >= 0 && G.players.some((q, j) => j !== i && G.dist[q.pos] < Math.min(d, 12))) await useCard(p, has('yuki'));
  // 足したカード：その場で使えるもの（使ったあとも手番は続く）
  const oth = G.players.map((_, j) => j).filter(j => j !== i), od = oth.map(j => G.dist[G.players[j].pos]), minO = Math.min(...od);
  const cardsOf = j => G.players[j].cards.filter(x => CARDS[x.id].kind !== 'junk').length;
  if (has('tairyo') >= 0) await useCard(p, has('tairyo'));
  if (has('kuchiki') >= 0) await useCard(p, has('kuchiki'));
  if (has('negiri') >= 0 && discountList(p, .5).some(q => q.price >= 20000)) await useCard(p, has('negiri'));
  if (has('shirotori') >= 0) await useCard(p, has('shirotori'));
  if (has('ikisaki') >= 0 && d >= 30 && minO < d - 8) await useCard(p, has('ikisaki'));
  const D = G.dist[p.pos];
  if (has('meshiage') >= 0 && oth.some(j => cardsOf(j) >= 2)) await useCard(p, has('meshiage'));
  if (has('tsubute') >= 0 && oth.reduce((a, j) => a + cardsOf(j), 0) >= 4) await useCard(p, has('tsubute'));
  if (has('ushi') >= 0 && minO <= Math.min(D, 15)) await useCard(p, has('ushi'));
  if (has('yoriai') >= 0 && minO < D - 10) await useCard(p, has('yoriai'));
  if (has('utsushi') >= 0 && p.cards.length < RULE.MAX_CARDS && p.cards.some(x => x.id !== 'utsushi' && CARDS[x.id].kind !== 'junk' && CARDS[x.id].price >= 20000)) await useCard(p, has('utsushi'));
  if (has('roku') >= 0 && D >= 12) await useCard(p, has('roku'));
  // 足したカード：移動するもの
  const Dn = G.dist[p.pos], cur = nodes[p.pos];
  // 目的地に近づくカード：遠いとき、とくに近づける見こみのあるときに使う
  if (has('oroshi') >= 0 && Dn >= 16) return useCard(p, has('oroshi'));
  for (const id of ['kita', 'minami']) if (has(id) >= 0 && Dn >= 20 && Dn - dirBest(p, CARDS[id].dir) >= 12) return useCard(p, has(id));
  if (has('yorimichi') >= 0 && Dn <= 6 && Dn > 0) return useCard(p, has('yorimichi'));
  if (has('monotobi') >= 0 && Dn >= 15 && p.money >= 8000) return useCard(p, has('monotobi'));
  if (has('tonari') >= 0 && Dn >= 12 && p.money >= 10000 && Math.random() < .4) return useCard(p, has('tonari'));
  if (has('fudasho') >= 0 && Dn >= 20 && p.cards.length <= 3 && p.money >= 6000 && Math.random() < .3) return useCard(p, has('fudasho'));
  if (has('toji') >= 0 && Dn >= 15 && ((cur.type === 'plus' && season() !== '冬') || cur.type === 'card') && Math.random() < .5) return useCard(p, has('toji'));
  if (has('nerai') >= 0 && Dn <= 6) return useCard(p, has('nerai'));
  if (has('tengu') >= 0 && Dn >= 35 && Math.random() < .4) return useCard(p, has('tengu'));
  const moves = p.cards.map((c, k) => [c, k]).filter(([c]) => CARDS[c.id].kind === 'move' && !canUse(p, c) && (c.id !== 'ryusei' || Dn >= 25));
  if (moves.length && Dn >= 6) {
    moves.sort((a, b) => CARDS[a[0].id].dice - CARDS[b[0].id].dice);
    let choice;
    if (G.cpuLv === 2) choice = moves.find(([c]) => CARDS[c.id].dice * 3.5 >= Dn * .75) || moves.at(-1);
    else if (G.cpuLv === 1) choice = Dn >= 10 ? moves.at(-1) : moves[0];
    else choice = Math.random() < .45 ? pick(moves) : null;
    if (choice) return useCard(p, choice[1]);
  }
  return move(p, RULE.BASE_DICE);
}

// ---------- 止まったマスの効果 ----------
const yearMult = r => 1 + r * (G.year - 1);
function slotAmount(kind, month = G.month) {
  const base = pick(RULE.SLOT[kind][month]);
  return Math.floor(base * (G.year + RULE.SLOT.yearAdd) / 10) * 10;
}
// ときどき何倍（RULE.SLOT_MULT）：その月に何倍かになるなら倍、ならないなら 1
function slotMult(kind) {
  const sm = RULE.SLOT_MULT[kind];
  if (!sm.months.includes(G.month) || Math.random() >= sm.p) return 1;
  let r = Math.random() * sm.k.reduce((a, [, w]) => a + w, 0);
  for (const [k, w] of sm.k) if ((r -= w) < 0) return k;
  return 1;
}
async function land(p) {
  const n = nodes[p.pos], i = idx(p);
  render();
  if (n.type === 'plus') {
    const b = slotAmount('plus'), k = slotMult('plus'), m = b * k; jingle('plus');
    await slot({ title: `プラス駅（${season()}）`, value: b, mult: k, tone: 'plus', artHTML: art('evBlue', '💰') });
    p.money += m; board.fx(p.pos, '+' + fmt(m), 'plus'); log(`🟦${pname(i)}は${fmt(m)}もらった${k > 1 ? `（${k}倍）` : ''}`);
  } else if (n.type === 'minus' && season() === '冬' && Math.random() < RULE.GODS.fukuP) await fukunokami(p);
  else if (n.type === 'minus') {
    const b = slotAmount('minus'), k = slotMult('minus'), m = b * k; jingle('minus');
    await slot({ title: `マイナス駅（${season()}）${season() === '冬' ? '・除雪費がかさむ' : ''}`, value: b, mult: k, tone: 'minus', artHTML: art('evRed', '💸'), sign: '−' });
    p.money -= m; board.fx(p.pos, '-' + fmt(m), 'minus'); log(`🟥${pname(i)}は${fmt(m)}払った`);
  } else if (n.type === 'card') { const id = drawCard(n.lv); await cardRoulette(id); await giveCard(p, id, 'msg'); }
  else if (n.type === 'shop') await cardShop(p, n.shop);
  else if (n.type === 'warp') {
    const to = pick(WARPS.filter(w => w !== p.pos));
    await cutin({ tone: 'card', artHTML: '🌀', title: 'かくれ道', body: '雪の下の抜け道を通って、別のかくれ道へ', ms: 1200 });
    await teleport(p, to, 'ひゅるり！');
  } else if (n.type === 'lot') await lottery(p);
  else if (n.type === 'dup') await duplicate(p);
  else if (n.type === 'home') await impHome(p);
  else if (n.type === 'jinja') await shrine(p, n);
  else if (n.type === 'st') {
    if (n.refuel) refuel(p);
    if (p.pos === G.dest) await arrive(p);
    if (hasFree(p.pos)) { if (p.cpu) { cpuBuyProps(p, p.pos); await wait(350); } else await stationShop(p, p.pos); }
  }
  render();
}
async function lottery(p) {
  const r = Math.random(); let acc = 0, prize = 0;
  for (const [pr, v] of RULE.LOTTERY) { acc += pr; if (r < acc) { prize = round10(v * yearMult(.2)); break; } }
  if (!prize) { jingle('miss'); await cutin({ tone: 'card', artHTML: '🎰', title: '福引き所', body: 'はずれ…白い玉が出た' }); return; }
  jingle('lucky');
  await slot({ title: '福引き所 大当たり！', value: prize, tone: 'gold', artHTML: '🎰' });
  p.money += prize; board.fx(p.pos, '+' + fmt(prize), 'plus');
}
async function duplicate(p) {
  const ok = p.cards.map((c, k) => [c, k]).filter(([c]) => CARDS[c.id].kind !== 'junk');
  if (!ok.length) { await cutin({ tone: 'card', artHTML: '📋', title: '写し所', body: '写せるカードを持っていなかった', ms: 1200 }); return; }
  let k;
  if (p.cpu) k = ok.sort((a, b) => CARDS[b[0].id].price - CARDS[a[0].id].price)[0][1];
  else k = await modal(mHead('写し所', 'カードを1枚えらぶと、同じものがもう1枚もらえる', '📋', 'var(--sora)') + `<div class="hand-grid">${p.cards.map((c, j) => cardFace(c, `data-k="${j}" ${CARDS[c.id].kind === 'junk' ? 'disabled' : ''}`)).join('')}</div>`, [['写さない', -1]], (b, close) => b.querySelectorAll('[data-k]').forEach(x => { x.onclick = () => close(+x.dataset.k); }), -1);
  if (k >= 0) await giveCard(p, p.cards[k].id);
}
// お参り所：いらないカードはただでお祓い、お賽銭でカードを1枚さずかる
async function shrine(p, n) {
  const i = idx(p), where = n.label || SQ.jinja.name, junk = p.cards.filter(c => CARDS[c.id].kind === 'junk');
  if (junk.length) {
    junk.forEach(c => p.cards.splice(p.cards.indexOf(c), 1)); SFX.card(); render();
    log(`⛩${pname(i)}は${where}でお祓いを受け、${[...new Set(junk.map(c => CARDS[c.id].name))].join('・')}が消えた`);
    await cutin({ tone: 'card', artHTML: '⛩', title: where, body: `お祓いを受けて、${[...new Set(junk.map(c => CARDS[c.id].name))].join('と')}がきれいに消えた`, ms: 1600 });
  }
  const fee = round10(RULE.SHRINE.fee * yearMult(RULE.SHRINE.yearRate));
  const full = p.cards.length >= RULE.MAX_CARDS;
  if (full || p.money < fee) {
    if (!junk.length) await cutin({ tone: 'card', artHTML: '⛩', title: where, body: full ? '手札がいっぱいなので、お参りだけしていった' : `お賽銭の${fmt(fee)}が足りないので、お参りだけしていった`, ms: 1400 });
    return;
  }
  const pay = p.cpu ? p.money >= fee * 3 && (G.cpuLv > 0 || Math.random() < .5)
    : await modal(mHead(where, `お賽銭 ${fmt(fee)} を納めると、上カード駅のカードを1枚さずかる（持ち金 ${fmt(p.money)}）`, '⛩', '#c8372d'), [['やめておく', false], [`納める（${fmt(fee)}）`, true, 'primary']], null, false);
  if (!pay) { log(`⛩${pname(i)}は${where}でお参りだけした`); return; }
  p.money -= fee; board.fx(p.pos, '-' + fmt(fee), 'minus'); SFX.coin(); render();
  log(`⛩${pname(i)}は${where}にお賽銭${fmt(fee)}を納めた`);
  const id = drawCard(RULE.SHRINE.cardLv); await cardRoulette(id); await giveCard(p, id, 'msg');
}
async function impHome(p) {
  const fee = Math.max(1000, round10(Math.max(0, p.money) * RULE.HOME_FEE));
  p.money -= fee; board.fx(p.pos, '-' + fmt(fee), 'minus'); SFX.lose();
  await cutin({ tone: 'storm', artHTML: art('impSly', '⛄'), title: 'ふぶき谷', body: `ふぶき小僧のすみかに迷いこんだ。${fmt(fee)}取られ、いらないカードを押し付けられた` });
  await giveCard(p, pick(['geta', 'shakuyo']), true);
  if (Math.random() < .5) await giveCard(p, pick(['geta', 'shakuyo']), true);
}


// ---------- 全画面の演出（目的地ルーレット・決算・年のはじめ・最終結果） ----------
// タップか Enter で進む。人がいないときや早送りのときは自動で進む
const autoStage = () => !hasHuman() || G.ff;
function stageOpen(cls, html) { const s = $('#stage'); s.className = cls; s.innerHTML = html; s.hidden = false; s.onclick = null; return s; }
function stageClose() { const s = $('#stage'); s.hidden = true; s.innerHTML = ''; s.onclick = null; G.stageKey = null; }
// 次へ進む合図を待つ。ms があればその時間で自動で進む
function stageWait(ms, tap = true) {
  return new Promise(res => {
    const s = $('#stage'); let t;
    const go = () => { clearTimeout(t); s.onclick = null; G.stageKey = null; res(); };
    if (tap) { s.onclick = go; G.stageKey = go; }
    if (ms != null) t = setTimeout(go, ms * speedNow());
  });
}
// 順に見せていく演出。途中でタップすると最後まで一気に進む
function sequence() {
  let skip = false, wake = null;
  const s = $('#stage');
  const hurry = () => { skip = true; wake?.(); };
  s.onclick = hurry; G.stageKey = hurry;
  return {
    get skip() { return skip; },
    pause(ms) { return skip ? Promise.resolve() : new Promise(r => { const t = setTimeout(r, ms * speedNow()); wake = () => { clearTimeout(t); r(); }; }); },
    done() { s.onclick = null; G.stageKey = null; },
  };
}
function countTo(el, from, to, ms, sq, sign = '') {
  const t0 = performance.now(), dur = ms * speedNow();
  const tick = now => {
    const k = sq?.skip ? 1 : Math.min(1, (now - t0) / dur), e = 1 - (1 - k) ** 3;
    el.textContent = sign + fmt(from + (to - from) * e);
    if (k < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
// 舞い落ちる金箔（決算）・桜の花びら（新年度）・紙吹雪（優勝）
const confetti = (kind, n = 36) => `<div class="fall ${kind}" aria-hidden="true">${Array.from({ length: n }, () =>
  `<i style="left:${rnd(100)}%;animation-delay:${(Math.random() * 2.4).toFixed(2)}s;animation-duration:${(2.6 + Math.random() * 2.2).toFixed(2)}s;--r:${rnd(360)}deg;--s:${(.6 + Math.random() * .8).toFixed(2)}"></i>`).join('')}</div>`;
// 金沢駅の鼓門と、もてなしドームの夕景（オリジナルの絵）
// 出発式と決算の背景（夕暮れの金沢駅・生成画像）。出発式と決算の扉絵はそのまま、収益・順位の画面は暗くぼかして敷く
const KS_BG = `<img class="ks-scene ks-bg" src="${ART.bgKessan}" alt="" aria-hidden="true">`;
new Image().src = ART.bgKessan;

// ---------- 目的地ルーレット（駅の発車標のように駅名がめくれる） ----------
async function destRoulette(first) {
  const cands = G.cands, dest = G.dest, p = G.players[G.cur];
  const okSet = new Set(G.destOk || cands), okIdx = cands.map((id, j) => (okSet.has(id) ? j : -1)).filter(j => j >= 0), n = okIdx.length;   // めくれるのは止まりうる駅だけ
  const stopper = first ? G.players.find(q => !q.cpu) : (!p.cpu ? p : null);
  const auto = !stopper || G.ff;
  G.picking = true; render(); Audio.bgm('roulette');
  const s = stageOpen('roulette', `<div class="rl-board">
      <div class="rl-head"><span class="rl-tag">${first ? '最初の目的地' : '次の目的地'}</span><span>${destHead()}</span></div>
      <div class="rl-flap"><div class="rl-name">？？？</div><div class="rl-sub">&nbsp;</div></div>
      <ul class="rl-lamps">${cands.map((id, k) => `<li data-k="${k}"${okSet.has(id) ? '' : ' class="off" title="遠すぎる・近すぎる駅は、短いゲームでは目的地にならない"'}>${esc(nodes[id].name)}</li>`).join('')}</ul>
      <div class="rl-foot">${auto ? `<p class="rl-auto">ルーレットを回している…</p>` : `<button class="primary big rl-stop">ストップ！<small>${esc(stopper.name)}がとめる（Space・Enter）</small></button>`}</div>
    </div>`);
  const flap = s.querySelector('.rl-flap'), nameEl = s.querySelector('.rl-name'), subEl = s.querySelector('.rl-sub'), lamps = [...s.querySelectorAll('.rl-lamps li')];
  let q = rnd(n), k = okIdx[q];
  const show = j => {
    const id = cands[j], nd = nodes[id];
    nameEl.textContent = nd.name; subEl.textContent = `${nd.kana}・${nd.city}`;
    lamps.forEach((l, x) => l.classList.toggle('on', x === j));
    flap.classList.remove('flip'); void flap.offsetWidth; flap.classList.add('flip');
    SFX.flap();
  };
  // とめるまで回る
  let stop = false;
  const press = () => { stop = true; };
  if (auto) setTimeout(press, (first ? 1900 : 1500) * speedNow());
  else { s.querySelector('.rl-stop').onclick = press; G.stageKey = press; }
  while (!stop) { q = (q + 1) % n; k = okIdx[q]; show(k); await sleep(Math.max(35, 70 * speedNow())); }
  G.stageKey = null;
  const btn = s.querySelector('.rl-stop'); if (btn) { btn.disabled = true; btn.firstChild.textContent = 'とまるよ…'; }
  // 目的地でとまるように、少しずつ遅くする（最低8コマは回る）
  const target = okIdx.indexOf(cands.indexOf(dest));
  let left = ((target - q) % n + n) % n; while (left < 8) left += n;
  for (let j = 1; j <= left; j++) {
    q = (q + 1) % n; k = okIdx[q]; show(k);
    await sleep(Math.max(30, (60 + 420 * (j / left) ** 3) * speedNow()));
  }
  // 決まった！
  s.classList.add('landed'); Audio.bgm(null); jingle('dest');
  const lm = ART['lm:' + nodes[dest].name] || ART.lmDefault;
  s.querySelector('.rl-foot').innerHTML = `<div class="rl-result">${lm ? `<img src="${lm}" alt="">` : '<span class="rl-flag">🚩</span>'}
    <div><b>${esc(nodes[dest].name)}駅</b><span>${esc(nodes[G.from].name)}から ${distFrom(G.from)[dest]}マス</span><span class="rl-bonus">援助金 ${fmt(G.bonus)}</span></div></div>
    <p class="stage-next">${auto ? '' : 'タップで地図へ'}</p>`;
  log(`🚩${first ? '最初の' : '次の'}目的地は ${nodes[dest].name}（援助金 ${fmt(G.bonus)}）`);
  await stageWait(auto ? 1600 : 3200);
  G.picking = false;
  stageClose();
}
// 出発式：プレイヤーの列車が並んで、金沢駅から出発
async function opening() {
  stageOpen('opening', KS_BG + `<div class="op-body"><p class="op-kicker">いしかわ鉄道すごろく</p><h2>出発式</h2>
    <ul class="op-lineup">${G.players.map((p, i) => `<li style="--pc:${p.color};animation-delay:${.25 + i * .18}s">${avatar(i, 56)}<b>${esc(p.name)}</b><small>${p.cpu ? 'CPU' : 'プレイヤー'}</small></li>`).join('')}</ul>
    <p class="op-from">${esc(RULE.START_STATION)}駅から ${G.years}年間の旅。資本金 ${fmt(RULE.START_MONEY)}</p><p class="stage-next">タップで目的地を決める</p></div>`);
  Audio.bgm(null); jingle('opening');
  await stageWait(autoStage() ? 1800 : 4200);
  stageClose();
}
// はじめて遊ぶ人への短い案内（一度だけ）：何をめざすか・何をするか・どうすれば勝ちか
async function firstGuide() {
  if (!hasHuman() || store.get('guided', false)) return;
  await modal(mHead('このゲームの流れ', 'これだけ知っていれば遊べる', art('evGoal', '🚩'), 'var(--kusa)') + `<ol class="flow">
    <li><b>目的地をめざす</b>サイコロをふって、いちばんに着くと援助金がもらえる。いまの目的地は<b class="hl">${nodes[G.dest].name}駅</b></li>
    <li><b>駅で物件を買う</b>白い札の駅に止まったら買える。毎年3月に収益が入る</li>
    <li><b>お金と物件の合計で勝負</b>${G.years}年目の3月の決算で、総資産がいちばん多い社長の勝ち</li></ol>
    <p class="vol-note">くわしいルールは、下の「あそびかた」でいつでも読める。</p>`, [['はじめる', true, 'primary']], null, true);
  store.set('guided', true);
}
// 新しい年のはじまり（4月）
async function newYearScene() {
  board.setSeason('春'); Audio.bgm(null); jingle('newyear');
  stageOpen('newyear', confetti('petal', 30) + `<div class="ny-body"><p>新年度</p><h2>${G.year}<small>年目</small></h2><p class="ny-sub">${G.year === G.years ? '最後の年！ 3月の決算で順位が決まる' : `のこり ${G.years - G.year + 1}年`}</p></div>`);
  log(`🌸 ${G.year}年目スタート`);
  await stageWait(autoStage() ? 1100 : 1800);
  stageClose(); fieldMusic();
}

// ---------- 目的地 ----------
function destHead() {
  const span = G.mode === 'sprint' ? RULE.DEST.spanSprint : RULE.DEST.span, a = destPeriod() * span + 1, b = Math.min(a + span - 1, G.years);
  return `${a === b ? `${a}年目` : `${a}〜${b}年目`}の目的地候補 ${G.cands.length}駅`;
}
// 目的地の候補 16 駅（期間ごと）：盤を北から南へ bands 本の帯に分けて、帯ごとに同じ数ずつ物件駅を選ぶ
function destPeriod() { const D = RULE.DEST; return Math.floor((G.year - 1) / (G.mode === 'sprint' ? D.spanSprint : D.span)); }
function destPool() {
  const per = destPeriod(); G.destPools ||= {};
  if (G.destPools[per]) return G.destPools[per];
  const D = RULE.DEST, edge = id => per === 0 && snowZone(nodes[id]);
  const ok = STATION_IDS.filter(id => props.some(q => q.st === id) && !edge(id) && nodes[id].name !== RULE.START_STATION);
  const ys = ok.map(id => nodes[id].gy), y0 = Math.min(...ys), y1 = Math.max(...ys) + 1e-6;
  const band = id => Math.floor((nodes[id].gy - y0) / (y1 - y0) * D.bands);
  const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const j = rnd(i + 1); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const chosen = [], per1 = Math.ceil(D.cands / D.bands);
  for (let b = 0; b < D.bands; b++) chosen.push(...shuffle(ok.filter(id => band(id) === b)).slice(0, per1));
  const rest = shuffle(ok.filter(id => !chosen.includes(id)));
  while (chosen.length < D.cands && rest.length) chosen.push(rest.pop());
  return (G.destPools[per] = shuffle(chosen).slice(0, D.cands).sort((a, b) => nodes[a].gy - nodes[b].gy));
}
// 短い年数のゲームでは、前の目的地から遠すぎる（と近すぎる）候補は選ばない。年数×perYear マス（最低 min マス）以内、floor マス以上。
// 条件に合う候補が keep 駅に満たないときは、近い順に keep 駅
function nearPool(pool, df) {
  const nr = RULE.DEST.near;
  if (!nr || !pool.length) return pool;
  const lim = Math.max(nr.min, nr.perYear * G.years), ok = pool.filter(s => df[s] <= lim && df[s] >= nr.floor);
  return ok.length >= nr.keep ? ok : pool.slice().sort((a, b) => df[a] - df[b]).slice(0, nr.keep);
}
function newDest(from = G.dest >= 0 ? G.dest : byName[RULE.START_STATION]) {
  G.from = from;
  const df = distFrom(G.from);
  G.cands = destPool();
  const pool = nearPool(G.cands.filter(s => s !== G.dest && s !== G.from), df);
  G.destOk = pool.length ? pool : G.cands;   // ルーレットで止まりうる駅（ほかのランプは暗くする）
  G.dest = pick(G.destOk);
  G.dist = distFrom(G.dest);
  G.bonus = round10(RULE.BONUS.base * yearMult(RULE.BONUS.yearRate));   // 援助金は年数で決まる（距離は関係ない）
}
async function announceDest(first) {
  await destRoulette(first);
  board.setDest(G.dest); board.focusNode(G.dest, 16); render(); fieldMusic();
  await wait(1100);
  if (G.follow) board.track(G.cur, TD());
}
async function arrive(p) {
  const i = idx(p), reached = G.dest;
  jingle('goal');
  await cutin({ tone: 'gold', artHTML: art('evGoal', '🎉'), title: `${nodes[reached].name}駅に一番乗り！`, body: `${plain(i)}が援助金を受け取る` });
  const flag = p.fx.tora, bonus = G.bonus * (flag ? 2 : 1); p.fx.tora = false;
  await slot({ title: flag ? '援助金（大漁旗で2倍！）' : '援助金', value: bonus, tone: 'gold', artHTML: art('evGoal', '🎉') });
  p.money += bonus;
  // 援助金を受け取ってもまだ借金が残るなら、その分は帳消し
  if (p.money < 0 && RULE.DEBT_ON_ARRIVAL === 'wipe') { log(`📜${pname(i)}の援助金で返しきれない借金 ${fmt(-p.money)} は帳消しになった`); p.money = 0; }
  render();
  // 目的地からいちばん遠い人にふぶき小僧が付く
  const dd = distFrom(reached), others = G.players.map((_, j) => j).filter(j => j !== i);
  const far = Math.max(...others.map(j => dd[G.players[j].pos]));
  const to = pick(others.filter(j => dd[G.players[j].pos] === far));
  const was = G.imp;
  G.imp = to; if (was !== to) G.impAge = 0;
  render(); board.focusNode(G.players[to].pos, TD()); jingle('impAppear');
  await wait(1300);   // 空から降りてくる・乗り移る動きを見せる
  await cutin({ tone: 'snow', artHTML: impArt(), title: was === to ? `${impName()}は離れない` : `${impName()}があらわれた！`, body: `目的地からいちばん遠い ${plain(to)} に付いた` });
  newDest();
  await announceDest(false);
}

// ---------- お金が足りないとき ----------
async function sellMenu(p, forced) {
  await modal('', forced ? [] : [['閉じる', 'x', 'primary']], (body, close) => {
    const draw = () => {
      const list = mine(idx(p)).filter(q => !forced || q.cat !== SAFE_CAT).sort((a, b) => a.price * a.rate - b.price * b.rate);
      if (!list.length || (forced && p.money >= 0)) { if (forced && p.money >= 0) toast('不足分を埋めた'); return close('done'); }
      body.innerHTML = mHead(forced ? 'お金が足りない' : '物件を売る', forced ? `足りない分を物件の売却で埋める（売値は買値の${RULE.SELL_RATE * 10}割）。${SAFE_CAT}の物件は売らなくてよい。売れる物件がなくなったら残りは借金` : `売値は買値の${RULE.SELL_RATE * 10}割。売ると収益は入らなくなる`, art('evDebt', '💸'), forced ? 'var(--murasaki)' : 'var(--odo)')
        + `<div class="wallet"><span>所持金</span><strong class="${p.money < 0 ? 'debt' : ''}">${fmt(p.money)}</strong>${forced ? `<span class="debt">あと ${fmt(-p.money)}</span>` : ''}</div>`
        + `<ul class="props">${list.map((q, k) => `<li class="prop"><div><div class="pn">${catChip(q.cat)}${nodes[q.st].name}・${q.name}</div>
          <div class="pm">買値 ${fmt(q.price)}・年収益 ${fmt(q.price * q.rate / 100)}</div></div>
          <button class="gold-btn" data-sell="${k}">${fmt(round10(q.price * RULE.SELL_RATE))}で売る</button></li>`).join('')}</ul>`;
      body.querySelectorAll('[data-sell]').forEach(b => { b.onclick = () => { sellProp(p, list[+b.dataset.sell]); SFX.coin(); render(); draw(); const l = body.querySelectorAll('[data-sell]'); l[Math.min(+b.dataset.sell, l.length - 1)]?.focus({ preventScroll: true }); }; });
    };
    draw();
  }, forced ? undefined : 'x');
}
const SAFE_CAT = '農林'; // 農林の物件は借金でも手放さなくてよい
async function shortfall(p) {
  if (p.money >= 0) return;
  const i = idx(p);
  if (mine(i).some(q => q.cat !== SAFE_CAT)) {
    if (p.cpu) {
      const list = mine(i).filter(q => q.cat !== SAFE_CAT).sort((a, b) => a.price * a.rate - b.price * b.rate);
      while (p.money < 0 && list.length) { const q = list.shift(); sellProp(p, q); board.fx(q.st, '売却', 'minus'); }
      render(); await wait(400);
    } else await sellMenu(p, true);
  }
  if (p.money < 0) {
    log(`💸${pname(i)}は ${fmt(-p.money)} の借金をかかえた`);
    toast(`${esc(p.name)}は${fmt(-p.money)}の借金…（目的地に着くと帳消し）`, 'evDebt');
  }
  render();
}

// ---------- ふぶき小僧（厄介者）の悪さ ----------
// 付いて何か月かたつと、ときどき別の姿に変身して数か月で元に戻る。名前と中身はオリジナル
// w：変身先に選ばれる重み、months：その姿でいる月数、strong：曲が大ふぶきの曲になる強い姿
const IMP_KINDS = {
  normal:   { name: 'ふぶき小僧' },
  mini:     { name: 'こゆき坊', w: 30, months: 4, art: 'imp', intro: 'ちっちゃな赤ちゃんの姿になった。おこづかいをねだるだけ' },
  king:     { name: '大ふぶき', w: 20, months: 3, strong: true, intro: 'いたずらがぐんと強くなった' },
  tsumuji:  { name: 'つむじ小僧', w: 16, months: 3, strong: true, intro: 'つむじ風で、まわりの物件を吹き飛ばす' },
  nadare:   { name: 'なだれ入道', w: 12, months: 2, strong: true, intro: '勝手に走りまわって、通った駅の物件をこわす' },
  tabi:     { name: '旅がらす小僧', w: 11, months: 3, intro: '遠くの駅へ連れまわして、運賃を取る' },
  baramaki: { name: 'ばらまき雪んこ', w: 11, months: 3, art: 'imp', intro: 'お金やカードや物件を、盤面の駅にばらまく' },
};
const impName = (k = G.impKind) => IMP_KINDS[k]?.name || 'ふぶき小僧';
// カットインの絵：その姿の絵（img/imp-<種類>.webp）があればそれ、なければ前からのふぶき小僧の絵
const impArt = (k = G.impKind, fallback = IMP_KINDS[k]?.art || 'impSly') => art(ART['imp_' + k] ? 'imp_' + k : fallback, '⛄');
const MISCHIEF = {
  normal: [['sleep', 20], ['sellHalf', 15], ['buyCard', 15], ['lowDice', 15], ['pushAway', 15], ['takeMoney', 15], ['dumpCard', 5]],
  king: [['sellMany', 25], ['bigTake', 25], ['toHome', 20], ['junk', 15], ['buyCard3', 15]],
  mini: [['allowance', 75], ['pickCard', 25]],
  tsumuji: [['whirl', 1]], nadare: [['avalanche', 1]], tabi: [['travel', 1]], baramaki: [['scatter', 1]],
};
async function mischief(p) {
  const i = idx(p), kind0 = G.impKind, own = mine(i);
  const okay = ([k]) => !((k === 'sellHalf' || k === 'sellMany') && !own.length) && !(k === 'dumpCard' && !p.cards.length);
  const table = MISCHIEF[kind0].filter(okay), tot = table.reduce((a, [, w]) => a + w, 0);
  let r = Math.random() * tot, kind = table[0][0];
  for (const [k, w] of table) { if ((r -= w) < 0) { kind = k; break; } }
  if (G.forceMischief) kind = G.forceMischief;
  if (G.follow) board.track(i, 13);
  const who = impName(), tone = IMP_KINDS[kind0].strong ? 'storm' : 'snow';
  const say = (body, a = impArt()) => cutin({ tone, artHTML: a, title: `${who}のいたずら`, body: `${plain(i)}：${body}` });
  // 盤面の厄介者が、雪玉を投げる・居眠りする・手をふる（演出を見せてから文字で知らせる）
  board.impAct(kind === 'sleep' ? 'sleep' : kind0 === 'mini' ? 'cheer' : 'prank'); SFX.snow();
  await wait(kind === 'sleep' ? 1100 : 1200);
  if (kind === 'sleep') return say('こたつで寝ている…今月は何もしなかった', art('impSleep', '⛄'));
  if (kind === 'sellHalf' || kind === 'sellMany') {
    const n = kind === 'sellHalf' ? 1 : 2 + rnd(3), sold = own.sort(() => Math.random() - .5).slice(0, n);
    const got = sold.reduce((a, q) => a + sellProp(p, q), 0); render();
    return say(`${sold.map(q => q.name).join('・')}を勝手に半額で売りとばした（${fmt(got)}）`);
  }
  if (kind === 'buyCard' || kind === 'buyCard3') {
    const pool = Object.keys(CARDS).filter(id => CARDS[id].shop !== false && CARDS[id].tier <= (kind === 'buyCard' ? 1 : 2)), id = pick(pool), cost = CARDS[id].price * (kind === 'buyCard' ? 1 : 2);   // ふつうは定価・大ふぶきは2倍（前は2倍・3倍）
    p.money -= cost; board.fx(p.pos, '-' + fmt(cost), 'minus');
    await say(`${CARDS[id].name}を${fmt(cost)}で勝手に${kind === 'buyCard' ? '' : '高く'}買ってきた`);
    if (p.cards.length < RULE.MAX_CARDS) await giveCard(p, id, true);
    return;
  }
  if (kind === 'lowDice') { p.fx.low = 3; return say('サイコロに雪をつめた。3か月のあいだ、目が1か2しか出ない'); }
  if (kind === 'takeMoney' || kind === 'bigTake') {
    const m = kind === 'takeMoney' ? Math.max(500, round10(Math.abs(p.money) * .15)) : Math.max(3000, round10(Math.max(0, p.money) * .4));
    p.money -= m; board.fx(p.pos, '-' + fmt(m), 'minus');
    return say(`「雪かき代ちょうだい！」${fmt(m)}持っていかれた`);
  }
  if (kind === 'dumpCard') { const c = p.cards.splice(rnd(p.cards.length), 1)[0]; render(); return say(`${CARDS[c.id].name}を雪にうめた`); }
  if (kind === 'junk') { await say('いらないカードを押し付けてきた'); await giveCard(p, 'geta', true); await giveCard(p, 'shakuyo', true); return; }
  if (kind === 'pushAway') {
    const n = 3 + rnd(5), path = []; let u = p.pos, prev = -1;
    for (let k = 0; k < n; k++) { const nb = adj[u].filter(v => v !== prev); const v = (nb.length ? nb : adj[u]).sort((a, b) => G.dist[b] - G.dist[a])[0]; path.push(v); prev = u; u = v; }
    await say(`吹雪で列車を押しもどした（${n}マス）`);
    return walk(p, path);
  }
  if (kind === 'toHome') { await say('ふぶき谷へ連れ去った'); await teleport(p, HOME, 'さらわれた！'); return impHome(p); }
  // こゆき坊：少しのおこづかい。たまにカードを拾ってきてくれる
  if (kind === 'allowance') {
    const m = Math.max(100, round10(Math.max(0, p.money) * RULE.IMP.allowance));
    p.money -= m; board.fx(p.pos, '-' + fmt(m), 'minus');
    return say(`「おこづかい、ちょーだい」${fmt(m)}あげた`);
  }
  if (kind === 'pickCard') {
    const id = pick(Object.keys(CARDS).filter(id => CARDS[id].shop !== false && CARDS[id].tier <= 1));
    await say(`雪の中から${CARDS[id].name}を拾ってきてくれた`);
    if (p.cards.length < RULE.MAX_CARDS) await giveCard(p, id, true);
    return;
  }
  // つむじ小僧：付いた人と、近くにいる人の物件を吹き飛ばす（持ち主なしに戻る。農林も飛ぶ）
  if (kind === 'whirl') {
    const dd = distFrom(p.pos), lines = [];
    G.players.forEach((q, j) => {
      if (j !== i && dd[q.pos] > RULE.IMP.whirlRange) return;
      const blown = mine(j).sort(() => Math.random() - .5).slice(0, j === i ? 1 + rnd(3) : 1 + rnd(2));
      blown.forEach(x => { x.owner = -1; board.fx(x.st, '吹き飛んだ', 'minus'); });
      if (blown.length) { lines.push(`${plain(j)}の${blown.map(x => x.name).join('・')}`); log(`🌪️${pname(j)}の${blown.map(x => x.name).join('・')}が吹き飛んだ`); }
    });
    render();
    return say(lines.length ? `つむじ風で物件が吹き飛んだ<br>${lines.join('<br>')}` : 'つむじ風が吹いたが、飛ばされる物件はなかった');
  }
  // なだれ入道：サイコロの数だけ勝手に走り、通った駅の物件を持ち主を問わずこわす。付いた人のいちばん高い物件をめざす
  if (kind === 'avalanche') {
    await say('なだれのように走り出した！');
    const n = await rollDice(1);
    const goal = (own.length ? own : props.filter(q => q.owner >= 0)).sort((a, b) => b.price - a.price)[0]?.st;
    const dg = goal != null ? distFrom(goal) : null, path = [];
    const start = p.pos; let u = p.pos, prev = -1;
    for (let k = 0; k < n; k++) {
      const nb = adj[u].filter(v => v !== prev), c = nb.length ? nb : adj[u];
      const v = dg && dg[u] > 0 ? c.sort((a, b) => dg[a] - dg[b])[0] : pick(c);
      path.push(v); prev = u; u = v;
    }
    await walk(p, path);
    const broken = [];
    [...new Set([start, ...path])].forEach(st => propsAt[st]?.forEach(q => {
      if (q.owner >= 0 && Math.random() < RULE.IMP.breakP) { broken.push(`${plain(q.owner)}の${q.name}`); log(`🏔️${pname(q.owner)}の${nodes[st].name}・${q.name}がなだれでこわれた`); q.owner = -1; board.fx(st, 'こわれた', 'minus'); }
    }));
    render();
    return say(broken.length ? `通った駅の物件がこわれた<br>${broken.join('・')}` : '走りまわったが、こわれた物件はなかった');
  }
  // 旅がらす小僧：遠くの駅へ連れまわし、マス数に応じた運賃を取る（ときどきもう1回飛ぶ）
  if (kind === 'travel') {
    let fare = 0, hops = 0;
    do {
      const dd = distFrom(p.pos), [lo, hi] = RULE.IMP.travel, far = STATION_IDS.filter(s => dd[s] >= lo && dd[s] <= hi);
      const to = pick(far.length ? far : STATION_IDS.filter(s => s !== p.pos)), d = dd[to];
      await say(`${nodes[to].name}駅まで ${d}マス連れまわした`);
      await teleport(p, to, 'ばさばさっ！');
      fare += round10(d * RULE.IMP.fare * yearMult(.2)); hops++;
    } while (hops < 3 && Math.random() < RULE.IMP.travelAgain);
    p.money -= fare; board.fx(p.pos, '-' + fmt(fare), 'minus'); SFX.lose(); render();
    return say(`運賃 ${fmt(fare)} を取られた${hops > 1 ? `（${hops}回飛んだ）` : ''}`);
  }
  // ばらまき雪んこ：持ち金の一部・カード・物件を近くの駅にばらまく。そこを通った人（だれでも）が拾える
  if (kind === 'scatter') {
    const dd = distFrom(p.pos), spots = STATION_IDS.filter(s => dd[s] >= 2 && dd[s] <= RULE.IMP.scatterRange), lost = [];
    const m = round10(Math.max(0, p.money) * RULE.IMP.scatterMoney);
    if (m > 0) { p.money -= m; const k = 2 + rnd(3); for (let j = 0; j < k; j++) if (round10(m / k) > 0) G.drops.push({ st: pick(spots), money: round10(m / k) }); lost.push(fmt(m)); }
    const cs = p.cards.map((c, k) => [c, k]).filter(([c]) => CARDS[c.id].kind !== 'junk').sort(() => Math.random() - .5).slice(0, 1 + rnd(2));
    cs.sort((a, b) => b[1] - a[1]).forEach(([c, k]) => { p.cards.splice(k, 1); G.drops.push({ st: pick(spots), card: c.id }); lost.push(CARDS[c.id].name); });
    const q = own.sort(() => Math.random() - .5)[0];
    if (q && Math.random() < .6) { q.owner = -1; G.drops.push({ st: pick(spots), prop: props.indexOf(q) }); lost.push(`${q.name}の権利書`); }
    render();
    return say(lost.length ? `${lost.join('・')}を近くの駅にばらまいた。通れば、だれでも拾える` : 'ばらまく物がなかった');
  }
}
// ばらまかれた物を拾う（歩いて通った駅・ワープした先）
function pickDrops(p) {
  const here = G.drops.filter(d => d.st === p.pos);
  if (!here.length) return;
  const i = idx(p), got = [];
  here.forEach(d => {
    if (d.money != null) { p.money += d.money; got.push(fmt(d.money)); }
    else if (d.card) { if (p.cards.length >= RULE.MAX_CARDS) return; p.cards.push(newCard(d.card)); got.push(CARDS[d.card].name); }
    else { const q = props[d.prop]; if (q.owner < 0) { q.owner = i; got.push(`${nodes[q.st].name}の${q.name}`); } }
    G.drops.splice(G.drops.indexOf(d), 1);
  });
  if (!got.length) return;
  SFX.coin(); board.fx(p.pos, '拾った！', 'plus');
  toast(`✨ ${esc(p.name)}は ${got.join('・')} を拾った`); log(`✨${pname(i)}は${got.join('・')}を拾った`);
  render();
}

// ---------- 月のはじめ：季節のイベントと、ふぶき小僧の変身 ----------
async function monthStart() {
  board.setSeason(season()); fieldMusic();
  const ev = EVENTS[G.month];
  if (ev) {
    let lines = [];
    if (ev.cats) {
      G.players.forEach((p, i) => {
        let sum = 0;
        mine(i).filter(q => ev.cats.includes(q.cat) && (ev.area !== 'noto' || inNoto(nodes[q.st])) && Math.random() < (ev.p ?? 1)).forEach(q => { sum += q.price * q.rate / 100 * ev.rate; });
        sum = round10(sum);
        if (sum > 0) { p.money += sum; lines.push(`${plain(i)} +${fmt(sum)}`); }
      });
    }
    render(); jingle('event');
    await cutin({ tone: ev.snow ? 'snow' : 'gold', artHTML: art(ev.art, '🎐'), title: `${G.month}月　${ev.title}`, body: ev.body + (ev.cats ? `<br>${lines.join('　') || '対象の物件を持っている人はいなかった'}` : ''), ms: 2300 });
  }
  if (G.imp >= 0) {
    G.impAge++;
    if (G.impKind === 'normal' && G.impAge >= RULE.IMP.evolveAfter && Math.random() < RULE.IMP.evolveP) {
      const ks = Object.keys(IMP_KINDS).filter(k => IMP_KINDS[k].w), tot = ks.reduce((a, k) => a + IMP_KINDS[k].w, 0);
      let r = Math.random() * tot, k = ks[0];
      for (const x of ks) { if ((r -= IMP_KINDS[x].w) < 0) { k = x; break; } }
      if (G.forceKind) k = G.forceKind;
      if (G.follow) board.focusImp(9);
      G.impKind = k; G.impStrong = IMP_KINDS[k].months; render(); jingle(IMP_KINDS[k].strong ? 'storm' : 'impAppear');
      await wait(1700);   // 盤面で変身するところを見せる
      await cutin({ tone: IMP_KINDS[k].strong ? 'storm' : 'snow', artHTML: impArt(), title: `ふぶき小僧が${impName()}に変身！`, body: `${plain(G.imp)}に付いたまま、${IMP_KINDS[k].intro}（${IMP_KINDS[k].months}か月）` });
    } else if (G.impKind !== 'normal' && --G.impStrong <= 0) {
      if (G.follow) board.track(G.imp, 13);
      const was = impName();
      G.impKind = 'normal'; G.impAge = 0; render(); await wait(1000);
      await cutin({ tone: 'snow', artHTML: art('imp', '⛄'), title: `${was}がもとにもどった`, body: 'もとのふぶき小僧にもどった' });
    }
  }
  await tennyo();
}
// ---------- 神様 ----------
const godArt = (k, e) => art(ART[k] ? k : null, e);
// 雪見の福の神：冬のマイナス駅で低い確率で出て、マイナスを打ち消し、8月のプラス駅の何倍ものお金をくれる
async function fukunokami(p) {
  const i = idx(p), m = slotAmount('plus', 8) * (RULE.GODS.fukuMin + rnd(RULE.GODS.fukuMax - RULE.GODS.fukuMin + 1));
  jingle('lucky');
  await cutin({ tone: 'gold', artHTML: godArt('godFuku', '🎍'), title: '雪見の福の神があらわれた！', body: `${plain(i)}のマイナスを打ち消して、福をさずけてくれる`, ms: 1800 });
  await slot({ title: '雪見の福の神のおくりもの', value: m, tone: 'gold', artHTML: godArt('godFuku', '🎍') });
  p.money += m; board.fx(p.pos, '+' + fmt(m), 'plus'); log(`🎍雪見の福の神が${pname(i)}に${fmt(m)}さずけた`);
}
// 天女さま：最後の年の7月・8月に、総資産が最下位の人のところへ一度だけ。持ち金を0円にして（借金も消える）、カードを3〜5枚くれる
async function tennyo() {
  if (G.tennyo || G.year < G.years || G.players.length < 2) return;
  const pr = RULE.GODS.tennyo[G.month];
  if (!pr || Math.random() >= pr) return;
  G.tennyo = true;
  const i = G.players.map((_, j) => j).sort((a, b) => assets(a) - assets(b))[0], p = G.players[i], was = p.money;
  if (G.follow) board.track(i, 13);
  jingle('lucky');
  await cutin({ tone: 'gold', artHTML: godArt('godTennyo', '🪽'), title: '天女さまがおりてきた！', body: `いちばん苦しんでいる ${plain(i)} に、運命のいたずらを`, ms: 1800 });
  p.money = 0; render();
  board.fx(p.pos, '0円', was < 0 ? 'plus' : 'minus');
  log(`🪽天女さまが${pname(i)}の持ち金を0円にした（前は${fmt(was)}）`);
  const n = Math.min(RULE.GODS.tennyoCards[0] + rnd(RULE.GODS.tennyoCards[1] - RULE.GODS.tennyoCards[0] + 1), RULE.MAX_CARDS - p.cards.length);
  const pool = Object.keys(CARDS).filter(id => CARDS[id].shop !== false && CARDS[id].kind !== 'junk' && CARDS[id].tier >= 1);
  await cutin({ tone: 'gold', artHTML: godArt('godTennyo', '🪽'), title: '天女さま', body: `${plain(i)}の持ち金が0円になった${was < 0 ? `（${fmt(-was)}の借金が消えた！）` : `（${fmt(was)}が消えた…）`}${n > 0 ? `<br>おまけにカードを${n}枚くれた` : ''}` });
  for (let k = 0; k < n; k++) await giveCard(p, pick(pool), true);
}
function snowbound(p) { return season() === '冬' && snowZone(nodes[p.pos]) && Math.random() < RULE.SNOWBOUND_P; }

// ---------- 決算・資産・物件一覧 ----------
async function settle() {
  const gains = G.players.map((p, i) => income(i)), before = G.players.map(p => p.money);
  const info = G.players.map((_, i) => { const sts = [...new Set(mine(i).map(q => q.st))]; return { n: mine(i).length, mono: sts.filter(st => propsAt[st].every(q => q.owner === i)).length }; });
  const prevRank = G.rankHist?.at(-1);
  board.setSeason('春');
  // 1. 決算の扉絵：鼓門の夕景に金箔が舞う
  Audio.bgm('kessan'); SFX.cymbal();
  stageOpen('kessan', KS_BG + '<div class="ks-shade"></div>' + confetti('gold', 42) + `<div class="ks-title"><small>${G.year}年目</small><b>決算</b><span>3月末　年度の締め</span></div>`);
  await stageWait(autoStage() ? 1300 : 2600);
  // 2. 収益の発表（ひとりずつ）
  G.players.forEach((p, i) => { p.money += gains[i]; });
  log(`📊${G.year}年目の決算：` + G.players.map((_, i) => `${pname(i)} +${fmt(gains[i])}`).join('、'));
  stageOpen('ks-board', KS_BG + confetti('gold', 16) + `<div class="ks-panel"><h2><small>${G.year}年目</small>収益の発表</h2>
    <p class="ks-note">物件の収益（価格×収益率）が入る。独占している駅は${RULE.MONO_MULT}倍</p>
    <ul class="ks-rows">${G.players.map((p, i) => `<li style="--pc:${p.color}" data-row="${i}">${avatar(i, 44)}<div class="ks-who"><b>${esc(p.name)}</b>
      <small>物件 ${info[i].n}件${info[i].mono ? `・独占 ${info[i].mono}駅` : ''}</small></div>
      <div class="ks-inc" data-inc="${i}">+${fmt(0)}</div><div class="ks-tot">所持金 <span data-tot="${i}">${fmt(before[i])}</span></div></li>`).join('')}</ul>
    <p class="stage-next" hidden>タップで順位の発表へ</p></div>`);
  let sq = sequence();
  for (let i = 0; i < G.players.length; i++) {
    const row = $(`#stage [data-row="${i}"]`); row.classList.add('show');
    await sq.pause(250);
    countTo($(`#stage [data-inc="${i}"]`), 0, gains[i], 900, sq, '+'); countTo($(`#stage [data-tot="${i}"]`), before[i], G.players[i].money, 900, sq);
    if (!sq.skip) SFX.coin();
    await sq.pause(1000);
    if (gains[i] === Math.max(...gains) && gains[i] > 0) row.classList.add('top');
  }
  sq.done(); $('#stage .stage-next').hidden = autoStage();
  await stageWait(autoStage() ? 1200 : null);
  // 3. 総資産の順位発表（下の順位から）
  const order = G.players.map((_, i) => i).sort((a, b) => assets(b) - assets(a)), max = Math.max(1, ...order.map(i => Math.max(0, assets(i))));
  G.rankHist = [...(G.rankHist || []), order];
  const move = i => { if (!prevRank) return ''; const d = prevRank.indexOf(i) - order.indexOf(i); return d > 0 ? `<em class="up">▲${d}</em>` : d < 0 ? `<em class="down">▼${-d}</em>` : '<em class="keep">→</em>'; };
  stageOpen('ks-board', KS_BG + `<div class="ks-panel"><h2><small>${G.year}年目</small>総資産の順位</h2>
    <ol class="ks-rank">${order.map((i, r) => { const p = G.players[i], a = assets(i); return `<li style="--pc:${p.color}" data-rank="${r}"><span class="ks-no">${r + 1}<small>位</small></span>${avatar(i, 40)}
      <div class="ks-bar"><b>${esc(p.name)}${move(i)}</b><span class="track"><i style="--w:${Math.max(0, a) / max * 100}%"></i></span></div><span class="ks-val">${fmt(a)}</span></li>`; }).join('')}</ol>
    ${chartSVG() ? `<div class="ks-chart" hidden><h3>総資産の移り変わり</h3>${chartSVG()}</div>` : ''}
    <p class="stage-next" hidden>${G.year >= G.years ? 'タップで最終結果へ' : 'タップで次の年へ'}</p></div>`);
  sq = sequence();
  for (let r = order.length - 1; r >= 0; r--) {
    await sq.pause(r === 0 ? 900 : 550);
    $(`#stage [data-rank="${r}"]`).classList.add('show');
    if (!sq.skip) r === 0 ? jingle('lucky') : SFX.pop();
  }
  sq.done(); const chart = $('#stage .ks-chart'); if (chart) chart.hidden = false; $('#stage .stage-next').hidden = autoStage();
  await stageWait(autoStage() ? 1400 : null);
  stageClose();
  // カード駅が上位に変わる
  let up = 0;
  nodes.forEach(n => { if (n.type === 'card' && n.lv < 2 && Math.random() < RULE.CARD_UPGRADE_P) { n.lv++; up++; } });
  if (up) { board.layoutSquares(); toast(`🃏 カード駅のうち${up}か所が上位の駅に変わった`); }
  render();
}
function chartSVG() {
  const h = G.hist, w = 520, ht = 200, pad = 28;
  if (h.length < 2) return '';
  const all = h.flat(), lo = Math.min(0, ...all), hi = Math.max(1, ...all);
  const X = k => pad + k / (h.length - 1) * (w - pad * 2), Y = v => ht - pad - (v - lo) / (hi - lo) * (ht - pad * 2);
  const lines = G.players.map((p, i) => `<polyline points="${h.map((r, k) => X(k) + ',' + Y(r[i])).join(' ')}" fill="none" stroke="${p.color}" stroke-width="3" stroke-linejoin="round"/>`).join('');
  const zero = lo < 0 ? `<line x1="${pad}" x2="${w - pad}" y1="${Y(0)}" y2="${Y(0)}" stroke="#ccc" stroke-dasharray="4 4"/>` : '';
  return `<svg class="chart" viewBox="0 0 ${w} ${ht}" role="img" aria-label="総資産の移り変わり">${zero}${lines}
    <text x="${pad}" y="${ht - 8}">スタート</text><text x="${w - pad}" y="${ht - 8}" text-anchor="end">いま</text><text x="${pad}" y="16">${fmt(hi)}</text></svg>`;
}
function assetView(title = '資産くらべ') {
  const order = G.players.map((_, i) => i).sort((a, b) => assets(b) - assets(a)), max = Math.max(1, ...order.map(i => Math.max(assets(i), 0)));
  const html = mHead(title, '総資産 ＝ 所持金 ＋ 持っている物件の価格の合計', art('evMono', '🏆'), 'var(--kin)')
    + `<div class="bars">${order.map((i, r) => { const p = G.players[i], pv = assets(i) - p.money; return `<div class="barrow"><span>${r + 1}位 ${pname(i)}</span>
      <span class="track"><span class="fill" style="width:${Math.max(0, p.money) / max * 100}%;background:${p.color}"></span><span class="fill pv" style="width:${pv / max * 100}%;background:${p.color}"></span>
      <span class="val">${fmt(assets(i))}</span></span><small>所持金 ${fmt(p.money)}・物件 ${fmt(pv)}（${mine(i).length}件）・年収益 ${fmt(income(i))}</small></div>`; }).join('')}</div>
      <h3>総資産の移り変わり</h3>${chartSVG() || '<p class="chart-empty">決算（3月）のたびに、ここに線がのびていく</p>'}`;
  return modal(html, [['閉じる', 0, 'primary']], null, 0);
}
// 会社情報
function companyView(i) {
  const p = G.players[i], my = mine(i), order = G.players.map((_, k) => k).sort((a, b) => assets(b) - assets(a));
  const sts = [...new Set(my.map(q => q.st))].sort((a, b) => nodes[a].gy - nodes[b].gy);
  const monoN = sts.filter(st => propsAt[st].every(q => q.owner === i)).length;
  const rows = sts.map(st => { const ps = propsAt[st], hold = ps.filter(q => q.owner === i), mono = hold.length === ps.length;
    const inc = hold.reduce((a, q) => a + q.price * q.rate / 100, 0) * (mono ? RULE.MONO_MULT : 1);
    return `<tr><th>${nodes[st].name}${mono ? ' <span class="mono-tag">独占</span>' : ''}</th><td>${hold.map(q => catChip(q.cat) + q.name).join('<br>')}</td><td class="r">${hold.length}/${ps.length}</td><td class="r">${fmt(inc)}</td></tr>`; }).join('');
  const tabs = `<div class="seg small">${G.players.map((q, k) => `<button role="radio" aria-checked="${k === i}" data-co="${k}">${esc(q.name)}</button>`).join('')}</div>`;
  const html = mHead(`${esc(p.name)}の会社情報`, `${order.indexOf(i) + 1}位・いま ${sqName(nodes[p.pos])}・目的地まで ${G.dist[p.pos]}マス`, avatar(i, 64), p.color)
    + tabs + `<dl class="co-stats"><div><dt>総資産</dt><dd>${fmt(assets(i))}</dd></div><div><dt>持ち金</dt><dd class="${p.money < 0 ? 'debt' : ''}">${fmt(p.money)}</dd></div>
      <div><dt>物件</dt><dd>${my.length}件・${fmt(assets(i) - p.money)}</dd></div><div><dt>独占</dt><dd>${monoN}駅</dd></div>
      <div><dt>次の決算の収益</dt><dd>${fmt(income(i))}</dd></div><div><dt>カード</dt><dd>${p.cards.length}/${RULE.MAX_CARDS}枚</dd></div></dl>`
    + (p.cards.length ? `<p class="co-cards">${p.cards.map(c => esc(CARDS[c.id].name) + fuelPips(c)).join('・')}</p>` : '')
    + `<h3>持っている物件</h3>` + (rows ? `<table class="plist"><thead><tr><th>駅</th><th>物件</th><th>件数</th><th>年収益</th></tr></thead><tbody>${rows}</tbody></table>` : '<p>まだ物件を持っていない</p>');
  return modal(html, [['位置を見る', 'pos'], ['閉じる', 0, 'primary']], (b, close) => b.querySelectorAll('[data-co]').forEach(x => { x.onclick = () => close('co' + x.dataset.co); }), 0)
    .then(v => { if (v === 'pos') board.focusNode(p.pos, TD()); else if (String(v).startsWith('co')) return companyView(+String(v).slice(2)); });
}
// 音の設定（BGM と効果音を別々に。動かすとその場で聞ける）
const VOLS = [['off', 0], ['小', .3], ['中', .6], ['大', 1]];
function soundHTML(rows) {
  const c = Audio.conf, near = v => VOLS.reduce((b, x) => Math.abs(x[1] - v) < Math.abs(b[1] - v) ? x : b)[1];
  const on = `<div class="seg" data-snd="on">${[['出す', true], ['消す', false]].map(([l, v]) => `<button role="radio" aria-checked="${v === c.on}" data-v="${v}">${l}</button>`).join('')}</div>`;
  const vol = k => `<div class="seg small" data-snd="${k}">${VOLS.map(([l, v]) => `<button role="radio" aria-checked="${v === near(c[k])}" data-v="${v}">${l === 'off' ? 'なし' : l}</button>`).join('')}</div>`;
  if (rows) return `<span>音</span>${on}<span>BGM・ジングル</span>${vol('bgm')}<span>効果音</span>${vol('sfx')}`;   // 設定の表の中
  return `<h3>音</h3>${on}<div class="vol-row"><span>BGM・ジングル</span>${vol('bgm')}</div><div class="vol-row"><span>効果音</span>${vol('sfx')}</div>`;
}
function bindSound(b) {
  b.querySelectorAll('[data-snd] button').forEach(x => { x.onclick = () => {
    const k = x.parentElement.dataset.snd, v = k === 'on' ? x.dataset.v === 'true' : +x.dataset.v;
    x.parentElement.querySelectorAll('button').forEach(y => y.setAttribute('aria-checked', y === x));
    Audio.set(k, v); if (k === 'sfx' || k === 'on') SFX.coin();
    document.querySelectorAll('#snd, #sndTitle').forEach(btn => setPressed(btn, Audio.conf.on));
  }; });
}
// ゲーム中の設定
function settingsView() {
  let sp = SPEED, yr = G.years;
  const opts = [['ゆっくり', 1.4], ['ふつう', 1], ['はやい', 0.55], ['さいそく', 0.25]], yrs = [1, 3, 5, 10, 20].filter(y => y >= G.year);
  return modal(mHead('設定', 'ゲームの途中でも変えられる', '⚙', 'var(--kon)')
    + `<div class="cfg-rows"><span>演出のスピード</span><div class="seg" id="cfgSp">${opts.map(([l, v]) => `<button role="radio" aria-checked="${v === sp}" data-sp="${v}">${l}</button>`).join('')}</div>
      <span>終了年数<small>（いま${G.year}年目）</small></span><div class="seg" id="cfgYr">${yrs.map(y => `<button role="radio" aria-checked="${y === yr}" data-yr="${y}">${y}年</button>`).join('')}</div>
      <i class="sep"></i><span>画質</span><div class="seg" data-now="q">${[['高', 'high'], ['中', 'mid'], ['低', 'low']].map(([l, v]) => `<button role="radio" aria-checked="${v === board.quality()}" data-v="${v}">${l}</button>`).join('')}</div>
      <span>手番の人を追う</span><div class="seg" data-now="f">${[['する', true], ['しない', false]].map(([l, v]) => `<button role="radio" aria-checked="${v === G.follow}" data-v="${v}">${l}</button>`).join('')}</div>
      ${soundHTML(true)}</div><p class="vol-note">線より下はえらぶとすぐ変わる（「やめる」でももどらない）</p>`,
  [['やめる', false], ['変える', true, 'primary']], b => {
    bindSound(b);
    b.querySelectorAll('[data-now] button').forEach(x => { x.onclick = () => {
      if (x.parentElement.dataset.now === 'q') { board.setQuality(x.dataset.v); store.set('quality', x.dataset.v); } else setFollow(x.dataset.v === 'true');
      x.parentElement.querySelectorAll('button').forEach(y => y.setAttribute('aria-checked', y === x));
    }; });
    b.querySelectorAll('[data-sp]').forEach(x => { x.onclick = () => { sp = +x.dataset.sp; b.querySelectorAll('[data-sp]').forEach(y => y.setAttribute('aria-checked', y === x)); }; });
    b.querySelectorAll('[data-yr]').forEach(x => { x.onclick = () => { yr = +x.dataset.yr; b.querySelectorAll('[data-yr]').forEach(y => y.setAttribute('aria-checked', y === x)); }; });
  }, false, 'wide').then(ok => {
    if (!ok) return;
    SPEED = sp; cfg.speed = sp; if (yr !== G.years) { G.years = yr; log(`⚙終了年数を${yr}年に変えた`); }
    store.set('setup', cfg); render(); toast('設定を変えた');
  });
}
function propList() {
  let filter = 'all';
  return modal('', [['閉じる', 0, 'primary']], body => {
    const draw = () => {
      const me = G.cur;
      const rows = STATION_IDS.slice().sort((a, b) => nodes[a].gy - nodes[b].gy).map(st => {
        let ps = props.filter(q => q.st === st);
        if (filter === 'mine') ps = ps.filter(q => q.owner === me);
        if (filter === 'free') ps = ps.filter(q => q.owner < 0);
        if (!ps.length) return '';
        return `<tr><th rowspan="${ps.length}">${nodes[st].name}${nodes[st].refuel ? ' ⛽' : ''}</th>${ps.map((q, k) => `${k ? '<tr>' : ''}<td>${catChip(q.cat)}${q.name}</td><td class="r">${fmt(q.price)}</td><td class="r">${q.rate}%</td>
          <td>${q.owner >= 0 ? `<span class="owner" style="background:${G.players[q.owner].color}">${esc(G.players[q.owner].name)}</span>` : ''}</td></tr>`).join('')}`;
      }).join('');
      body.innerHTML = mHead('物件一覧', '北から南の順。駅名をクリックすると盤面で見られる', '📋', 'var(--kon)')
        + `<div class="seg small" id="pf">${[['all', '全部'], ['mine', `${esc(G.players[me].name)}の物件`], ['free', '売り出し中']].map(([v, l]) => `<button role="radio" aria-checked="${v === filter}" data-f="${v}">${l}</button>`).join('')}</div>
        <table class="plist"><thead><tr><th>駅</th><th>物件</th><th>価格</th><th>収益率</th><th>持ち主</th></tr></thead><tbody>${rows || '<tr><td colspan="5">なし</td></tr>'}</tbody></table>`;
      body.querySelectorAll('[data-f]').forEach(b => { b.onclick = () => { filter = b.dataset.f; draw(); }; });
    };
    draw();
  }, 0);
}
async function finish() {
  const rank = G.players.map((_, i) => i).sort((a, b) => assets(b) - assets(a));
  G.finished = true; store.set('save', null); Audio.bgm('final');
  // 最終結果の発表：下の順位からひとりずつ、総資産が回って止まる
  stageOpen('final', `<div class="fn-panel"><p class="fn-kicker">${G.years}年間の旅が終わった</p><h2>最終結果の発表</h2>
    <ol class="fn-list">${rank.map((i, r) => `<li style="--pc:${G.players[i].color}" data-fn="${r}"><span class="fn-no">${r + 1}<small>位</small></span>${avatar(i, 52)}
      <b>${esc(G.players[i].name)}</b><span class="fn-val" data-v="${r}">？？？</span></li>`).join('')}</ol><p class="stage-next" hidden>タップで表彰式へ</p></div>`);
  const sq = sequence();
  await sq.pause(900);
  for (let r = rank.length - 1; r >= 0; r--) {
    const li = $(`#stage [data-fn="${r}"]`), v = li.querySelector('.fn-val');
    li.classList.add('show');
    if (!sq.skip) {   // ドラムロール
      const t0 = performance.now();
      while (performance.now() - t0 < (r === 0 ? 1600 : 900) * speedNow() && !sq.skip) { v.textContent = fmt(round10(Math.random() * assets(rank[0]) * 1.2)); SFX.roll(); await sleep(60); }
    }
    v.textContent = fmt(assets(rank[r]));
    if (r === 0) { li.classList.add('win'); $('#stage').insertAdjacentHTML('afterbegin', confetti('paper', 60)); SFX.cymbal(); jingle('win'); }
    else if (!sq.skip) { SFX.cymbal(); }
    await sq.pause(r === 1 ? 900 : 500);
  }
  sq.done(); $('#stage .stage-next').hidden = autoStage();
  await stageWait(autoStage() ? 2500 : null);
  stageClose();
  const pod = [rank[1], rank[0], rank[2]].map(i => i === undefined ? '' : `<div class="stand">${avatar(i, 56)}<div class="nm">${esc(G.players[i].name)}</div>
    <small>${fmt(assets(i))}</small><div class="blk" style="background:${G.players[i].color};height:${[70, 110, 50][[rank[1], rank[0], rank[2]].indexOf(i)]}px">${rank.indexOf(i) + 1}</div></div>`).join('');
  const rest = rank.slice(3).map(i => `<p>4位 ${pname(i)} ${fmt(assets(i))}</p>`).join('');
  const html = mHead('ゲーム終了', `${G.years}年目の決算が終わった。総資産で一番の ${esc(G.players[rank[0]].name)} の優勝！`, art('evMono', '🏆'), 'var(--kin)')
    + `<div class="podium">${pod}</div>${rest}<h3>総資産の移り変わり</h3>${chartSVG()}`;
  const v = await modal(html, [['盤面を見る', 'map', 'ghost'], ['もう一度あそぶ', 'again', 'primary']]);
  if (v === 'again') return location.reload();
  dock(`<div class="dock-head"><span class="who">ゲーム終了<small>優勝 ${esc(G.players[rank[0]].name)}社長</small></span></div><ul class="cmd"><li><button class="on" id="again"><span class="cur"></span>もう一度あそぶ</button></li><li><button id="res"><span class="cur"></span>結果を見る</button></li></ul>`);
  $('#again').onclick = () => location.reload();
  $('#res').onclick = () => modal(html, [['閉じる', 0, 'primary']], null, 0);
}

// ---------- 1手番・1か月・1年の流れ ----------
async function turn(p) {
  const i = idx(p);
  render(); board.setCurrent(i); if (G.follow) board.track(i, TD()); fieldMusic();
  log(`── ${G.month}月 ${pname(i)}の番 ──`);
  if (G.players.filter(q => !q.cpu).length > 1 && !p.cpu) toast(`${esc(p.name)}の番`);
  await devilDrain(p);
  if (snowbound(p)) {
    SFX.wind();
    await cutin({ tone: 'snow', artHTML: art('evRed', '❄'), title: '豪雪で列車が動かない', body: `${plain(i)}は今月は進めない` });
  } else {
    if (p.cpu) await cpuTurn(p); else await humanTurn(p);
    await land(p);
    board.setVehicle(i, null);
  }
  if (G.imp === i) await mischief(p);
  await shortfall(p);
  if (p.fx.slow > 0) p.fx.slow--;
  if (p.fx.low > 0) p.fx.low--;
}
// 厄介者に押し付けられたカード：持っている間、毎月お金を取られ、決まった月数で消える
async function devilDrain(p) {
  const bad = p.cards.filter(c => CARDS[c.id].drain);
  if (!bad.length) return;
  const i = idx(p), take = bad.reduce((a, c) => a + CARDS[c.id].drain, 0), gone = [];
  bad.forEach(c => { c.left = (c.left ?? CARDS[c.id].months) - 1; if (c.left <= 0) { p.cards.splice(p.cards.indexOf(c), 1); gone.push(CARDS[c.id].name); } });
  p.money -= take; board.fx(p.pos, '-' + fmt(take), 'minus'); SFX.lose(); render();
  log(`🥾${pname(i)}はいらないカードに${fmt(take)}取られた`);
  await cutin({ tone: 'storm', artHTML: cardIcon(bad[0].id), title: 'いらないカード', body: `${plain(i)}は${[...new Set(bad.map(c => CARDS[c.id].name))].join('と')}に<b class="hl">${fmt(take)}</b>取られた${gone.length ? `<br>${gone.join('・')}は消えた` : ''}`, ms: 1600 });
}
const SAVE_V = 3;   // 盤面（マスの並び）が変わったら上げる。古いセーブは「つづきから」に出さない
// オートセーブ（毎月）。月のはじめの状態を保存し、つづきはその月から
const SAVE_KEYS = ['cands', 'destPools', 'mode', 'rankHist', 'cur', 'year', 'month', 'years', 'dest', 'from', 'bonus', 'imp', 'impKind', 'impAge', 'impStrong', 'drops', 'tennyo', 'hist', 'cpuLv'];
let saveWarned = false;
function autosave() {
  const ok = store.set('save', { v: SAVE_V, at: Date.now(), speed: SPEED, g: Object.fromEntries(SAVE_KEYS.map(k => [k, G[k]])),
    players: G.players.map(({ shown, ...p }) => p), owners: props.map(q => q.owner), cardLv: nodes.map(n => n.type === 'card' ? n.lv : 0) });
  if (!ok && !saveWarned) { saveWarned = true; toast('この端末に保存できなかった（「つづきから」は使えない）'); }
}
// つづきから遊べる形かを確かめて返す。欠けている・こわれているセーブは null（消さずに置いておき、新しく始めたら上書きされる）
function loadSave() {
  const sv = store.get('save', null), num = Number.isFinite;
  if (sv?.v !== SAVE_V) return null;
  try {
    const g = sv.g, n = sv.players.length;
    const ok = n >= 2 && n <= 4 && num(sv.speed) && ['year', 'month', 'years', 'cur', 'bonus'].every(k => num(g[k])) && g.month >= 1 && g.month <= 12 && g.cur >= 0 && g.cur < n
      && nodes[g.dest] && g.imp >= -1 && g.imp < n && Array.isArray(g.hist)
      && sv.players.every(p => typeof p.name === 'string' && num(p.money) && nodes[p.pos] && p.fx && Array.isArray(p.cards) && p.cards.every(c => CARDS[c.id]))
      && sv.owners.length === props.length && sv.owners.every(o => Number.isInteger(o) && o >= -1 && o < n) && sv.cardLv.length === nodes.length;
    return ok ? sv : null;
  } catch { return null; }
}
async function loop() {
  for (;;) {
    if (G.cur === 0) { autosave(); await monthStart(); }
    await turn(G.players[G.cur]);
    if (++G.cur < G.players.length) continue;
    G.cur = 0;
    G.hist.push(G.players.map((_, i) => assets(i)));
    if (G.month === 3) {
      dock('');
      await settle();
      if (++G.year > G.years) return finish();
      G.month = 4; await newYearScene(); continue;
    }
    G.month = G.month % 12 + 1;
  }
}

// ---------- 操作の共通処理 ----------
// 窓の中のボタンを矢印キーでえらぶ（決めるのは Enter・Space）。まだどれもえらんでいないときの Enter は、最初のボタンをえらぶだけ
function modalMove(e) {
  const inBody = $('#modalBody').querySelector('button:not(:disabled)'), at = document.activeElement;
  const d = ['ArrowDown', 'ArrowRight'].includes(e.key) ? 1 : ['ArrowUp', 'ArrowLeft'].includes(e.key) ? -1 : 0;
  const start = !at?.matches('#modal button') && (e.key === 'Enter' || e.code === 'Space');
  if (!inBody || (!d && !start)) return;
  e.preventDefault();
  const list = [...document.querySelectorAll('#modal button:not(:disabled)')], k = list.indexOf(at);
  const b = list[k < 0 ? (d < 0 ? list.length - 1 : 0) : (k + d + list.length) % list.length];
  b.focus({ preventScroll: true }); b.scrollIntoView({ block: 'nearest' }); SFX.ui();
}
document.addEventListener('keydown', e => {
  if (e.target.matches('input, select, textarea')) return;
  if (!$('#modal').hidden) { if (G.modalKey?.(e)) return; if (e.key === 'Escape') G.modalEsc?.(); else modalMove(e); return; }
  if (!$('#stage').hidden && (e.key === 'Enter' || e.code === 'Space')) { e.preventDefault(); G.stageKey?.(); return; }
  for (const id of ['#cutin', '#slot']) if (!$(id).hidden && (e.key === 'Enter' || e.code === 'Space')) { e.preventDefault(); $(id).click(); return; }
  if (e.target.matches('button') && (e.key === 'Enter' || e.code === 'Space') && !G.choosing) return;
  G.onKey?.(e);
});
const setPressed = (btn, on) => btn.setAttribute('aria-pressed', on);
const setFollow = on => { G.follow = on; if (on) board.track(G.cur, TD()); };
function bindTools() {
  // マウス・指で押したあとはボタンから離れる（残っていると、次の Space がサイコロでなくそのボタンに効いてしまう）
  $('#guide').addEventListener('click', e => { if (e.detail) document.activeElement?.blur(); }, true);
  $('#zIn').onclick = () => board.zoom(1 / 1.3);
  $('#zOut').onclick = () => board.zoom(1.3);
  $('#zFit').onclick = () => board.fitAll();
  $('#ff').onclick = () => { G.ff = !G.ff; setPressed($('#ff'), G.ff); };
  $('#yen').onclick = () => { G.yen = !G.yen; setPressed($('#yen'), G.yen); buyMarks(); if (G.yen) toast(`￥＝${esc(viewer().name)}が買える物件のある駅。回る￥は全部買えば独占`); };
  // ほかの画面（買い物など）を開いているときは重ねない
  $('#co').onclick = () => { if ($('#modal').hidden) companyView(idx(viewer())); };
  $('#cfg').onclick = () => { if ($('#modal').hidden) settingsView(); };
  setPressed($('#snd'), Audio.conf.on);
  $('#snd').onclick = () => { Audio.set('on', !Audio.conf.on); setPressed($('#snd'), Audio.conf.on); toast(Audio.conf.on ? '♪ 音を出す' : '音を消した'); };
  $('#help').onclick = () => modal(mHead('あそびかた', 'いしかわ鉄道すごろく', '📖', 'var(--kusa)') + `<div class="rules">${$('#rulesTpl').innerHTML}</div>`, [['閉じる', 0, 'primary']], null, 0, 'wide');
  $('#destBox').onclick = () => board.focusNode(G.dest, 16);
  $('#rank').onclick = () => { if ($('#modal').hidden) assetView('いまの順位'); };
  $('#feedToggle').onclick = () => { const o = $('#feed').classList.toggle('open'); $('#feedToggle').setAttribute('aria-expanded', o); };
  // 下の案内のキー
  const KEYS = { z: '#ff', l: '#feedToggle', b: '#snd', o: '#cfg', h: '#help', r: '#rank', '-': '#zOut', '+': '#zIn', '=': '#zIn', m: '#zFit', y: '#yen', i: '#co' };
  document.addEventListener('keydown', e => {
    if (e.target.matches('input, select, textarea') || !$('#modal').hidden || !$('#stage').hidden || e.metaKey || e.ctrlKey) return;
    if (e.key === 'f') { setFollow(!G.follow); toast(G.follow ? '手番の人を追いかける' : '追いかけるのをやめた'); return; }
    const b = KEYS[e.key]; if (b) { e.preventDefault(); $(b).click(); }
  });
}
// 遅い端末では自動で画質を下げる
function autoQuality() {
  if (store.get('quality', null)) return;
  let n = 0;
  const t = setInterval(() => {
    if (++n > 6) return clearInterval(t);
    // 画面の更新が遅く、しかも描画に時間がかかっているときだけ下げる
    // （省電力モードなどで 30 回/秒に抑えられているだけなら下げない）
    const slow = board.fps < 27 || (board.fps < 45 && board.cost > 8);
    if (slow && board.quality() !== 'low') { board.setQuality(board.quality() === 'high' ? 'mid' : 'low'); }
  }, 2500);
}

// ---------- タイトル・設定画面 ----------
// 順に進む：タイトル（ボタンを押してね）→ 遊び方（ひとりで・みんなで）→ モード（いつもの・3年決戦）→ 年数 → 社長の登録 → 確認 → 出発
// 窓はゲーム中のコマンド窓と同じ見た目。↑↓でえらび、←→で値をかえ、Enterで決定、Escでもどる（マウス・タップでも同じ）
const DEF = { slots: [['あなた', 'human'], ['CPU加賀', 'cpu'], ['CPU能登', 'cpu'], ['プレイヤー4', 'none']], years: 3, speed: 1, cpuLv: 1, style: 'solo', mode: 'normal' };
const cfg = { ...DEF, ...store.get('setup', {}) };
const SPRINT = { years: 3, cards: ['kaga', 'nerai'] };   // 3年決戦：3年で決着。カードを多めに持ってスタート
const CPU_LV = [['よわい', 0], ['ふつう', 1], ['つよい', 2]];
const SPEEDS = [['ゆっくり', 1.4], ['ふつう', 1], ['はやい', 0.55], ['さいそく', 0.25]];
const TYPES = { human: '人間', cpu: 'CPU', none: 'なし' };
const TS = { screen: 'title', hist: [], sel: 0, items: [] };
function seg(box, opts, val, onChange) {
  box.innerHTML = opts.map(([label, v]) => `<button role="radio" aria-checked="${v === val}" data-v="${v}">${label}</button>`).join('');
  box.querySelectorAll('button').forEach(b => { b.onclick = () => { box.querySelectorAll('button').forEach(x => x.setAttribute('aria-checked', x === b)); onChange(opts.find(o => String(o[1]) === b.dataset.v)[1]); }; });
}
const tsItem = (key, label, desc = '', extra = '') => `<button class="ts-item" data-nav data-k="${key}" ${extra}><span class="cur"></span><span class="ts-il"><b>${label}</b>${desc ? `<small>${desc}</small>` : ''}</span></button>`;
const tsHead = (step, title, sub = '') => `<header class="ts-head"><span class="ts-step">${step}</span><h2>${title}</h2>${sub ? `<p>${sub}</p>` : ''}</header>`;
const cycle = (opts, v, d) => opts[(opts.findIndex(o => o[1] === v) + d + opts.length) % opts.length][1];
const saveSetup = () => store.set('setup', cfg);
// 社長の種類として選べるもの（ひとりで遊ぶときは、1人目だけが人間）
const typeOpts = i => cfg.style === 'solo' ? (i === 0 ? ['human'] : ['cpu', 'none']) : ['human', 'cpu', 'none'];
function fixSlots() {
  cfg.slots.forEach((sl, i) => { const ok = typeOpts(i); if (!ok.includes(sl[1])) sl[1] = ok[0]; });
  if (cfg.style === 'party' && cfg.slots.filter(sl => sl[1] === 'human').length < 2) cfg.slots[1][1] = 'human';
  if (cfg.style === 'solo' && cfg.slots.filter(sl => sl[1] !== 'none').length < 2) cfg.slots[1][1] = 'cpu';
}
const SCREENS = {
  style() {
    const sv = loadSave(), has = !!sv, broken = !sv && store.get('save', null)?.v === SAVE_V;
    const info = has ? `${sv.g.year}年目 ${sv.g.month}月・${sv.players.map(p => esc(p.name)).join('・')}（${new Date(sv.at).toLocaleString('ja-JP', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })}）` : broken ? 'セーブデータがこわれていて読めない' : 'セーブデータがない';
    return {
      html: tsHead('メニュー', 'どうやって遊ぶ？') + `<div class="ts-list">${tsItem('solo', 'ひとりで遊ぶ', 'CPUの社長と対戦する')}${tsItem('party', 'みんなで遊ぶ', '2〜4人で、この画面をかわりばんこに使う')}${tsItem('resume', 'つづきから', info, has ? '' : 'disabled')}${tsItem('rules', 'あそびかた', 'マスの種類とルール')}</div>`,
      act: k => {
        if (k === 'resume') return resume();
        if (k === 'rules') return tsGo('rules');
        cfg.style = k; fixSlots(); saveSetup(); tsGo('mode');
      },
      sel: has && cfg.style !== 'party' ? 0 : cfg.style === 'party' ? 1 : 0,
    };
  },
  mode() {
    return {
      html: tsHead('モード', 'どの遊び方にする？', cfg.style === 'solo' ? 'ひとりで遊ぶ' : 'みんなで遊ぶ') + `<div class="ts-list">${tsItem('normal', 'いつものすごろく', '年数を1〜100年から選ぶ。季節のできごとも全部起こる')}${tsItem('sprint', '3年決戦', `3年で決着。かが特急とねらい撃ち札を持ってスタート`)}</div>`,
      act: k => { cfg.mode = k; saveSetup(); if (k === 'sprint') { cfg.years = SPRINT.years; tsGo('players'); } else tsGo('years'); },
      sel: cfg.mode === 'sprint' ? 1 : 0,
    };
  },
  years() {
    const PRE = [1, 3, 5, 10, 20, 30, 50, 100];
    return {
      html: tsHead('年数', '何年遊ぶ？', '毎年3月に決算。最後の決算で総資産がいちばん多い社長の勝ち') + `
        <div class="ts-years" data-nav data-k="ok" tabindex="0" aria-label="年数">
          <button class="ts-yb" data-d="1" aria-label="1年ふやす">▲</button>
          <div class="ts-ynum"><b id="tsY">${cfg.years}</b><span>年</span></div>
          <button class="ts-yb" data-d="-1" aria-label="1年へらす">▼</button>
        </div>
        <div class="ts-pre">${PRE.map(n => `<button data-y="${n}">${n}年</button>`).join('')}</div>
        <div class="ts-list"><button class="ts-item ts-ok" id="tsYOk"><span class="cur"></span><span class="ts-il"><b>決定</b></span></button></div>`,
      bind: w => {
        const set = v => { cfg.years = Math.min(100, Math.max(1, v)); $('#tsY').textContent = cfg.years; w.querySelectorAll('.ts-pre button').forEach(b => b.classList.toggle('on', +b.dataset.y === cfg.years)); SFX.tick(); };
        w.querySelectorAll('.ts-yb').forEach(b => { b.onclick = e => { e.stopPropagation(); set(cfg.years + +b.dataset.d); }; });
        w.querySelectorAll('.ts-pre button').forEach(b => { b.onclick = () => set(+b.dataset.y); });
        set(cfg.years);
        const pk = w.querySelector('.ts-years'); pk.ud = d => set(cfg.years + d); pk.lr = d => set(cfg.years + d * 10);
        $('#tsYOk').onclick = () => { SFX.pop(); saveSetup(); tsGo('players'); };
      },
      act: () => { saveSetup(); tsGo('players'); },
      guide: '<span><kbd>↑</kbd><kbd>↓</kbd>1年</span><span><kbd>←</kbd><kbd>→</kbd>10年</span>', ownKeys: true,
    };
  },
  players() {
    fixSlots();
    const row = ([n, t], i) => `<div class="ts-row ${t === 'none' ? 'off' : ''}" data-nav data-k="row" data-i="${i}" tabindex="0">
      <span class="cur"></span><span class="ava" style="background:${COLORS[i]}">${img('train' + i) || i + 1}</span>
      <input value="${esc(n)}" maxlength="8" aria-label="${i + 1}人目の名前" tabindex="-1">
      <div class="seg small" role="radiogroup" aria-label="${i + 1}人目の種類"></div></div>`;
    return {
      html: tsHead('社長の登録', '社長をきめる', '名前はクリックするか、えらんでEnterで書きかえ') + `<div class="ts-rows">${cfg.slots.map(row).join('')}</div>
        <div class="ts-opt" data-nav data-k="lv" tabindex="0"><span class="cur"></span><b>CPUの強さ</b><div class="seg small" id="tsLv"></div></div>
        <div class="ts-opt" data-nav data-k="sp" tabindex="0"><span class="cur"></span><b>演出のスピード</b><div class="seg small" id="tsSp"></div></div>
        <p class="ts-err" id="tsErr" role="alert"></p>
        <div class="ts-list">${tsItem('ok', '決定')}</div>`,
      bind: w => {
        w.querySelectorAll('.ts-row').forEach(r => {
          const i = +r.dataset.i, inp = r.querySelector('input'), sg = r.querySelector('.seg');
          const setT = t => { cfg.slots[i][1] = t; r.classList.toggle('off', t === 'none'); draw(); saveSetup(); };
          const draw = () => seg(sg, typeOpts(i).map(t => [TYPES[t], t]), cfg.slots[i][1], setT);
          draw();
          r.lr = d => { const o = typeOpts(i); setT(o[(o.indexOf(cfg.slots[i][1]) + d + o.length) % o.length]); SFX.tick(); };
          r.enter = () => { inp.focus(); inp.select(); };
          inp.oninput = () => { cfg.slots[i][0] = inp.value; };
          inp.onchange = () => { cfg.slots[i][0] = inp.value.trim() || `P${i + 1}`; inp.value = cfg.slots[i][0]; saveSetup(); };
        });
        const lv = w.querySelector('[data-k="lv"]'), sp = w.querySelector('[data-k="sp"]');
        const drawLv = () => seg($('#tsLv'), CPU_LV, cfg.cpuLv, v => { cfg.cpuLv = v; saveSetup(); });
        const drawSp = () => seg($('#tsSp'), SPEEDS, cfg.speed, v => { cfg.speed = v; saveSetup(); });
        drawLv(); drawSp();
        lv.lr = d => { cfg.cpuLv = cycle(CPU_LV, cfg.cpuLv, d); drawLv(); saveSetup(); SFX.tick(); };
        sp.lr = d => { cfg.speed = cycle(SPEEDS, cfg.speed, d); drawSp(); saveSetup(); SFX.tick(); };
      },
      act: k => {
        if (k !== 'ok') return;
        const n = cfg.slots.filter(sl => sl[1] !== 'none').length;
        if (n < 2) { $('#tsErr').textContent = '2人以上で遊んでね（CPUでもOK）'; SFX.lose(); return; }
        saveSetup(); tsGo('confirm');
      },
      guide: '<span><kbd>←</kbd><kbd>→</kbd>かえる</span>', enter: '決定・名前を書く',
    };
  },
  confirm() {
    const ps = cfg.slots.map(([n, t], i) => ({ n, t, i })).filter(p => p.t !== 'none');
    return {
      html: tsHead('確認', 'この内容で出発する？') + `<dl class="ts-sum">
        <dt>モード</dt><dd>${cfg.mode === 'sprint' ? '3年決戦' : 'いつものすごろく'}（${cfg.style === 'solo' ? 'ひとりで' : 'みんなで'}）</dd>
        <dt>年数</dt><dd>${cfg.years}年（${byName[RULE.START_STATION] != null ? esc(RULE.START_STATION) + '駅から出発・' : ''}資本金 ${fmt(RULE.START_MONEY)}）</dd>
        <dt>社長</dt><dd class="ts-chips">${ps.map(p => `<span style="--c:${COLORS[p.i]}">${esc(p.n)}<small>${TYPES[p.t]}</small></span>`).join('')}</dd>
        ${ps.some(p => p.t === 'cpu') ? `<dt>CPU</dt><dd>${CPU_LV.find(o => o[1] === cfg.cpuLv)[0]}</dd>` : ''}
      </dl><div class="ts-list ts-go">${tsItem('go', '出発進行！')}${tsItem('back', 'もどる')}</div>`,
      act: k => { if (k === 'go') start(); else tsBack(); },
    };
  },
  rules() {
    return {
      html: tsHead('あそびかた', 'マスとルール') + `<div class="ts-rules rules" id="tsRules">${$('#rulesTpl').innerHTML}</div><div class="ts-list">${tsItem('back', 'もどる')}</div>`,
      bind: w => { w.querySelector('[data-k="back"]').ud = d => { $('#tsRules').scrollBy({ top: d * -80, behavior: 'smooth' }); }; },
      act: () => tsBack(),
      wide: true,
      guide: '<span><kbd>↑</kbd><kbd>↓</kbd>読む</span>', ownKeys: true,
    };
  },
};
function tsShow(name) {
  TS.screen = name; $('#setup').dataset.screen = name;
  const w = $('#tsWin');
  if (name === 'title') { w.hidden = true; $('#tsGuide').hidden = true; $('#tsPress').focus({ preventScroll: true }); return; }
  const sc = SCREENS[name]();
  w.hidden = false; w.className = 'ts-win' + (sc.wide ? ' wide' : ''); w.innerHTML = sc.html;
  w.style.animation = 'none'; void w.offsetWidth; w.style.animation = '';
  $('#tsGuide').hidden = false;
  $('#tsGuide').innerHTML = `${sc.ownKeys ? '' : '<span><kbd>↑</kbd><kbd>↓</kbd>えらぶ</span>'}${sc.guide || ''}<span><kbd>Enter</kbd>${sc.enter || '決定'}</span><button id="tsBack"><kbd>Esc</kbd>もどる</button>`;
  $('#tsBack').onclick = tsBack;
  sc.bind?.(w);
  TS.items = [...w.querySelectorAll('[data-nav]')].filter(x => !x.disabled);
  TS.act = sc.act;
  TS.items.forEach((x, k) => {
    x.onmouseenter = () => tsSel(k, false);
    if (x.matches('button.ts-item')) x.onclick = () => { tsSel(k, false); SFX.pop(); sc.act(x.dataset.k); };
    else x.addEventListener('click', e => { if (!e.target.closest('button, input')) tsSel(k); });
    x.addEventListener('focusin', () => tsSel(k, false));
  });
  tsSel(Math.min(sc.sel || 0, TS.items.length - 1));
}
function tsSel(k, focus = true) {
  if (!TS.items.length) return;
  TS.sel = (k + TS.items.length) % TS.items.length;
  TS.items.forEach((x, j) => x.classList.toggle('on', j === TS.sel));
  if (focus && document.activeElement?.tagName !== 'INPUT') TS.items[TS.sel].focus({ preventScroll: true });
}
const tsGo = name => { TS.hist.push(TS.screen); tsShow(name); };
const tsBack = () => { if (!TS.hist.length) return; SFX.tick(); tsShow(TS.hist.pop()); };
function tsPress() { if (TS.screen !== 'title') return; SFX.pop(); TS.hist = ['title']; tsShow('style'); }
function setupKey(e) {
  if ($('#setup').hidden || e.isComposing || e.keyCode === 229) return;
  const k = e.key;
  if (e.target.matches('input')) {   // 名前の書きかえ：Enter・Esc・↑↓で決めて、行えらびにもどる
    if (['Enter', 'Escape', 'ArrowUp', 'ArrowDown'].includes(k)) { e.preventDefault(); e.target.dispatchEvent(new Event('change')); e.target.blur(); const r = e.target.closest('[data-nav]'); r?.focus({ preventScroll: true }); if (k.startsWith('Arrow')) tsSel(TS.sel + (k === 'ArrowUp' ? -1 : 1)); }
    return;
  }
  if (TS.screen === 'title') { if (k === 'Enter' || k === ' ') { e.preventDefault(); tsPress(); } return; }
  const it = TS.items[TS.sel];
  if (k === 'ArrowUp' || k === 'ArrowDown') { e.preventDefault(); const d = k === 'ArrowUp' ? 1 : -1; if (it?.ud) it.ud(d); else { tsSel(TS.sel - d); SFX.tick(); } }
  else if (k === 'ArrowLeft' || k === 'ArrowRight') { if (it?.lr) { e.preventDefault(); it.lr(k === 'ArrowLeft' ? -1 : 1); } }
  else if (k === 'Enter' || k === ' ') {
    e.preventDefault(); if (!it) return;
    if (it.enter) it.enter(); else if (it.matches('button.ts-item')) it.click(); else { SFX.pop(); TS.act(it.dataset.k); }
  } else if (k === 'Escape' || k === 'Backspace') { e.preventDefault(); tsBack(); }
}
function setupScreen() {
  if (ART.title) $('#heroArt').innerHTML = img('title');
  Audio.bgm('title');   // 最初にどこかを押したときに鳴りはじめる
  setPressed($('#sndTitle'), Audio.conf.on);
  $('#sndTitle').onclick = e => { e.stopPropagation(); Audio.set('on', !Audio.conf.on); setPressed($('#sndTitle'), Audio.conf.on); };
  $('#tsPress').onclick = tsPress;
  $('#setup').addEventListener('click', e => { if (TS.screen === 'title' && !e.target.closest('#sndTitle')) tsPress(); });
  document.addEventListener('keydown', setupKey, true);
  tsShow('title');
}
async function resume() {
  const sv = loadSave(); if (!sv) return tsShow('style');
  Object.assign(G, sv.g); G.players = sv.players; SPEED = sv.speed;
  if (!IMP_KINDS[G.impKind]) G.impKind = sv.g.impLv ? 'king' : 'normal';   // 前の形のセーブ（大ふぶき＝impLv 1）
  G.drops ??= [];
  props.forEach((q, k) => { q.owner = sv.owners[k]; });
  nodes.forEach((n, k) => { if (n.type === 'card') n.lv = sv.cardLv[k] || 0; });
  document.removeEventListener('keydown', setupKey, true);
  $('#setup').hidden = true; $('#game').hidden = false;
  board = createBoard({ canvas: $('#board'), overlay: $('#overlay'), getViewRect: viewArea, onPick, onHover });
  const sq = store.get('quality', null); if (sq) board.setQuality(sq);
  applyModels(board);   // Blender で作った模型（駅・木・家・名所・マス・線路・湖）
  board.setPlayers(G.players); G.players.forEach((p, i) => board.placeToken(i, p.pos));
  G.dist = distFrom(G.dest); board.setDest(G.dest); board.layoutSquares();
  bindTools(); render(); autoQuality(); board.setSeason(season()); fieldMusic();
  log(`💾 ${G.year}年目${G.month}月からつづける`);
  await wait(400); board.focusNode(G.dest, 16); await wait(600);
  if (G.follow) board.track(G.cur, TD());
  loop();
}
async function start() {
  cfg.slots.forEach((sl, i) => { sl[0] = String(sl[0]).trim() || `P${i + 1}`; });
  const ps = cfg.slots.map(([name, type], i) => ({ name, type, i })).filter(p => p.type !== 'none');
  if (ps.length < 2) return;
  if (cfg.mode === 'sprint') cfg.years = SPRINT.years;
  store.set('setup', cfg);
  document.removeEventListener('keydown', setupKey, true);
  G.years = cfg.years; G.cpuLv = cfg.cpuLv; G.mode = cfg.mode; G.destPools = {}; SPEED = cfg.speed;
  const startId = byName[RULE.START_STATION];
  G.players = ps.map(p => ({ name: p.name, color: COLORS[p.i], cpu: p.type === 'cpu', art: p.i, money: RULE.START_MONEY, pos: startId, cards: [newCard('noto'), ...(cfg.mode === 'sprint' ? SPRINT.cards.map(newCard) : [])], fx: { slow: 0, low: 0 } }));
  $('#setup').hidden = true; $('#game').hidden = false;
  board = createBoard({ canvas: $('#board'), overlay: $('#overlay'), getViewRect: viewArea, onPick, onHover });
  const sq = store.get('quality', null); if (sq) board.setQuality(sq);
  applyModels(board);   // Blender で作った模型（駅・木・家・名所・マス・線路・湖）
  board.setPlayers(G.players);
  newDest();
  G.hist.push(G.players.map((_, i) => assets(i)));
  bindTools(); render(); autoQuality();
  board.setSeason(season());
  await wait(400);
  await opening();
  await announceDest(true);
  await firstGuide();
  loop();
}
// 検証用（ブラウザから状態を見る）
window.__game = { G, Audio, devilDrain, fukunokami, tennyo, pickDrops, IMP_KINDS, cpuTurn, canUse, stationShop, cardRoulette, choose, opening, destRoulette, RULE, nodes, props, CARDS, get board() { return board; }, land, mischief, shortfall, monthStart, arrive, settle, finish, newYearScene, giveCard, newCard, useCard, propList, assetView, render, MISCHIEF };
setupScreen();
