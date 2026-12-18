// 標準 MIDI ファイル（フォーマット1）を書く小さな道具。外の部品は使わない
// track = { name, events: [{ tick, type: 'on'|'off'|'pc'|'pb'|'cc'|'rpn', ch, a, b }] }
const vlq = n => { const out = [n & 0x7f]; while ((n >>= 7)) out.unshift((n & 0x7f) | 0x80); return out; };
const str = s => [...new TextEncoder().encode(s)];
const be = (n, k) => Array.from({ length: k }, (_, i) => (n >> (8 * (k - 1 - i))) & 0xff);

function chunk(id, body) { return [...str(id), ...be(body.length, 4), ...body]; }

function trackBytes(events, meta = []) {
  // meta は先頭の拍で出すメタ（{tick, bytes}）。同じ tick では オフ → メタ → そのほか → オン の順
  const rank = { off: 0, meta: 1, pc: 2, cc: 2, rpn: 2, pb: 3, on: 4 };
  const all = [...meta.map(m => ({ tick: m.tick, type: 'meta', bytes: m.bytes })), ...events]
    .map((e, i) => ({ ...e, i })).sort((x, y) => x.tick - y.tick || rank[x.type] - rank[y.type] || x.i - y.i);
  const out = []; let t = 0;
  for (const e of all) {
    out.push(...vlq(e.tick - t)); t = e.tick;
    if (e.type === 'meta') out.push(...e.bytes);
    else if (e.type === 'on') out.push(0x90 | e.ch, e.a, e.b);
    else if (e.type === 'off') out.push(0x80 | e.ch, e.a, 0);
    else if (e.type === 'pc') out.push(0xc0 | e.ch, e.a);
    else if (e.type === 'cc') out.push(0xb0 | e.ch, e.a, e.b);
    else if (e.type === 'pb') { const v = e.a + 8192; out.push(0xe0 | e.ch, v & 0x7f, (v >> 7) & 0x7f); }
    else if (e.type === 'rpn') out.push(0xb0 | e.ch, 101, 0, 0, 0xb0 | e.ch, 100, 0, 0, 0xb0 | e.ch, 6, e.a, 0, 0xb0 | e.ch, 38, 0);   // ベンドの幅（半音）。イベントの間に時間0を入れる
  }
  out.push(...vlq(0), 0xff, 0x2f, 0x00);
  return out;
}

export function writeMidi({ division = 480, bpm = 120, beats = 4, tracks, endTick = 0 }) {
  const tempo = Math.round(60e6 / bpm);
  const conductor = trackBytes([], [
    { tick: 0, bytes: [0xff, 0x03, ...vlq(9), ...str('conductor')] },
    { tick: 0, bytes: [0xff, 0x51, 0x03, ...be(tempo, 3)] },
    { tick: 0, bytes: [0xff, 0x58, 0x04, beats, 2, 24, 8] },
  ]);
  const bodies = tracks.map(t => {
    const nm = str(t.name || '');
    const meta = [{ tick: 0, bytes: [0xff, 0x03, ...vlq(nm.length), ...nm] }];
    if (endTick) meta.push({ tick: endTick, bytes: [0xff, 0x06, ...vlq(3), ...str('end')] });   // 曲の長さをそろえる目印
    return trackBytes(t.events, meta);
  });
  const header = chunk('MThd', [...be(1, 2), ...be(1 + tracks.length, 2), ...be(division, 2)]);
  return Buffer.from([...header, ...chunk('MTrk', conductor), ...bodies.flatMap(b => chunk('MTrk', b))]);
}
