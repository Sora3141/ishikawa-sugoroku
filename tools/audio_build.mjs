#!/usr/bin/env node
// 音づくり：audio.js の楽譜（SONGS・JINGLES）と、ここに書いた効果音の楽譜から
//   ① MIDI ファイルを書く（audio/midi/）… GarageBand で開いて、あとから手で直せる
//   ② GarageBand（Logic）の楽器と Apple の GM 音源、GarageBand のドラムの音で、音のファイルに書き出す（audio/bgm・jingle・sfx）
//   ③ audio/manifest.json を書く（ゲームはこれを見て音のファイルを鳴らす。無い音は今までの合成音で鳴る）
// 書き出しは tools/render_midi.swift（オフライン描画なので、スピーカーからは音が出ない）。
//
// 使い方
//   node tools/audio_build.mjs                 全部つくる
//   node tools/audio_build.mjs title spring    曲名・効果音名を選ぶ（bgm・jingle・sfx のどれでも）
//   node tools/audio_build.mjs --stems title   楽器ごとの音の大きさを出す（バランス確認用。ファイルは書かない）
//   AUDIO_TMP=/どこか node ...                 途中の WAV を置くところ（既定は一時フォルダ）
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { writeMidi } from './midi_writer.mjs';

const ROOT = path.resolve(import.meta.dirname, '..');
const OUT = path.join(ROOT, 'audio');
const TMP = process.env.AUDIO_TMP || fs.mkdtempSync(path.join(os.tmpdir(), 'ishi-audio-'));
fs.mkdirSync(TMP, { recursive: true });

// ---------- 楽譜を audio.js から読む（楽譜は1か所だけに置く） ----------
const code = fs.readFileSync(path.join(ROOT, 'audio.js'), 'utf8');
const part = code.slice(code.indexOf('const NOTE'), code.indexOf('// ---------- 鳴らす仕組み'));
const { SONGS, JINGLES, compile } = new Function(part + '\nreturn { SONGS, JINGLES, compile };')();

// ---------- 音源 ----------
const LOGIC = '/Library/Application Support/Logic/Sampler Instruments/';
const UB = '/Library/Application Support/Logic/Ultrabeat Samples/';
const exs = (p, gm) => ({ kind: 'exs', path: LOGIC + p, gm });   // GarageBand の楽器（.exs）。gm は MIDI に書く目印の音色番号
const gm = n => ({ kind: 'dls', program: n, gm: n });             // Apple の GM 音源
const SRC = {
  flute: exs('09 Orchestral/01 Woodwinds/Flute Solo Legato.exs', 73),
  clarinetS: exs('09 Orchestral/01 Woodwinds/Clarinet Solo Staccato.exs', 71),
  clarinet: exs('09 Orchestral/01 Woodwinds/Clarinet Solo Legato.exs', 71),
  sax: exs('09 Orchestral/01 Woodwinds/Alto Sax.exs', 65),
  horn: exs('09 Orchestral/02 Brass/French Horn Solo Legato.exs', 60),
  trumpets: exs('09 Orchestral/02 Brass/Trumpets Legato.exs', 56),
  trumpetsS: exs('09 Orchestral/02 Brass/Trumpets Staccato.exs', 56),
  trombones: exs('09 Orchestral/02 Brass/Trombones Legato.exs', 57),
  tuba: exs('09 Orchestral/02 Brass/Tuba Solo Legato.exs', 58),
  brass: exs('09 Orchestral/02 Brass/Full Brass Legato.exs', 61),
  brassS: exs('09 Orchestral/02 Brass/Full Brass Staccato.exs', 61),
  strings: exs('09 Orchestral/09 Strings/String Ensemble.exs', 48),
  upright: exs('02 Bass/01 Acoustic Bass/Upright Jazz Bass.exs', 32),
  ebass: exs('02 Bass/02 Electric Bass/Fingerstyle Electric Bass.exs', 33),
  piano: gm(0), nylon: gm(24), harp: gm(46), marimba: gm(12), xylo: gm(13), vibes: gm(11), glock: gm(9),
  celesta: gm(8), musicbox: gm(10), koto: gm(107), organ: gm(19), taiko: gm(116),
};

