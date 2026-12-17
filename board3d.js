// いしかわ鉄道すごろく：Three.js の盤面（おもちゃの模型のようなジオラマ）
import * as THREE from './vendor/three.module.js';
import { nodes, adj, props, STATION_IDS, TERRAIN, SQ, CARD_TABLE, BIG, BOUNDS } from './data.js';

const [BX0, BY0, BX1, BY1] = BOUNDS;
const CX = (BX0 + BX1) / 2, CZ = (BY0 + BY1) / 2, LAND = 0.62;   // 盤の中心（マス目）と、陸の上面の高さ
const MW = BX1 - BX0, MH = BY1 - BY0;                 // 地図の広さ（マス）
const CELL = 1.6;                                    // マスとマスの間隔（マスの大きさは変えずに間を広げる）
const W = (gx, gy) => [(gx - CX) * CELL, (gy - CZ) * CELL];
const QUALITY = {
  high: { pr: 2, shadows: true, trees: 3800, snow: 900 },
  mid: { pr: 1.5, shadows: false, trees: 2000, snow: 500 },
  low: { pr: 1, shadows: false, trees: 700, snow: 0 },
};
const SEASON_LOOK = {
  春: { land: '#8fcb67', trees: ['#4f9a45', '#f2a9c4', '#5fae4d'] },
  夏: { land: '#6db948', trees: ['#2f7d32', '#3f8f3a', '#27692b'] },
  秋: { land: '#a5b950', trees: ['#d8782a', '#c4462c', '#e0a530', '#4f8a3c'] },
  冬: { land: '#e8f0f3', trees: ['#dfe9ee', '#c9d8df', '#f4f8fa'] },
};
let seed = 7;
const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const inPoly = (x, y, pts) => {
  let ins = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i], [xj, yj] = pts[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) ins = !ins;
  }
  return ins;
};