// 楽譜の楽器名 → 使う音源と役。曲ごとに上書きもできる（STYLE）
const DEFAULT = {
  pulse: { src: 'marimba' }, flute: { src: 'flute' }, fue: { src: 'flute' }, koto: { src: 'koto' },
  bell: { src: 'glock' }, celesta: { src: 'celesta' }, brass: { src: 'trumpets' }, strings: { src: 'strings' },
  stacc: { src: 'clarinetS' }, saw: { src: 'brass' },
  bassTri: { src: 'upright' }, bassSq: { src: 'ebass' }, bassSaw: { src: 'ebass' },
  pad: { src: 'strings', role: 'pad' }, organ: { src: 'organ', role: 'pad' },
  comp: { src: 'nylon', role: 'comp' }, pluck: { src: 'nylon' },
};
const STYLE = {
  winter: { bell: { src: 'musicbox' } },
  sea: { pluck: { src: 'harp', role: 'comp' } },   // 船：ズン・チャッ・チャッの「チャッ」をハープで
};
// 楽器の無理のない音域。上にはみだす旋律は、そのままの形で1オクターブ下げる（高すぎて作り物の声になるのを避ける）
const RANGE = { trumpets: [52, 86], brass: [40, 82], clarinetS: [50, 91], flute: [59, 96] };
const ROLE_DB = { lead: 0, lead2: -3, bass: -3, comp: -7, pad: -9, drums: -5 };   // 主旋律を0として、ほかをどれだけ小さくするか（dB）
const ROLE_VEL = { lead: 100, lead2: 84, bass: 98, comp: 74, pad: 62 };
const REF = -24;   // 主旋律の平均の大きさのめやす（dBFS。ここから役ごとにずらす。最後に曲全体は別にそろえる）

// ドラム：音の置き場。GarageBand のドラムの単発の音（Ultrabeat）を、MIDI のドラムのキーに当てる
const GMD = { k: 36, s: 38, h: 42, o: 49, t: 45, w: 76, j: 83 };
const HIT_DB = { k: -2, s: -4, h: -12, o: -6, t: -4, w: -8, j: -14 };
const kit = (dir, p, x = {}) => Object.fromEntries(Object.entries({
  k: [`Kick_1`], s: [`Snare_1`], h: [`Closed_Hat_1`, `Closed_Hat_2`], o: [`Crash`], t: [`Tom_Low`, `Tom_Hi`], w: [`Woodblock`], j: null, ...x,
}).map(([k, v]) => [k, v ? v.map(f => `${UB}${dir}/${p}_${f}.aif`) : [`${UB}Boutique 78/GB_Tasty78_Tamb1.aif`]]));
const KITS = {
  indie: kit('Indie Disco', 'SS_Kit04'),
  funk: kit('Gritty Funk', 'SS_Kit05'),
  b78: Object.fromEntries(Object.entries({ k: ['BD2'], s: ['SD1'], h: ['HH_Soft1', 'HH_Hard1'], o: ['Crash'], t: ['Conga1', 'Conga2'], w: ['Clave'], j: ['Tamb1'] })
    .map(([k, v]) => [k, v.map(f => f === 'Crash' ? `${UB}Indie Disco/SS_Kit04_Crash.aif` : `${UB}Boutique 78/GB_Tasty78_${f}.aif`)])),
};
const SONG_DB = { summer: -2, imp: -3, storm: -3, roulette: -1 };   // 曲ごとの大きさのずらし（dB）。今までの合成音の大きさの違いに合わせた
const SONG_KIT = { title: 'indie', spring: 'b78', summer: 'indie', autumn: 'indie', winter: 'b78', imp: 'funk', storm: 'funk', roulette: 'indie', kessan: 'indie', final: 'indie',
  express: 'indie', liner: 'funk', sea: 'b78' };
const hitsFile = (kitName, k, i) => { const v = KITS[kitName][k]; return v[i % v.length]; };

// サイコロ：Logic の効果音素材「小さな木の棒」（12秒）から、前後に音がかぶらない「カチッ」を1打ずつ切り出して使う
// [何秒目から, 長さ, 素材の中での大きさ(dB)]。重心はどれも4〜7kHz で、20〜45ミリ秒で消える（ウッドブロックは160ミリ秒鳴って拍子木のように聞こえた）。
// 大きさは1打ごとにちがうので -10dB にそろえてから db をかける。最後の2つは低めで、止まるとき用
const STICKS = '/Library/Application Support/Logic/Alchemy Samples/Sound Effects/Foley/Small Wood Sticks.wav';
const CLACK = [[2.1265, .035, -9.4], [5.1845, .035, -11.2], [6.5154, .022, -10.6], [7.1178, .03, -9.8], [7.4677, .035, -6.1], [8.6528, .02, -7.4], [8.8288, .018, -8.2],
  [11.4978, .03, -10.8], [9.3706, .03, -11.5], [4.4928, .022, -15.5], [3.4660, .024, -20.6], [5.0258, .018, -22.3]];
const clack = (t, c, db, rate = 1, pan = 0) => ({ t, k: 'w', file: STICKS, from: CLACK[c][0], len: CLACK[c][1], fade: .04, db: db - 10 - CLACK[c][2], rate, pan, mono: true });
// 転がる音は「カチャ」1〜3打のかたまりを6通り。めくれるたびにくじで選ぶ（間・強さ・高さ・左右をばらばらに）
const DICE = [
  [clack(0, 0, -6, 1, -.2), clack(.016, 5, -13, 1.08, .25)],
  [clack(.004, 3, -7, .95, .1)],
  [clack(0, 4, -6, 1.05, -.25), clack(.021, 6, -12, .98, .2), clack(.038, 2, -16, 1.1, 0)],
  [clack(.008, 7, -7, .92, .3)],
  [clack(0, 1, -8, 1, 0), clack(.027, 8, -11, 1.12, -.3)],
  [clack(.012, 9, -8, 1.04, -.1), clack(.024, 3, -14, .9, .15)],
];
const diceSfx = Object.fromEntries(DICE.map((hits, k) => [k ? `dice${k + 1}` : 'dice',
  { db: -8, hits, rate: [.94, 1.08], ...(k ? {} : { alt: DICE.slice(1).map((_, j) => `dice${j + 2}`) }) }]));

// ---------- 効果音の楽譜（音の長さは秒）。楽器の音がしやすいものだけ。雪・風・ひゅっ・ぽん は今までの合成音のまま ----------
const SFX = {
  ui:       { db: 0, hits: [{ t: 0, k: 'w', db: -11, len: .07 }], rate: [.96, 1.06] },
  tick:     { db: 0, hits: [{ t: 0, k: 'h', i: 1, db: -10, len: .05 }] },   // 2番目のハイハット（1番目は47ミリ秒で、消えきる前に終わる）
  flap:     { db: 0, hits: [{ t: 0, k: 'w', db: -8, len: .05 }, { t: .03, k: 'h', db: -9, len: .05 }] },
  ...diceSfx,
  // 止まる：「カッ、コト、ト」と3回はねて止まり（はねるたびに間が短く小さく）、そのあと目が決まった「ポロン」
  diceStop: { db: -4, hits: [clack(0, 1, -3, .8), clack(.07, 10, -9, .9, .05), clack(.115, 11, -15, .95, -.05), clack(.14, 6, -21)],
    notes: [{ t: .2, m: 79, d: .15, src: 'marimba', v: 58 }, { t: .26, m: 84, d: .4, src: 'marimba', v: 63 }] },   // ポロンは、はねる音より小さく
  step:     { db: -18, hits: [{ t: 0, k: 't', db: -10, len: .12 }, { t: .075, k: 't', db: -13, i: 1, len: .12 }] },
  roll:     { db: -14, hits: [{ t: 0, k: 'w', db: -12, len: .07 }], rate: [.9, 1.12] },
  // 決算・順位の発表。生ドラムの組（Silverlake）の長いシンバルを、1.2秒から1秒かけて自然に小さくする（Indie Disco のは0.7秒で途切れる）
  cymbal:   { db: -6, hits: [{ t: 0, k: 'o', db: -2, file: `${UB}Drum Machine Designer/Silverlake GB/Crash_Silverlake_GB.aif`, len: 1.2, fade: 1 }] },
  coin:     { db: -6, notes: [{ t: 0, m: 83, d: .07, src: 'glock', v: 104 }, { t: .07, m: 88, d: .4, src: 'glock', v: 110 }] },
  lose:     { db: -8, notes: [{ t: 0, m: 55, d: .12, src: 'trombones', v: 96 }, { t: .12, m: 51, d: .12, src: 'trombones', v: 96 }, { t: .24, m: 48, d: .45, src: 'trombones', v: 100 }] },
  card:     { db: -4, notes: [76, 79, 83, 88].map((m, k) => ({ t: k * .05, m, d: .3, src: 'celesta', v: 96 })) },
  buy:      { db: -2, hits: [{ t: 0, k: 'w', db: -9 }], notes: [{ t: .04, m: 93, d: .6, src: 'glock', v: 110 }, { t: .04, m: 100, d: .6, src: 'glock', v: 90 }] },
  start:    { db: -6, notes: [72, 79, 84].map((m, k) => ({ t: k * .08, m, d: .35, src: 'marimba', v: 104 })) },
};