export function createBoard({ canvas, overlay, getViewRect, onPick, onHover }) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  const SKY = new THREE.Color('#bfe3f5');
  scene.background = SKY;
  scene.fog = new THREE.Fog(SKY, 60, 160);
  const camera = new THREE.PerspectiveCamera(38, 1, 0.5, 1600);
  scene.add(new THREE.HemisphereLight('#ffffff', '#6f7f55', 1.7));
  const sun = new THREE.DirectionalLight('#fff3dc', 2.3);
  sun.position.set(-8, 20, 10);
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -16, right: 16, top: 16, bottom: -16, near: 1, far: 60 });
  sun.shadow.bias = -0.0008;
  scene.add(sun, sun.target);

  const lam = (color, extra) => new THREE.MeshLambertMaterial({ color, ...extra });
  const flat = (color, extra) => new THREE.MeshLambertMaterial({ color, flatShading: true, ...extra });
  const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
  const shadowy = (m, cast = true, recv = true) => { m.castShadow = cast; m.receiveShadow = recv; return m; };

  // ---------- 絵の具（canvas で作るテクスチャ） ----------
  const canvasTex = (w, h, draw, rep) => {
    const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
    if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); }
    return t;
  };
  // 端をまたいで描くので、並べてもつなぎ目が出ない
  const blotches = (x, w, h, n, r0, r1, colors) => {
    for (let i = 0; i < n; i++) {
      const cx = rand() * w, cy = rand() * h, r = r0 + rand() * (r1 - r0); x.fillStyle = colors[i % colors.length];
      for (const dx of [-w, 0, w]) for (const dy of [-h, 0, h]) { x.beginPath(); x.arc(cx + dx, cy + dy, r, 0, 7); x.fill(); }
    }
  };
  const grassTex = canvasTex(256, 256, (x, w, h) => {
    seed = 11; x.fillStyle = '#f4f4f4'; x.fillRect(0, 0, w, h);
    blotches(x, w, h, 70, 12, 38, ['rgba(255,255,255,.35)', 'rgba(60,70,20,.07)']);
    blotches(x, w, h, 1400, .7, 1.7, ['rgba(40,50,10,.13)', 'rgba(255,255,255,.45)']);
  }, [1 / 6, 1 / 6]);
  const woodTex = canvasTex(512, 64, (x, w, h) => {
    seed = 13; x.fillStyle = '#f1f1f1'; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 46; i++) {
      const y0 = rand() * h, a = .05 + rand() * .12; x.strokeStyle = `rgba(70,35,10,${a})`; x.lineWidth = .6 + rand() * 1.8;
      x.beginPath(); for (let px = 0; px <= w; px += 16) x.lineTo(px, y0 + Math.sin(px / 60 + i) * 2.5); x.stroke();
    }
  }, [3, 1]);
  const stripeTex = canvasTex(64, 64, (x, w, h) => {
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h);
    x.fillStyle = 'rgba(30,50,0,.16)'; for (let y = 3; y < h; y += 8) x.fillRect(0, y, w, 2);
    x.strokeStyle = 'rgba(110,80,40,.55)'; x.lineWidth = 4; x.strokeRect(0, 0, w, h);   // あぜ道
  });
  const blobTex = canvasTex(64, 64, (x, w) => {
    const g = x.createRadialGradient(w / 2, w / 2, 2, w / 2, w / 2, w / 2); g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = g; x.fillRect(0, 0, w, w);
  });
  const puffTex = canvasTex(64, 64, (x, w) => {
    const g = x.createRadialGradient(w / 2, w / 2, 1, w / 2, w / 2, w / 2); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    x.fillStyle = g; x.fillRect(0, 0, w, w);
  });
  scene.background = canvasTex(4, 256, (x, w, h) => { const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#7fc0ea'); g.addColorStop(.6, '#bfe3f5'); g.addColorStop(1, '#e8f5fb'); x.fillStyle = g; x.fillRect(0, 0, w, h); });

  // ---------- 地形（木の台にのった海と陸） ----------
  const TX0 = BX0 - MW * .3, TX1 = BX1 + MW * .3, TY0 = BY0 - MH * .08, TY1 = BY1 + MH * .08;   // 木の台の広さ（石川県のまわりに少し海）
  function jitter(pts, amp, sd) {
    seed = sd; const out = [];
    pts.forEach((p, i) => {
      const q = pts[(i + 1) % pts.length], dx = q[0] - p[0], dy = q[1] - p[1], len = Math.hypot(dx, dy) || 1, k = Math.max(1, Math.round(len / 1.1));
      for (let j = 0; j < k; j++) { const t = j / k, o = j ? (rand() - .5) * amp : 0; out.push([p[0] + dx * t - dy / len * o, p[1] + dy * t + dx / len * o]); }
    });
    return out;
  }
  // 海岸線を外へ d マスずらす（砂浜に使う）
  function offsetPoly(pts, d) {
    const nrm = (a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [dy / l, -dx / l]; };
    const m0 = [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2], n0 = nrm(pts[0], pts[1]);
    const sgn = inPoly(m0[0] + n0[0] * .05, m0[1] + n0[1] * .05, pts) ? -1 : 1;
    return pts.map((p, i) => {
      const a = nrm(pts[(i - 1 + pts.length) % pts.length], p), b = nrm(p, pts[(i + 1) % pts.length]);
      let nx = a[0] + b[0], ny = a[1] + b[1]; const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
      return [p[0] + sgn * nx * d, p[1] + sgn * ny * d];
    });
  }
  function landMesh(pts, depth, capMat, sideColor, y = .12) {
    const sh = new THREE.Shape();
    pts.forEach(([gx, gy], i) => { const [x, z] = W(gx, gy); i ? sh.lineTo(x, -z) : sh.moveTo(x, -z); });
    const g = new THREE.ExtrudeGeometry(sh, { depth, bevelEnabled: true, bevelThickness: .12, bevelSize: .2, bevelSegments: 1, curveSegments: 1 });
    const m = new THREE.Mesh(g, [capMat, flat(sideColor)]);
    m.rotation.x = -Math.PI / 2; m.position.y = y;
    m.receiveShadow = true;
    scene.add(m);
    return m;
  }
  const [tx0, tz0] = W(TX0, TY0), [tx1, tz1] = W(TX1, TY1), TW = tx1 - tx0, TD = tz1 - tz0, TCX = (tx0 + tx1) / 2, TCZ = (tz0 + tz1) / 2;
  const wood = c => new THREE.MeshLambertMaterial({ color: c, map: woodTex });
  const tray = new THREE.Mesh(box(TW + 2, 2, TD + 2), [wood('#7a4c2a'), wood('#7a4c2a'), wood('#9b6a3e'), wood('#5c381d'), wood('#8a5a32'), wood('#8a5a32')]);
  tray.position.set(TCX, -1, TCZ); scene.add(tray);
  {  // 台のふち（額縁）と、手前の真ちゅうの銘板
    const RIM = 1.1, rimMat = wood('#a87444');
    [[TCX, tz0 - RIM / 2 + .5, TW + 2.2, RIM], [TCX, tz1 + RIM / 2 - .5, TW + 2.2, RIM], [tx0 - RIM / 2 + .5, TCZ, RIM, TD], [tx1 + RIM / 2 - .5, TCZ, RIM, TD]].forEach(([x, z, w, d]) => {
      const m = new THREE.Mesh(box(w, .5, d), rimMat); m.position.set(x, .25, z); scene.add(m);
    });
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(9, 1.1), new THREE.MeshPhongMaterial({ shininess: 80, specular: '#fff3c0', map: canvasTex(720, 88, (x, w, h) => {
      const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#f3d98b'); g.addColorStop(.5, '#c99a3c'); g.addColorStop(1, '#e8c66c');
      x.fillStyle = g; x.fillRect(0, 0, w, h); x.strokeStyle = 'rgba(90,60,10,.6)'; x.lineWidth = 4; x.strokeRect(6, 6, w - 12, h - 12);
      x.fillStyle = '#5a3c0c'; x.font = '900 46px "Zen Maru Gothic", sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('石 川 県　鉄 道 模 型 図', w / 2, h / 2 + 2);
    }) }));
    plate.rotation.x = -Math.PI / 2; plate.position.set(TCX, .51, tz1 + RIM / 2 - .5); scene.add(plate);
  }
  const ishiPts = jitter(TERRAIN.ishikawa, .45, 3), notoPts = jitter(TERRAIN.notojima, .3, 5);
  // 海：沖は濃く、岸に近いほど明るい水色。波打ちぎわに白い泡
  const seaTex = canvasTex(1024, Math.round(1024 * TD / TW), (x, w, h) => {
    const g = x.createLinearGradient(0, 0, w, h); g.addColorStop(0, '#1d5f9e'); g.addColorStop(1, '#236fb0');
    x.fillStyle = g; x.fillRect(0, 0, w, h);
    const px = w / (TX1 - TX0), path = pts => { x.beginPath(); pts.forEach(([gx, gy], i) => x[i ? 'lineTo' : 'moveTo']((gx - TX0) * px, (gy - TY0) * px)); x.closePath(); };
    x.lineJoin = 'round';
    for (let k = 14; k >= 1; k--) {   // 少しずつ細くして重ねる＝ぼかし
      x.strokeStyle = `rgba(110,200,235,${.09})`; x.lineWidth = k * .5 * px;
      [ishiPts, notoPts].forEach(p => { path(p); x.stroke(); });
    }
    x.strokeStyle = 'rgba(255,255,255,.75)'; x.lineWidth = 1.3 * px; [ishiPts, notoPts].forEach(p => { path(p); x.stroke(); });
  });
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(TW, TD), new THREE.MeshPhongMaterial({ map: seaTex, shininess: 70, specular: '#a8dcff' }));
  sea.rotation.x = -Math.PI / 2; sea.position.set(TCX, .02, TCZ); sea.receiveShadow = true; scene.add(sea);
  const waveTex = canvasTex(256, 256, (x, w, h) => {
    seed = 17; x.strokeStyle = 'rgba(255,255,255,.9)'; x.lineCap = 'round';
    for (let i = 0; i < 70; i++) { const cx = rand() * w, cy = rand() * h, r = 4 + rand() * 7; x.lineWidth = 1.2 + rand(); x.beginPath(); x.arc(cx, cy, r, Math.PI * 1.15, Math.PI * 1.85); x.stroke(); }
  }, [TW / 9, TD / 9]);
  const waves = new THREE.Mesh(new THREE.PlaneGeometry(TW, TD), new THREE.MeshBasicMaterial({ map: waveTex, transparent: true, opacity: .32, depthWrite: false }));
  waves.rotation.x = -Math.PI / 2; waves.position.set(TCX, .035, TCZ); scene.add(waves);
  const beachMat = flat('#e9d6a3');
  const beach = [landMesh(offsetPoly(ishiPts, .32), .28, beachMat, '#cdb27a'), landMesh(offsetPoly(notoPts, .32), .28, beachMat, '#cdb27a')];
  const landMat = new THREE.MeshLambertMaterial({ color: SEASON_LOOK.夏.land, map: grassTex });
  const home = [landMesh(ishiPts, .38, landMat, '#8f6c45'), landMesh(notoPts, .38, landMat, '#8f6c45')];
  const onLand = (x, y) => inPoly(x, y, TERRAIN.ishikawa) || inPoly(x, y, TERRAIN.notojima);
  // 湖・川
  // 湖：本物の形（[名前, 輪郭]、tools/geoterrain.py）。前の楕円 [x, y, rx, ry] なら丸く作る
  const lakePolys = TERRAIN.lakes.map(l => typeof l[0] === 'string' ? l[1]
    : Array.from({ length: 36 }, (_, k) => [l[0] + l[2] * Math.cos(k / 36 * Math.PI * 2), l[1] + l[3] * Math.sin(k / 36 * Math.PI * 2)]));
  const flatShape = (pts, y, mat) => {
    const sh = new THREE.Shape();
    pts.forEach(([gx, gy], i) => { const [x, z] = W(gx, gy); i ? sh.lineTo(x, -z) : sh.moveTo(x, -z); });
    const m = new THREE.Mesh(new THREE.ShapeGeometry(sh), mat); m.rotation.x = -Math.PI / 2; m.position.y = y; m.receiveShadow = true; scene.add(m); return m;
  };
  const lakeMat = new THREE.MeshPhongMaterial({ color: '#4aa6dc', shininess: 80, specular: '#cdeeff' }), lakeShore = lam('#e3d29c');
  lakePolys.forEach((pts, k) => {
    const p = jitter(pts, .12, 40 + k);
    flatShape(offsetPoly(p, .25), LAND + .008, lakeShore);
    flatShape(p, LAND + .015, lakeMat);
  });
  for (let i = 1; i < TERRAIN.river.length; i++) {
    const [ax, az] = W(...TERRAIN.river[i - 1]), [bx, bz] = W(...TERRAIN.river[i]), len = Math.hypot(bx - ax, bz - az);
    const bank = new THREE.Mesh(box(.85, .016, len + .5), lam('#d9c993')); bank.position.set((ax + bx) / 2, LAND + .008, (az + bz) / 2); bank.rotation.y = Math.atan2(bx - ax, bz - az); scene.add(bank);
    const m = new THREE.Mesh(box(.55, .02, len + .5), new THREE.MeshPhongMaterial({ color: '#4aa6dc', shininess: 80 }));
    m.position.set((ax + bx) / 2, LAND + .012, (az + bz) / 2); m.rotation.y = Math.atan2(bx - ax, bz - az); scene.add(m);
  }

  // ---------- 置き場所の判定（マス・線路・家・山をよける） ----------
  const nodeAt = new Map(nodes.map(n => [n.gx + ',' + n.gy, n.id]));
  const segDist = (px, py, ax, ay, bx, by) => { const dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(px - ax - t * dx, py - ay - t * dy); };
  function busy(x, y, r = .15) {   // r：置くものの半径（マス）
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
      const id = nodeAt.get((Math.round(x) + dx) + ',' + (Math.round(y) + dy)); if (id === undefined) continue;
      const n = nodes[id];
      if (Math.max(Math.abs(n.gx - x), Math.abs(n.gy - y)) < r + (n.type === 'st' ? .38 : .3)) return true;
      for (const v of adj[id]) if (segDist(x, y, n.gx, n.gy, nodes[v].gx, nodes[v].gy) < r + .17) return true;
    }
    return false;
  }
  const placed = new Map();   // 家・田んぼ・木などを置いた場所（1マスごとのバケツ）
  const crowded = (x, y, r) => {
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (const [px, py, pr] of placed.get((Math.floor(x) + dx) + ',' + (Math.floor(y) + dy)) || []) if (Math.hypot(px - x, py - y) < r + pr) return true;
    return false;
  };
  const mark = (x, y, r) => { const k = Math.floor(x) + ',' + Math.floor(y); placed.has(k) ? placed.get(k).push([x, y, r]) : placed.set(k, [[x, y, r]]); };
  const polyDist = (x, y, pts) => { let d = Infinity; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) d = Math.min(d, segDist(x, y, pts[j][0], pts[j][1], pts[i][0], pts[i][1])); return d; };
  const lakeNear = (x, y) => lakePolys.some(pts => inPoly(x, y, pts) || polyDist(x, y, pts) < .6);
  const onMt = (x, y, k = 1.15) => TERRAIN.mountains.some(([mx, my, ms]) => Math.hypot(x - mx, y - my) < ms * k);
  const riverNear = (x, y) => TERRAIN.river.some((p, i) => i && segDist(x, y, ...TERRAIN.river[i - 1], ...p) < .5);
  const free = (x, y, r) => onLand(x, y) && !busy(x, y, r) && !crowded(x, y, r) && !lakeNear(x, y) && !riverNear(x, y);
  const blobs = [];   // 足もとの影 [x, z, 半径]

  // ---------- 町並み（駅のまわりに家。大きな駅にはビル。北陸らしく黒い瓦が多い） ----------
  const houses = [], towers = [], propCount = {};
  let paintRoofs = () => {};
  props.forEach(q => { propCount[q.st] = (propCount[q.st] || 0) + 1; });
  const GATE = [-.5, -.5];   // 金沢駅の鼓の門は駅の左奥（家を建てない）
  STATION_IDS.forEach(id => { if (nodes[id].name === '金沢') mark(nodes[id].gx + GATE[0], nodes[id].gy + GATE[1], .5); });
  seed = 21;
  STATION_IDS.forEach(id => {
    const n = nodes[id], big = BIG.includes(n.name), want = 1 + Math.min(4, Math.ceil((propCount[id] || 0) / 2)) + (big ? 5 : 0), nt = big ? 4 : 0;
    let got = 0, gotT = 0;
    for (let k = 0; k < want * 8 && got < want; k++) {
      const a = rand() * Math.PI * 2, r = .7 + rand() * (big ? 2.2 : 1.5), x = n.gx + Math.cos(a) * r, y = n.gy + Math.sin(a) * r;
      const tall = gotT < nt && r < 1.6, sz = tall ? .2 : .16;
      if (!free(x, y, sz + .06) || onMt(x, y)) continue;
      mark(x, y, sz); got++;
      if (tall) { gotT++; towers.push([x, y, .3 + rand() * .14, .55 + rand() * .7, .3 + rand() * .14, rand()]); }
      else houses.push([x, y, .26 + rand() * .12, .24 + rand() * .07, .24 + rand() * .1, (rand() < .5 ? 0 : Math.PI / 2) + (rand() - .5) * .3, rand(), rand()]);
    }
  });
  const gable = (() => { const sh = new THREE.Shape(); sh.moveTo(-.5, 0); sh.lineTo(.5, 0); sh.lineTo(0, .5); sh.closePath();
    const g = new THREE.ExtrudeGeometry(sh, { depth: 1, bevelEnabled: false }); g.translate(0, 0, -.5); return g; })();
  const winTex = (cols, rows, door) => canvasTex(64, 64, (x, w, h) => {
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h);
    const cw = w / cols, rh = h / rows;
    for (let c = 0; c < cols; c++) for (let r = 0; r < rows; r++) {
      if (door && r === rows - 1 && c === Math.floor(cols / 2)) { x.fillStyle = '#6b4b32'; x.fillRect(c * cw + cw * .25, r * rh + rh * .2, cw * .5, rh * .8); continue; }
      x.fillStyle = '#5d7e96'; x.fillRect(c * cw + cw * .22, r * rh + rh * .24, cw * .56, rh * .46);
      x.fillStyle = 'rgba(255,255,255,.5)'; x.fillRect(c * cw + cw * .22, r * rh + rh * .24, cw * .56, rh * .08);
    }
  });
  {
    const hWall = new THREE.MeshLambertMaterial({ map: winTex(2, 2, true) }), hTop = flat('#ffffff');
    const hb = shadowy(new THREE.InstancedMesh(box(1, 1, 1), [hWall, hWall, hTop, hTop, hWall, hWall], houses.length));
    const hr = shadowy(new THREE.InstancedMesh(gable, flat('#ffffff'), houses.length));
    const tWall = new THREE.MeshLambertMaterial({ map: winTex(3, 4) });
    const tb = shadowy(new THREE.InstancedMesh(box(1, 1, 1), [tWall, tWall, flat('#d9dde2'), hTop, tWall, tWall], Math.max(1, towers.length)));
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
    const WALLS = ['#fbf6ea', '#f1e6d0', '#e9dcc4', '#d9c3a0', '#f7f2ea', '#c9a882'], ROOFS = ['#4d5563', '#59616e', '#454c58', '#4d5563', '#8a4a35', '#6d7b8a', '#5b6472'];   // 北陸の黒瓦は光で青みがかった灰色に見える
    houses.forEach(([gx, gy, w, h, d, rot, cw, cr], i) => {
      const [x, z] = W(gx, gy); q.setFromAxisAngle(up, rot);
      M.compose(new THREE.Vector3(x, LAND + h / 2, z), q, new THREE.Vector3(w, h, d)); hb.setMatrixAt(i, M);
      M.compose(new THREE.Vector3(x, LAND + h, z), q, new THREE.Vector3(w * 1.16, .2 + w * .2, d * 1.12)); hr.setMatrixAt(i, M);
      hb.setColorAt(i, c.set(WALLS[Math.floor(cw * WALLS.length)])); hr.setColorAt(i, c.set(ROOFS[Math.floor(cr * ROOFS.length)]));
      blobs.push([x, z, w * 1.1]);
    });
    towers.forEach(([gx, gy, w, h, d, cc], i) => {
      const [x, z] = W(gx, gy);
      M.compose(new THREE.Vector3(x, LAND + h / 2, z), q.identity(), new THREE.Vector3(w, h, d)); tb.setMatrixAt(i, M);
      tb.setColorAt(i, c.set(['#f4f1ea', '#dfe4ea', '#e9e2d4', '#cfd8e0'][Math.floor(cc * 4)]));
      blobs.push([x, z, w * 1.3]);
    });
    tb.count = towers.length;
    scene.add(hb, hr, tb);
    // 冬は屋根に雪が積もる
    paintRoofs = s => { houses.forEach((h, i) => hr.setColorAt(i, c.set(s === '冬' ? (i % 3 ? '#f4f8fa' : '#e3ebef') : ROOFS[Math.floor(h[7] * ROOFS.length)]))); hr.instanceColor.needsUpdate = true; };
  }

  // ---------- 田んぼ（季節で色が変わる：春は水を張り、秋は黄金色） ----------
  const paddies = [];
  {
    seed = 31;
    TERRAIN.fields.forEach(([fx, fy]) => { for (let k = 0; k < 14; k++) paddies.push([fx + (rand() - .5) * 4, fy + (rand() - .5) * 3]); });
    for (let tries = 0; paddies.length < 1800 && tries < 20000; tries++) paddies.push([BX0 + rand() * MW, BY0 + rand() * MH]);
  }
  const paddyOK = [];
  paddies.forEach(([x, y]) => { if (paddyOK.length < 520 && free(x, y, .3) && !onMt(x, y, 1.4)) { mark(x, y, .3); paddyOK.push([x, y, rand()]); } });
  const paddy = new THREE.InstancedMesh(box(1, .03, 1), new THREE.MeshLambertMaterial({ map: stripeTex }), Math.max(1, paddyOK.length));
  paddy.receiveShadow = true;
  {
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    paddyOK.forEach(([gx, gy, r], i) => { const [x, z] = W(gx, gy); q.setFromAxisAngle(up, (r - .5) * .25); M.compose(new THREE.Vector3(x, LAND + .015, z), q, new THREE.Vector3(.95 + r * .3, 1, .75 + r * .25)); paddy.setMatrixAt(i, M); });
    paddy.count = paddyOK.length; scene.add(paddy);
  }
  const PADDY = { 春: ['#a9dbe0', '#bfe6dc'], 夏: ['#9fd15c', '#b3db6c'], 秋: ['#e8c552', '#dcb240'], 冬: ['#f3f7f9', '#e6eef2'] };
  function paintPaddies(s) { const c = new THREE.Color(); paddyOK.forEach((p, i) => paddy.setColorAt(i, c.set(PADDY[s][i % 2]))); if (paddy.instanceColor) paddy.instanceColor.needsUpdate = true; }

  // ---------- 山（ごつごつした円すい。高い山だけ雪をかぶる。冬はみんな白い） ----------
  const ML = [...TERRAIN.mountains].sort((a, b) => b[2] - a[2]), SNOWY = ML.filter(m => m[2] > 1.6).length;
  const mtGeo = new THREE.ConeGeometry(1, 1, 8, 4, false);
  {
    const p = mtGeo.attributes.position, h = v => { const s = Math.sin(v) * 43758.5453; return s - Math.floor(s) - .5; };
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i); if (y > .49 || y < -.49) continue;
      const k = 1 + h(x * 12.9898 + z * 78.233 + y * 37.719) * .38;
      p.setXYZ(i, x * k, y + h(x * 3.1 + z * 9.7) * .08, z * k);
    }
  }
  const mts = shadowy(new THREE.InstancedMesh(mtGeo, flat('#ffffff'), ML.length));
  const caps = shadowy(new THREE.InstancedMesh(new THREE.ConeGeometry(1, 1, 8), flat('#ffffff'), ML.length));
  {
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    ML.forEach(([x, y, s], i) => {
      const [wx, wz] = W(x, y), r = s * 1.4 * CELL, h = s * (s > 1.6 ? 2.2 : 1.7) * CELL * .85;
      q.setFromAxisAngle(up, x * 1.7 + y);
      M.compose(new THREE.Vector3(wx, LAND + h / 2 - .02, wz), q, new THREE.Vector3(r, h, r)); mts.setMatrixAt(i, M);
      M.compose(new THREE.Vector3(wx, LAND + h * .76, wz), q, new THREE.Vector3(r * .54, h * .5, r * .54)); caps.setMatrixAt(i, M);
    });
    scene.add(mts, caps);
  }
  const MT_COL = { 春: ['#6f9a4e', '#5f8c46', '#7ea65a', '#678f50'], 夏: ['#4f8240', '#5b8c45', '#467a3c', '#62914c'], 秋: ['#9a8a45', '#a8743a', '#7f8a44', '#b0853f'], 冬: ['#e9f0f3', '#dfe8ec', '#f3f7f9', '#d8e3e8'] };
  function paintMountains(s) {
    const c = new THREE.Color();
    ML.forEach((_, i) => mts.setColorAt(i, c.set(MT_COL[s][i % 4]).offsetHSL(0, 0, ((i * 7) % 5 - 2) * .012)));
    mts.instanceColor.needsUpdate = true; caps.count = s === '冬' ? 0 : SNOWY;
  }

  // ---------- 木（針葉樹と広葉樹。数は画質で変える） ----------
  const treeSpots = [];
  seed = 42;
  TERRAIN.forests.forEach(([x, y]) => { for (let k = 0; k < 26; k++) { const p = [x + (rand() - .5) * 6, y + (rand() - .5) * 5]; if (free(...p, .14) && !onMt(...p, .9)) { mark(...p, .12); treeSpots.push(p); } } });
  // 山のすそ野は木を多めに
  ML.forEach(([x, y, s]) => { for (let k = 0; k < 10; k++) { const a = rand() * 7, r = s * (1.05 + rand() * .6), p = [x + Math.cos(a) * r, y + Math.sin(a) * r]; if (free(...p, .14) && !onMt(...p, .95)) { mark(...p, .12); treeSpots.push(p); } } });
  for (let tries = 0; treeSpots.length < 3800 && tries < 90000; tries++) {
    const x = BX0 + rand() * MW, y = BY0 + rand() * MH;
    if (free(x, y, .14) && !onMt(x, y, .95)) { mark(x, y, .12); treeSpots.push([x, y]); }
  }
  // 並びをまぜる（画質を下げて数を減らしたときに場所が偏らないように）
  for (let i = treeSpots.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [treeSpots[i], treeSpots[j]] = [treeSpots[j], treeSpots[i]]; }
  const conGeo = new THREE.LatheGeometry([[0, 0], [.3, 0], [.13, .3], [.25, .3], [.09, .6], [.17, .6], [0, .92]].map(([x, y]) => new THREE.Vector2(x, y)), 7);
  const broadGeo = new THREE.IcosahedronGeometry(.3, 0), trunkGeo = new THREE.CylinderGeometry(.045, .06, .24, 5);
  const conifers = shadowy(new THREE.InstancedMesh(conGeo, flat('#ffffff'), treeSpots.length), true, false);
  const broads = shadowy(new THREE.InstancedMesh(broadGeo, flat('#ffffff'), treeSpots.length), true, false);
  const trunks = new THREE.InstancedMesh(trunkGeo, flat('#6e4a2c'), treeSpots.length);
  scene.add(conifers, broads, trunks);
  const CON_COL = { 春: ['#2f6b3a', '#356f3c', '#2a5e35'], 夏: ['#285f32', '#2f6b3a', '#24562d'], 秋: ['#2f6337', '#36693b', '#2a5a33'], 冬: ['#e9f1f4', '#d6e4ea', '#c9dae1'] };
  function layoutTrees(count, season) {
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), col = new THREE.Color();
    seed = 99; let nc = 0, nb = 0;
    count = Math.min(count, treeSpots.length);
    for (let i = 0; i < count; i++) {
      const [x, y] = treeSpots[i], [wx, wz] = W(x, y), s = .75 + rand() * .55, con = (x * 7 + y * 13) % 10 < (onMt(x, y, 1.8) ? 7 : 4);
      q.setFromAxisAngle(up, rand() * 6);
      M.compose(new THREE.Vector3(wx, LAND + .12 * s, wz), q, new THREE.Vector3(s, s, s)); trunks.setMatrixAt(i, M);
      const jit = (rand() - .5) * .08;
      if (con) {
        M.compose(new THREE.Vector3(wx, LAND + .14 * s, wz), q, new THREE.Vector3(s, s * 1.1, s)); conifers.setMatrixAt(nc, M);
        conifers.setColorAt(nc++, col.set(pick(CON_COL[season])).offsetHSL(0, 0, jit));
      } else {
        M.compose(new THREE.Vector3(wx, LAND + .42 * s, wz), q, new THREE.Vector3(s, s * .9, s)); broads.setMatrixAt(nb, M);
        broads.setColorAt(nb++, col.set(pick(SEASON_LOOK[season].trees)).offsetHSL(0, 0, jit));
      }
    }
    trunks.count = count; conifers.count = nc; broads.count = nb;
    [trunks, conifers, broads].forEach(m => { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; });
  }
  const pick = a => a[Math.floor(rand() * a.length)];

  // ---------- 線路 ----------
  const pairs = [];
  nodes.forEach(n => adj[n.id].forEach(v => { if (v > n.id) pairs.push([n, nodes[v]]); }));
  const TIES = [-.32, 0, .32];   // マスの間に見える枕木
  const bed = new THREE.InstancedMesh(box(CELL, .07, .44), flat('#8b8378'), pairs.length);
  const rails = new THREE.InstancedMesh(box(CELL, .05, .05), flat('#59606a'), pairs.length * 2);
  const ties = new THREE.InstancedMesh(box(.11, .05, .52), flat('#7b5a3c'), pairs.length * TIES.length);
  {
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), one = new THREE.Vector3(1, 1, 1);
    pairs.forEach(([a, b], i) => {
      const [ax, az] = W(a.gx, a.gy), [bx, bz] = W(b.gx, b.gy), cx = (ax + bx) / 2, cz = (az + bz) / 2, vert = a.gx === b.gx;
      q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), vert ? Math.PI / 2 : 0);
      M.compose(new THREE.Vector3(cx, LAND + .035, cz), q, one); bed.setMatrixAt(i, M);
      [-.13, .13].forEach((o, k) => { M.compose(new THREE.Vector3(cx + (vert ? o : 0), LAND + .1, cz + (vert ? 0 : o)), q, one); rails.setMatrixAt(i * 2 + k, M); });
      TIES.forEach((o, k) => { M.compose(new THREE.Vector3(cx + (vert ? 0 : o), LAND + .075, cz + (vert ? o : 0)), q, one); ties.setMatrixAt(i * TIES.length + k, M); });
    });
  }
  bed.receiveShadow = true; scene.add(bed, rails, ties);

  // ---------- マス（種類ごとにまとめて描く。上面に記号の絵） ----------
  function symTex(bg, sym, fg = '#fff') {
    return canvasTex(128, 128, x => {
      const base = new THREE.Color(bg), hi = base.clone().lerp(new THREE.Color('#ffffff'), .28).getStyle(), lo = base.clone().multiplyScalar(.82).getStyle();
      const g = x.createLinearGradient(0, 0, 0, 128); g.addColorStop(0, hi); g.addColorStop(1, lo);
      x.fillStyle = g; x.fillRect(0, 0, 128, 128);
      const rr = (o, r) => { x.beginPath(); x.roundRect(o, o, 128 - o * 2, 128 - o * 2, r); };
      x.strokeStyle = 'rgba(255,255,255,.9)'; x.lineWidth = 7; rr(11, 16); x.stroke();
      x.strokeStyle = 'rgba(0,0,0,.16)'; x.lineWidth = 2; rr(16, 12); x.stroke();
      x.fillStyle = 'rgba(255,255,255,.16)'; x.beginPath(); x.ellipse(44, 34, 42, 18, -.4, 0, 7); x.fill();   // つや
      x.font = '900 70px "Zen Maru Gothic", sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
      x.shadowColor = 'rgba(0,0,0,.35)'; x.shadowOffsetY = 3; x.shadowBlur = 2; x.fillStyle = fg; x.fillText(sym, 64, 70);
    });
  }
  // 本家と同じく、プラス（青）・マイナス（赤）・カード（黄）のマスは字を書かず色だけで見分ける。このゲームで足したマスは字を残す
  const SQ_KINDS = { plus: { ...SQ.plus, sym: '' }, minus: { ...SQ.minus, sym: '' }, shop: SQ.shop, warp: SQ.warp, lot: SQ.lot, dup: SQ.dup, home: SQ.home,
    card0: { color: CARD_TABLE[0].color, sym: '' }, card1: { color: CARD_TABLE[1].color, sym: '上' }, card2: { color: CARD_TABLE[2].color, sym: '特' } };
  const sqGeo = box(.72, .12, .72), sqMesh = {};
  // マスの下の白い台（タイルの縁どり）
  const sqBase = shadowy(new THREE.InstancedMesh(box(.86, .05, .86), flat('#f4ecd9'), nodes.length), false, true);
  scene.add(sqBase);
  for (const k in SQ_KINDS) {
    const { color, sym, fg } = SQ_KINDS[k], side = flat(new THREE.Color(color).multiplyScalar(.7));
    const top = lam('#ffffff', { map: symTex(color, sym, fg) });
    sqMesh[k] = shadowy(new THREE.InstancedMesh(sqGeo, [side, side, top, side, side, side], nodes.length), false, true);
    scene.add(sqMesh[k]);
  }
  function layoutSquares() {
    const M = new THREE.Matrix4(), buckets = {};
    nodes.forEach(n => { if (n.type === 'st') return; const k = n.type === 'card' ? 'card' + n.lv : n.type; (buckets[k] ??= []).push(n); });
    for (const k in sqMesh) {
      const list = buckets[k] || [];
      list.forEach((n, i) => { const [x, z] = W(n.gx, n.gy); M.makeTranslation(x, LAND + .1, z); sqMesh[k].setMatrixAt(i, M); });
      sqMesh[k].count = list.length; sqMesh[k].instanceMatrix.needsUpdate = true;
    }
    let b = 0;
    nodes.forEach(n => { if (n.type === 'st') return; const [x, z] = W(n.gx, n.gy); M.makeTranslation(x, LAND + .025, z); sqBase.setMatrixAt(b++, M); });
    sqBase.count = b; sqBase.instanceMatrix.needsUpdate = true;
  }

  // ---------- 駅（石の基壇・ホーム・窓と扉のある駅舎・切妻屋根。屋根が金色の駅は給油駅。大きな駅には時計塔） ----------
  const N = STATION_IDS.length;
  const stoneTex = canvasTex(64, 64, (x, w, h) => { x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h); x.strokeStyle = 'rgba(0,0,0,.18)'; x.lineWidth = 2;
    for (let y = 0; y <= h; y += 16) { x.beginPath(); x.moveTo(0, y); x.lineTo(w, y); x.stroke(); for (let px = (y / 16) % 2 ? 0 : 16; px < w; px += 32) { x.beginPath(); x.moveTo(px, y); x.lineTo(px, y + 16); x.stroke(); } } });
  const hallFront = canvasTex(128, 96, (x, w, h) => {
    x.fillStyle = '#fff8ea'; x.fillRect(0, 0, w, h);
    x.fillStyle = '#e4d6bb'; x.fillRect(0, h - 12, w, 12);                                    // 腰板
    x.fillStyle = '#28446e'; x.fillRect(w * .3, 6, w * .4, 18); x.fillStyle = '#fff'; x.font = '900 15px sans-serif'; x.textAlign = 'center'; x.fillText('駅', w / 2, 20);
    x.fillStyle = '#7a5434'; x.fillRect(w * .4, h * .38, w * .2, h * .62 - 12);               // 入口
    x.fillStyle = '#9fc3dc'; x.fillRect(w * .43, h * .44, w * .14, h * .2);
    [[.1, .4], [.7, .4]].forEach(([u, v]) => { x.fillStyle = '#5d7e96'; x.fillRect(w * u, h * v, w * .2, h * .3); x.fillStyle = 'rgba(255,255,255,.55)'; x.fillRect(w * u, h * v, w * .2, h * .07); x.fillStyle = '#fff'; x.fillRect(w * (u + .095), h * v, w * .01, h * .3); });
  });
  const hallSide = winTex(2, 1);
  const stoneMat = new THREE.MeshLambertMaterial({ color: '#c9c3b6', map: stoneTex });
  const base0 = shadowy(new THREE.InstancedMesh(box(1.08, .08, 1.08), stoneMat, N), false, true);
  const plat = shadowy(new THREE.InstancedMesh(box(1, .14, 1), flat('#ffffff'), N));
  const edge = new THREE.InstancedMesh(box(1.005, .02, .08), flat('#f2c94c'), N);           // ホームの黄色い線
  const hallMat = new THREE.MeshLambertMaterial({ map: hallSide }), hallTop = flat('#f2ead8');
  const hall = shadowy(new THREE.InstancedMesh(box(.62, .42, .48), [hallMat, hallMat, hallTop, hallTop, new THREE.MeshLambertMaterial({ map: hallFront }), hallMat], N));
  const roof = shadowy(new THREE.InstancedMesh(gable, flat('#ffffff'), N));
  const BIG_IDS = STATION_IDS.filter(id => BIG.includes(nodes[id].name));
  const clockFace = canvasTex(64, 128, (x, w, h) => {
    x.fillStyle = '#f6efe0'; x.fillRect(0, 0, w, h); x.fillStyle = '#e4d6bb'; x.fillRect(0, h - 10, w, 10);
    x.fillStyle = '#ffffff'; x.strokeStyle = '#3b3b3b'; x.lineWidth = 3; x.beginPath(); x.arc(w / 2, 30, 20, 0, 7); x.fill(); x.stroke();
    x.lineWidth = 3; x.beginPath(); x.moveTo(w / 2, 30); x.lineTo(w / 2, 16); x.moveTo(w / 2, 30); x.lineTo(w / 2 + 10, 34); x.stroke();
    x.fillStyle = '#5d7e96'; [62, 92].forEach(y => x.fillRect(w * .3, y, w * .4, 18));
  });
  const towerM = shadowy(new THREE.InstancedMesh(box(.24, .62, .24), [hallMat, hallMat, hallTop, hallTop, new THREE.MeshLambertMaterial({ map: clockFace }), hallMat], Math.max(1, BIG_IDS.length)));
  const towerRoof = shadowy(new THREE.InstancedMesh(new THREE.ConeGeometry(.21, .26, 4), flat('#2f4f6f'), Math.max(1, BIG_IDS.length)));
  const stScale = id => BIG.includes(nodes[id].name) ? 1.3 : 1;
  // 駅舎は線路の上に建てず、線路がつながっていない側に置いて線路のほうを向ける。
  // 四方に線路がある駅は、斜め奥の角に小さめに置く
  const stSide = id => {
    const n = nodes[id], has = d => adj[id].some(v => nodes[v].gx - n.gx === d[0] && nodes[v].gy - n.gy === d[1]);
    // 手前（カメラ側）には建てない：奥 → 右 → 左 → 奥の角 の順
    const side = [[0, -1], [1, 0], [-1, 0]].find(d => !has(d));
    if (side) return { dx: side[0], dz: side[1], ang: Math.atan2(-side[0], -side[1]), k: 1, off: .66 };
    return { dx: -.72, dz: -.72, ang: Math.atan2(1, 1), k: .72, off: .66 };
  };
  const annex = shadowy(new THREE.InstancedMesh(box(1, .2, 1), stoneMat, N), false, true);   // 駅舎の下の土台
  const stTop = id => LAND + .2 + (BIG.includes(nodes[id].name) ? 1.08 : .72);
  const sideOf = {};
  {
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color(), one = new THREE.Vector3(1, 1, 1);
    STATION_IDS.forEach((id, i) => {
      const n = nodes[id], [x, z] = W(n.gx, n.gy), s = stScale(id);
      M.compose(new THREE.Vector3(x, LAND + .04, z), q, one); base0.setMatrixAt(i, M);
      M.compose(new THREE.Vector3(x, LAND + .13, z), q, one); plat.setMatrixAt(i, M);
      const sd = stSide(id), hs = s * sd.k, hx = x + sd.dx * sd.off, hz = z + sd.dz * sd.off, hq = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), sd.ang);
      sideOf[id] = sd;
      M.compose(new THREE.Vector3(x + sd.dx * .38, LAND + .205, z + sd.dz * .38), hq, new THREE.Vector3(sd.k, 1, 1)); edge.setMatrixAt(i, M);   // ホームの黄色い線（線路ぎわ）
      M.compose(new THREE.Vector3(hx, LAND + .1, hz), hq, new THREE.Vector3(.74 * hs, 1, .6 * hs)); annex.setMatrixAt(i, M);
      M.compose(new THREE.Vector3(hx, LAND + .2 + .21 * hs, hz), hq, new THREE.Vector3(hs, hs, hs)); hall.setMatrixAt(i, M);
      M.compose(new THREE.Vector3(hx, LAND + .2 + .42 * hs, hz), hq, new THREE.Vector3(.76 * hs, .6 * hs, .6 * hs)); roof.setMatrixAt(i, M);
      plat.setColorAt(i, c.set('#efe5cf')); roof.setColorAt(i, c.set(n.refuel ? '#d9a521' : '#c23b2e'));
      blobs.push([x, z, .95]);
    });
    BIG_IDS.forEach((id, i) => {
      const n = nodes[id], [x, z] = W(n.gx, n.gy), sd = sideOf[id], a = sd.ang;
      // 時計塔は駅舎の横（駅舎から見て右うしろ）
      const tx = x + sd.dx * sd.off + Math.cos(a) * .5 * sd.k + Math.sin(a) * -.12, tz = z + sd.dz * sd.off - Math.sin(a) * .5 * sd.k + Math.cos(a) * -.12;
      M.compose(new THREE.Vector3(tx, LAND + .2 + .31, tz), q, one); towerM.setMatrixAt(i, M);
      M.compose(new THREE.Vector3(tx, LAND + .2 + .62 + .13, tz), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 4), one); towerRoof.setMatrixAt(i, M);
    });
    towerM.count = towerRoof.count = BIG_IDS.length;
  }
  scene.add(base0, plat, edge, annex, hall, roof, towerM, towerRoof);
  const stIndex = Object.fromEntries(STATION_IDS.map((id, i) => [id, i]));

  // ---------- 海の上を通る線路の橋脚 ----------
  {
    const spots = [];
    nodes.forEach(n => { if (!onLand(n.gx, n.gy)) spots.push([n.gx, n.gy]); adj[n.id].forEach(v => { const m = nodes[v]; if (v > n.id && !onLand((n.gx + m.gx) / 2, (n.gy + m.gy) / 2)) spots.push([(n.gx + m.gx) / 2, (n.gy + m.gy) / 2]); }); });
    const pier = shadowy(new THREE.InstancedMesh(box(.5, 1, .16), stoneMat, Math.max(1, spots.length)));
    const M = new THREE.Matrix4(), q = new THREE.Quaternion();
    spots.forEach(([gx, gy], i) => { const [x, z] = W(gx, gy); M.compose(new THREE.Vector3(x, LAND / 2, z), q, new THREE.Vector3(1, LAND, 1)); pier.setMatrixAt(i, M); });
    pier.count = spots.length; scene.add(pier);
  }

  // ---------- 名所（金沢駅の鼓の門・岬の灯台） ----------
  const landmark = (name, build) => { const id = STATION_IDS.find(i => nodes[i].name === name); if (id !== undefined) build(nodes[id]); };
  landmark('金沢', n => {   // 鼓をかたどった2本の柱と、その上の梁
    const [x, z] = W(n.gx, n.gy), g = new THREE.Group(), wm = flat('#8a5a32');
    const drum = new THREE.LatheGeometry([[.09, 0], [.05, .3], [.035, .45], [.05, .6], [.09, .9]].map(([a, b]) => new THREE.Vector2(a, b)), 10);
    [-.42, .42].forEach(dx => { const d = shadowy(new THREE.Mesh(drum, wm)); d.position.set(dx, 0, 0); g.add(d); });
    const beam1 = shadowy(new THREE.Mesh(box(1.15, .07, .14), wm)); beam1.position.y = .93; g.add(beam1);
    const beam2 = shadowy(new THREE.Mesh(box(1.3, .05, .3), flat('#6b4426'))); beam2.position.y = 1; g.add(beam2);
    const [ox, oz] = W(n.gx + GATE[0], n.gy + GATE[1]); g.position.set(ox, LAND, oz); g.scale.setScalar(.85); scene.add(g); blobs.push([ox, oz, .7]);
  });
  landmark('狼煙', n => {   // 岬の白い灯台
    let best = null, bd = 1e9;
    for (let a = 0; a < 16; a++) { const gx = n.gx + Math.cos(a / 16 * 7) * 1.2, gy = n.gy + Math.sin(a / 16 * 7) * 1.2; if (!free(gx, gy, .2)) continue; const d = -gx + gy * .5; if (d < bd) { bd = d; best = [gx, gy]; } }
    if (!best) return;
    mark(...best, .2);
    const [x, z] = W(...best), g = new THREE.Group();
    const body = shadowy(new THREE.Mesh(new THREE.CylinderGeometry(.11, .17, .9, 10), flat('#ffffff'))); body.position.y = .45; g.add(body);
    const room = new THREE.Mesh(new THREE.CylinderGeometry(.1, .1, .14, 10), new THREE.MeshBasicMaterial({ color: '#fff2a6' })); room.position.y = .97; g.add(room);
    const cap = shadowy(new THREE.Mesh(new THREE.ConeGeometry(.13, .14, 10), flat('#c23b2e'))); cap.position.y = 1.11; g.add(cap);
    g.position.set(x, LAND, z); scene.add(g); blobs.push([x, z, .5]);
  });

  // ---------- 足もとの影（影を描かない画質でも建物が浮いて見えないように） ----------
  {
    const bm = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: blobTex, color: '#203018', transparent: true, opacity: .28, depthWrite: false }), blobs.length);
    const M = new THREE.Matrix4(), q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2);
    blobs.forEach(([x, z, r], i) => { M.compose(new THREE.Vector3(x, LAND + .036, z), q, new THREE.Vector3(r * 1.6, r * 1.6, 1)); bm.setMatrixAt(i, M); });
    bm.renderOrder = -1; scene.add(bm);
  }

  // ---------- 漁船（沖でゆれる） ----------
  const boats = [];
  {
    seed = 61;
    const coast = offsetPoly(ishiPts, 2.2).concat(offsetPoly(notoPts, 1.6));
    for (let k = 0; k < 400 && boats.length < 16; k++) {
      const [gx, gy] = coast[Math.floor(rand() * coast.length)];
      if (onLand(gx, gy) || gx < TX0 + 2 || gx > TX1 - 2 || gy < TY0 + 2 || gy > TY1 - 2 || boats.some(b => Math.hypot(b.gx - gx, b.gy - gy) < 6)) continue;
      boats.push({ gx, gy, rot: rand() * 7, ph: rand() * 7 });
    }
    const hullGeo = (() => { const sh = new THREE.Shape(); sh.moveTo(-.13, -.3); sh.lineTo(.13, -.3); sh.lineTo(.13, .18); sh.lineTo(0, .36); sh.lineTo(-.13, .18); sh.closePath();
      const g = new THREE.ExtrudeGeometry(sh, { depth: .1, bevelEnabled: false }); g.rotateX(Math.PI / 2); g.translate(0, .1, 0); return g; })();
    boats.forEach(b => {
      const g = new THREE.Group();
      g.add(shadowy(new THREE.Mesh(hullGeo, flat('#f4f4f0'))));
      const band = new THREE.Mesh(box(.27, .03, .5), flat(rand() < .5 ? '#2f6fb0' : '#c23b2e')); band.position.set(0, .02, -.03); g.add(band);
      const cab = shadowy(new THREE.Mesh(box(.16, .12, .14), flat('#ffffff'))); cab.position.set(0, .16, -.1); g.add(cab);
      const mast = new THREE.Mesh(box(.02, .22, .02), flat('#555')); mast.position.set(0, .28, .02); g.add(mast);
      const [x, z] = W(b.gx, b.gy); g.position.set(x, .04, z); g.rotation.y = b.rot; b.g = g; scene.add(g);
    });
  }

  // ---------- 温泉の湯けむり ----------
  const steam = [];
  STATION_IDS.forEach(id => {
    const n = nodes[id]; if (!n.name.includes('温泉')) return;
    const [x, z] = W(n.gx, n.gy);
    for (let k = 0; k < 3; k++) {
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTex, transparent: true, depthWrite: false, opacity: 0 }));
      sp.userData = { x: x - .38 + k * .05, z: z + .05, ph: k / 3 }; scene.add(sp); steam.push(sp);
    }
  });

  // ---------- 雲（引いて見たときだけ見える） ----------
  const clouds = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshLambertMaterial({ color: '#ffffff', transparent: true, opacity: 0, depthWrite: false }), 40);
  const cloudData = [];
  { seed = 71;
    for (let c = 0; c < 10; c++) { const cx = tx0 + rand() * TW, cz = tz0 + rand() * TD, sc = 1.6 + rand() * 1.6; for (let k = 0; k < 4; k++) cloudData.push([cx, cz, (k - 1.5) * sc * .9, (rand() - .5) * sc * .6, sc * (k === 1 || k === 2 ? 1 : .7), 14 + rand() * 3]); } }
  clouds.visible = false; scene.add(clouds);

  // ---------- 駅名の札（HTML） ----------
  const labels = new Map();
  STATION_IDS.forEach(id => {
    const n = nodes[id], d = document.createElement('button');
    d.className = 'lbl' + (BIG.includes(n.name) ? ' big' : '') + (n.refuel ? ' fuel' : '');
    d.innerHTML = `<b>${n.name}</b><span class="pips"></span>`;
    d.onclick = e => { e.stopPropagation(); onPick?.(id); };
    d.onmouseenter = () => onHover?.(id);
    overlay.append(d);
    labels.set(id, { el: d, big: BIG.includes(n.name), pos: new THREE.Vector3(W(n.gx, n.gy)[0], stTop(id) + .25, W(n.gx, n.gy)[1]) });
  });

  // ---------- 列車のコマ ----------
  const tokens = [];
  function makeTrain(color) {
    const g = new THREE.Group();
    const add = (geo, mat, x, y, z) => { const m = shadowy(new THREE.Mesh(geo, mat), true, false); m.position.set(x, y, z); g.add(m); return m; };
    add(box(.4, .26, .84), flat(color), 0, .2, 0);
    add(box(.41, .05, .85), flat('#e0b13a'), 0, .13, 0);
    add(box(.42, .08, .66), flat('#1f2c44'), 0, .25, -.02);
    add(box(.3, .09, .03), flat('#1f2c44'), 0, .25, .42);
    add(box(.36, .05, .78), flat('#e6e2da'), 0, .355, 0);
    [-.2, 0, .2].forEach(z => add(box(.43, .055, .015), flat(color), 0, .25, z));            // 窓の間の柱
    add(box(.34, .02, .05), flat('#8a8f98'), 0, .39, -.12);                                    // 屋根の機器
    { const pg = new THREE.Group(); pg.position.set(0, .38, .12); g.add(pg);                   // パンタグラフ
      [[.7, -.06], [-.7, .06]].forEach(([r, z]) => { const a = new THREE.Mesh(box(.018, .02, .2), flat('#3c4048')); a.rotation.x = r; a.position.set(0, .06, z); pg.add(a); });
      const bar = new THREE.Mesh(box(.26, .02, .03), flat('#3c4048')); bar.position.y = .12; pg.add(bar); }
    const lightM = new THREE.MeshBasicMaterial({ color: '#fff6c2' });
    [-.12, .12].forEach(x => add(box(.07, .045, .02), lightM, x, .14, .425));                  // 前照灯
    add(box(.3, .05, .02), flat('#e0b13a'), 0, .3, .425);                                       // 行き先表示
    const wg = new THREE.CylinderGeometry(.07, .07, .44, 10), wm = flat('#222428');
    [-.26, .26].forEach(z => { const w = add(wg, wm, 0, .07, z); w.rotation.z = Math.PI / 2; });
    g.scale.setScalar(1.2);
    return g;
  }
  // ---------- 急行カードで乗りかえる列車（カードの絵に合わせたオリジナルの模型。持ち主の色の帯つき） ----------
  // のと急行＝赤い気動車、かが特急＝丸い鼻の黄色い特急、白山号＝白と青のとがった鼻、金箔ライナー＝金色の気動車、九谷流星号＝銀の車体に五色の光の尾
  const shiny = (color, spec = '#ffffff', sh = 70) => new THREE.MeshPhongMaterial({ color, specular: spec, shininess: sh, flatShading: true });
  const glassM = new THREE.MeshPhongMaterial({ color: '#16213a', specular: '#9fc4ff', shininess: 90 });
  const headM = new THREE.MeshBasicMaterial({ color: '#fff6c2' });
  const KUTANI = ['#1f4aa8', '#2f9e5a', '#f2c230', '#7b4bb0', '#d6453d'];   // 九谷五彩（紺青・緑・黄・紫・赤）
  const trailTex = canvasTex(64, 256, (x, w, h) => {
    KUTANI.forEach((c, k) => { x.fillStyle = c; x.fillRect(k * w / 5, 0, w / 5 + 1, h); });
    x.globalCompositeOperation = 'destination-in';
    const gr = x.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(0,0,0,.95)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = gr; x.fillRect(0, 0, w, h);
  }, [1, 1]);
  const sparkGeo = new THREE.OctahedronGeometry(.045);
  function makeVehicle(kind, color) {
    const g = new THREE.Group(), anim = [];
    const add = (geo, mat, x, y, z, par = g) => { const m = shadowy(new THREE.Mesh(geo, mat), true, false); m.position.set(x, y, z); par.add(m); return m; };
    const wheels = zs => { const wg = new THREE.CylinderGeometry(.07, .07, .44, 10), wm = flat('#222428'); zs.forEach(z => { add(wg, wm, 0, .07, z).rotation.z = Math.PI / 2; add(box(.3, .06, .2), wm, 0, .07, z); }); };
    const band = (len, y = .12, z = 0) => add(box(.41, .045, len), flat(color), 0, y, z);          // 持ち主の色の帯
    // 前も後ろも平らな車体（気動車・ふつうの電車）
    const railcar = (len, bodyM, frontM, roofM, diesel) => {
      add(box(.4, .27, len), bodyM, 0, .21, 0);
      add(box(.415, .075, len - .24), glassM, 0, .26, 0);
      [-1, 1].forEach(s => {
        add(box(.41, .27, .04), frontM, 0, .21, s * len / 2);
        add(box(.3, .09, .02), glassM, 0, .27, s * (len / 2 + .02));
        [-.12, .12].forEach(x => add(box(.06, .04, .02), headM, x, .15, s * (len / 2 + .02)));
      });
      add(box(.36, .05, len - .04), roofM, 0, .365, 0);
      if (diesel) { add(new THREE.CylinderGeometry(.03, .03, .08, 8), flat('#3c4048'), .08, .42, len / 2 - .2); add(box(.22, .05, .18), flat('#b8bcc4'), 0, .41, -.1); }
      band(len + .01); wheels([-len / 2 + .18, len / 2 - .18]);
    };
    // 丸い鼻・とがった鼻の特急（前が +z）
    const express = (len, bodyM, noseLen, pointed, noseM = bodyM, stripeM) => {
      add(box(.38, .27, len), bodyM, 0, .21, 0);
      add(box(.395, .07, len - .1), glassM, 0, .27, 0);
      if (stripeM) add(box(.39, .035, len + .01), stripeM, 0, .2, 0);
      const nose = new THREE.Mesh(pointed ? new THREE.ConeGeometry(.19, noseLen, 14) : new THREE.SphereGeometry(.19, 16, 12), noseM);
      if (pointed) { nose.rotation.x = Math.PI / 2; nose.scale.set(1, 1, .72); nose.position.set(0, .19, len / 2 + noseLen / 2); }
      else { nose.scale.set(1, .72, noseLen / .19 / 2); nose.position.set(0, .21, len / 2); }
      g.add(shadowy(nose, true, false));
      const visor = new THREE.Mesh(new THREE.SphereGeometry(.15, 14, 10), glassM);              // 運転席の窓
      visor.scale.set(.95, .42, pointed ? 1.3 : 1.05); visor.position.set(0, .3, len / 2 + (pointed ? .1 : .06)); g.add(visor);
      [-.1, .1].forEach(x => add(box(.05, .03, .03), headM, x, .15, len / 2 + (pointed ? noseLen * .55 : .17)));
      add(box(.34, .05, len - .04), bodyM, 0, .36, 0);
      add(box(.38, .1, .03), bodyM, 0, .21, -len / 2);
      band(len + .01, .1); wheels([-len / 2 + .2, len / 2 - .2]);
    };
    if (kind === 'noto') railcar(.92, flat('#c8352e'), flat('#f1c94a'), flat('#e8e2d6'), true);
    else if (kind === 'kaga') express(.92, shiny('#f3c534', '#fff4c0', 50), .5, false, shiny('#f3c534', '#fff4c0', 50));
    else if (kind === 'hakusan') express(1.0, shiny('#f4f6fa', '#ffffff', 60), .62, true, shiny('#f4f6fa', '#ffffff', 60), flat('#1f4aa8'));
    else if (kind === 'kinpaku') {
      const gold = shiny('#d29f22', '#fff3b8', 110);
      railcar(.92, gold, gold, shiny('#f2cf6a', '#fff6c8', 90), true);
      // 金箔が舞う
      const sm = new THREE.MeshBasicMaterial({ color: '#ffe27a' });
      const sp = Array.from({ length: 10 }, (_, k) => { const m = new THREE.Mesh(sparkGeo, sm); g.add(m); return { m, ph: k / 10 * Math.PI * 2, r: .38 + (k % 3) * .08 }; });
      anim.push(t => sp.forEach(({ m, ph, r }) => { const a = t * 2.2 + ph; m.position.set(Math.cos(a) * r, .2 + ((t * .5 + ph) % 1) * .45, Math.sin(a) * r * 1.4); m.rotation.y = t * 4 + ph; }));
    } else if (kind === 'ryusei') {
      express(1.0, shiny('#d9dee8', '#ffffff', 100), .66, true, shiny('#eef1f6', '#ffffff', 100), flat('#3a4f8f'));
      // 五色の光の尾（上から見えるように寝かせた帯と立てた帯の2枚）
      const tm = new THREE.MeshBasicMaterial({ map: trailTex, transparent: true, depthWrite: false, side: THREE.DoubleSide });
      const L = 2.4, flatT = new THREE.Mesh(new THREE.PlaneGeometry(.34, L), tm), upT = new THREE.Mesh(new THREE.PlaneGeometry(.34, L), tm);
      // 帯の濃いほう（テクスチャの上）が列車の側に来るよう +x に90°。立てた帯はその帯を z 軸のまわりに90°起こしたもの
      flatT.rotation.x = Math.PI / 2; flatT.position.set(0, .4, -.5 - L / 2);
      upT.rotation.x = Math.PI / 2;
      const upG = new THREE.Group(); upG.position.set(0, .3, -.5 - L / 2); upG.rotation.z = Math.PI / 2; upG.add(upT);
      g.add(flatT, upG);
      const sm = new THREE.MeshBasicMaterial({ color: '#fff7c8' });
      const st = Array.from({ length: 8 }, (_, k) => { const m = new THREE.Mesh(sparkGeo, sm); g.add(m); return { m, ph: k / 8 }; });
      anim.push(t => {
        flatT.position.y = .4 + Math.sin(t * 3) * .03; upG.rotation.z = Math.PI / 2 + Math.sin(t * 2.4) * .08;
        st.forEach(({ m, ph }) => { const u = (t * .6 + ph) % 1; m.position.set(Math.sin(ph * 40 + t) * .3, .3 + Math.cos(ph * 30) * .15, -.6 - u * 2.2); m.scale.setScalar(1.2 - u); m.rotation.y = t * 5; });
      });
    }
    g.userData.anim = anim;
    return g;
  }
  // 乗り物を替える（kind が null ならふだんの電車にもどす）
  function setVehicle(i, kind) {
    const t = tokens[i]; if (!t || (t.vehicle || null) === (kind || null)) return;
    const src = kind ? makeVehicle(kind, t.color) : makeTrain(t.color);
    t.g.clear(); [...src.children].forEach(c => t.g.add(c));
    t.anim = src.userData.anim || []; t.vehicle = kind || null;
    puff(t.g.position.clone().setY(t.g.position.y + .3), 16, .7);
  }
  const ringGeo = new THREE.RingGeometry(.42, .56, 32);
  function setPlayers(list) {
    tokens.forEach(t => { scene.remove(t.g, t.ring); t.tag.remove(); });
    tokens.length = 0;
    list.forEach((p, i) => {
      const g = makeTrain(p.color);
      const ring = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: p.color, transparent: true, opacity: .9, depthWrite: false }));
      ring.rotation.x = -Math.PI / 2; ring.visible = false;
      const tag = document.createElement('div'); tag.className = 'ttag'; tag.style.background = p.color; tag.textContent = p.name[0];
      overlay.append(tag);
      scene.add(g, ring);
      tokens.push({ g, ring, tag, node: p.pos, pos: new THREE.Vector3(), hop: 0, color: p.color, anim: [], vehicle: null });
      placeToken(i, p.pos);
    });
  }
  // ---------- 線路の上を走る ----------
  // コマはいつもレールの中心線の上にいる。同じマスに何台かいるときは、線路の上に前後に並ぶ（あとから来た列車はうしろで止まる）
  const railY = id => LAND + (nodes[id].type === 'st' ? .2 : .16);
  const center = id => { const n = nodes[id], [x, z] = W(n.gx, n.gy); return new THREE.Vector3(x, railY(id), z); };
  const dirOf = (a, b) => { const p = center(a), q = center(b); return new THREE.Vector3(Math.sign(q.x - p.x), 0, Math.sign(q.z - p.z)); };
  const headingVec = yaw => new THREE.Vector3(Math.round(Math.sin(yaw)), 0, Math.round(Math.cos(yaw)));
  const yawOf = d => Math.atan2(d.x, d.z);
  // 止まれる場所の候補：マスの中心 → 来た線路のうしろ → 前の線路 → ほかの線路。どれも実際にある線路の上。
  // 4台目以降は横の待避線（駅では駅舎と反対側）
  const PARK = .86;
  const hasLink = (id, d) => adj[id].some(v => dirOf(id, v).dot(d) > .9);
  function parkSpots(id, head) {
    const c = center(id), out = [{ pos: c.clone(), head: head.clone(), via: true }];
    const back = head.clone().negate();
    if (hasLink(id, back)) out.push({ pos: c.clone().addScaledVector(back, PARK), head: head.clone(), via: false });
    if (hasLink(id, head)) out.push({ pos: c.clone().addScaledVector(head, PARK), head: head.clone(), via: true });
    adj[id].map(v => dirOf(id, v)).filter(d => Math.abs(d.dot(head)) < .1)
      .forEach(d => out.push({ pos: c.clone().addScaledVector(d, PARK), head: d, via: true }));
    const side = new THREE.Vector3(head.z, 0, -head.x), sd = sideOf[id];
    if (sd && side.x * sd.dx + side.z * sd.dz > 0) side.negate();
    out.push({ pos: c.clone().addScaledVector(side, .46), head: head.clone(), via: true });
    return out;
  }
  // そのマスで空いている止まり場所（自分以外の止まっている列車の数で決める）
  const slotAt = (i, id) => tokens.filter((t, k) => k !== i && t.node === id && !t.moving).length;
  const parkSpot = (i, id, head) => { const sp = parkSpots(id, head); return sp[Math.min(slotAt(i, id), sp.length - 1)]; };
  // 置くときの向き：うしろに線路がある向き（＝その線路から来た向き）
  function restHeading(t, id) {
    const links = adj[id].map(v => dirOf(id, v)), h = headingVec(t.g.rotation.y), both = d => hasLink(id, d) && hasLink(id, d.clone().negate());
    if (both(h)) return h;                                     // 通り抜けの線路に沿っている
    const thru = links.find(both); if (thru) return thru.clone();
    if (hasLink(id, h.clone().negate())) return h;
    return links.length ? links[0].clone().negate() : h;
  }
  function placeToken(i, id) {
    const t = tokens[i]; t.node = id;
    const sp = parkSpot(i, id, restHeading(t, id));
    t.pos.copy(sp.pos); t.g.position.copy(t.pos); t.g.rotation.y = yawOf(sp.head);
  }
  // 折れ線の角を円弧で丸めた道のりを、細かい点の列にする
  function railPolyline(wps) {
    const out = [wps[0].clone()];
    for (let k = 1; k < wps.length - 1; k++) {
      const a = wps[k - 1], b = wps[k], c = wps[k + 1];
      const d1 = b.clone().sub(a).setY(0), d2 = c.clone().sub(b).setY(0), l1 = d1.length(), l2 = d2.length();
      if (l1 < 1e-4 || l2 < 1e-4) { out.push(b.clone()); continue; }
      d1.divideScalar(l1); d2.divideScalar(l2);
      const dot = d1.dot(d2);
      if (dot > .999 || dot < -.999) { out.push(b.clone()); continue; }   // まっすぐ、または行き止まりで折り返し
      const r = Math.min(.5, l1 / 2, l2 / 2);                              // 直角の角を半径 r の円弧で
      const p0 = b.clone().addScaledVector(d1, -r), p1 = b.clone().addScaledVector(d2, r);
      for (let j = 0; j <= 8; j++) {                                        // 2次ベジェで円弧に近い形
        const u = j / 8, m = 1 - u;
        out.push(new THREE.Vector3(m * m * p0.x + 2 * m * u * b.x + u * u * p1.x, m * m * p0.y + 2 * m * u * b.y + u * u * p1.y, m * m * p0.z + 2 * m * u * b.z + u * u * p1.z));
      }
    }
    out.push(wps.at(-1).clone());
    return out;
  }
  // 線路に沿って走る：角は円弧で曲がり、走り出しは加速・止まる前は減速。マスを通るたびに onStep(k) を呼ぶ
  function runPath(i, path, msPerStep, onStep) {
    const t = tokens[i];
    if (!path.length) return Promise.resolve();
    const from = t.node, ids = [from, ...path];
    const endHead = dirOf(ids.at(-2), ids.at(-1));
    t.moving = true;
    const spot = parkSpot(i, path.at(-1), endHead), end = spot.pos;
    // 通る点：いまの位置 → 出発マスの中心 → 途中のマスの中心 → 止まる位置
    const wps = [t.g.position.clone()];
    const c0 = center(from);
    if (wps[0].distanceTo(c0) > .05) wps.push(c0);
    path.slice(0, -1).forEach(id => wps.push(center(id)));
    const last = center(path.at(-1));
    // うしろに並ぶときは中心まで行かずに手前で止まる。ほかは中心を通ってから
    if (spot.via && last.distanceTo(end) > .01) wps.push(last);
    wps.push(end);
    const pts = railPolyline(wps);
    const cum = [0]; for (let k = 1; k < pts.length; k++) cum.push(cum[k - 1] + pts[k].distanceTo(pts[k - 1]));
    const L = cum.at(-1) || 1;
    // 各マスを通る道のり：マスの中心にいちばん近い点
    const at = path.map((id, k) => {
      if (k === path.length - 1) return L;
      const c = center(id); let best = 0, bd = Infinity;
      pts.forEach((p, j) => { const d = (p.x - c.x) ** 2 + (p.z - c.z) ** 2; if (d < bd) { bd = d; best = j; } });
      return cum[best];
    });
    for (let k = 1; k < at.length; k++) at[k] = Math.max(at[k], at[k - 1]);
    const T = msPerStep * path.length, ta = Math.min(T * .3, 450), vmax = L / (T - ta);   // 加速・減速は同じ長さ
    const dist = s => s < ta ? vmax / ta * s * s / 2 : s < T - ta ? vmax * (s - ta / 2) : L - vmax / ta * (T - s) ** 2 / 2;
    const pointAt = d => {
      let lo = 0, hi = cum.length - 1;
      while (hi - lo > 1) { const m = (lo + hi) >> 1; if (cum[m] <= d) lo = m; else hi = m; }
      const seg = cum[hi] - cum[lo] || 1, u = Math.min(1, Math.max(0, (d - cum[lo]) / seg));
      return { p: pts[lo].clone().lerp(pts[hi], u), dir: pts[hi].clone().sub(pts[lo]).setY(0) };
    };
    let next = 0, yaw = t.g.rotation.y, lastD = 0;
    return new Promise(res => {
      const t0 = performance.now();
      const tick = now => {
        const s = Math.min(T, now - t0), d = Math.min(L, Math.max(0, dist(s)));
        const { p, dir } = pointAt(d);
        t.g.position.copy(p); t.pos.copy(p);
        if (dir.lengthSq() > 1e-8) {
          // 車体の向きは進んだ道のりに応じてなめらかに線路の向きへ（その場でくるっと回らない）
          const want = Math.atan2(dir.x, dir.z);
          let dy = want - yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
          yaw += dy * (1 - Math.exp(-(d - lastD) / .08));
          t.g.rotation.y = yaw;
        }
        lastD = d;
        while (next < path.length && (at[next] <= d + 1e-4 || s >= T)) { t.node = path[next]; onStep?.(next); next++; }
        if (s < T) requestAnimationFrame(tick);
        else { t.moving = false; t.g.position.copy(end); t.pos.copy(end); t.g.rotation.y = yawOf(spot.head); res(); }
      };
      requestAnimationFrame(tick);
    });
  }
  let curPlayer = -1;
  const setCurrent = i => { curPlayer = i; tokens.forEach((t, k) => { t.ring.visible = k === i; }); };

  // ---------- 厄介者：ふぶき小僧（わらの帽子と蓑をつけた雪ん子。three.js で組み立てた模型） ----------
  // 本家の貧乏神のように、付いた人の列車のそばに浮かんでついて回る。登場・乗り移り・大ふぶきへの変身・いたずら・居眠りの動きがある
  const strawTex = canvasTex(256, 128, (x, w, h) => {
    x.fillStyle = '#c99a52'; x.fillRect(0, 0, w, h);
    for (let k = 0; k < 150; k++) {
      const px = Math.random() * w, c = ['#e2bb6e', '#a97a37', '#d8ad5d', '#8f6630', '#f0cf86'][k % 5];
      x.strokeStyle = c; x.globalAlpha = .55 + Math.random() * .45; x.lineWidth = 1 + Math.random() * 2.2;
      x.beginPath(); x.moveTo(px, -2); x.lineTo(px + (Math.random() - .5) * 8, h + 2); x.stroke();
    }
    x.globalAlpha = 1;
  }, [1, 1]);
  strawTex.wrapS = THREE.RepeatWrapping;
  const FACES = {};
  const faceTex = kind => FACES[kind] ??= canvasTex(256, 256, (x, w, h) => {
    x.lineCap = 'round'; x.lineJoin = 'round';
    const ink = '#2a1d1a', mouthIn = '#8a2a33';
    x.fillStyle = 'rgba(255,110,120,.5)';                                    // ほっぺ
    [[60, 156], [196, 156]].forEach(([cx, cy]) => { x.beginPath(); x.ellipse(cx, cy, 24, 14, 0, 0, Math.PI * 2); x.fill(); });
    // 前髪（毛先をぎざぎざに）
    x.fillStyle = '#2b2f3a'; x.beginPath(); x.moveTo(0, 0); x.lineTo(256, 0); x.lineTo(256, 70);
    [[232, 62], [214, 84], [196, 60], [172, 80], [150, 58], [128, 76], [106, 58], [84, 80], [60, 60], [42, 84], [24, 62], [0, 70]].forEach(([px, py]) => x.lineTo(px, py));
    x.closePath(); x.fill();
    x.strokeStyle = ink; x.fillStyle = ink; x.lineWidth = 9;
    const eye = (cx, cy, rx = 12, ry = 17) => { x.fillStyle = ink; x.beginPath(); x.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.arc(cx - 4, cy - 6, 4.5, 0, Math.PI * 2); x.fill(); };
    const arc = (cx, cy, r, a0, a1) => { x.beginPath(); x.arc(cx, cy, r, a0, a1); x.stroke(); };
    const line = (...p) => { x.beginPath(); x.moveTo(p[0], p[1]); for (let k = 2; k < p.length; k += 2) x.lineTo(p[k], p[k + 1]); x.stroke(); };
    const openMouth = (y0, y1, wd) => { x.fillStyle = mouthIn; x.beginPath(); x.moveTo(128 - wd, y0); x.quadraticCurveTo(128, y0 + 8, 128 + wd, y0); x.quadraticCurveTo(128, y1 + 14, 128 - wd, y0); x.fill();
      x.fillStyle = '#ff8f9a'; x.beginPath(); x.ellipse(128, y1 - 6, wd * .45, 7, 0, 0, Math.PI * 2); x.fill(); };
    if (kind === 'happy') { arc(86, 132, 16, Math.PI * 1.1, Math.PI * 1.9); arc(170, 132, 16, Math.PI * 1.1, Math.PI * 1.9); openMouth(160, 196, 30); }
    if (kind === 'sly') {
      eye(88, 128); eye(168, 128);
      x.fillStyle = '#ffe3cc'; x.fillRect(66, 100, 46, 22); x.fillRect(146, 100, 46, 22);   // 半目
      x.lineWidth = 7; line(70, 120, 106, 117); line(150, 117, 186, 120);
      x.lineWidth = 8; line(66, 92, 104, 102); line(152, 102, 190, 92);                       // いたずらな眉
      x.lineWidth = 8; x.beginPath(); x.moveTo(104, 172); x.quadraticCurveTo(136, 190, 160, 164); x.stroke();
    }
    if (kind === 'sleep') { arc(86, 124, 15, Math.PI * .15, Math.PI * .85); arc(170, 124, 15, Math.PI * .15, Math.PI * .85); x.lineWidth = 6; x.beginPath(); x.ellipse(128, 178, 8, 10, 0, 0, Math.PI * 2); x.stroke(); }
    if (kind === 'oh') { eye(88, 126, 14, 19); eye(168, 126, 14, 19); x.fillStyle = mouthIn; x.beginPath(); x.ellipse(128, 180, 14, 18, 0, 0, Math.PI * 2); x.fill(); }
    if (kind === 'cry') {
      x.lineWidth = 9; line(72, 114, 100, 128, 72, 142); line(184, 114, 156, 128, 184, 142);
      openMouth(162, 200, 34);
      x.fillStyle = '#7cc4ff'; [[64, 150], [192, 150]].forEach(([cx, cy]) => { x.beginPath(); x.moveTo(cx, cy); x.quadraticCurveTo(cx - 12, cy + 26, cx, cy + 30); x.quadraticCurveTo(cx + 12, cy + 26, cx, cy); x.fill(); });
    }
    if (kind === 'angry') {
      eye(90, 132, 13, 15); eye(166, 132, 13, 15);
      x.lineWidth = 11; line(62, 96, 108, 116); line(148, 116, 194, 96);
      x.fillStyle = mouthIn; x.beginPath(); x.moveTo(94, 190); x.quadraticCurveTo(128, 158, 162, 190); x.closePath(); x.fill();
      x.fillStyle = '#fff'; x.beginPath(); x.moveTo(104, 182); x.lineTo(112, 172); x.lineTo(120, 180); x.lineTo(128, 168); x.lineTo(136, 180); x.lineTo(144, 172); x.lineTo(152, 182); x.closePath(); x.fill();
    }
  });
  function makeImp() {
    const g = new THREE.Group(), body = new THREE.Group(); g.add(body);
    const soft = c => new THREE.MeshLambertMaterial({ color: c });
    const straw = new THREE.MeshLambertMaterial({ map: strawTex, side: THREE.DoubleSide });
    const add = (geo, mat, x, y, z, parent = body) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = true; parent.add(m); return m; };
    const white = soft('#f6f4ef'), skin = soft('#ffe3cc'), rope = soft('#7a4f25'), sandal = soft('#b88a4a');
    // 足とわらじ
    [-.055, .055].forEach(x => { add(new THREE.CylinderGeometry(.04, .045, .13, 10), white, x, .085, 0); add(new THREE.BoxGeometry(.07, .025, .12), sandal, x, .012, .015); });
    // 着物と帯
    add(new THREE.CylinderGeometry(.1, .14, .3, 16), white, 0, .29, 0);
    add(new THREE.CylinderGeometry(.122, .128, .035, 16), rope, 0, .3, 0);
    // 蓑（ふちがぎざぎざのわら。前はあいていて着物が見える）
    const cape = (rt, rb, ht, y, gap, jag) => {
      const geo = new THREE.CylinderGeometry(rt, rb, ht, 36, 3, true, gap / 2, Math.PI * 2 - gap);
      const p = geo.attributes.position;
      for (let k = 0; k < p.count; k++) if (p.getY(k) < -ht / 2 + .001) { const a = Math.atan2(p.getX(k), p.getZ(k)), r = 1 + (Math.random() - .3) * .08; p.setXYZ(k, p.getX(k) * r, p.getY(k) - Math.random() * jag, p.getZ(k) * r); void a; }
      geo.computeVertexNormals();
      return add(geo, straw, 0, y, 0);
    };
    cape(.12, .26, .36, .3, .9, .06);
    cape(.11, .22, .16, .44, .7, .045);
    // 首のひも（ちょう結び）
    add(new THREE.TorusGeometry(.03, .01, 6, 12), rope, -.028, .5, .125).rotation.y = .3;
    add(new THREE.TorusGeometry(.03, .01, 6, 12), rope, .028, .5, .125).rotation.y = -.3;
    [-.02, .02].forEach(x => { const s = add(new THREE.CylinderGeometry(.008, .008, .09, 5), rope, x, .45, .128); s.rotation.z = x * 8; });
    // 腕（肩を軸に動かせる）。右手には雪玉を持てる
    const arm = side => {
      const pv = new THREE.Group(); pv.position.set(side * .17, .47, .05); body.add(pv);
      const a = add(new THREE.CylinderGeometry(.038, .05, .19, 10), white, 0, -.095, 0, pv);
      add(new THREE.SphereGeometry(.042, 12, 10), skin, 0, -.19, 0, pv);
      pv.rotation.z = side * .35; void a;
      return pv;
    };
    const armL = arm(1), armR = arm(-1);
    const ball = add(new THREE.SphereGeometry(.065, 14, 12), soft('#ffffff'), 0, -.24, .03, armR); ball.visible = false;
    // 頭・前髪・顔
    const head = new THREE.Group(); head.position.y = .63; body.add(head);
    add(new THREE.SphereGeometry(.17, 28, 22), skin, 0, 0, 0, head);
    add(new THREE.SphereGeometry(.174, 28, 12, 0, Math.PI * 2, 0, 1.05), soft('#2b2f3a'), 0, 0, 0, head);   // 帽子の下の髪（前髪は顔の絵）
    const faceMat = new THREE.MeshBasicMaterial({ map: faceTex('happy'), transparent: true, depthWrite: false });
    const face = new THREE.Mesh(new THREE.SphereGeometry(.1715, 24, 18, Math.PI / 2 - .85, 1.7, Math.PI / 2 - .75, 1.5), faceMat);
    head.add(face);
    // わら帽子（頭のうしろと横をつつみ、てっぺんで結んである）
    add(new THREE.SphereGeometry(.205, 30, 10, 0, Math.PI * 2, 0, .85), straw, 0, .005, 0, head);
    add(new THREE.SphereGeometry(.205, 30, 12, Math.PI / 2 + .95, Math.PI * 2 - 1.9, .8, 1.25), straw, 0, .005, 0, head);
    add(new THREE.ConeGeometry(.07, .16, 14, 1, true), straw, 0, .24, 0, head);
    add(new THREE.TorusGeometry(.04, .012, 6, 14), rope, 0, .27, 0, head).rotation.x = Math.PI / 2;
    { const tuft = new THREE.ConeGeometry(.075, .1, 16, 1, true), p = tuft.attributes.position;
      for (let k = 0; k < p.count; k++) if (p.getY(k) < 0) p.setY(k, p.getY(k) - Math.random() * .04);
      tuft.computeVertexNormals(); add(tuft, straw, 0, .33, 0, head).rotation.x = Math.PI; }
    // 大ふぶきのときの雪の渦
    const aura = new THREE.Group(); g.add(aura);
    const flakes = new THREE.BufferGeometry(), fp = [];
    for (let k = 0; k < 70; k++) { const a = Math.random() * Math.PI * 2, r = .32 + Math.random() * .3; fp.push(Math.cos(a) * r, Math.random() * 1.1, Math.sin(a) * r); }
    flakes.setAttribute('position', new THREE.Float32BufferAttribute(fp, 3));
    const flakeMat = new THREE.PointsMaterial({ map: puffTex, size: .09, color: '#eaf6ff', transparent: true, opacity: 0, depthWrite: false });
    aura.add(new THREE.Points(flakes, flakeMat));
    const ringMat = new THREE.MeshBasicMaterial({ color: '#cfe8ff', transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
    const ring = new THREE.Mesh(new THREE.TorusGeometry(.5, .025, 6, 40), ringMat); ring.rotation.x = Math.PI / 2 - .25; ring.position.y = .35; aura.add(ring);
    return { g, body, head, armL, armR, ball, faceMat, straw, flakeMat, ringMat, aura };
  }
  // 姿ごとの見た目：s＝大きさ、tint＝わらの色の掛け算、aura＝まわりの渦の色（なければ渦なし）、face＝ふだんの顔、spin＝渦の回る速さ
  const IMP_LOOK = {
    normal: { s: 1 },
    mini: { s: .62, face: 'happy' },
    king: { s: 1.5, tint: [.6, .82, 1.15], aura: '#eaf6ff', face: 'angry' },
    tsumuji: { s: 1.25, tint: [.82, 1.05, .78], aura: '#d6f5c4', face: 'sly', spin: 6 },
    nadare: { s: 1.75, tint: [.78, .8, .88], aura: '#ffffff', face: 'angry', spin: 1.2 },
    tabi: { s: 1.1, tint: [1.08, .82, .6], face: 'sly' },
    baramaki: { s: 1.1, tint: [1.15, 1.02, .55], aura: '#ffd76a', face: 'happy', spin: 3 },
  };
  const look = k => IMP_LOOK[k] || IMP_LOOK.normal;
  const IMP = { ...makeImp(), owner: -1, want: -1, kind: 'normal', anim: null, face: '', pos: new THREE.Vector3(), scale: 1, storm: 0, tint: new THREE.Color(1, 1, 1) };
  IMP.g.visible = false; scene.add(IMP.g);
  // 浮かんでいる足もとの影
  const impShadow = new THREE.Mesh(new THREE.PlaneGeometry(.7, .7), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, opacity: .35, depthWrite: false }));
  impShadow.rotation.x = -Math.PI / 2; impShadow.visible = false; scene.add(impShadow);
  // 居眠りの Z と、雪けむり・雪玉
  const zTex = canvasTex(64, 64, (x, w) => { x.font = '900 48px sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineWidth = 6; x.strokeStyle = '#fff'; x.strokeText('Z', w / 2, w / 2); x.fillStyle = '#3a6ea8'; x.fillText('Z', w / 2, w / 2); });
  const zs = [0, 1, 2].map(() => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: zTex, transparent: true, depthWrite: false })); s.visible = false; scene.add(s); return s; });
  const bits = [];
  const bitGeo = new THREE.SphereGeometry(.05, 8, 6);
  function puff(at, n = 14, spread = 1) {
    for (let k = 0; k < n; k++) {
      const m = new THREE.Mesh(bitGeo, new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, depthWrite: false }));
      m.position.copy(at); scene.add(m);
      const a = Math.random() * Math.PI * 2;
      bits.push({ m, v: new THREE.Vector3(Math.cos(a) * spread * (1 + Math.random()), .8 + Math.random() * 1.6, Math.sin(a) * spread * (1 + Math.random())), life: .7 + Math.random() * .3, age: 0 });
    }
  }
  const thrown = new THREE.Mesh(new THREE.SphereGeometry(.065, 14, 12), new THREE.MeshLambertMaterial({ color: '#ffffff' })); thrown.visible = false; scene.add(thrown);
  const ANIM = { appear: 1.1, fly: 1.1, leave: .9, grow: 1.6, shrink: 1.1, prank: 1.3, sleep: 2.6, cheer: 1.2 };
  const play = (kind, extra = {}) => { IMP.anim = { kind, t0: performance.now() / 1000, dur: ANIM[kind], ...extra }; };
  const ease = k => k < .5 ? 2 * k * k : 1 - (-2 * k + 2) ** 2 / 2;
  const setFace = kind => { if (IMP.face !== kind) { IMP.face = kind; IMP.faceMat.map = faceTex(kind); IMP.faceMat.needsUpdate = true; } };
  // 付いている列車の横（画面で見て右）に浮かぶ位置
  const camRight = new THREE.Vector3();
  const impSpot = i => {
    const tk = tokens[i]; if (!tk) return IMP.pos.clone();
    camRight.setFromMatrixColumn(camera.matrixWorld, 0).setY(0).normalize();
    return tk.g.position.clone().addScaledVector(camRight, .62).setY(tk.g.position.y + .34);
  };
  function setImp(i, kind) {
    if (typeof kind === 'number') kind = kind ? 'king' : 'normal';   // 前の呼び方（0／1）
    kind ||= 'normal';
    if (i === IMP.want && kind === IMP.kind) return;
    const was = IMP.want, wasS = look(IMP.kind).s;
    IMP.want = i; IMP.kind = kind;
    IMP.flakeMat.color.set(look(kind).aura || '#eaf6ff');
    if (i < 0) { if (was >= 0 && IMP.g.visible) play('leave'); return; }   // 消えるまでは前の列車の横で
    IMP.owner = i;
    if (was < 0 || !IMP.g.visible) { IMP.g.visible = true; IMP.pos.copy(impSpot(i)); play('appear'); }
    else if (was !== i) play('fly', { from: IMP.pos.clone() });
    else play(look(kind).s >= wasS ? 'grow' : 'shrink', { s0: IMP.scale });
  }
  // いたずら（game.js から呼ぶ）。kind：prank（雪玉を投げる）・sleep（こたつで居眠り）・cheer（手をふる）
  function impAct(kind) { if (IMP.g.visible && ANIM[kind]) play(kind); }
  function impTick(t, dt) {
    for (let k = bits.length - 1; k >= 0; k--) {
      const b = bits[k]; b.age += dt; b.v.y -= 3.2 * dt; b.m.position.addScaledVector(b.v, dt);
      const u = b.age / b.life; b.m.material.opacity = 1 - u; b.m.scale.setScalar(1 + u * 1.5);
      if (u >= 1) { scene.remove(b.m); b.m.material.dispose(); bits.splice(k, 1); }
    }
    impShadow.visible = IMP.g.visible && !!tokens[IMP.owner];
    if (!impShadow.visible) { zs.forEach(z => { z.visible = false; }); return; }
    const A = IMP.anim, k = A ? Math.min(1, (t - A.t0) / A.dur) : 0, home = impSpot(IMP.owner);
    const L = look(IMP.kind);
    let lift = Math.sin(t * 2.6) * .06, spin = 0, extra = 1, face = L.face || 'happy';
    let armL = .35 + Math.sin(t * 2) * .12, armR = -.35 - Math.sin(t * 2 + 1) * .12, bodyTilt = Math.sin(t * 1.7) * .06;
    IMP.ball.visible = false;
    // ふだんは列車に少し遅れてついていく
    IMP.pos.lerp(home, 1 - Math.exp(-dt * 7));
    if (A) {
      if (A.kind === 'appear') { lift += (1 - ease(k)) * 6; spin = (1 - k) * Math.PI * 4; face = 'oh'; if (k >= 1) { puff(home.clone().setY(home.y + .1)); play('cheer'); } }
      if (A.kind === 'fly') {
        IMP.pos.lerpVectors(A.from, home, ease(k)); lift += Math.sin(Math.PI * k) * 1.8; spin = ease(k) * Math.PI * 4; face = k < .5 ? 'cry' : 'oh';
        armL = 1.4 + Math.sin(t * 20) * .5; armR = -1.4 - Math.sin(t * 20) * .5;
        if (k >= 1) { puff(home.clone().setY(home.y + .1), 10, .7); play('cheer'); }
      }
      if (A.kind === 'leave') { lift += ease(k) * 7; spin = k * Math.PI * 6; extra = 1 - k; face = 'cry'; if (k >= 1) { IMP.g.visible = false; IMP.anim = null; return; } }
      if (A.kind === 'grow' || A.kind === 'shrink') {
        const sh = Math.sin(k * Math.PI) * .07;
        IMP.pos.x += (Math.random() - .5) * sh; IMP.pos.z += (Math.random() - .5) * sh;
        spin = ease(k) * Math.PI * (A.kind === 'grow' ? 6 : 2); face = A.kind === 'grow' ? (k < .6 ? 'oh' : L.face || 'happy') : 'oh';
        armL = armR = 0; armL = 2.4 * Math.sin(k * Math.PI); armR = -armL;
        if (A.kind === 'grow' && k > .55 && !A.boom) { A.boom = true; puff(home.clone().setY(home.y + .5), 24, 1.4); }
      }
      if (A.kind === 'cheer') { armR = -2.5 + Math.sin(t * 14) * .45; face = L.face === 'angry' ? 'angry' : 'happy'; lift += Math.abs(Math.sin(k * Math.PI * 2)) * .15; }
      if (A.kind === 'prank') {
        face = 'sly'; lift += Math.abs(Math.sin(k * Math.PI)) * .35;
        if (k < .5) { armR = -.4 - ease(k * 2) * 2.4; IMP.ball.visible = true; }       // 雪玉を振りかぶる
        else {
          armR = -2.8 + ease((k - .5) * 2) * 3.4;                                       // 投げる
          const tk = tokens[IMP.owner].g.position, u = Math.min(1, (k - .5) * 3.2);
          if (!A.thrownFrom) A.thrownFrom = IMP.g.position.clone().setY(IMP.g.position.y + .6 * IMP.scale);
          thrown.visible = u < 1; thrown.position.lerpVectors(A.thrownFrom, tk, u).setY(thrown.position.y + Math.sin(u * Math.PI) * .5);
          if (u >= 1 && !A.hit) { A.hit = true; const big = L.s > 1.2; puff(tk.clone().setY(tk.y + .35), big ? 26 : 16, big ? 1.3 : .8); }
        }
      }
      if (A.kind === 'sleep') { face = 'sleep'; lift = -.08 + Math.sin(t * 1.3) * .03; bodyTilt = .25 + Math.sin(t * 1.3) * .05; armL = .15; armR = -.15; }
      if (k >= 1 && IMP.anim === A) IMP.anim = null;
    }
    if (!A || A.kind !== 'prank') thrown.visible = false;
    // 居眠りの Z
    zs.forEach((z, j) => {
      const on = A?.kind === 'sleep', u = (t * .6 + j / 3) % 1;
      z.visible = on; if (!on) return;
      z.position.copy(IMP.g.position).add(new THREE.Vector3(.15 + u * .35, .95 * IMP.scale + u * .6, 0)); z.scale.setScalar(.12 + u * .18); z.material.opacity = Math.sin(u * Math.PI);
    });
    // 姿ごとに大きさ・わらの色・まわりの渦が変わる（大ふぶきは青白く凍り雪の渦、つむじ小僧は若葉色の速い渦、ばらまき雪んこは金色…）
    const ws = A && (A.kind === 'grow' || A.kind === 'shrink') ? A.s0 + (L.s - A.s0) * ease(k) : L.s;
    IMP.scale += (ws - IMP.scale) * Math.min(1, dt * 10);
    IMP.storm += ((L.aura ? 1 : 0) - IMP.storm) * Math.min(1, dt * 3);
    const tn = L.tint || [1, 1, 1];
    IMP.tint.lerp(new THREE.Color(tn[0], tn[1], tn[2]), Math.min(1, dt * 3)); IMP.straw.color.copy(IMP.tint);
    IMP.flakeMat.opacity = .9 * IMP.storm; IMP.ringMat.opacity = .35 * IMP.storm; IMP.ringMat.color.copy(IMP.flakeMat.color);
    IMP.aura.visible = IMP.storm > .02; IMP.aura.rotation.y = t * 2.2 * (L.spin || 1);
    setFace(face);
    IMP.g.position.copy(IMP.pos).setY(IMP.pos.y + lift);
    const hgt = Math.max(0, IMP.g.position.y - LAND - .19);
    impShadow.position.set(IMP.g.position.x, LAND + .19, IMP.g.position.z); impShadow.scale.setScalar(IMP.scale * extra * Math.max(.3, 1 - hgt * .15)); impShadow.material.opacity = .35 / (1 + hgt * .5);
    IMP.g.scale.setScalar(IMP.scale * extra);
    IMP.g.rotation.y = Math.atan2(camera.position.x - IMP.g.position.x, camera.position.z - IMP.g.position.z) + spin;
    IMP.body.rotation.z = bodyTilt; IMP.armL.rotation.z = armL; IMP.armR.rotation.z = armR;
    IMP.head.rotation.z = Math.sin(t * 2.1) * .08;
  }

  // ---------- ばらまかれた物（お金の袋・カード・権利書）。駅の上でふわふわ回る ----------
  const dropMats = { money: lam('#f2c14e'), card: lam('#ffffff'), prop: lam('#d7263d') };
  const dropGeo = { money: new THREE.CylinderGeometry(.22, .22, .09, 20), card: new THREE.BoxGeometry(.28, .38, .04), prop: new THREE.CylinderGeometry(.08, .08, .42, 12) };
  const dropGroup = new THREE.Group(); scene.add(dropGroup);
  function setDrops(list) {
    while (dropGroup.children.length) dropGroup.remove(dropGroup.children[0]);
    const per = {};
    list.forEach(d => {
      const n = nodes[d.st], k = per[d.st] = (per[d.st] || 0) + 1, [x, z] = W(n.gx, n.gy);
      const m = new THREE.Mesh(dropGeo[d.kind], dropMats[d.kind]); m.castShadow = true;
      if (d.kind === 'money') m.rotation.x = Math.PI / 2;
      if (d.kind === 'prop') m.rotation.z = Math.PI / 2;
      m.userData = { x: x + (k - 1) * .3, z, ph: Math.random() * 6 }; dropGroup.add(m);
    });
  }
  function dropTick(t) { dropGroup.children.forEach(m => { const u = m.userData; m.position.set(u.x, LAND + .7 + Math.sin(t * 2 + u.ph) * .08, u.z); m.rotation.y = t * 1.5 + u.ph; }); }

  // ---------- 目的地（光の柱と旗） ----------
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(.5, .5, 9, 24, 1, true), new THREE.MeshBasicMaterial({ color: '#ffd23f', transparent: true, opacity: .22, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending }));
  const flag = new THREE.Group();
  { const pole = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, 1.1, 6), flat('#5b4636')); pole.position.y = .55; flag.add(pole);
    const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.lineTo(.55, -.17); sh.lineTo(0, -.34);
    const f = new THREE.Mesh(new THREE.ShapeGeometry(sh), lam('#d7263d', { side: THREE.DoubleSide })); f.position.set(.02, 1.08, 0); flag.add(f); }
  const destRing = new THREE.Mesh(new THREE.RingGeometry(.7, .85, 40), new THREE.MeshBasicMaterial({ color: '#ffd23f', transparent: true, depthWrite: false }));
  destRing.rotation.x = -Math.PI / 2;
  scene.add(beam, flag, destRing);
  let destId = -1;
  function setDest(id) {
    destId = id; const n = nodes[id], [x, z] = W(n.gx, n.gy);
    beam.position.set(x, LAND + 4.5, z); flag.position.set(x + .35, stTop(id) - .15, z + .1); destRing.position.set(x, LAND + .22, z);
    labels.forEach((l, k) => l.el.classList.toggle('dest', k === id));
  }

  // ---------- 行き先えらび（候補の輪と経路の点） ----------
  const candMat = new THREE.MeshBasicMaterial({ color: '#ff2d95', transparent: true, depthWrite: false });
  const candPool = [];
  const dots = new THREE.InstancedMesh(new THREE.CylinderGeometry(.13, .13, .04, 12), new THREE.MeshBasicMaterial({ color: '#ff2d95' }), 80);
  dots.count = 0; scene.add(dots);
  function setCandidates(list, sel, path) {
    while (candPool.length < list.length) { const m = new THREE.Mesh(new THREE.RingGeometry(.42, .55, 32), candMat); m.rotation.x = -Math.PI / 2; scene.add(m); candPool.push(m); }
    candPool.forEach((m, k) => {
      m.visible = k < list.length;
      if (!m.visible) return;
      const n = nodes[list[k]], [x, z] = W(n.gx, n.gy);
      m.position.set(x, LAND + .3, z); m.userData.sel = list[k] === sel;
    });
    const M = new THREE.Matrix4(), pts = (path || []).slice(1);
    dots.count = Math.min(80, pts.length);
    pts.slice(0, 80).forEach((id, k) => { const n = nodes[id], [x, z] = W(n.gx, n.gy); M.makeTranslation(x, LAND + .2, z); dots.setMatrixAt(k, M); });
    dots.instanceMatrix.needsUpdate = true;
  }
  const clearCandidates = () => setCandidates([], -1, []);

  // ---------- 雪（冬だけ降らせる） ----------
  const SNOW_MAX = 900, snowPos = new Float32Array(SNOW_MAX * 3);
  seed = 5;
  for (let i = 0; i < SNOW_MAX; i++) { snowPos[i * 3] = (rand() - .5) * 60; snowPos[i * 3 + 1] = rand() * 14; snowPos[i * 3 + 2] = (rand() - .5) * 60; }
  const snowGeo = new THREE.BufferGeometry(); snowGeo.setAttribute('position', new THREE.BufferAttribute(snowPos, 3));
  const snow = new THREE.Points(snowGeo, new THREE.PointsMaterial({ color: '#ffffff', size: .16, transparent: true, opacity: .9, depthWrite: false }));
  snow.visible = false; scene.add(snow);

  // ---------- 浮かぶ文字（お金の増減など） ----------
  const floats = [];
  function fx(id, text, cls) {
    const n = nodes[id], d = document.createElement('div');
    d.className = 'fx3 ' + (cls || ''); d.textContent = text; overlay.append(d);
    floats.push({ el: d, pos: new THREE.Vector3(W(n.gx, n.gy)[0], LAND + 1.2, W(n.gx, n.gy)[1]), t0: performance.now() });
  }

  // ---------- 季節・画質 ----------
  let season = '夏', Q = QUALITY.high, qName = 'high';
  function setSeason(s) {
    season = s;
    landMat.color.set(SEASON_LOOK[s].land); beachMat.color.set(s === '冬' ? '#eef2f2' : '#e9d6a3');
    layoutTrees(Q.trees, s); paintPaddies(s); paintMountains(s); paintRoofs(s);
    snow.visible = s === '冬' && Q.snow > 0;
    snowGeo.setDrawRange(0, Q.snow);
  }
  function setQuality(name) {
    qName = name; Q = QUALITY[name];
    renderer.setPixelRatio(Math.min(devicePixelRatio, Q.pr));
    renderer.shadowMap.enabled = Q.shadows; sun.castShadow = Q.shadows;
    scene.traverse(o => { if (o.material) [].concat(o.material).forEach(m => { m.needsUpdate = true; }); });
    setSeason(season); resize();
  }

  // ---------- カメラ（斜め上から見下ろし。追いかけ・ドラッグ・ズーム） ----------
  const cam = { target: new THREE.Vector3(0, LAND, 0), want: new THREE.Vector3(0, LAND, 0), dist: 30, wantDist: 30, pitch: 0.98, track: null };
  const MIN_D = 5, MAX_D = Math.max(120, MH * 1.6 * CELL);
  function viewCenter() {
    const r = getViewRect(), Wd = canvas.clientWidth, Hd = canvas.clientHeight;
    return { cx: (r.l + r.r) / 2, cy: (r.t + r.b) / 2, w: r.r - r.l, h: r.b - r.t, Wd, Hd };
  }
  function applyCamera() {
    const { cx, cy, Wd, Hd } = viewCenter();
    camera.aspect = Wd / Hd;
    camera.setViewOffset(Wd, Hd, Wd / 2 - cx, Hd / 2 - cy, Wd, Hd);
    camera.position.set(cam.target.x, cam.target.y + Math.sin(cam.pitch) * cam.dist, cam.target.z + Math.cos(cam.pitch) * cam.dist);
    camera.lookAt(cam.target);
    camera.updateProjectionMatrix();
    scene.fog.near = cam.dist * 1.3; scene.fog.far = cam.dist * 3.2 + 30;
  }
  function focusNode(id, dist) { cam.track = null; const n = nodes[id], [x, z] = W(n.gx, n.gy); cam.want.set(x, LAND, z); if (dist) cam.wantDist = dist; }
  function track(i, dist) { cam.track = i; if (dist) cam.wantDist = dist; }
  // ふぶき小僧を画面の真ん中に（変身などを見せるとき）
  function focusImp(dist) { if (!IMP.g.visible) return; cam.track = null; cam.want.copy(IMP.pos).setY(LAND); if (dist) cam.wantDist = dist; }
  function fitNodes(ids, pad = 3) {
    const xs = ids.map(id => nodes[id].gx), ys = ids.map(id => nodes[id].gy);
    fitBox(Math.min(...xs) - pad, Math.max(...xs) + pad, Math.min(...ys) - pad, Math.max(...ys) + pad);
  }
  function fitBox(gx0, gx1, gy0, gy1) {
    cam.track = null;
    const [x0, z0] = W(gx0, gy0), [x1, z1] = W(gx1, gy1), { w, h, Wd, Hd } = viewCenter(), t = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    cam.want.set((x0 + x1) / 2, LAND, (z0 + z1) / 2);
    const dz = (z1 - z0) * Math.sin(cam.pitch) / (2 * t) * (Hd / h) * .92, dx = (x1 - x0) / (2 * t * (Wd / Hd)) * (Wd / w) * 1.05;
    cam.wantDist = Math.min(MAX_D, Math.max(MIN_D, dz, dx));
  }
  const fitAll = () => fitBox(BX0, BX1, BY0, BY1);
  const zoom = f => { cam.wantDist = Math.min(MAX_D, Math.max(MIN_D, cam.wantDist * f)); };
  // 画面の点 → 陸の上面の点
  const ray = new THREE.Raycaster(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -LAND), ndc = new THREE.Vector2();
  function groundAt(px, py) {
    const r = canvas.getBoundingClientRect();
    ndc.set((px - r.left) / r.width * 2 - 1, -(py - r.top) / r.height * 2 + 1);
    ray.setFromCamera(ndc, camera);
    return ray.ray.intersectPlane(plane, new THREE.Vector3());
  }
  function nodeAtScreen(px, py) {
    const p = groundAt(px, py); if (!p) return -1;
    let best = -1, bd = .6;
    nodes.forEach(n => { const [x, z] = W(n.gx, n.gy), d = Math.max(Math.abs(x - p.x), Math.abs(z - p.z)); if (d < bd) { bd = d; best = n.id; } });
    return best;
  }
  {
    const ptrs = new Map(); let moved = 0, last = null;
    canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; });
    canvas.addEventListener('pointermove', e => {
      const old = ptrs.get(e.pointerId);
      if (!old) { const id = nodeAtScreen(e.clientX, e.clientY); if (id !== last) { last = id; if (id >= 0) onHover?.(id); } return; }
      moved += Math.abs(e.clientX - old[0]) + Math.abs(e.clientY - old[1]);
      if (ptrs.size === 1 && moved > 4) {
        const a = groundAt(...old), b = groundAt(e.clientX, e.clientY);
        if (a && b) { cam.track = null; cam.want.add(a.sub(b)); cam.target.copy(cam.want); }
      } else if (ptrs.size === 2) {
        const other = [...ptrs].find(([id]) => id !== e.pointerId)[1];
        const d0 = Math.hypot(old[0] - other[0], old[1] - other[1]), d1 = Math.hypot(e.clientX - other[0], e.clientY - other[1]);
        if (d0 > 0 && d1 > 0) { zoom(d0 / d1); cam.dist = cam.wantDist; }
      }
      ptrs.set(e.pointerId, [e.clientX, e.clientY]);
    });
    const up = e => {
      if (ptrs.has(e.pointerId) && ptrs.size === 1 && moved <= 4) { const id = nodeAtScreen(e.clientX, e.clientY); if (id >= 0) onPick?.(id); }
      ptrs.delete(e.pointerId);
    };
    canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', e => ptrs.delete(e.pointerId));
    canvas.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(e.deltaY * .0015)); }, { passive: false });
  }

  // ---------- 毎フレーム ----------
  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (canvas.width !== Math.floor(w * renderer.getPixelRatio()) || canvas.height !== Math.floor(h * renderer.getPixelRatio())) renderer.setSize(w, h, false);
  }
  addEventListener('resize', resize);
  const v = new THREE.Vector3();
  const toScreen = (p, el, minK = .55, maxK = 1.15) => {
    v.copy(p).project(camera);
    const on = v.z < 1 && Math.abs(v.x) < 1.15 && Math.abs(v.y) < 1.2;
    el.style.display = on ? '' : 'none';
    if (!on) return;
    const k = Math.min(maxK, Math.max(minK, 22 / camera.position.distanceTo(p)));
    el.style.transform = `translate(${(v.x + 1) / 2 * canvas.clientWidth}px,${(1 - v.y) / 2 * canvas.clientHeight}px) translate(-50%,-100%) scale(${k.toFixed(3)})`;
  };
  let lastT = performance.now(), fpsAcc = 0, fpsN = 0, costAcc = 0;
  const api = { fps: 60, cost: 0 };   // cost：1フレームの処理にかかった時間（ms）
  function frame(now) {
    const dt = Math.min(.1, (now - lastT) / 1000); lastT = now;
    fpsAcc += dt; fpsN++;
    if (fpsAcc > 1) { api.fps = fpsN / fpsAcc; api.cost = costAcc / fpsN; fpsAcc = fpsN = costAcc = 0; }
    const work0 = performance.now();
    if (cam.track !== null && tokens[cam.track]) cam.want.copy(tokens[cam.track].pos).setY(LAND);
    const k = 1 - Math.exp(-dt * 6);
    cam.target.lerp(cam.want, k); cam.dist += (cam.wantDist - cam.dist) * k;
    resize(); applyCamera();
    if (Q.shadows) { sun.target.position.copy(cam.target); sun.position.copy(cam.target).add(new THREE.Vector3(-8, 20, 10)); }
    const t = now / 1000;
    tokens.forEach((tk, i) => {
      if (i === curPlayer) { tk.ring.position.set(tk.g.position.x, LAND + .23, tk.g.position.z); tk.ring.scale.setScalar(1 + Math.sin(t * 5) * .08); }
      toScreen(tk.g.position.clone().setY(tk.g.position.y + .75), tk.tag, .6, 1);
      tk.anim.forEach(f => f(t));
    });
    impTick(t, dt); dropTick(t);
    beam.material.opacity = .16 + Math.sin(t * 3) * .07; destRing.scale.setScalar(1 + (t % 1.2) * .35); destRing.material.opacity = 1 - (t % 1.2) / 1.2;
    flag.rotation.y = Math.sin(t * 1.5) * .3;
    waveTex.offset.set(t * .012, Math.sin(t * .4) * .02);
    boats.forEach(b => { b.g.position.y = .04 + Math.sin(t * 1.6 + b.ph) * .025; b.g.rotation.z = Math.sin(t * 1.3 + b.ph) * .06; b.g.rotation.x = Math.sin(t * 1.1 + b.ph * 2) * .04; });
    steam.forEach(sp => { const u = (t * .32 + sp.userData.ph) % 1; sp.position.set(sp.userData.x + Math.sin(t + u * 4) * .08, LAND + .55 + u * 1.2, sp.userData.z); sp.scale.setScalar(.35 + u * .75); sp.material.opacity = Math.sin(u * Math.PI) * .8; });
    const co = Math.min(.85, Math.max(0, (cam.dist - 45) / 50));
    clouds.visible = co > .01; clouds.material.opacity = co;
    if (clouds.visible) {
      const M = new THREE.Matrix4(), q = new THREE.Quaternion();
      cloudData.forEach(([cx, cz, dx, dz, sc, y], i) => { const x = tx0 + ((cx - tx0 + t * .35) % TW + TW) % TW; M.compose(new THREE.Vector3(x + dx, y, cz + dz), q, new THREE.Vector3(sc, sc * .6, sc)); clouds.setMatrixAt(i, M); });
      clouds.instanceMatrix.needsUpdate = true;
    }
    candPool.forEach(m => { if (m.visible) m.scale.setScalar((m.userData.sel ? 1.35 : 1) + Math.sin(t * 6) * .06); });
    if (snow.visible) {
      for (let i = 0; i < Q.snow; i++) {
        snowPos[i * 3 + 1] -= dt * (1.2 + (i % 7) * .12); snowPos[i * 3] += Math.sin(t + i) * dt * .2;
        if (snowPos[i * 3 + 1] < 0) snowPos[i * 3 + 1] += 14;
      }
      snowGeo.attributes.position.needsUpdate = true; snow.position.set(cam.target.x, LAND, cam.target.z);
    }
    // 引いて見ているときは小さな駅の名前を隠す（大きな駅・目的地・独占駅は出す）
    const far = cam.dist > 34;
    labels.forEach(l => { if (far && !l.big && !l.el.classList.contains('dest') && !l.el.classList.contains('mono') && !l.el.classList.contains('yen')) { l.el.style.display = 'none'; return; } toScreen(l.pos, l.el); });
    for (let i = floats.length - 1; i >= 0; i--) {
      const f = floats[i], age = (now - f.t0) / 1500;
      if (age >= 1) { f.el.remove(); floats.splice(i, 1); continue; }
      toScreen(f.pos.clone().setY(f.pos.y + age * 1.2), f.el, .9, 1.2); f.el.style.opacity = age > .7 ? (1 - age) / .3 : 1;
    }
    renderer.render(scene, camera);
    costAcc += performance.now() - work0;
    requestAnimationFrame(frame);
  }

  // 駅の表示（物件の持ち主の点・独占の色）
  // 買えるかな：0＝なし、1＝￥（買える物件あり）、2＝回る￥（全部買えば独占）
  function setBuyMark(id, m) { const el = labels.get(id).el; el.classList.toggle('yen', m > 0); el.classList.toggle('yen2', m === 2); }
  function setStation(id, { pips, mono }) {
    const l = labels.get(id); l.el.querySelector('.pips').innerHTML = pips.map(c => `<i style="background:${c || ''}"></i>`).join('');
    l.el.style.setProperty('--mono', mono || ''); l.el.classList.toggle('mono', !!mono);
    plat.setColorAt(stIndex[id], new THREE.Color(mono || '#efe5cf')); plat.instanceColor.needsUpdate = true;
  }

  layoutSquares(); setQuality(innerWidth < 700 ? 'mid' : 'high'); fitAll(); cam.target.copy(cam.want); cam.dist = cam.wantDist;
  requestAnimationFrame(frame);
  return Object.assign(api, {
    setPlayers, placeToken, runPath, setVehicle, setCurrent, setImp, setDrops, impAct, focusImp, setDest, setCandidates, clearCandidates, fx, setSeason, setQuality,
    quality: () => qName, focusNode, track, fitNodes, fitAll, zoom, layoutSquares, setStation, setBuyMark,
    tokenNode: i => tokens[i]?.node,
    _debug: { cam, camera, tokens, W, LAND, renderer, scene, labels },
  });
}