// ---------- 楽譜 → 「演奏の台本」（秒）に ----------
function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const hash = s => [...s].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7);

function fromDef(kind, name, def) {
  const c = compile(def), dt = c.dt, rnd = mulberry(hash(kind + name));
  const style = k => ({ ...DEFAULT[k], ...(STYLE[name]?.[k] || {}) });
  const tracks = new Map(), hits = [], hi = {};
  const track = (role, inst) => { const key = role; if (!tracks.has(key)) tracks.set(key, { role, inst, src: style(inst).src, notes: [] }); return tracks.get(key); };
  const roleOf = i => i === def.lead ? 'lead' : i === def.lead2 ? 'lead2' : i === def.bass ? 'bass' : i === def.comp ? (style(i).role || 'comp') : 'lead';
  c.ev.forEach((evs, step) => {
    for (const e of evs) {
      if (e.wind) continue;
      if (e.d) { const t = (step + (e.at || 0)) * dt; hits.push({ t, k: e.d, step, i: hi[e.d] = (hi[e.d] ?? -1) + 1 }); continue; }
      const isL2 = e.soft && def.lead2 && def.lead2 === e.i && e.i !== def.lead;
      const role = isL2 ? 'lead2' : roleOf(e.i);
      const tr = track(role, e.i);
      const base = ROLE_VEL[role] ?? 90;
      tr.notes.push({ t: step * dt, d: Math.max(e.len * dt * .94, .06), m: e.m, v: Math.max(30, Math.min(120, Math.round(base * (e.soft && !isL2 ? .84 : 1) + (rnd() - .5) * 8))), bend: e.bend });
    }
  });
  for (const tr of tracks.values()) {
    const r = RANGE[tr.src]; if (!r || !tr.notes.length) continue;
    const hi = Math.max(...tr.notes.map(n => n.m));
    if (hi > r[1]) { const sh = -12 * Math.ceil((hi - r[1]) / 12); for (const n of tr.notes) n.m += sh; }
    for (const n of tr.notes) { while (n.m < r[0]) n.m += 12; while (n.m > r[1]) n.m -= 12; }
  }
  return { kind, name, bpm: def.bpm, beats: Math.max(1, Math.round(c.bar / 2)), seconds: c.len * dt, loop: kind === 'bgm', tracks: [...tracks.values()], hits, kit: SONG_KIT[name] || 'indie', rnd, db: kind === 'bgm' ? SONG_DB[name] || 0 : 0 };
}
function fromSfx(name, def) {
  const rnd = mulberry(hash('sfx' + name)), tracks = new Map();
  for (const n of def.notes || []) { if (!tracks.has(n.src)) tracks.set(n.src, { role: 'lead', inst: n.src, src: n.src, notes: [] }); tracks.get(n.src).notes.push({ t: n.t, d: n.d, m: n.m, v: n.v ?? 100 }); }
  const last = Math.max(0, ...(def.notes || []).map(n => n.t + n.d), ...(def.hits || []).map(h => h.t));
  return { kind: 'sfx', name, bpm: 120, beats: 4, seconds: last, loop: false, tracks: [...tracks.values()], hits: (def.hits || []).map(h => ({ t: h.t, k: h.k, i: h.i || 0, db: h.db, len: h.len, fade: h.fade, file: h.file, from: h.from, rate: h.rate, pan: h.pan, mono: h.mono })), kit: 'indie', rnd, rate: def.rate, alt: def.alt, db: def.db || 0 };
}

// ---------- MIDI ----------
function midiOf(sc) {
  const div = 480, tick = s => Math.round(s * div * sc.bpm / 60);
  const out = []; let ch = 0;
  for (const tr of sc.tracks) {
    if (ch === 9) ch++;
    const c = ch++, ev = [{ tick: 0, type: 'pc', ch: c, a: SRC[tr.src].gm ?? 0 }];
    if (tr.notes.some(n => n.bend)) ev.push({ tick: 0, type: 'rpn', ch: c, a: 12 });
    for (const n of tr.notes) {
      const on = tick(n.t), off = Math.max(on + 10, tick(n.t + n.d));
      ev.push({ tick: on, type: 'on', ch: c, a: n.m, b: n.v }, { tick: off, type: 'off', ch: c, a: n.m });
      if (n.bend) { const per = Math.round(8191 / 12 * n.bend); for (let q = 0; q <= 6; q++) ev.push({ tick: on + Math.round((off - on) * (.3 + .7 * q / 6)), type: 'pb', ch: c, a: Math.round(per * q / 6) }); ev.push({ tick: off + 1, type: 'pb', ch: c, a: 0 }); }
    }
    out.push({ name: `${tr.role}: ${tr.src}`, events: ev });
  }
  if (sc.hits.length) {
    const ev = sc.hits.map(h => ({ tick: tick(h.t), type: 'on', ch: 9, a: GMD[h.k], b: 96 })).flatMap(e => [e, { tick: e.tick + 60, type: 'off', ch: 9, a: e.a }]);
    out.push({ name: 'drums', events: ev });
  }
  return writeMidi({ bpm: sc.bpm, beats: sc.beats, tracks: out, endTick: tick(sc.seconds) });
}

// ---------- 書き出し ----------
const BIN = path.join(TMP, 'render_midi');
function ensureBin() {
  const s = path.join(import.meta.dirname, 'render_midi.swift');
  if (!fs.existsSync(BIN) || fs.statSync(BIN).mtimeMs < fs.statSync(s).mtimeMs) {
    console.log('書き出しの道具をコンパイル中…');
    execFileSync('swiftc', ['-O', s, '-o', BIN], { stdio: ['ignore', 'ignore', 'ignore'] });
  }
}
const render = job => JSON.parse(execFileSync(BIN, [job], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'] }).trim().split('\n').pop());

// 音量のバランスは、楽器ごとに実際の曲を鳴らして測り、役ごとのめやすに合わせる（耳でなく数字で決める）
function jobOf(sc, wav, { only, gains } = {}) {
  const tracks = sc.tracks.map((tr, k) => {
    const s = SRC[tr.src];
    return { kind: s.kind, path: s.path, program: s.program, gain: only != null ? (only === k ? 0 : -90) : (gains?.tracks[k] ?? 0) };
  });
  let hits = [];
  if (sc.hits.length) {
    tracks.push({ kind: 'hits' });
    if (only == null || only === 'drums') hits = sc.hits.map(h => {
      const db = (h.db ?? ((HIT_DB[h.k] ?? -6) + ((h.k === 'h' && h.step % 2 === 1) ? -3.5 : 0))) + (sc.rnd() - .5) * 2.4;
      return { t: h.t, file: h.file || hitsFile(sc.kit, h.k, h.i ?? 0), gain: db + (only == null ? gains?.drums ?? 0 : 0), len: h.len, fade: h.fade, from: h.from, rate: h.rate, mono: h.mono, pan: h.pan ?? (h.k === 'h' ? .25 : h.k === 'j' ? -.3 : 0) };
    });
  }
  const mid = path.join(TMP, `${sc.kind}-${sc.name}.mid`);
  fs.writeFileSync(mid, midiOf(sc));
  const js = path.join(TMP, `${sc.kind}-${sc.name}.json`);
  const target = (sc.kind === 'bgm' ? -17 : sc.kind === 'jingle' ? -17 : -18) + (sc.db || 0);
  // 効果音の余韻は3秒まで書いて、静かになったところで切る（0.6秒の枠だと鳴っている途中で切れていた）。大きさは前と同じ範囲（音＋0.6秒）で測る
  const seconds = Math.max(sc.seconds, .1), sfx = sc.kind === 'sfx';
  fs.writeFileSync(js, JSON.stringify({ midi: mid, out: wav, tracks, hits, seconds, tail: sc.loop ? 2.5 : (sfx ? 3 : 1.6), loop: sc.loop, reverb: sc.kind === 'bgm' ? 9 : 8, targetDb: target, ...(sfx ? { measureSec: seconds + .6 } : {}) }));
  return js;
}
// 楽器ごとに単独で鳴らして平均の大きさを測る
function stemLevels(sc) {
  const out = sc.tracks.map((tr, k) => ({ name: `${tr.role}(${tr.src})`, role: tr.role, db: render(jobOf(sc, path.join(TMP, 'stem.wav'), { only: k })).rmsDbBefore }));
  if (sc.hits.length) out.push({ name: 'drums', role: 'drums', db: render(jobOf(sc, path.join(TMP, 'stem.wav'), { only: 'drums' })).rmsDbBefore });
  return out;
}
function mixOf(sc) {
  const levels = stemLevels(sc), g = lv => lv.db < -100 ? 0 : Math.max(-30, Math.min(12, REF + ROLE_DB[lv.role] - lv.db));
  return { tracks: levels.slice(0, sc.tracks.length).map(g), drums: sc.hits.length ? g(levels.at(-1)) : 0, levels };
}

function build(sc, { stems = false } = {}) {
  ensureBin();
  if (stems) {
    const m = mixOf(sc);
    m.levels.forEach((lv, k) => console.log(`  ${lv.name.padEnd(24)} 素の平均 ${lv.db.toFixed(1)} dB → ${(k < sc.tracks.length ? m.tracks[k] : m.drums) >= 0 ? '+' : ''}${(k < sc.tracks.length ? m.tracks[k] : m.drums).toFixed(1)} dB`));
    return;
  }
  const wav = path.join(TMP, `${sc.kind}-${sc.name}.wav`), r = render(jobOf(sc, wav, { gains: sc.kind === 'sfx' ? null : mixOf(sc) }));
  const dir = path.join(OUT, sc.kind), mdir = path.join(OUT, 'midi');
  fs.mkdirSync(dir, { recursive: true }); fs.mkdirSync(mdir, { recursive: true });
  const m4a = path.join(dir, `${sc.name}.m4a`);
  execFileSync('afconvert', ['-f', 'm4af', '-d', 'aac', '-b', sc.kind === 'bgm' ? '128000' : '96000', '-q', '127', wav, m4a]);
  fs.writeFileSync(path.join(mdir, `${sc.kind}-${sc.name}.mid`), midiOf(sc));
  console.log(`${sc.kind}/${sc.name}: ${r.seconds.toFixed(2)}秒 平均${(r.rmsDbBefore + r.appliedGainDb).toFixed(1)}dB ピーク${r.peakDbAfter.toFixed(1)}dB ${(fs.statSync(m4a).size / 1024).toFixed(0)}KB`);
  return { file: `audio/${sc.kind}/${sc.name}.m4a`, sec: Math.round(r.seconds * 1000) / 1000, ...(sc.loop ? { loop: true } : {}), ...(sc.rate ? { rate: sc.rate } : {}), ...(sc.alt ? { alt: sc.alt } : {}) };
}

// ---------- 実行 ----------
const args = process.argv.slice(2), stems = args.includes('--stems'), want = args.filter(a => !a.startsWith('--'));
const all = [
  ...Object.entries(SONGS).map(([n, d]) => fromDef('bgm', n, d)),
  ...Object.entries(JINGLES).map(([n, d]) => fromDef('jingle', n, d)),
  ...Object.entries(SFX).map(([n, d]) => fromSfx(n, d)),
];
if (process.env.RANGE_REPORT) {
  for (const sc of all) for (const tr of sc.tracks) { const ms = tr.notes.map(n => n.m); console.log(`${sc.kind}/${sc.name} ${tr.role}(${tr.src}) ${Math.min(...ms)}-${Math.max(...ms)}`); }
  process.exit(0);
}
const todo = all.filter(sc => !want.length || want.includes(sc.name) || want.includes(`${sc.kind}/${sc.name}`));
if (!todo.length) { console.error('そんな曲・効果音は無い:', want.join(' ')); process.exit(1); }

const MAN = path.join(OUT, 'manifest.json');
const man = fs.existsSync(MAN) ? JSON.parse(fs.readFileSync(MAN, 'utf8')) : {};
for (const sc of todo) {
  if (stems) { console.log(`${sc.kind}/${sc.name}`); build(sc, { stems }); continue; }
  (man[sc.kind] ??= {})[sc.name] = build(sc);
}
if (!stems) {
  fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(MAN, JSON.stringify(man, null, 1) + '\n');
  fs.writeFileSync(path.join(import.meta.dirname, 'audition.html'), auditionPage(man));
}

// 試聴ページ（ブラウザで開いて、押して聴く。MIDI は GarageBand で開ける）
function auditionPage(m) {
  const NAME = {
    bgm: { title: 'タイトル', spring: '春', summer: '夏', autumn: '秋', winter: '冬', imp: 'ふぶき小僧が付いているとき', storm: '大ふぶき', roulette: '目的地ルーレット', kessan: '決算', final: '最終結果',
      express: '急行の旅（のと急行・かが特急・白山号）', liner: '流星の旅（金箔ライナー・九谷流星号）', sea: '船の航路' },
    jingle: { opening: '出発式', dest: '目的地が決まった', goal: '目的地に着いた', plus: 'プラス駅', minus: 'マイナス駅', lucky: '当たり・うれしい', miss: 'はずれ', mono: '独占', impAppear: 'ふぶき小僧の登場', storm: '大ふぶきの登場', newyear: '新年', event: '臨時収入', win: '勝利（1位）' },
    sfx: { ui: 'ボタン', tick: 'カチ（目盛り）', flap: '発車標のめくれ', dice: 'サイコロが転がる（1）', ...Object.fromEntries([2, 3, 4, 5, 6].map(k => [`dice${k}`, `サイコロが転がる（${k}）`])), diceStop: 'サイコロが止まる', step: '線路のつなぎ目', roll: 'ルーレットの目盛り', cymbal: 'シンバル', coin: 'お金', lose: 'お金が減る', card: 'カード', buy: '買う', start: 'はじめ' },
  };
  const TITLE = { bgm: 'BGM（くり返し）', jingle: 'ジングル（1回だけ）', sfx: '効果音' };
  const sec = k => `<h2>${TITLE[k]}</h2>\n` + Object.entries(m[k] || {}).map(([n, e]) => `<div class="r"><b>${NAME[k][n] || n}</b> <small>${k}/${n} ・ ${e.sec}秒</small><audio controls preload="none" ${e.loop ? 'loop' : ''} src="../${e.file}"></audio> <a href="../audio/midi/${k}-${n}.mid">MIDI</a></div>`).join('\n');
  return `<!doctype html><meta charset="utf-8"><title>音の試聴</title>
<style>body{font:15px/1.6 system-ui,sans-serif;max-width:760px;margin:24px auto;padding:0 16px}h2{margin:28px 0 6px;border-bottom:1px solid #ccc}.r{display:flex;align-items:center;gap:10px;padding:4px 0}.r b{width:15em}.r small{color:#888;width:11em}audio{height:32px}</style>
<h1>音の試聴</h1><p>tools/audio_build.mjs が書いたもの。MIDI は GarageBand にドラッグすると開ける。</p>
${sec('bgm')}\n${sec('jingle')}\n${sec('sfx')}\n`;
}
