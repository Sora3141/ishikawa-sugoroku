// いしかわ鉄道すごろく：Three.js の盤面（おもちゃの模型のようなジオラマ）
import * as THREE from './vendor/three.module.js';
import { GLTFLoader } from './vendor/addons/loaders/GLTFLoader.js';
import { nodes, adj, props, STATION_IDS, TERRAIN, SQ, CARD_TABLE, BIG, BOUNDS } from './data.js';
import { MOUNTAIN_HEIGHTS } from './models/mountains/mountains_height.js';

const [BX0, BY0, BX1, BY1] = BOUNDS;
const CX = (BX0 + BX1) / 2, CZ = (BY0 + BY1) / 2, LAND = 0.62;   // 盤の中心（マス目）と、陸の上面の高さ
const SEA_SQ = 0.2;                                   // 航路（海の上）のマスの高さ（海面は .02）
const MW = BX1 - BX0, MH = BY1 - BY0;                 // 地図の広さ（マス）
const CELL = 1.6;                                    // マスとマスの間隔（マスの大きさは変えずに間を広げる）
const W = (gx, gy) => [(gx - CX) * CELL, (gy - CZ) * CELL];
// 乗り物の模型（models/vehicles2/<種類>.glb）を読む。盤をいくつ作っても読むのは 1 回（形 { 種類: { 部品の名前: ジオメトリ } }）
const vmCache = {};
function vehicleModels(kinds) {
  const loader = new GLTFLoader();
  return Promise.all(kinds.map(k => (vmCache[k] ||= loader.loadAsync(new URL(`./models/vehicles2/${k}.glb`, import.meta.url).href).then(gl => {
    const o = {}; gl.scene.traverse(m => { if (m.isMesh) o[m.name.split('_')[2]] = m.geometry; }); return o;
  })).then(o => [k, o]))).then(Object.fromEntries);
}
const QUALITY = {
  high: { pr: 2, shadows: true, trees: 5600, snow: 900 },
  mid: { pr: 1.5, shadows: false, trees: 2800, snow: 500 },
  low: { pr: 1, shadows: false, trees: 1000, snow: 0 },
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
  sun.position.set(-13, 16, 7);
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -16, right: 16, top: 16, bottom: -16, near: 1, far: 60 });
  sun.shadow.bias = -0.0006; sun.shadow.normalBias = .03;
  scene.add(sun, sun.target);

  const lam = (color, extra) => new THREE.MeshLambertMaterial({ color, ...extra });
  const flat = (color, extra) => new THREE.MeshLambertMaterial({ color, flatShading: true, ...extra });
  const box = (w, h, d) => new THREE.BoxGeometry(w, h, d);
  const shadowy = (m, cast = true, recv = true) => { m.castShadow = cast; m.receiveShadow = recv; return m; };

  // ---------- 絵の具（canvas で作るテクスチャ） ----------
  const canvasTex = (w, h, draw, rep) => {
    const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());   // 斜めから見てもぼやけにくく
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
      x.beginPath(); for (let px = 0; px <= w; px += 16) x.lineTo(px, y0 + Math.sin(px / w * Math.PI * 4 + i) * 2.5); x.stroke();   // うねりは絵の幅でちょうど 2 回。左右のはしがつながるので、並べてもつなぎ目が出ない
    }
  }, [3, 1]);
  const stripeTex = canvasTex(64, 64, (x, w, h) => {
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h);
    x.fillStyle = 'rgba(30,50,0,.16)'; for (let y = 3; y < h; y += 8) x.fillRect(0, y, w, 2);
    x.strokeStyle = 'rgba(110,80,40,.55)'; x.lineWidth = 4; x.strokeRect(0, 0, w, h);   // あぜ道
  });
  // 平地の絵：Blender で一から作った草地（植毛した草のマット）・田んぼ・砂・波頭（tools/blender/flat_tex.py → models/flat/）。
  // 草地と田んぼと波頭は上の canvas の絵の中身を差しかえる（貼り方・季節の色はそのまま）。砂は砂浜と湖岸に新しく貼る。読めるまでと ?flat=old は前の絵
  const FLAT_NEW = new URLSearchParams(location.search).get('flat') !== 'old';
  const flatImg = (file, fn) => { if (FLAT_NEW) new THREE.ImageLoader().load(new URL('./models/flat/' + file, import.meta.url).href, fn, undefined, e => console.warn('平地の絵が読めなかった（前の絵のまま）', file, e)); };
  const swapImg = (tex, file) => flatImg(file, img => { tex.dispose(); tex.image = img; tex.needsUpdate = true; });   // 大きさがかわるので GPU の絵は作り直す
  swapImg(grassTex, 'grass.png'); swapImg(stripeTex, 'paddy.png');
  const withSand = (...mats) => flatImg('sand.png', img => {   // 砂の絵：盤で 2 単位に 1 枚（陸と湖岸の面の UV はワールドの x・-z）
    const t = new THREE.Texture(img); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(.5, .5);
    t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); t.needsUpdate = true;
    mats.forEach(m => { m.map = t; m.needsUpdate = true; });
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

  // ---------- 地形（木の台にのった海と陸。隣の県も描き、山は起伏のある地面で作る） ----------
  const TX0 = BX0 - MW * .3, TX1 = BX1 + MW * .3, TY0 = BY0 - MH * .08, TY1 = BY1 + MH * .08;   // 木の台の広さ（石川県のまわりに少し海）
  const segDist = (px, py, ax, ay, bx, by) => { const dx = bx - ax, dy = by - ay, t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(px - ax - t * dx, py - ay - t * dy); };
  const polyDist = (x, y, pts) => { let d = Infinity; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) d = Math.min(d, segDist(x, y, pts[j][0], pts[j][1], pts[i][0], pts[i][1])); return d; };
  const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  // 海岸線を少しゆらす。still[i] が true の点どうしの間（隣の県との県境）はゆらさない
  function jitter(pts, amp, sd, still) {
    seed = sd; const out = [];
    pts.forEach((p, i) => {
      const q = pts[(i + 1) % pts.length], dx = q[0] - p[0], dy = q[1] - p[1], len = Math.hypot(dx, dy) || 1, k = Math.max(1, Math.round(len / 1.1));
      const calm = still && still[i] && still[(i + 1) % pts.length];
      for (let j = 0; j < k; j++) { const t = j / k, o = j ? (rand() - .5) * amp : 0; out.push([p[0] + dx * t - dy / len * (calm ? 0 : o), p[1] + dy * t + dx / len * (calm ? 0 : o)]); }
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
  // 多角形を長方形で切る（台からはみ出す隣の県を台の中におさめる）
  function clipRect(pts, x0, y0, x1, y1) {
    const atX = (a, b, x) => [x, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])], atY = (a, b, y) => [a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), y];
    let out = pts;
    for (const [ins, cut] of [[p => p[0] >= x0, (a, b) => atX(a, b, x0)], [p => p[0] <= x1, (a, b) => atX(a, b, x1)], [p => p[1] >= y0, (a, b) => atY(a, b, y0)], [p => p[1] <= y1, (a, b) => atY(a, b, y1)]]) {
      const src = out; out = [];
      src.forEach((p, i) => { const q = src[(i + src.length - 1) % src.length]; if (ins(p)) { if (!ins(q)) out.push(cut(q, p)); out.push(p); } else if (ins(q)) out.push(cut(q, p)); });
      if (out.length < 3) return [];
    }
    return out;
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
  // 台の上面は海の板より少し下げる（遠くから見たとき海と重なってちらつかないように）
  const tray = new THREE.Mesh(box(TW + 2, 2, TD + 2), [wood('#7a4c2a'), wood('#7a4c2a'), wood('#9b6a3e'), wood('#5c381d'), wood('#8a5a32'), wood('#8a5a32')]);
  tray.position.set(TCX, -1.4, TCZ); scene.add(tray);
  {  // 台のふち（額縁）と、手前の真ちゅうの銘板
    const RIM = 1.1, rimMat = wood('#a87444'), oldRim = [];
    [[TCX, tz0 - RIM / 2 + .5, TW + 2.2, RIM], [TCX, tz1 + RIM / 2 - .5, TW + 2.2, RIM], [tx0 - RIM / 2 + .5, TCZ, RIM, TD], [tx1 + RIM / 2 - .5, TCZ, RIM, TD]].forEach(([x, z, w, d]) => {
      const m = new THREE.Mesh(box(w, 1.3, d), rimMat); m.position.set(x, -.15, z); scene.add(m); oldRim.push(m);
    });
    const plate = new THREE.Mesh(new THREE.PlaneGeometry(9, 1.1), new THREE.MeshPhongMaterial({ shininess: 80, specular: '#fff3c0', map: canvasTex(720, 88, (x, w, h) => {
      const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#f3d98b'); g.addColorStop(.5, '#c99a3c'); g.addColorStop(1, '#e8c66c');
      x.fillStyle = g; x.fillRect(0, 0, w, h); x.strokeStyle = 'rgba(90,60,10,.6)'; x.lineWidth = 4; x.strokeRect(6, 6, w - 12, h - 12);
      x.fillStyle = '#5a3c0c'; x.font = '900 46px "Zen Maru Gothic", sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('石 川 県　鉄 道 模 型 図', w / 2, h / 2 + 2);
    }) }));
    plate.rotation.x = -Math.PI / 2; plate.position.set(TCX, .51, tz1 + RIM / 2 - .5); scene.add(plate);
    // Blender で一から作ったふち（tools/blender/frame_mini.py → models/frame/frame_mini.glb）に差しかえる。?frame=old で前のふち
    // まっすぐな区間（長さ 1、外が +z）を 4 辺にのばして置き、角は丸めた角の部品。どちらも前のふちの内側の線（台の端から .5 内）から外へ作ってある
    if (new URLSearchParams(location.search).get('frame') !== 'old') new GLTFLoader().loadAsync(new URL('./models/frame/frame_mini.glb', import.meta.url).href).then(gltf => {
      const src = {}; gltf.scene.traverse(o => { if (o.isMesh) src[o.name] = o; });
      if (['SM_RimStraight', 'SM_RimCorner', 'SM_RimBrass', 'SM_Plate', 'SM_PlateFace'].some(k => !src[k])) throw new Error('部品が足りない');
      const woodMat = len => { const t = woodTex.clone(); t.repeat.set(len / 6, 1); t.needsUpdate = true; return new THREE.MeshLambertMaterial({ vertexColors: true, map: t }); };
      const brass = new THREE.MeshPhongMaterial({ vertexColors: true, shininess: 70, specular: '#fff0c0' });
      const ix0 = tx0 + .5, ix1 = tx1 - .5, iz0 = tz0 + .5, iz1 = tz1 - .5, LX = ix1 - ix0, LZ = iz1 - iz0;
      const add = (geo, mat, x, z, rot, sx = 1) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, 0, z); m.rotation.y = rot; m.scale.x = sx; m.receiveShadow = true; scene.add(m); return m; };
      // 辺：手前（外 +z）・奥（外 −z）・右（外 +x）・左（外 −x）
      add(src.SM_RimStraight.geometry, woodMat(LX), ix0, iz1, 0, LX);
      add(src.SM_RimStraight.geometry, woodMat(LX), ix1, iz0, Math.PI, LX);
      add(src.SM_RimStraight.geometry, woodMat(LZ), ix1, iz1, Math.PI / 2, LZ);
      add(src.SM_RimStraight.geometry, woodMat(LZ), ix0, iz0, -Math.PI / 2, LZ);
      const cornerMat = woodMat(6);
      [[ix1, iz1, 0], [ix1, iz0, Math.PI / 2], [ix0, iz0, Math.PI], [ix0, iz1, -Math.PI / 2]].forEach(([x, z, r]) => {
        add(src.SM_RimCorner.geometry, cornerMat, x, z, r); add(src.SM_RimBrass.geometry, brass, x, z, r);
      });
      // 銘板：手前のふちの上（ふちの内側の線から .55 外）。文字の絵は前のものをそのまま貼る
      add(src.SM_Plate.geometry, brass, TCX, iz1 + .55, 0);
      add(src.SM_PlateFace.geometry, new THREE.MeshPhongMaterial({ shininess: 80, specular: '#fff3c0', map: plate.material.map }), TCX, iz1 + .55, 0);
      oldRim.forEach(m => scene.remove(m)); scene.remove(plate);
      window.__frame = true;
    }).catch(e => console.warn('台のふちの模型が読めなかった（前のふちのまま）', e));
  }
  // 隣の県（富山・岐阜・福井）。台の中に切っておく
  const NBR = ['toyama', 'gifu', 'fukui'].map(k => TERRAIN[k] || []).filter(p => p.length > 2);
  const nbPolys = NBR.map(p => clipRect(p, TX0 + .2, TY0 + .2, TX1 - .2, TY1 - .2)).filter(p => p.length > 2);
  const border = TERRAIN.ishikawa.map(([x, y]) => NBR.some(q => polyDist(x, y, q) < .4));   // 県境の点
  const ishiPts = jitter(TERRAIN.ishikawa, .45, 3, border), notoPts = jitter(TERRAIN.notojima, .3, 5);
  // 湖：本物の形（[名前, 輪郭]、tools/geoterrain.py）。前の楕円 [x, y, rx, ry] なら丸く作る
  const lakePolys = TERRAIN.lakes.map(l => typeof l[0] === 'string' ? l[1]
    : Array.from({ length: 36 }, (_, k) => [l[0] + l[2] * Math.cos(k / 36 * Math.PI * 2), l[1] + l[3] * Math.sin(k / 36 * Math.PI * 2)]));

  // ---------- 地面の下絵（陸・線路のまわり・水辺を、マス目の 4 倍の細かさの絵にして、起伏・海の色・置き場所の判定に使う） ----------
  const RES = 4, FW = Math.ceil((TX1 - TX0) * RES), FH = Math.ceil((TY1 - TY0) * RES);
  const fieldCtx = Object.assign(document.createElement('canvas'), { width: FW, height: FH }).getContext('2d', { willReadFrequently: true });
  const polyPath = (x, pts) => { x.beginPath(); pts.forEach(([gx, gy], i) => x[i ? 'lineTo' : 'moveTo'](gx, gy)); x.closePath(); };
  function raster(draw) {
    const x = fieldCtx; x.setTransform(1, 0, 0, 1, 0, 0); x.clearRect(0, 0, FW, FH);
    x.setTransform(RES, 0, 0, RES, -TX0 * RES, -TY0 * RES); x.fillStyle = x.strokeStyle = '#fff'; x.lineCap = x.lineJoin = 'round';
    draw(x);
    const d = x.getImageData(0, 0, FW, FH).data, out = new Float32Array(FW * FH);
    for (let i = 0; i < out.length; i++) out[i] = d[i * 4 + 3] / 255;
    return out;
  }
  // ぼかし（横・縦の移動平均を 3 回。ほぼガウスぼかし）
  function blurField(src, r, passes = 3) {
    r = Math.max(1, Math.round(r)); const n = 2 * r + 1, a = Float32Array.from(src), b = new Float32Array(a.length), cx = v => Math.min(FW - 1, Math.max(0, v)), cy = v => Math.min(FH - 1, Math.max(0, v));
    for (let p = 0; p < passes; p++) {
      for (let y = 0; y < FH; y++) { const o = y * FW; let s = 0; for (let x = -r; x <= r; x++) s += a[o + cx(x)]; for (let x = 0; x < FW; x++) { b[o + x] = s / n; s += a[o + cx(x + r + 1)] - a[o + cx(x - r)]; } }
      for (let x = 0; x < FW; x++) { let s = 0; for (let y = -r; y <= r; y++) s += b[cy(y) * FW + x]; for (let y = 0; y < FH; y++) { a[y * FW + x] = s / n; s += b[cy(y + r + 1) * FW + x] - b[cy(y - r) * FW + x]; } }
    }
    return a;
  }
  const fAt = (f, gx, gy) => {
    const fx = (gx - TX0) * RES - .5, fy = (gy - TY0) * RES - .5, x0 = Math.max(0, Math.min(FW - 2, Math.floor(fx))), y0 = Math.max(0, Math.min(FH - 2, Math.floor(fy)));
    const u = Math.min(1, Math.max(0, fx - x0)), v = Math.min(1, Math.max(0, fy - y0)), i = y0 * FW + x0;
    return (f[i] * (1 - u) + f[i + 1] * u) * (1 - v) + (f[i + FW] * (1 - u) + f[i + FW + 1] * u) * v;
  };
  const fIshi = raster(x => { polyPath(x, TERRAIN.ishikawa); x.fill(); polyPath(x, TERRAIN.notojima); x.fill(); });
  const fNb = raster(x => nbPolys.forEach(p => { polyPath(x, p); x.fill(); }));
  const fLand = fIshi.map((v, i) => Math.max(v, fNb[i]));
  const fInland = blurField(fLand, 1.4 * RES);   // 海岸に近いほど小さい
  const fFar = blurField(fLand, 4 * RES);        // 大きくぼかした陸（海の深さ・隣の県の山）
  const fRail = blurField(raster(x => {           // 線路と駅のまわり（ここは平らにする）
    x.lineWidth = 2.1;
    nodes.forEach(n => adj[n.id].forEach(v => { if (v > n.id) { x.beginPath(); x.moveTo(n.gx, n.gy); x.lineTo(nodes[v].gx, nodes[v].gy); x.stroke(); } }));
    nodes.forEach(n => { x.beginPath(); x.arc(n.gx, n.gy, n.type === 'st' ? 1.55 : 1.05, 0, 7); x.fill(); });
  }), .8 * RES);
  const fWater = blurField(raster(x => {          // 湖と川のまわり
    lakePolys.forEach(p => { polyPath(x, p); x.fill(); x.lineWidth = 1.3; x.stroke(); });
    x.lineWidth = 1.7; x.beginPath(); TERRAIN.river.forEach(([gx, gy], i) => x[i ? 'lineTo' : 'moveTo'](gx, gy)); x.stroke();
  }), .6 * RES);
  const onLand = (x, y) => fAt(fIshi, x, y) > .5;    // 石川県（能登島をふくむ）
  // 航路のうち、海面すれすれに浮かべるマス（low）。陸のとなりや岸の上のマスは桟橋として陸と同じ高さにし、その先で坂になって海へおりる
  const low = nodes.map(n => !!n.sea && !onLand(n.gx, n.gy) && adj[n.id].every(v => nodes[v].sea));
  const onAny = (x, y) => fAt(fLand, x, y) > .5;     // 隣の県もふくむ

  // ---------- 置き場所の判定（マス・線路・家・山をよける） ----------
  const nodeAt = new Map(nodes.map(n => [n.gx + ',' + n.gy, n.id]));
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
  const free = (x, y, r) => onLand(x, y) && !busy(x, y, r) && !crowded(x, y, r) && fAt(fWater, x, y) < .2;   // 湖・川のまわりもよける
  const blobs = [];   // 足もとの影 [x, z, 半径]
  // 駅舎の建つ側（駅舎の陰になるところには名所を置かない）
  const hallDir = n => { const id = STATION_IDS.find(i => nodes[i] === n), has = d => adj[id].some(v => nodes[v].gx - n.gx === d[0] && nodes[v].gy - n.gy === d[1]);
    return [[0, -1], [1, 0], [-1, 0]].find(d => !has(d)) || [-.7, -.7]; };
  const behind = (x, y, n) => { const [hx, hy] = hallDir(n), dx = x - n.gx, dy = y - n.gy, l = Math.hypot(dx, dy) || 1; return (dx * hx + dy * hy) / l / Math.hypot(hx, hy) > .6 ? 3 : 0; };
  STATION_IDS.forEach(id => { const n = nodes[id]; if (hallDir(n)[0] === -.7) mark(n.gx - .41, n.gy - .41, .3); });   // 角に建つ駅舎の場所（家を建てない）

  // 名所の場所を先にとっておく（家や木を建てない）。score が大きいところを選ぶ
  const spotNear = (name, rad, dists, score, test = (x, y) => onLand(x, y) && heightAt(x, y) < .15) => {
    const id = STATION_IDS.find(i => nodes[i].name === name); if (id === undefined) return null;
    const n = nodes[id]; let best = null, bd = -Infinity;
    for (let a = 0; a < 32; a++) for (const r of dists) {
      const gx = n.gx + Math.cos(a / 32 * Math.PI * 2) * r, gy = n.gy + Math.sin(a / 32 * Math.PI * 2) * r;
      if (busy(gx, gy, rad) || crowded(gx, gy, rad) || !test(gx, gy)) continue;
      const sc = score(gx, gy, r, n); if (sc > bd) { bd = sc; best = [gx, gy]; }
    }
    if (best) mark(...best, rad);
    return best && { at: best, st: n };
  };
  // 白米千枚田は場所を先に決める（扇のかなめから海へ下る斜面を起伏に足すため）。th は海の向き、(cx, cy) は扇のかなめ（at から山側へ .55 マス）
  const SEN = spotNear('千枚田', .6, [1, 1.3, 1.7, 2.1], (x, y, r, n) => -behind(x, y, n), onLand);
  if (SEN) {
    const [gx, gy] = SEN.at; let bv = 9; SEN.th = 0;
    for (let a = 0; a < 24; a++) { const t = a / 24 * Math.PI * 2, v = fAt(fInland, gx + Math.cos(t) * 1.6, gy + Math.sin(t) * 1.6); if (v < bv) { bv = v; SEN.th = t; } }
    SEN.cx = gx - Math.cos(SEN.th) * .55; SEN.cy = gy - Math.sin(SEN.th) * .55;
  }

  // ---------- 起伏（山・丘・隣の県の山地。線路・駅・湖・川・海岸のまわりは平らにする） ----------
  const hash = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
  const vnoise = (x, y) => {
    const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    const a = hash(xi, yi), b = hash(xi + 1, yi), c = hash(xi, yi + 1), d = hash(xi + 1, yi + 1);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  };
  const fbm = (x, y, o = 4) => { let s = 0, a = .5, f = 1, n = 0; for (let i = 0; i < o; i++) { s += a * vnoise(x * f + i * 17.3, y * f - i * 9.1); n += a; f *= 2.07; a *= .5; } return s / n; };
  const ridge = (x, y, o = 4) => { let s = 0, a = .5, f = 1, n = 0; for (let i = 0; i < o; i++) { const r = 1 - Math.abs(vnoise(x * f + i * 5.7, y * f + i * 3.1) * 2 - 1); s += a * r * r; n += a; f *= 2.11; a *= .5; } return s / n; };
  const HAKU = TERRAIN.mountains.find(m => m[3] === '白山') || [1e9, 1e9, 0];
  const hakuNear = (gx, gy) => smooth(9, 4, Math.hypot(gx - HAKU[0], gy - HAKU[1]));   // 白山のそば（春・秋も頂に雪が残る）
  const hakuBoost = (gx, gy) => 1.6 * smooth(4.5, 0, Math.hypot(gx - HAKU[0], gy - HAKU[1]));
  // 山の形：Blender で作った山（tools/blender/mountains_mini.py → models/mountains/）。?mountains=old で前の丸い山
  // 1 つの山＝足もとの円（半径 1）に収まる高さの表（65×65）。山ごとに種類・向き・半径 R（マス）・高さ H をかけて置く
  const MT_NEW = new URLSearchParams(location.search).get('mountains') !== 'old';
  const RG_NEW = new URLSearchParams(location.search).get('ridges') !== 'old';   // 尾根と谷の森の濃淡・雪のふち（?ridges=old で前のまま）
  const MT = { kinds: {}, list: [] };
  if (MT_NEW) {
    const n = MOUNTAIN_HEIGHTS.n;
    for (const [k, b64] of Object.entries(MOUNTAIN_HEIGHTS.kinds)) {
      const bin = atob(b64), u16 = new Uint16Array(n * n);
      for (let i = 0; i < n * n; i++) u16[i] = bin.charCodeAt(i * 2) | bin.charCodeAt(i * 2 + 1) << 8;
      MT.kinds[k] = Float32Array.from(u16, v => v / 65535);
    }
    const GEN = ['yama_a', 'yama_b', 'yama_c', 'yama_d', 'yama_e', 'yama_f'];
    TERRAIN.mountains.forEach(([mx, my, ms, name], i) => {
      const r1 = hash(mx * .37 + 1, my * .53), r2 = hash(mx * .71, my * .29 + 3), haku = name === '白山';
      const kind = haku ? 'hakusan' : ms < 1.05 ? (r1 < .5 ? 'yama_f' : 'yama_a') : GEN[Math.floor(r1 * GEN.length) % GEN.length];
      const R = ms * 2.4 * (haku ? 1.3 : 1) * (.92 + .16 * r2), rot = haku ? .35 : r2 * Math.PI * 2;
      MT.list.push({ kind, mx, my, R, H: ms ** 1.55 * 1.55, haku, c: Math.cos(rot), s: Math.sin(rot), sx: haku ? 1 : .85 + .3 * hash(mx, my + 7) });
    });
  }
  // 山ひとつの高さ（0〜1）。足もとの円の外は 0
  const mtLocal = (m, gx, gy) => {
    const dx = gx - m.mx, dy = gy - m.my, u = (dx * m.c + dy * m.s) / (m.R * m.sx), v = (-dx * m.s + dy * m.c) / m.R;
    if (u * u + v * v >= 1) return 0;
    const n = MOUNTAIN_HEIGHTS.n, t = MT.kinds[m.kind], fx = (u + 1) / 2 * (n - 1), fy = (v + 1) / 2 * (n - 1);
    const i = Math.min(n - 2, Math.floor(fx)), j = Math.min(n - 2, Math.floor(fy)), a = fx - i, b = fy - j, k = j * n + i;
    return (t[k] * (1 - a) + t[k + 1] * a) * (1 - b) + (t[k + n] * (1 - a) + t[k + n + 1] * a) * b;
  };
  const sat = x => 4.4 * (1 - Math.exp(-x / 4.4));                      // 重なると頭打ちになって、なだらかな山なみになる
  const HAKU_H = 4.8;                                                      // 白山の高さ（ほかの山より頭ひとつ高い）
  // 千枚田の斜面（ワールドの単位の高さ）。段は扇のかなめを中心にした輪なので、斜面も同じ輪（等高線）にして、段の内側のふちを通る坂にする。
  // かなめのすぐうしろが頂で、山側（盤では手前）へゆるく下る森。段の形は Blender の模型（tools/blender/landmarks_mini.py の senmaida）と同じ数：
  // 段 t の内側の半径 R0 + t·DR、高さ KY·H·(1 − t/8)。?senmaida=old で前の平らな場所
  const SEN_NEW = new URLSearchParams(location.search).get('senmaida') !== 'old';
  const TANADA = { R0: .34, DR: .152, H: .32, KY: 1.9, BACK: 4 };
  if (SEN) Object.assign(SEN, { slope: SEN_NEW, ky: SEN_NEW ? TANADA.KY : 1 });
  const railDist = (x, y) => {   // いちばん近い線路・マスまでの距離（マス。駅は .3 広く）
    let d = 9;
    for (let dx = -2; dx <= 2; dx++) for (let dy = -2; dy <= 2; dy++) {
      const id = nodeAt.get((Math.round(x) + dx) + ',' + (Math.round(y) + dy)); if (id === undefined) continue;
      const n = nodes[id]; d = Math.min(d, Math.hypot(n.gx - x, n.gy - y) - (n.type === 'st' ? .6 : .3));
      for (const v of adj[id]) d = Math.min(d, segDist(x, y, n.gx, n.gy, nodes[v].gx, nodes[v].gy) - .1);
    }
    return d;
  };
  const senH = (gx, gy) => {
    if (!SEN || !SEN_NEW) return 0;
    const dx = (gx - SEN.cx) * CELL, dy = (gy - SEN.cy) * CELL, c = Math.cos(SEN.th), s = Math.sin(SEN.th);
    const u = dx * c + dy * s, v = -dx * s + dy * c, r = Math.hypot(u, v), { R0, DR, H, KY, BACK } = TANADA, top = KY * H;
    const cone = top * Math.min(1, Math.max(0, 1 - (r - R0 - .06) / (8 * DR))) - .05;              // 段の内側のふちを通る坂（少し下げて段の下にかくす）
    const back = (top + .04) * smooth(.22, -.12, u) * smooth(-BACK, -.3, u)                        // かなめのうしろが頂。そこから山側へゆるく下る森
      * smooth(2.5, .7, Math.abs(v)) * (1 + .15 * (fbm(gx * .9, gy * .9, 3) - .5));
    return Math.max(0, cone, back) * smooth(.12, .6, railDist(gx, gy));                                // 線路と駅のそばは平ら
  };
  const HS = .5, GW = Math.ceil((TX1 - TX0) / HS) + 1, GH = Math.ceil((TY1 - TY0) / HS) + 1;
  const hGrid = new Float32Array(GW * GH);
  const bGrid = new Float32Array(GW * GH), flGrid = new Float32Array(GW * GH);   // 山をのぞいた起伏（丘・隣の県）と、平らにする割合
  {
    const acc = new Float32Array(GW * GH), hk = new Float32Array(GW * GH);
    if (MT_NEW) MT.list.forEach(m => {
      const R = m.R * Math.max(1, m.sx);
      const i0 = Math.max(0, Math.floor((m.mx - R - TX0) / HS)), i1 = Math.min(GW - 1, Math.ceil((m.mx + R - TX0) / HS));
      const j0 = Math.max(0, Math.floor((m.my - R - TY0) / HS)), j1 = Math.min(GH - 1, Math.ceil((m.my + R - TY0) / HS));
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const v = mtLocal(m, TX0 + i * HS, TY0 + j * HS);
        if (m.haku) hk[j * GW + i] = Math.max(hk[j * GW + i], v); else acc[j * GW + i] += m.H * v;
      }
    });
    else TERRAIN.mountains.forEach(([mx, my, ms]) => {
      const R = ms * 2.4, H = ms ** 1.55 * 1.55;
      const i0 = Math.max(0, Math.floor((mx - R - TX0) / HS)), i1 = Math.min(GW - 1, Math.ceil((mx + R - TX0) / HS));
      const j0 = Math.max(0, Math.floor((my - R - TY0) / HS)), j1 = Math.min(GH - 1, Math.ceil((my + R - TY0) / HS));
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const gx = TX0 + i * HS, gy = TY0 + j * HS, wx = (vnoise(gx * .21 + 5, gy * .21) - .5) * 2.4, wy = (vnoise(gx * .21, gy * .21 + 9) - .5) * 2.4;   // 形をゆがめて丸くならないように
        const d = Math.hypot(gx + wx - mx, gy + wy - my) / R;
        if (d < 1) acc[j * GW + i] += H * (1 - d * d) ** 2;
      }
    });
    for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) {
      const k = j * GW + i, gx = TX0 + i * HS, gy = TY0 + j * HS;
      if (fAt(fLand, gx, gy) < .02) continue;
      const nb = fAt(fNb, gx, gy) * (1 - fAt(fIshi, gx, gy));
      let h = MT_NEW ? Math.max(sat(acc[k]), HAKU_H * hk[k])                                    // 石川の山（Blender の山。尾根と谷はもう刻んである）
        : (4.4 * (1 - Math.exp(-acc[k] / 4.4)) + hakuBoost(gx, gy)) * (.55 + .9 * ridge(gx * .17, gy * .17));   // 前の丸い山＋尾根と谷
      const b = .34 * smooth(.42, .7, fbm(gx * .045 + 3, gy * .045)) * fbm(gx * .22, gy * .22)   // 低い丘
        + nb * smooth(.8, .99, fAt(fFar, gx, gy)) * (.3 + 1.9 * ridge(gx * .08, gy * .08)) * smooth(.3, .55, fbm(gx * .03, gy * .03 + 7));   // 隣の県の山地
      const flatten = (1 - Math.min(1, fAt(fRail, gx, gy) * 1.7)) * (1 - Math.min(1, fAt(fWater, gx, gy) * 1.8)) * smooth(.5, .93, fAt(fInland, gx, gy));
      hGrid[k] = Math.max(0, (h + b) * flatten, senH(gx, gy)); bGrid[k] = b; flGrid[k] = flatten;
    }
  }
  const gridAt = (g, gx, gy) => {
    const fx = (gx - TX0) / HS, fy = (gy - TY0) / HS, i = Math.max(0, Math.min(GW - 2, Math.floor(fx))), j = Math.max(0, Math.min(GH - 2, Math.floor(fy)));
    const u = Math.min(1, Math.max(0, fx - i)), v = Math.min(1, Math.max(0, fy - j)), k = j * GW + i;
    return (g[k] * (1 - u) + g[k + 1] * u) * (1 - v) + (g[k + GW] * (1 - u) + g[k + GW + 1] * u) * v;
  };
  // 山の細かい形の高さ（格子より細かい尾根と谷。木や名所をこの上に置く）。近くの山だけを見るよう 8 マスごとに分けておく
  const MT_B = 8, mtBucket = new Map();
  MT.list.forEach((m, n) => {
    const R = m.R * Math.max(1, m.sx);
    for (let by = Math.floor((m.my - R) / MT_B); by <= Math.floor((m.my + R) / MT_B); by++) for (let bx = Math.floor((m.mx - R) / MT_B); bx <= Math.floor((m.mx + R) / MT_B); bx++) {
      const key = bx + ',' + by; if (!mtBucket.has(key)) mtBucket.set(key, []); mtBucket.get(key).push(n);
    }
  });
  const mtOne = (m, gx, gy) => { const v = mtLocal(m, gx, gy); return v <= 0 ? 0 : m.haku ? HAKU_H * v : sat(m.H * v); };
  const fineAt = (gx, gy) => {
    const ids = mtBucket.get(Math.floor(gx / MT_B) + ',' + Math.floor(gy / MT_B)); if (!ids) return 0;
    let h = 0; for (const n of ids) h = Math.max(h, mtOne(MT.list[n], gx, gy));
    return h ? (h + gridAt(bGrid, gx, gy)) * gridAt(flGrid, gx, gy) : 0;
  };
  // 地面の高さ（陸の上面からの高さ。ワールドの単位）
  const heightAt = (gx, gy) => Math.max(gridAt(hGrid, gx, gy), fineAt(gx, gy));
  const groundY = (gx, gy) => LAND + heightAt(gx, gy);

  // 海：沖は濃い藍、岸に近いほど明るい水色（陸を大きくぼかした絵から色を決める）。波打ちぎわに白い泡
  const seaTex = canvasTex(1024, Math.round(1024 * TD / TW), (x, w, h) => {
    const img = x.createImageData(w, h), d = img.data, C = [[18, 62, 122], [28, 98, 160], [52, 146, 190], [118, 204, 210]];
    const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
    for (let py = 0; py < h; py++) for (let px = 0; px < w; px++) {
      const gx = TX0 + (px + .5) / w * (TX1 - TX0), gy = TY0 + (py + .5) / h * (TY1 - TY0), far = fAt(fFar, gx, gy), near = fAt(fInland, gx, gy);
      let c = mix(C[0], C[1], smooth(0, .22, far)); c = mix(c, C[2], smooth(.18, .5, far)); c = mix(c, C[3], smooth(.12, .45, near));
      const n = (vnoise(gx * .35, gy * .35) - .5) * 10, o = (py * w + px) * 4;
      d[o] = c[0] + n; d[o + 1] = c[1] + n; d[o + 2] = c[2] + n; d[o + 3] = 255;
    }
    x.putImageData(img, 0, 0);
    const px = w / (TX1 - TX0), path = pts => { x.beginPath(); pts.forEach(([gx, gy], i) => x[i ? 'lineTo' : 'moveTo']((gx - TX0) * px, (gy - TY0) * px)); x.closePath(); };
    x.lineJoin = 'round';
    x.strokeStyle = 'rgba(255,255,255,.22)'; x.lineWidth = 2.6 * px; [ishiPts, notoPts, ...nbPolys].forEach(p => { path(p); x.stroke(); });
    x.strokeStyle = 'rgba(255,255,255,.8)'; x.lineWidth = 1.2 * px; [ishiPts, notoPts, ...nbPolys].forEach(p => { path(p); x.stroke(); });
  });
  // 水面のきらめき：法線を時間でゆらして、日の光の照り返しを動かす
  const waterU = { uTime: { value: 0 }, uAmp: { value: 1 } };
  const waterize = (mat, k = .09) => {
    mat.onBeforeCompile = sh => {
      sh.uniforms.uTime = waterU.uTime; sh.uniforms.uAmp = waterU.uAmp;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp = (modelMatrix * vec4(transformed, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uTime;\nuniform float uAmp;\nvarying vec3 vWp;')
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          { vec2 p = vWp.xz; float t = uTime;
            vec2 g = vec2(cos(p.x * 1.7 + t * 1.3) + .7 * cos(p.x * .93 + p.y * 1.21 - t * 1.1) + .4 * cos(p.x * 3.1 - p.y * 2.3 + t * 2.1),
                          cos(p.y * 1.9 - t * 1.2) + .7 * cos(p.y * .87 - p.x * 1.13 + t * .9) + .4 * cos(p.y * 2.9 + p.x * 2.7 - t * 1.9)) * ${k.toFixed(3)} * uAmp;
            normal = normalize(normal + (viewMatrix * vec4(g.x, 0.0, g.y, 0.0)).xyz); }`);
    };
    return mat;
  };
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(TW, TD), waterize(new THREE.MeshPhongMaterial({ map: seaTex, shininess: 90, specular: '#b8e2ff' }), .11));
  sea.rotation.x = -Math.PI / 2; sea.position.set(TCX, .02, TCZ); sea.receiveShadow = true; scene.add(sea);
  const waveTex = canvasTex(256, 256, (x, w, h) => {
    seed = 17; x.strokeStyle = 'rgba(255,255,255,.9)'; x.lineCap = 'round';
    for (let i = 0; i < 70; i++) { const cx = rand() * w, cy = rand() * h, r = 4 + rand() * 7; x.lineWidth = 1.2 + rand(); x.beginPath(); x.arc(cx, cy, r, Math.PI * 1.15, Math.PI * 1.85); x.stroke(); }
  }, [TW / 9, TD / 9]);
  swapImg(waveTex, 'wave.png');
  const waves = new THREE.Mesh(new THREE.PlaneGeometry(TW, TD), new THREE.MeshBasicMaterial({ map: waveTex, transparent: true, opacity: .2, depthWrite: false }));
  waves.rotation.x = -Math.PI / 2; waves.position.set(TCX, .045, TCZ); scene.add(waves);
  const beachMat = flat('#e9d6a3');
  [ishiPts, notoPts, ...nbPolys].forEach(p => landMesh(offsetPoly(p, .32), .28, beachMat, '#cdb27a'));
  const landMat = new THREE.MeshLambertMaterial({ color: SEASON_LOOK.夏.land, map: grassTex });
  const nbMat = new THREE.MeshLambertMaterial({ color: '#a8b07a', map: grassTex });   // 隣の県は少しくすんだ色
  landMesh(ishiPts, .38, landMat, '#8f6c45'); landMesh(notoPts, .38, landMat, '#8f6c45');
  nbPolys.forEach(p => landMesh(p, .38, nbMat, '#86704f', .1));   // 県境で重なっても石川県が上になるよう、少し低く

  // 起伏の地面（高さのあるところだけ三角形を作る。ふもとは平らな陸と同じ色なので、つなぎ目は見えない）
  const terrainGeo = new THREE.BufferGeometry(), tCol = new Float32Array(GW * GH * 3), tFor = new Float32Array(GW * GH), tRockA = new Float32Array(GW * GH), tUsed = new Uint8Array(GW * GH);
  const tHaku = new Float32Array(GW * GH), tNb = new Float32Array(GW * GH), tSlope = new Float32Array(GW * GH), tNz = new Float32Array(GW * GH), tShade = new Float32Array(GW * GH), tNz2 = new Float32Array(GW * GH);
  {
    const pos = new Float32Array(GW * GH * 3), uv = new Float32Array(GW * GH * 2), idx = [];
    for (let j = 0; j < GH; j++) for (let i = 0; i < GW; i++) {
      const k = j * GW + i, gx = TX0 + i * HS, gy = TY0 + j * HS, [x, z] = W(gx, gy), nb = 1 - smooth(.3, .7, fAt(fIshi, gx, gy));
      const dip = RG_NEW && MT_NEW && fineAt(gx, gy) > 0 ? .15 * smooth(.04, .3, hGrid[k]) : 0;   // 山の模型の下では少し下げて、模型の三角形のあいだから出ないように
      pos[k * 3] = x; pos[k * 3 + 1] = LAND - .022 * nb + hGrid[k] + .004 - dip; pos[k * 3 + 2] = z;
      uv[k * 2] = x; uv[k * 2 + 1] = -z;
      tHaku[k] = hakuNear(gx, gy); tNb[k] = nb; tNz[k] = fbm(gx * .3 + 11, gy * .3, 3);
      const hx = hGrid[Math.min(k + 1, GW * GH - 1)] - hGrid[Math.max(k - 1, 0)], hz = hGrid[Math.min(k + GW, GW * GH - 1)] - hGrid[Math.max(k - GW, 0)];
      tSlope[k] = Math.hypot(hx, hz) / (2 * HS * CELL);
      // 陰影（地図の段彩のように、北西から光を当てた明るさを色に焼きこむ。平らなところは 1）
      const E = 1.9 / (2 * HS * CELL), nx = -hx * E, nz = -hz * E, nl = Math.hypot(nx, 1, nz), L = [-.55, 1, -.65], ll = Math.hypot(...L);
      tShade[k] = Math.min(1.22, Math.max(.62, ((nx * L[0] + L[1] + nz * L[2]) / nl / ll) / (L[1] / ll)));
      tNz2[k] = fbm(gx * .12 - 4, gy * .12 + 2, 3);
    }
    for (let j = 0; j < GH - 1; j++) for (let i = 0; i < GW - 1; i++) {
      const a = j * GW + i, b = a + 1, c = a + GW, d = c + 1;
      if (Math.max(hGrid[a], hGrid[b], hGrid[c], hGrid[d]) < .004 || fAt(fLand, TX0 + (i + .5) * HS, TY0 + (j + .5) * HS) < .5) continue;
      idx.push(a, c, b, b, c, d); tUsed[a] = tUsed[b] = tUsed[c] = tUsed[d] = 1;
    }
    terrainGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    terrainGeo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    terrainGeo.setAttribute('color', new THREE.BufferAttribute(tCol, 3));
    terrainGeo.setAttribute('aForest', new THREE.BufferAttribute(tFor, 1));
    terrainGeo.setAttribute('aRock', new THREE.BufferAttribute(tRockA, 1));
    terrainGeo.setIndex(idx); terrainGeo.computeVertexNormals();
  }
  // 森の木々を上から見た絵（灰色。頂点の色で季節の色になる）
  const forestTex = canvasTex(256, 256, (x, w, h) => {
    seed = 77; x.fillStyle = '#5c5c5c'; x.fillRect(0, 0, w, h);
    for (let i = 0; i < 1100; i++) {
      const cx = rand() * w, cy = rand() * h, r = 5 + rand() * 8, v = 190 + rand() * 60;
      for (const dx of [-w, 0, w]) for (const dy of [-h, 0, h]) {
        const g = x.createRadialGradient(cx + dx - r * .35, cy + dy - r * .35, r * .1, cx + dx, cy + dy, r);
        g.addColorStop(0, `rgb(${v},${v},${v})`); g.addColorStop(.75, `rgb(${v * .72},${v * .72},${v * .72})`); g.addColorStop(1, 'rgba(70,70,70,0)');
        x.fillStyle = g; x.beginPath(); x.arc(cx + dx, cy + dy, r, 0, 7); x.fill();
      }
    }
  }, [1, 1]);
  const terrainMat = new THREE.MeshLambertMaterial({ map: grassTex, vertexColors: true });
  // 山の地面の絵：Blender で焼いた森（上から見た杉と広葉樹）と岩肌（tools/blender/mountain_tex.py → models/mountains/forest.png・rock.png）。
  // 読めるまで（と ?mountains=old）は前の森の絵、岩肌は草の絵のまま
  const forestU = { value: forestTex }, rockU = { value: grassTex }, rockOn = { value: 0 }, forestK = { value: 1.7 };
  if (MT_NEW) {
    const tl = new THREE.TextureLoader(), prep = t => { t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy()); return t; };
    tl.load(new URL('./models/mountains/forest.png', import.meta.url).href, t => { forestU.value = prep(t); forestK.value = 1; });
    tl.load(new URL('./models/mountains/rock.png', import.meta.url).href, t => { rockU.value = prep(t); rockOn.value = 1; });
  }
  terrainMat.onBeforeCompile = sh => {   // 森のところは草の絵のかわりに木々の絵、急な岩場は岩肌の絵を使う
    sh.uniforms.tForest = forestU; sh.uniforms.tRock = rockU; sh.uniforms.uRockOn = rockOn; sh.uniforms.uForestK = forestK;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aForest;\nattribute float aRock;\nvarying float vForest;\nvarying float vRock;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvForest = aForest; vRock = aRock;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D tForest;\nuniform sampler2D tRock;\nuniform float uRockOn;\nuniform float uForestK;\nvarying float vForest;\nvarying float vRock;')
      .replace('#include <map_fragment>', `#ifdef USE_MAP
        vec4 sampledDiffuseColor = mix(texture2D(map, vMapUv), texture2D(tForest, vMapUv * uForestK) * 1.15, vForest);   // 森の絵 1 枚 ＝ 前は 3.5、新しい絵は 6 ワールド単位（樹冠を盤の木と同じくらいに）
        sampledDiffuseColor = mix(sampledDiffuseColor, texture2D(tRock, vMapUv * 3.0), vRock * uRockOn);
        diffuseColor *= sampledDiffuseColor;
      #endif`);
  };
  const terrain = shadowy(new THREE.Mesh(terrainGeo, terrainMat));
  scene.add(terrain);
  // 山の細かい形（Blender の模型 models/mountains/mountains_mini.glb）。起伏の地面の上にかぶせる。
  // 起伏の地面は 0.5 マスの格子なので、尾根・沢・とがった峰は模型で見せる。格子の地面より低いところ（谷）は地面の下にかくれる。
  // 色は起伏の地面の色（季節）をそのまま写し、陰影だけ模型の向きで付け直す（＋くぼみの暗さ・急な斜面の岩・高いところの雪）
  let paintMountains = null;
  if (MT_NEW) new GLTFLoader().loadAsync(new URL('./models/mountains/mountains_mini.glb', import.meta.url).href).then(gltf => {
    const src = {};
    gltf.scene.traverse(o => { if (o.isMesh) src[o.name.replace(/^SM_/, '')] = o.geometry; });
    let nv = 0, ni = 0;
    for (const m of MT.list) { const g = src[m.kind]; if (!g) throw new Error('山の模型がない: ' + m.kind); nv += g.attributes.position.count; ni += g.index.count; }
    const pos = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), ao = new Float32Array(nv), gxy = new Float32Array(nv * 2), hv = new Float32Array(nv);
    const idx = new Uint32Array(ni);
    let o = 0, oi = 0;
    for (const m of MT.list) {
      const g = src[m.kind], P = g.attributes.position, C = g.attributes.color, I = g.index;
      for (let i = 0; i < I.count; i++) idx[oi++] = I.getX(i) + o;
      for (let i = 0; i < P.count; i++, o++) {
        const lu = P.getX(i) * m.R * m.sx, lv = P.getZ(i) * m.R;
        const gx = m.mx + lu * m.c - lv * m.s, gy = m.my + lu * m.s + lv * m.c, v = P.getY(i);
        const hm = v <= 0 ? 0 : m.haku ? HAKU_H * v : sat(m.H * v);
        // 前は格子より .03 下まで下げていたので、谷では格子の地面（雪や森の色の計算が別）が上に出て、雪のふちが格子のぎざぎざになった。
        // 今は格子の少し上にのせて、色はいつも模型で決める（?ridges=old で前のまま）
        const fy = (hm + gridAt(bGrid, gx, gy)) * gridAt(flGrid, gx, gy), gy0 = gridAt(hGrid, gx, gy);
        let y = RG_NEW ? Math.max(fy, gy0) + .012 : Math.max(fy, gy0 - .03);
        if (Math.max(fy, gy0) < .006) y = -.03;   // 平らなところは陸の下にしまう（陸の面とちらつかないように）
        const [x, z] = W(gx, gy);
        pos[o * 3] = x; pos[o * 3 + 1] = LAND + .004 + y; pos[o * 3 + 2] = z; uv[o * 2] = x; uv[o * 2 + 1] = -z;
        ao[o] = C ? Math.min(1.15, C.getX(i) * 1.12) : 1; gxy[o * 2] = gx; gxy[o * 2 + 1] = gy; hv[o] = y;
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(nv * 3), 3));
    geo.setAttribute('aForest', new THREE.BufferAttribute(new Float32Array(nv), 1));
    geo.setAttribute('aRock', new THREE.BufferAttribute(new Float32Array(nv), 1));
    const snD = new Float32Array(nv), snK = new Float32Array(nv), snU = new Float32Array(nv), snV = new Float32Array(nv);
    geo.setAttribute('aSnowD', new THREE.BufferAttribute(snD, 1)); geo.setAttribute('aSnowK', new THREE.BufferAttribute(snK, 1));
    geo.setAttribute('aUp', new THREE.BufferAttribute(snU, 1)); geo.setAttribute('aShadeV', new THREE.BufferAttribute(snV, 1));
    geo.setIndex(new THREE.BufferAttribute(idx, 1)); geo.computeVertexNormals();
    const nrm = geo.attributes.normal.array, col = geo.attributes.color.array, forA = geo.attributes.aForest.array, rockA = geo.attributes.aRock.array;
    const Lw = [-.55, 1, -.65], ll = Math.hypot(...Lw);
    const shadeF = new Float32Array(nv), steep = new Float32Array(nv), upN = new Float32Array(nv);
    for (let i = 0; i < nv; i++) {
      const nx = nrm[i * 3], ny = nrm[i * 3 + 1], nz = nrm[i * 3 + 2];
      shadeF[i] = Math.min(1.22, Math.max(.62, ((nx * Lw[0] + ny * Lw[1] + nz * Lw[2]) / ll) / (Lw[1] / ll)));
      steep[i] = smooth(.42, .78, 1 - ny); upN[i] = ny;
    }
    // 尾根と谷：まわりの頂点との高さの差（へこみ具合）。ラプラシアンを辺の長さの 2 乗で割り、となりと 2 回ならす。+ が谷、- が尾根
    const curv = new Float32Array(nv);
    if (RG_NEW) {
      const sum = new Float32Array(nv), cnt = new Float32Array(nv), el = new Float32Array(nv);
      for (let t = 0; t < ni; t += 3) for (let e = 0; e < 3; e++) {
        const a = idx[t + e], b = idx[t + (e + 1) % 3], l2 = (pos[a * 3] - pos[b * 3]) ** 2 + (pos[a * 3 + 2] - pos[b * 3 + 2]) ** 2;
        sum[a] += pos[b * 3 + 1]; cnt[a]++; el[a] += l2; sum[b] += pos[a * 3 + 1]; cnt[b]++; el[b] += l2;
      }
      for (let i = 0; i < nv; i++) curv[i] = cnt[i] ? (sum[i] / cnt[i] - pos[i * 3 + 1]) / (el[i] / cnt[i] + .02) : 0;
      for (let pass = 0; pass < 2; pass++) {
        sum.fill(0);
        for (let t = 0; t < ni; t += 3) for (let e = 0; e < 3; e++) { const a = idx[t + e], b = idx[t + (e + 1) % 3]; sum[a] += curv[b]; sum[b] += curv[a]; }
        for (let i = 0; i < nv; i++) if (cnt[i]) curv[i] = (curv[i] + sum[i] / cnt[i]) / 2;
      }
    }
    const tri = (g, gx, gy) => gridAt(g, gx, gy);
    const rgb = [0, 0, 0], landC = new THREE.Color();
    const colAt = (gx, gy) => {   // 起伏の地面の色（格子をなめらかにつなぐ）
      const fx = (gx - TX0) / HS, fy = (gy - TY0) / HS, i = Math.max(0, Math.min(GW - 2, Math.floor(fx))), j = Math.max(0, Math.min(GH - 2, Math.floor(fy)));
      const u = Math.min(1, Math.max(0, fx - i)), v = Math.min(1, Math.max(0, fy - j)), k = j * GW + i, w = [(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v], ks = [k, k + 1, k + GW, k + GW + 1];
      rgb[0] = rgb[1] = rgb[2] = 0; let ws = 0, sh = 0, fo = 0;
      for (let q = 0; q < 4; q++) { if (!tUsed[ks[q]]) continue; ws += w[q]; sh += tShade[ks[q]] * w[q]; fo += tFor[ks[q]] * w[q]; for (let c = 0; c < 3; c++) rgb[c] += tCol[ks[q] * 3 + c] * w[q]; }
      if (ws > 0) { rgb[0] /= sh; rgb[1] /= sh; rgb[2] /= sh; fo /= ws; }   // 焼きこんだ陰影をはずす
      if (ws < 1) { const a = 1 - ws; rgb[0] = rgb[0] * ws + landC.r * a; rgb[1] = rgb[1] * ws + landC.g * a; rgb[2] = rgb[2] * ws + landC.b * a; }   // 起伏のない格子は陸の色
      return fo;
    };
    paintMountains = s => {
      landC.set(SEASON_LOOK[s].land);
      const L = TER[s], rock = new THREE.Color(L.rock), snow = new THREE.Color('#f6f9fb'), c = new THREE.Color(), hiC = new THREE.Color(L.high).lerp(new THREE.Color(s === '冬' ? '#ffffff' : '#c9c27a'), .25), deepC = new THREE.Color(s === '冬' ? '#9aa9b3' : '#2c5a3c');
      for (let i = 0; i < nv; i++) {
        const gx = gxy[i * 2], gy = gxy[i * 2 + 1], h = hv[i];
        let fo = colAt(gx, gy); c.setRGB(rgb[0], rgb[1], rgb[2]);
        const rw = Math.max(steep[i] * smooth(.5, 1.6, h) * .75, smooth(3.3, 4.1, h) * (.55 + .4 * steep[i]));   // 急な斜面と、白山の森林限界より上は岩場
        c.lerp(rock, rw);
        const hk = tri(tHaku, gx, gy), lo = L.snow - .25 - .7 * hk, hi = L.snow + .2 - .7 * hk, amt = (s === '冬' ? 1 : hk);   // 白山は低いところまで雪が残る
        const v = shadeF[i] * ao[i];
        if (RG_NEW) {
          // 尾根は明るく黄みに（日当たり・雑木）、谷は暗く青みに（杉・沢の陰）。森のところほど強く
          const rg = smooth(.02, .25, -curv[i]), vl = smooth(.02, .2, curv[i]), k = .35 + .65 * fo;
          c.lerp(hiC, rg * .55 * k).multiplyScalar(1 + .28 * rg * k);
          c.lerp(deepC, vl * .5 * k).multiplyScalar(1 - .34 * vl * k);
          // 雪は画素ごとに決める（シェーダー）。ここでは雪線からの距離だけ渡す。谷は雪が下まで残り、尾根は早くとける
          snD[i] = (h - (lo + hi) / 2 + .55 * vl - .15 * rg) / ((hi - lo) / 2); snK[i] = amt; snU[i] = upN[i]; snV[i] = v;
          col[i * 3] = c.r * v; col[i * 3 + 1] = c.g * v; col[i * 3 + 2] = c.b * v;
          forA[i] = fo * (1 - rw); rockA[i] = Math.min(1, rw * 1.5);
          continue;
        }
        const sw = smooth(lo, hi, h) * amt * smooth(.25, .6, upN[i]);
        c.lerp(snow, sw);
        col[i * 3] = c.r * v; col[i * 3 + 1] = c.g * v; col[i * 3 + 2] = c.b * v;
        forA[i] = fo * (1 - rw) * (1 - sw * .85); rockA[i] = Math.min(1, rw * 1.5) * (1 - sw);
      }
      geo.attributes.color.needsUpdate = true; geo.attributes.aForest.needsUpdate = true; geo.attributes.aRock.needsUpdate = true;
      for (const a of ['aSnowD', 'aSnowK', 'aUp', 'aShadeV']) geo.attributes[a].needsUpdate = true;
    };
    paintMountains(season);
    // 山の材質：地面の材質と同じ絵＋雪を画素ごとに（雪線からの距離に雪のふちの揺らぎを足して決めるので、三角形のぎざぎざが出ない）
    const mtMat = terrainMat.clone(), snowC = { value: new THREE.Color('#f6f9fb') };
    mtMat.onBeforeCompile = sh => {
      terrainMat.onBeforeCompile(sh); sh.uniforms.uSnowC = snowC;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aSnowD;\nattribute float aSnowK;\nattribute float aUp;\nattribute float aShadeV;\nvarying float vSnowD;\nvarying float vSnowK;\nvarying float vUp;\nvarying float vShadeV;\nvarying vec2 vMtXZ;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvSnowD = aSnowD; vSnowK = aSnowK; vUp = aUp; vShadeV = aShadeV; vMtXZ = position.xz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        uniform vec3 uSnowC;
        varying float vSnowD; varying float vSnowK; varying float vUp; varying float vShadeV; varying vec2 vMtXZ;
        float mtHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float mtNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(mtHash(i), mtHash(i + vec2(1, 0)), f.x), mix(mtHash(i + vec2(0, 1)), mtHash(i + vec2(1, 1)), f.x), f.y); }`)
        .replace('void main() {', `void main() {
        float mtN = mtNoise(vMtXZ * 2.3) * .6 + mtNoise(vMtXZ * 7.1) * .3 + mtNoise(vMtXZ * 19.0) * .1 - .5;
        float sw = vSnowK * smoothstep(-.55, .55, vSnowD + mtN * 1.3) * smoothstep(.25, .6, vUp + mtN * .25);`)
        .replace('vForest);', 'vForest * (1.0 - sw * .85));').replace('vRock * uRockOn', 'vRock * (1.0 - sw) * uRockOn')
        .replace('#include <color_fragment>', '#include <color_fragment>\n  diffuseColor.rgb = mix(diffuseColor.rgb, uSnowC * vShadeV * sampledDiffuseColor.rgb, sw);');
    };
    mtMat.customProgramCacheKey = () => 'mountain-snow';
    const mesh = shadowy(new THREE.Mesh(geo, mtMat)); mesh.name = 'Mountains';
    scene.add(mesh);
    window.__mountains = { tris: ni / 3, count: MT.list.length };
  }).catch(e => console.warn('山の模型が読めなかった（格子の起伏のまま）', e));
  // 季節の色：ふもとは陸の色 → 山はだは森の色 → 高いところは岩 → 頂は雪（冬はほとんど白）
  const TER = {   // forest＝杉など濃い森、wood＝雑木林（秋は紅葉）
    春: { forest: '#4a8a44', wood: '#86b456', high: '#7b8f5b', rock: '#8c8475', snow: 3.1 },
    夏: { forest: '#3a7a3a', wood: '#5c9c44', high: '#5a8743', rock: '#8a8273', snow: 9 },
    秋: { forest: '#467a3e', wood: '#d4823a', high: '#b4873f', rock: '#857b6c', snow: 3.6 },
    冬: { forest: '#d6e0e5', wood: '#e8eef1', high: '#f2f6f8', rock: '#9ca8ae', snow: .35 },
  };
  const nbTint = s => new THREE.Color(SEASON_LOOK[s].land).lerp(new THREE.Color(s === '冬' ? '#d9e0e3' : '#b3ab8e'), .38);
  function paintTerrain(s) {
    const L = TER[s], land = new THREE.Color(SEASON_LOOK[s].land), nbc = nbTint(s), forest = new THREE.Color(L.forest), wood = new THREE.Color(L.wood), high = new THREE.Color(L.high), rock = new THREE.Color(L.rock), snow = new THREE.Color('#f6f9fb'), c = new THREE.Color(), f = new THREE.Color(), dull = new THREE.Color(s === '冬' ? '#dfe5e8' : '#a9a58c');
    nbMat.color.copy(nbc);
    for (let k = 0; k < GW * GH; k++) {
      if (!tUsed[k]) continue;
      const h = hGrid[k], nz = tNz[k];
      c.copy(land).lerp(nbc, tNb[k]);
      f.copy(wood).lerp(forest, smooth(.35, .65, tNz2[k]));   // 森の色はまだらに
      const fw = smooth(.05, .8, h) * (.72 + .28 * nz);
      c.lerp(f, fw);
      c.lerp(high, smooth(1.3, 2.6, h) * .55);
      c.lerp(rock, smooth(.8, 1.5, tSlope[k]) * smooth(.5, 1.5, h) * .7);
      const sw = smooth(L.snow - .25, L.snow + .2, h + (nz - .5) * .5) * smooth(0, .15, h) * (s === '冬' ? 1 : tHaku[k]), rw = smooth(.8, 1.5, tSlope[k]) * smooth(.5, 1.5, h);
      c.lerp(snow, sw);
      tFor[k] = Math.min(1, fw * 1.15) * (1 - sw * .85) * (1 - rw * .6); tRockA[k] = Math.min(1, rw * 1.3) * (1 - sw);
      c.lerp(dull, tNb[k] * .3 * smooth(0, .3, h));   // 隣の県の山は少しくすませる
      const v = (1 + (nz - .5) * .16 * smooth(0, .2, h)) * tShade[k];
      tCol[k * 3] = c.r * v; tCol[k * 3 + 1] = c.g * v; tCol[k * 3 + 2] = c.b * v;
    }
    terrainGeo.attributes.color.needsUpdate = true; terrainGeo.attributes.aForest.needsUpdate = true; terrainGeo.attributes.aRock.needsUpdate = true;
    paintMountains?.(s);
  }

  // 湖・川（水面もきらめく）
  const flatShape = (pts, y, mat) => {
    const sh = new THREE.Shape();
    pts.forEach(([gx, gy], i) => { const [x, z] = W(gx, gy); i ? sh.lineTo(x, -z) : sh.moveTo(x, -z); });
    const m = new THREE.Mesh(new THREE.ShapeGeometry(sh), mat); m.rotation.x = -Math.PI / 2; m.position.y = y; m.receiveShadow = true; scene.add(m); return m;
  };
  const lakeMat = waterize(new THREE.MeshPhongMaterial({ color: '#3f9fd6', shininess: 90, specular: '#d6f0ff' }), .07), lakeShore = lam('#e3d29c');
  withSand(beachMat, lakeShore);
  lakePolys.forEach((pts, k) => {
    const p = jitter(pts, .12, 40 + k);
    flatShape(offsetPoly(p, .25), LAND + .008, lakeShore);
    flatShape(p, LAND + .015, lakeMat);
  });
  {  // 川：点をなめらかな曲線でつなぎ、川岸の砂と水面の帯にする
    const curve = new THREE.CatmullRomCurve3(TERRAIN.river.map(([gx, gy]) => { const [x, z] = W(gx, gy); return new THREE.Vector3(x, 0, z); }), false, 'centripetal');
    const ribbon = (wid0, wid1, y, mat) => {
      const N = 160, pos = [], uv = [], idx = [];
      let n = 0;
      for (let k = 0; k <= N; k++) {
        const u = k / N, p = curve.getPoint(u), t = curve.getTangent(u), w = (wid0 + (wid1 - wid0) * u) / 2;
        if (fAt(fIshi, p.x / CELL + CX, p.z / CELL + CZ) < .45) continue;   // 海に出たところで終わり
        pos.push(p.x - t.z * w, y, p.z + t.x * w, p.x + t.z * w, y, p.z - t.x * w);
        uv.push(p.x - t.z * w, -(p.z + t.x * w), p.x + t.z * w, -(p.z - t.x * w));   // 湖岸と同じくワールドの x・-z（砂の絵を貼る）
        if (n) idx.push(n * 2 - 2, n * 2, n * 2 - 1, n * 2 - 1, n * 2, n * 2 + 1);
        n++;
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
      const m = new THREE.Mesh(g, mat); m.receiveShadow = true; scene.add(m); return m;
    };
    const riverShore = lam('#ddcf98', { side: THREE.DoubleSide }); withSand(riverShore);   // 川岸にも砂の絵
    ribbon(.55, 1.15, LAND + .008, riverShore);
    ribbon(.3, .8, LAND + .014, waterize(new THREE.MeshPhongMaterial({ color: '#3f9fd6', shininess: 90, specular: '#d6f0ff', side: THREE.DoubleSide }), .06));
  }
  // 県境（白い点線。山の上もなぞる）
  {
    const dashes = [], P = TERRAIN.ishikawa;
    for (let i = 0; i < P.length; i++) {
      const j = (i + 1) % P.length; if (!border[i] || !border[j]) continue;
      const [ax, ay] = P[i], [bx, by] = P[j], len = Math.hypot(bx - ax, by - ay);
      for (let s = .15; s < len; s += .75) { const t0 = s / len, t1 = Math.min(1, (s + .42) / len); dashes.push([ax + (bx - ax) * t0, ay + (by - ay) * t0, ax + (bx - ax) * t1, ay + (by - ay) * t1]); }
    }
    const dm = new THREE.InstancedMesh(box(1, .03, .11), new THREE.MeshBasicMaterial({ color: '#fbf7ec' }), Math.max(1, dashes.length));
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    dashes.forEach(([ax, ay, bx, by], i) => {
      const [x0, z0] = W(ax, ay), [x1, z1] = W(bx, by), mx = (ax + bx) / 2, my = (ay + by) / 2;
      q.setFromAxisAngle(up, -Math.atan2(z1 - z0, x1 - x0));
      M.compose(new THREE.Vector3((x0 + x1) / 2, groundY(mx, my) + .03, (z0 + z1) / 2), q, new THREE.Vector3(Math.hypot(x1 - x0, z1 - z0), 1, 1)); dm.setMatrixAt(i, M);
    });
    dm.count = dashes.length; scene.add(dm);
  }
  // 地図の文字（日本海・富山湾・隣の県の名前）。引いて見たときだけ浮かび上がる
  const mapTexts = [];
  TERRAIN.labels.forEach(([text, gx, gy, kind]) => {
    if (kind === 'area') return;
    const isSea = kind.startsWith('sea'), vert = kind.includes('v'), chars = [...text], fs = 120;
    const cw = vert ? fs * 1.25 : fs * (chars.length + .6), ch = vert ? fs * (chars.length + .4) : fs * 1.3;
    const tex = canvasTex(Math.round(cw), Math.round(ch), x => {
      x.font = `900 ${fs}px "Zen Maru Gothic", sans-serif`; x.textAlign = 'center'; x.textBaseline = 'middle';
      x.fillStyle = isSea ? 'rgba(235,247,255,.9)' : 'rgba(255,253,240,.95)'; x.strokeStyle = isSea ? 'rgba(10,50,100,.35)' : 'rgba(40,52,30,.7)'; x.lineWidth = isSea ? 10 : 16; x.lineJoin = 'round';
      chars.forEach((c, i) => { const px = vert ? cw / 2 : fs * (i + .8), py = vert ? fs * (i + .7) : ch / 2; x.strokeText(c, px, py); x.fillText(c, px, py); });
    });
    const k = isSea ? 9 : 7.5, pw = cw / fs * k, ph = ch / fs * k;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(pw, ph), new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false }));
    m.rotation.x = -Math.PI / 2;
    const [x, z] = W(gx, gy);
    let top = 0; for (let a = -1; a <= 1; a += .5) for (let b = -1; b <= 1; b += .5) top = Math.max(top, heightAt(gx + a * pw / 2 / CELL, gy + b * ph / 2 / CELL));
    m.position.set(x, isSea ? .07 : LAND + top + .06, z); m.renderOrder = 2; scene.add(m); mapTexts.push(m);
  });

  // ---------- 町並み（駅のまわりに家。大きな駅にはビル。北陸らしく黒い瓦が多い。駅から離れたところにも集落） ----------
  const houses = [], towers = [], kura = [], propCount = {};
  let paintRoofs = () => {};
  props.forEach(q => { propCount[q.st] = (propCount[q.st] || 0) + 1; });
  const LMK = {
    kanazawa: spotNear('金沢', .6, [1.41, 2, 2.24, 2.83], (x, y, r, n) => (n.gy - y) * 2 - r),                     // 鼓門ともてなしドーム（駅の奥）
    castle: spotNear('香林坊', .55, [1.1, 1.4, 1.8, 2.2], (x, y, r, n) => -Math.abs(n.gy - y) * .5 - r * .6 - behind(x, y, n)),   // 金沢城
    pagoda: spotNear('那谷寺', .32, [.9, 1.1, 1.4], (x, y, r, n) => -r - behind(x, y, n)),                         // 三重塔
    senmaida: SEN,   // 海へ下る斜面の棚田（場所は起伏の前に決めた）
    mitsuke: spotNear('見附島', .4, [1.4, 1.8, 2.3, 2.9, 3.5, 4.2, 5], (x, y, r) => -r, (x, y) => fAt(fLand, x, y) < .02 && fAt(fInland, x, y) < .35),   // 海に浮かぶ見附島
    wakura: spotNear('和倉温泉', .45, [1, 1.3, 1.6], (x, y, r, n) => -fAt(fInland, x, y) * 3 - behind(x, y, n)),   // 海ぞいの旅館
  };
  const freeAny = (x, y, r) => onAny(x, y) && !busy(x, y, r) && !crowded(x, y, r) && fAt(fWater, x, y) < .2;
  seed = 21;
  // [x, y, 幅, 高さ, 奥行き, 向き, 壁の色, 屋根の色, 屋根の形（0＝寄棟 1＝切妻）]
  const addHouse = (x, y, town) => {
    const two = rand() < (town ? .45 : .18), w = .3 + rand() * .14;
    houses.push([x, y, w, two ? .36 + rand() * .08 : .22 + rand() * .06, .26 + rand() * .12, (rand() < .5 ? 0 : Math.PI / 2) + (rand() - .5) * .3, rand(), rand(), rand() < .55 ? 0 : 1]);
  };
  // ビルが建つのは町の駅だけ（金沢のまわりはとくに多い）。山あいの給油駅は家が多いだけ
  const CITY = { 金沢: 2.4, 香林坊: 1.6, 片町: 1.4, 近江町: 1.4, 西金沢: 1, 東金沢: .8, 金沢港: .8, 野々市: 1, 小松: 1.2, 七尾: 1, 松任: 1, 大聖寺: .7, 羽咋: .6, 輪島: .6, 津幡: .6 };
  STATION_IDS.forEach(id => {
    const n = nodes[id], big = BIG.includes(n.name), city = CITY[n.name] || 0;
    const want = 3 + Math.min(6, propCount[id] || 0) + (big ? 3 : 0) + Math.round(city * 7), nt = Math.round(city * 4), R = 1.6 + city * .7 + (big ? .4 : 0);
    let got = 0, gotT = 0;
    for (let k = 0; k < want * 10 && got < want; k++) {
      const a = rand() * Math.PI * 2, r = .75 + rand() * R, x = n.gx + Math.cos(a) * r, y = n.gy + Math.sin(a) * r;
      const tall = gotT < nt && r < 1.5 + city * .5, sz = tall ? .22 : .17;
      if (!free(x, y, sz + .05) || heightAt(x, y) > .1) continue;
      mark(x, y, sz); got++;
      if (tall) { gotT++; towers.push([x, y, .32 + rand() * .16, .55 + rand() * (.55 + city * .35), .3 + rand() * .16, rand()]); }
      else addHouse(x, y, big);
    }
  });
  // 集落：石川県の田畑の中と、隣の県の平野に、家が数けんずつ
  [[90, (x, y) => free(x, y, .4), BX0, BY0, MW, MH], [70, (x, y) => !onLand(x, y) && freeAny(x, y, .4), TX0, TY0, TX1 - TX0, TY1 - TY0]].forEach(([want, ok, x0, y0, w, h]) => {
    for (let c = 0, tries = 0; c < want && tries < 5000; tries++) {
      const x = x0 + rand() * w, y = y0 + rand() * h;
      if (!ok(x, y) || heightAt(x, y) > .08) continue;
      c++;
      const n = 2 + Math.floor(rand() * 5);
      for (let k = 0; k < n * 4; k++) {
        const px = x + (rand() - .5) * 1.7, py = y + (rand() - .5) * 1.7;
        if (!freeAny(px, py, .2) || heightAt(px, py) > .12) continue;
        mark(px, py, .17); rand() < .12 ? kura.push([px, py, rand() * Math.PI, rand()]) : addHouse(px, py, false);
      }
    }
  });
  const gable = (() => { const sh = new THREE.Shape(); sh.moveTo(-.5, 0); sh.lineTo(.5, 0); sh.lineTo(0, .5); sh.closePath();
    const g = new THREE.ExtrudeGeometry(sh, { depth: 1, bevelEnabled: false }); g.translate(0, 0, -.5); return g; })();
  // 寄棟の屋根（底が 1×1、高さ 1。棟は x の向き）
  const hipRoof = (() => {
    const A = [-.5, 0, -.5], B = [.5, 0, -.5], C = [.5, 0, .5], D = [-.5, 0, .5], R1 = [-.22, 1, 0], R2 = [.22, 1, 0];
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([D, C, R2, D, R2, R1, B, A, R1, B, R1, R2, A, D, R1, C, B, R2].flat(), 3));
    g.computeVertexNormals(); return g;
  })();
  const winTex = (cols, rows, door) => canvasTex(64, 64, (x, w, h) => {
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h);
    const cw = w / cols, rh = h / rows;
    for (let c = 0; c < cols; c++) for (let r = 0; r < rows; r++) {
      if (door && r === rows - 1 && c === Math.floor(cols / 2)) { x.fillStyle = '#6b4b32'; x.fillRect(c * cw + cw * .25, r * rh + rh * .2, cw * .5, rh * .8); continue; }
      x.fillStyle = '#5d7e96'; x.fillRect(c * cw + cw * .22, r * rh + rh * .24, cw * .56, rh * .46);
      x.fillStyle = 'rgba(255,255,255,.5)'; x.fillRect(c * cw + cw * .22, r * rh + rh * .24, cw * .56, rh * .08);
    }
  });
  // 民家の壁：しっくいの壁に木の腰板、格子の窓と戸
  const houseTex = canvasTex(128, 128, (x, w, h) => {
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h);
    x.fillStyle = 'rgba(60,40,20,.12)'; x.fillRect(0, 0, w, 7);                         // 軒の影
    x.fillStyle = '#6e5641'; x.fillRect(0, h * .74, w, h * .26);                        // 腰板
    x.fillStyle = 'rgba(0,0,0,.18)'; for (let i = 0; i < w; i += 9) x.fillRect(i, h * .74, 2, h * .26);
    [[.1, .26], [.66, .26]].forEach(([u, v]) => {
      x.fillStyle = '#3f4c55'; x.fillRect(w * u, h * v, w * .24, h * .28);
      x.fillStyle = '#e2d4b4'; for (let i = 1; i < 4; i++) x.fillRect(w * (u + .06 * i) - 1, h * v, 2, h * .28);
    });
    x.fillStyle = '#5a4130'; x.fillRect(w * .42, h * .44, w * .17, h * .56);                // 戸
    x.fillStyle = 'rgba(255,240,200,.35)'; x.fillRect(w * .44, h * .47, w * .13, h * .2);
  });
  // 蔵：白いしっくいと、黒いなまこ壁
  const kuraTex = canvasTex(64, 64, (x, w, h) => {
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h);
    x.fillStyle = '#2d3138'; x.fillRect(0, h * .62, w, h * .38);
    x.strokeStyle = 'rgba(255,255,255,.75)'; x.lineWidth = 1.5;
    for (let i = -h; i < w + h; i += 9) { x.beginPath(); x.moveTo(i, h * .62); x.lineTo(i + h * .38, h); x.moveTo(i + h * .38, h * .62); x.lineTo(i, h); x.stroke(); }
    x.fillStyle = '#3a3f47'; x.fillRect(w * .4, h * .2, w * .2, h * .16);
  });
  // ビルの壁：階ごとの窓の並び
  const towerTex = canvasTex(64, 128, (x, w, h) => {
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h);
    for (let r = 0; r < 8; r++) {
      x.fillStyle = 'rgba(0,0,0,.1)'; x.fillRect(0, r * 16 + 13, w, 2);
      for (let c = 0; c < 4; c++) { const g = x.createLinearGradient(0, r * 16 + 3, 0, r * 16 + 12); g.addColorStop(0, '#a9cde3'); g.addColorStop(1, '#4b6d86'); x.fillStyle = g; x.fillRect(c * 16 + 3, r * 16 + 3, 10, 9); }
    }
  });
  {
    const hWall = new THREE.MeshLambertMaterial({ map: houseTex }), hTop = flat('#ffffff');
    const hb = shadowy(new THREE.InstancedMesh(box(1, 1, 1), [hWall, hWall, hTop, hTop, hWall, hWall], Math.max(1, houses.length)));
    // 北陸の黒瓦は光って見える（つやのある屋根）
    const roofMat = new THREE.MeshPhongMaterial({ color: '#ffffff', shininess: 55, specular: '#6f7c8c', flatShading: true });
    const hipN = houses.filter(h => !h[8]).length;
    const hr0 = shadowy(new THREE.InstancedMesh(hipRoof, roofMat, Math.max(1, hipN)));
    const hr1 = shadowy(new THREE.InstancedMesh(gable, roofMat, Math.max(1, houses.length - hipN + kura.length)));
    const kb = shadowy(new THREE.InstancedMesh(box(1, 1, 1), new THREE.MeshLambertMaterial({ map: kuraTex }), Math.max(1, kura.length)));
    const tWall = new THREE.MeshLambertMaterial({ map: towerTex });
    const tb = shadowy(new THREE.InstancedMesh(box(1, 1, 1), [tWall, tWall, flat('#c9cdd3'), hTop, tWall, tWall], Math.max(1, towers.length)));
    const tt = shadowy(new THREE.InstancedMesh(box(1, 1, 1), flat('#9aa1ab'), Math.max(1, towers.length * 2)));   // 屋上の機械室と手すり
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color(), V = (x, y, z) => new THREE.Vector3(x, y, z);
    const WALLS = ['#fbf6ea', '#f1e6d0', '#e9dcc4', '#d9c3a0', '#f7f2ea', '#c9a882', '#ece4d6'];
    const ROOFS = ['#3c4350', '#454c58', '#363c47', '#4d5563', '#59616e', '#8a4a35', '#6d7b8a', '#3c4350'];   // 黒瓦が多く、ときどき赤瓦・銀色
    const roofIdx = []; let n0 = 0, n1 = 0;
    houses.forEach(([gx, gy, w, h, d, rot, cw, cr, kind], i) => {
      const [x, z] = W(gx, gy), y = groundY(gx, gy); q.setFromAxisAngle(up, rot);
      M.compose(V(x, y + h / 2, z), q, V(w, h, d)); hb.setMatrixAt(i, M);
      hb.setColorAt(i, c.set(WALLS[Math.floor(cw * WALLS.length)]));
      if (kind) { M.compose(V(x, y + h - .005, z), q, V(w * 1.22, .22 + w * .25, d * 1.16)); hr1.setMatrixAt(n1, M); roofIdx.push([1, n1++, cr]); }
      else { M.compose(V(x, y + h - .005, z), q, V(w * 1.28, .13 + w * .2, d * 1.3)); hr0.setMatrixAt(n0, M); roofIdx.push([0, n0++, cr]); }
      blobs.push([x, z, w * 1.15]);
    });
    kura.forEach(([gx, gy, rot], i) => {
      const [x, z] = W(gx, gy), y = groundY(gx, gy); q.setFromAxisAngle(up, rot);
      M.compose(V(x, y + .16, z), q, V(.22, .32, .3)); kb.setMatrixAt(i, M);
      M.compose(V(x, y + .315, z), q, V(.3, .2, .38)); hr1.setMatrixAt(n1, M); roofIdx.push([1, n1++, .1]);
      blobs.push([x, z, .3]);
    });
    towers.forEach(([gx, gy, w, h, d, cc], i) => {
      const [x, z] = W(gx, gy), y = groundY(gx, gy);
      M.compose(V(x, y + h / 2, z), q.identity(), V(w, h, d)); tb.setMatrixAt(i, M);
      tb.setColorAt(i, c.set(['#f4f1ea', '#dfe4ea', '#e9e2d4', '#cfd8e0', '#e6e9ee'][Math.floor(cc * 5)]));
      M.compose(V(x + w * .12, y + h + .045, z - d * .1), q, V(w * .42, .09, d * .38)); tt.setMatrixAt(i * 2, M);
      M.compose(V(x, y + h + .012, z), q, V(w * .96, .024, d * .96)); tt.setMatrixAt(i * 2 + 1, M);
      blobs.push([x, z, w * 1.35]);
    });
    hr0.count = n0; hr1.count = n1; hb.count = houses.length; kb.count = kura.length; tb.count = towers.length; tt.count = towers.length * 2;
    scene.add(hb, hr0, hr1, kb, tb, tt);
    // 冬は屋根に雪が積もる
    paintRoofs = s => {
      roofIdx.forEach(([k, i, cr]) => (k ? hr1 : hr0).setColorAt(i, c.set(s === '冬' ? (i % 3 ? '#f4f8fa' : '#e3ebef') : ROOFS[Math.floor(cr * ROOFS.length)])));
      [hr0, hr1].forEach(m => { if (m.instanceColor) m.instanceColor.needsUpdate = true; });
      roofMat.specular.set(s === '冬' ? '#2a2f36' : '#6f7c8c');
    };
  }

  // ---------- 田んぼ（季節で色が変わる：春は水を張って空を映し、秋は黄金色） ----------
  const paddyOK = [];
  {
    seed = 31;
    const cand = [];
    TERRAIN.fields.forEach(([fx, fy]) => { for (let k = 0; k < 16; k++) cand.push([fx + (rand() - .5) * 4.5, fy + (rand() - .5) * 3.5]); });
    for (let k = 0; k < 2400; k++) cand.push([BX0 + rand() * MW, BY0 + rand() * MH]);
    cand.forEach(([x, y]) => { if (paddyOK.length < 600 && free(x, y, .3) && heightAt(x, y) < .03) { mark(x, y, .3); paddyOK.push([x, y, rand()]); } });
    for (let k = 0, n = 0; k < 3000 && n < 260; k++) {   // 隣の県の平野（砺波平野など）
      const x = TX0 + rand() * (TX1 - TX0), y = TY0 + rand() * (TY1 - TY0);
      if (!onLand(x, y) && freeAny(x, y, .3) && heightAt(x, y) < .03) { mark(x, y, .3); paddyOK.push([x, y, rand()]); n++; }
    }
  }
  const paddyMat = new THREE.MeshPhongMaterial({ map: stripeTex, shininess: 70, specular: '#000000' });
  const tanada = { tops: null, bankMat: lam('#6f8a44') };   // 千枚田（名所のところで作る）
  const BANK = { 春: '#7f9a4c', 夏: '#5d8a3a', 秋: '#8c8a48', 冬: '#e6edf0' };
  const paddy = new THREE.InstancedMesh(box(1, .03, 1), paddyMat, Math.max(1, paddyOK.length));
  paddy.receiveShadow = true;
  {
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
    paddyOK.forEach(([gx, gy, r], i) => { const [x, z] = W(gx, gy); q.setFromAxisAngle(up, (r - .5) * .25); M.compose(new THREE.Vector3(x, LAND + .015, z), q, new THREE.Vector3(.95 + r * .3, 1, .75 + r * .25)); paddy.setMatrixAt(i, M); });
    paddy.count = paddyOK.length; scene.add(paddy);
  }
  const PADDY = { 春: ['#9fd3dc', '#b6e2dc'], 夏: ['#9fd15c', '#b3db6c'], 秋: ['#e8c552', '#dcb240'], 冬: ['#f3f7f9', '#e6eef2'] };
  function paintPaddies(s) {
    const c = new THREE.Color(); paddyOK.forEach((p, i) => paddy.setColorAt(i, c.set(PADDY[s][i % 2]))); if (paddy.instanceColor) paddy.instanceColor.needsUpdate = true;
    paddyMat.specular.set(s === '春' ? '#9cc6dc' : '#000000');   // 春の水を張った田んぼは光る
    if (tanada.tops) { for (let i = 0; i < tanada.tops.count; i++) tanada.tops.setColorAt(i, c.set(PADDY[s][i % 2])); tanada.tops.instanceColor.needsUpdate = true; tanada.bankMat.color.set(BANK[s]); }
  }

  // ---------- 木（針葉樹と広葉樹。山の斜面には杉の森。数は画質で変える） ----------
  const treeSpots = [];
  seed = 42;
  const treeOK = (x, y) => freeAny(x, y, .14) && heightAt(x, y) < 2.5;
  TERRAIN.forests.forEach(([x, y]) => { for (let k = 0; k < 30; k++) { const p = [x + (rand() - .5) * 6, y + (rand() - .5) * 5]; if (onLand(...p) && treeOK(...p)) { mark(...p, .12); treeSpots.push(p); } } });
  // 山の斜面（高いほど多い。頂の近くは岩と雪）
  for (let tries = 0, n = 0; n < 2600 && tries < 60000; tries++) {
    const x = TX0 + rand() * (TX1 - TX0), y = TY0 + rand() * (TY1 - TY0), h = heightAt(x, y);
    if (h < .05 || rand() > smooth(.05, .5, h) || !treeOK(x, y)) continue;
    mark(x, y, .12); treeSpots.push([x, y]); n++;
  }
  // 平地にもぽつぽつ（屋敷林・神社の森）
  for (let tries = 0, n = 0; n < 1500 && tries < 60000; tries++) {
    const x = TX0 + rand() * (TX1 - TX0), y = TY0 + rand() * (TY1 - TY0);
    if (!onLand(x, y) && rand() < .6) continue;
    if (treeOK(x, y)) { mark(x, y, .12); treeSpots.push([x, y]); n++; }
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
      const [x, y] = treeSpots[i], [wx, wz] = W(x, y), h = heightAt(x, y), gy0 = LAND + h, s = (.75 + rand() * .55) * (h > .3 ? .85 : 1), con = (Math.abs(Math.round(x * 7 + y * 13)) % 10) < (h > .3 ? 8 : 4);
      q.setFromAxisAngle(up, rand() * 6);
      M.compose(new THREE.Vector3(wx, gy0 + .12 * s - .03, wz), q, new THREE.Vector3(s, s, s)); trunks.setMatrixAt(i, M);
      const jit = (rand() - .5) * .08;
      if (con) {
        M.compose(new THREE.Vector3(wx, gy0 + .14 * s - .03, wz), q, new THREE.Vector3(s, s * 1.1, s)); conifers.setMatrixAt(nc, M);
        conifers.setColorAt(nc++, col.set(pick(CON_COL[season])).offsetHSL(0, 0, jit));
      } else {
        M.compose(new THREE.Vector3(wx, gy0 + .42 * s - .03, wz), q, new THREE.Vector3(s, s * .9, s)); broads.setMatrixAt(nb, M);
        broads.setColorAt(nb++, col.set(pick(SEASON_LOOK[season].trees)).offsetHSL(0, 0, jit));
      }
    }
    trunks.count = count; conifers.count = nc; broads.count = nb;
    [trunks, conifers, broads].forEach(m => { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; });
  }
  const pick = a => a[Math.floor(rand() * a.length)];

  // ---------- 線路 ----------
  const pairs = [], seaPairs = [];
  nodes.forEach(n => adj[n.id].forEach(v => { if (v > n.id) (low[n.id] || low[v] ? seaPairs : pairs).push([n, nodes[v]]); }));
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
  const harbor = {};   // Blender の模型に差しかえる海の小物（桟橋の床・杭・橋脚）
  // ---------- 船の航路：海の上は白い点線。港の駅から海へおりるところは木の桟橋 ----------
  {
    const DASH = [-.5, -.17, .17, .5], hY = n => low[n.id] ? SEA_SQ + .07 : LAND + .16;
    const dash = new THREE.InstancedMesh(box(.2, .03, .07), flat('#ffffff'), Math.max(1, seaPairs.length * DASH.length));
    const deck = shadowy(new THREE.InstancedMesh(box(1, .06, .5), lam('#9a7552'), Math.max(1, seaPairs.length)));
    const post = shadowy(new THREE.InstancedMesh(new THREE.CylinderGeometry(.045, .045, 1, 6), lam('#6e5238'), Math.max(1, seaPairs.length * 4)));
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
    let nd = 0, nk = 0, np = 0;
    seaPairs.forEach(([a, b]) => {
      const [ax, az] = W(a.gx, a.gy), [bx, bz] = W(b.gx, b.gy), ay = hY(a), by = hY(b), yaw = Math.atan2(bz - az, bx - ax);
      if (low[a.id] && low[b.id]) {   // 海の上：点線
        DASH.forEach(o => { const u = .5 + o / CELL; e.set(0, -yaw, 0); q.setFromEuler(e); M.compose(new THREE.Vector3(ax + (bx - ax) * u, .05, az + (bz - az) * u), q, new THREE.Vector3(1, 1, 1)); dash.setMatrixAt(nd++, M); });
      } else {                // 港の駅から海へ：坂になった桟橋と、それを支える杭
        const len = Math.hypot(bx - ax, by - ay, bz - az), pitch = Math.atan2(by - ay, Math.hypot(bx - ax, bz - az));
        e.set(0, -yaw, pitch, 'YXZ'); q.setFromEuler(e);
        M.compose(new THREE.Vector3((ax + bx) / 2, (ay + by) / 2 - .06, (az + bz) / 2), q, new THREE.Vector3(len, 1, 1)); deck.setMatrixAt(nk++, M);
        [.3, .7].forEach(u => [-.22, .22].forEach(o => {
          const x = ax + (bx - ax) * u - Math.sin(yaw) * o, z = az + (bz - az) * u + Math.cos(yaw) * o, top = ay + (by - ay) * u - .08;
          M.compose(new THREE.Vector3(x, top / 2, z), new THREE.Quaternion(), new THREE.Vector3(1, Math.max(.05, top), 1)); post.setMatrixAt(np++, M);
        }));
      }
    });
    dash.count = nd; deck.count = nk; post.count = np; scene.add(dash, deck, post); Object.assign(harbor, { deck, post });
  }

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
  // プラス（青）・マイナス（赤）・カード（黄）のマスは字を書かず色だけで見分ける。このゲームで足したマスは字を残す
  const SQ_KINDS = { plus: { ...SQ.plus, sym: '' }, minus: { ...SQ.minus, sym: '' }, shop: SQ.shop, warp: SQ.warp, lot: SQ.lot, dup: SQ.dup, home: SQ.home, jinja: SQ.jinja,
    card0: { color: CARD_TABLE[0].color, sym: '' }, card1: { color: CARD_TABLE[1].color, sym: '上' }, card2: { color: CARD_TABLE[2].color, sym: '特' } };
  const sqGeo = box(.72, .12, .72), sqMesh = {};
  // マスの下の白い台（タイルの縁どり）
  const sqBase = shadowy(new THREE.InstancedMesh(box(.86, .05, .86), flat('#f4ecd9'), nodes.length), false, true);
  scene.add(sqBase);
  // 海の上のマスを浮かべるいかだ（丸太の色）
  const raft = shadowy(new THREE.InstancedMesh(box(1.02, .08, 1.02), lam('#8a6a4c'), Math.max(1, low.filter(Boolean).length)), false, true);
  scene.add(raft);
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
      list.forEach((n, i) => { const [x, z] = W(n.gx, n.gy); M.makeTranslation(x, low[n.id] ? SEA_SQ : LAND + .1, z); sqMesh[k].setMatrixAt(i, M); });
      sqMesh[k].count = list.length; sqMesh[k].instanceMatrix.needsUpdate = true;
    }
    let b = 0;
    nodes.forEach(n => { if (n.type === 'st') return; const [x, z] = W(n.gx, n.gy); M.makeTranslation(x, low[n.id] ? SEA_SQ - .075 : LAND + .025, z); sqBase.setMatrixAt(b++, M); });
    sqBase.count = b; sqBase.instanceMatrix.needsUpdate = true;
    let r = 0;
    nodes.forEach(n => { if (!low[n.id]) return; const [x, z] = W(n.gx, n.gy); M.makeTranslation(x, SEA_SQ - .12, z); raft.setMatrixAt(r++, M); });
    raft.count = r; raft.instanceMatrix.needsUpdate = true;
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
  // ホームの敷石（白っぽい絵。ふだんは生成り色、独占すると持ち主の色に染まる）
  const paveTex = canvasTex(128, 128, (x, w, h) => {
    x.fillStyle = '#ffffff'; x.fillRect(0, 0, w, h);
    seed = 83; for (let i = 0; i < 60; i++) { x.fillStyle = `rgba(0,0,0,${.02 + rand() * .03})`; x.fillRect(Math.floor(rand() * 8) * 16 + 1, Math.floor(rand() * 8) * 16 + 1, 15, 15); }
    x.strokeStyle = 'rgba(0,0,0,.1)'; x.lineWidth = 1.5;
    for (let i = 16; i < w; i += 16) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, h); x.stroke(); x.beginPath(); x.moveTo(0, i); x.lineTo(w, i); x.stroke(); }
    x.strokeStyle = 'rgba(70,60,40,.3)'; x.lineWidth = 6; x.strokeRect(3, 3, w - 6, h - 6);   // ふち石
  });
  const platSide = flat('#ffffff'), platTop = new THREE.MeshLambertMaterial({ map: paveTex });
  const plat = shadowy(new THREE.InstancedMesh(box(1, .14, 1), [platSide, platSide, platTop, platSide, platSide, platSide], N));
  // 駅の中を通る線路（ホームの上にも線路が見えるように）
  const stLinks = []; STATION_IDS.forEach(id => adj[id].forEach(v => stLinks.push([id, v])));
  const stRail = new THREE.InstancedMesh(box(.5, .03, .045), flat('#6b7280'), Math.max(1, stLinks.length * 2));
  const stTie = new THREE.InstancedMesh(box(.09, .02, .46), flat('#8a6a4c'), Math.max(1, stLinks.length * 2));
  const edge = new THREE.InstancedMesh(box(1.005, .02, .08), flat('#f2c94c'), N);           // ホームの黄色い線
  const hallMat = new THREE.MeshLambertMaterial({ map: hallSide }), hallTop = flat('#f2ead8');
  const hall = shadowy(new THREE.InstancedMesh(box(.62, .42, .48), [hallMat, hallMat, hallTop, hallTop, new THREE.MeshLambertMaterial({ map: hallFront }), hallMat], N));
  const roof = shadowy(new THREE.InstancedMesh(hipRoof, new THREE.MeshPhongMaterial({ color: '#ffffff', shininess: 50, specular: '#665544', flatShading: true }), N));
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
    return { dx: -.72, dz: -.72, ang: Math.atan2(1, 1), k: .72, off: .92, corner: true };   // ホームにかぶらないよう角の外へ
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
      M.compose(new THREE.Vector3(x + sd.dx * .38, LAND + .205, z + sd.dz * .38), hq, new THREE.Vector3(sd.corner ? 1e-4 : sd.k, 1, 1)); edge.setMatrixAt(i, M);   // ホームの黄色い線（線路ぎわ。角に駅舎がある駅は線が斜めになるので出さない）
      M.compose(new THREE.Vector3(hx, LAND + .1, hz), hq, new THREE.Vector3(.74 * hs, 1, .6 * hs)); annex.setMatrixAt(i, M);
      M.compose(new THREE.Vector3(hx, LAND + .2 + .21 * hs, hz), hq, new THREE.Vector3(hs, hs, hs)); hall.setMatrixAt(i, M);
      M.compose(new THREE.Vector3(hx, LAND + .2 + .415 * hs, hz), hq, new THREE.Vector3(.8 * hs, .3 * hs, .64 * hs)); roof.setMatrixAt(i, M);
      plat.setColorAt(i, c.set('#efe5cf')); roof.setColorAt(i, c.set(n.refuel ? '#e0aa1e' : '#b8382b'));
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
    const up = new THREE.Vector3(0, 1, 0);
    stLinks.forEach(([id, v], i) => {
      const a = nodes[id], b = nodes[v], dx = Math.sign(b.gx - a.gx), dz = Math.sign(b.gy - a.gy), [x, z] = W(a.gx, a.gy), r = new THREE.Quaternion().setFromAxisAngle(up, dz ? Math.PI / 2 : 0);
      [-.13, .13].forEach((o, k) => { M.compose(new THREE.Vector3(x + dx * .25 + (dz ? o : 0), LAND + .215, z + dz * .25 + (dx ? o : 0)), r, one); stRail.setMatrixAt(i * 2 + k, M); });
      [.16, .38].forEach((o, k) => { M.compose(new THREE.Vector3(x + dx * o, LAND + .205, z + dz * o), r, one); stTie.setMatrixAt(i * 2 + k, M); });
    });
    stRail.count = stTie.count = stLinks.length * 2;
  }
  scene.add(base0, plat, edge, annex, hall, roof, towerM, towerRoof, stTie, stRail);
  const stIndex = Object.fromEntries(STATION_IDS.map((id, i) => [id, i]));

  // ---------- 海の上を通る線路の橋脚 ----------
  {
    const spots = [];
    nodes.forEach(n => { if (low[n.id]) return; if (!onLand(n.gx, n.gy)) spots.push([n.gx, n.gy]); adj[n.id].forEach(v => { const m = nodes[v]; if (v > n.id && !low[v] && !onLand((n.gx + m.gx) / 2, (n.gy + m.gy) / 2)) spots.push([(n.gx + m.gx) / 2, (n.gy + m.gy) / 2]); }); });
    const pier = shadowy(new THREE.InstancedMesh(box(.5, 1, .16), stoneMat, Math.max(1, spots.length)));
    const M = new THREE.Matrix4(), q = new THREE.Quaternion();
    spots.forEach(([gx, gy], i) => { const [x, z] = W(gx, gy); M.compose(new THREE.Vector3(x, LAND / 2, z), q, new THREE.Vector3(1, LAND, 1)); pier.setMatrixAt(i, M); });
    pier.count = spots.length; scene.add(pier); harbor.pier = pier;
  }

  // ---------- 名所（金沢の鼓門ともてなしドーム・金沢城・那谷寺の三重塔・千枚田・見附島・和倉温泉・岬の灯台） ----------
  const landmark = (name, build) => { const id = STATION_IDS.find(i => nodes[i].name === name); if (id !== undefined) build(nodes[id]); };
  // 名所の模型。st をわたすと模型の正面（+z）を駅に向ける
  const lmGroup = (at, st, turn = 0) => {
    const [x, z] = W(...at), g = new THREE.Group(); g.position.set(x, groundY(...at), z);
    if (st) { const [sx, sz] = W(st.gx, st.gy); g.rotation.y = Math.atan2(sx - x, sz - z) + turn; }
    scene.add(g); return g;
  };
  const part = (g, geo, mat, x, y, z, sx = 1, sy = 1, sz = 1) => { const m = shadowy(new THREE.Mesh(geo, mat)); m.position.set(x, y, z); m.scale.set(sx, sy, sz); g.add(m); return m; };
  if (LMK.kanazawa) {   // 鼓門（鼓のしめ緒のようにねじれた木の柱）と、ガラスのもてなしドーム
    const { at, st } = LMK.kanazawa, g = lmGroup(at, st), wm = lam('#b07a48'), wd = lam('#8a5a33');
    // 鼓門はまずコードの模型を建て、Blender で作った模型（tools/blender/tsuzumimon_mini.py）が読めたら models3d.js が差しかえる
    const gate = new THREE.Group(); gate.name = 'TsuzumimonCode'; g.add(gate);
    [-.36, .36].forEach(px => {   // 柱：細い板を輪に並べてねじる（まん中がくびれた鼓の形）
      for (let k = 0; k < 18; k++) {
        const pv = new THREE.Group(); pv.position.set(px, 0, .3); pv.rotation.y = k / 18 * Math.PI * 2; gate.add(pv);
        part(pv, box(.03, .9, .016), wm, .085, .45, 0).rotation.x = .3;
      }
      part(gate, new THREE.CylinderGeometry(.13, .13, .05, 18), wd, px, .025, .3);   // 足もとの台
    });
    part(gate, box(1.06, .06, .26), wd, 0, .9, .3);                    // 梁
    for (let k = -4; k <= 4; k++) part(gate, box(.035, .05, .5), wm, k * .13, .955, .3);   // 屋根の格子
    part(gate, box(1.22, .03, .54), lam('#6e4528'), 0, .995, .3);
    const domeMat = new THREE.MeshPhongMaterial({ color: '#d6eef8', transparent: true, opacity: .5, shininess: 160, specular: '#ffffff', depthWrite: false, side: THREE.DoubleSide });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(.64, 36, 14, 0, Math.PI * 2, 0, Math.PI / 2), domeMat);
    dome.scale.set(1.15, 1.6, 1);   // 縦に高くして、ガラスが鼓門の屋根のうしろにとどくようにする（本物もドームは門より高い）
    dome.position.set(0, 0, -.34); dome.renderOrder = 2; g.add(dome);
    const frame = new THREE.Mesh(new THREE.SphereGeometry(.646, 20, 7, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#e8f2f7', wireframe: true, transparent: true, opacity: .85 }));
    frame.scale.copy(dome.scale); frame.position.copy(dome.position); g.add(frame);
    part(g, new THREE.CylinderGeometry(.74, .74, .03, 36), lam('#d9d2c2'), 0, .015, -.34, 1, 1, .87);   // 足もとの広場
    g.scale.setScalar(.82); blobs.push([g.position.x, g.position.z, .75]);
  }
  if (LMK.castle) {   // 金沢城（石垣・白い壁・鉛瓦の青みがかった屋根）
    const { at, st } = LMK.castle, g = lmGroup(at, st);
    const sq = (rt, rb, h) => { const ge = new THREE.CylinderGeometry(rt, rb, h, 4, 1); ge.rotateY(Math.PI / 4); return ge; };
    const lead = new THREE.MeshPhongMaterial({ color: '#8eaaa4', shininess: 45, specular: '#a6c4be', flatShading: true }), white = lam('#f6f3ea');
    part(g, sq(.46, .58, .22), new THREE.MeshLambertMaterial({ color: '#a8a293', map: stoneTex }), 0, .11, 0, 1, 1, .8);
    part(g, box(.56, .2, .4), white, 0, .32, 0);
    part(g, box(.565, .035, .405), lam('#40464d'), 0, .25, 0);   // 腰のなまこ壁
    part(g, hipRoof, lead, 0, .415, 0, .78, .15, .6);
    part(g, box(.38, .17, .28), white, 0, .58, 0);
    part(g, hipRoof, lead, 0, .66, 0, .56, .17, .44);
    blobs.push([g.position.x, g.position.z, .75]);
  }
  if (LMK.pagoda) {   // 那谷寺の三重塔
    const g = lmGroup(LMK.pagoda.at), red = lam('#b5432c'), roofM = new THREE.MeshPhongMaterial({ color: '#3b3a38', shininess: 30, flatShading: true });
    let y = 0;
    [.25, .21, .18].forEach(w => {
      part(g, box(w * .62, .16, w * .62), red, 0, y + .08, 0);
      part(g, new THREE.CylinderGeometry(w * .22, w * .9, .07, 4), roofM, 0, y + .19, 0).rotation.y = Math.PI / 4;
      y += .2;
    });
    part(g, new THREE.CylinderGeometry(.012, .018, .26, 6), lam('#c9a13a'), 0, y + .1, 0);
    g.scale.setScalar(1.35); blobs.push([g.position.x, g.position.z, .4]);
  }
  if (LMK.senmaida) {   // 白米千枚田：海に向かって段になった小さな田んぼ（あぜは草、田は季節の色）
    const { at: [gx, gy], th, cx, cy, ky } = LMK.senmaida, base = SEN.slope ? LAND : groundY(gx, gy), list = [];
    seed = 77;
    for (let t = 0; t < 7; t++) {
      const r = .22 + t * .14, span = .75 + t * .05;
      for (let a = th - span; a < th + span;) {
        const st = (.22 + rand() * .2) * .9 / r * .6, ang = a + st / 2, x = cx + Math.cos(ang) * r, y = cy + Math.sin(ang) * r; a += st;
        if (!onLand(x, y)) continue;
        const g0 = groundY(x, y), top = Math.max(g0 + .02, base + .03 + (6 - t) * .05 * ky + (rand() - .5) * .015);
        list.push([x, y, r * st * CELL * .96, top, top - g0 + .06, Math.PI / 2 - ang]);
      }
    }
    const bankGeo = box(1, 1, .25); bankGeo.translate(0, -.5, 0);
    const banks = new THREE.InstancedMesh(bankGeo, tanada.bankMat, list.length), tops = new THREE.InstancedMesh(box(1, .012, .19), paddyMat, list.length);
    const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3();
    list.forEach(([x, y, len, top, hgt, rot], i) => {
      const [wx, wz] = W(x, y); q.setFromAxisAngle(up, rot);
      M.compose(v.set(wx, top, wz), q, new THREE.Vector3(len, hgt, 1)); banks.setMatrixAt(i, M);
      M.compose(v.set(wx, top + .004, wz), q, new THREE.Vector3(len * .94, 1, 1)); tops.setMatrixAt(i, M);
    });
    banks.receiveShadow = tops.receiveShadow = true; banks.castShadow = true;
    scene.add(banks, tops); tanada.tops = tops;
  }
  if (LMK.mitsuke) {   // 見附島（軍艦のような切り立った岩の島。上は木におおわれている）
    const g = lmGroup(LMK.mitsuke.at, LMK.mitsuke.st); g.position.y = 0;
    const rough = (geo, amp) => { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const k = 1 + (hash(p.getX(i) * 11 + p.getY(i) * 3, p.getZ(i) * 11) - .5) * amp; p.setXYZ(i, p.getX(i) * k, p.getY(i), p.getZ(i) * k); } geo.computeVertexNormals(); return geo; };
    part(g, rough(new THREE.CylinderGeometry(.2, .25, .62, 9, 4), .3), new THREE.MeshLambertMaterial({ color: '#c2ab84', flatShading: true }), 0, .27, 0, 1, 1, 1.9);
    part(g, rough(new THREE.IcosahedronGeometry(.23, 1), .25), flat('#3d6b35'), 0, .6, 0, .95, .32, 1.85);
    const foamTex = canvasTex(64, 64, (x, w, h) => { const gr = x.createRadialGradient(w / 2, h / 2, w * .2, w / 2, h / 2, w / 2); gr.addColorStop(0, 'rgba(255,255,255,.9)'); gr.addColorStop(.45, 'rgba(255,255,255,.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = gr; x.fillRect(0, 0, w, h); });
    const foam = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: foamTex, transparent: true, depthWrite: false }));
    foam.rotation.x = -Math.PI / 2; foam.position.y = .03; foam.scale.set(.75, 1.15, 1); g.add(foam);
  }
  if (LMK.wakura) {   // 和倉温泉：海ぞいに並ぶ大きな旅館
    const g = lmGroup(LMK.wakura.at, LMK.wakura.st), roofM = flat('#c9ccd1'), boxM = flat('#9aa1ab');
    [[-.32, .95, .34, '#f3eee4'], [.05, 1.25, .4, '#ece5d6'], [.4, .8, .3, '#f6f2ea']].forEach(([px, h, w, c]) => {
      const wm = new THREE.MeshLambertMaterial({ map: towerTex, color: c });
      part(g, box(w, h, .28), [wm, wm, roofM, wm, wm, wm], px, h / 2, 0);
      part(g, box(w * .4, .08, .1), boxM, px, h + .04, 0);
    });
    blobs.push([g.position.x, g.position.z, .8]);
  }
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
    const coast = offsetPoly(ishiPts, 2.2).concat(offsetPoly(notoPts, 1.6), ...nbPolys.map(p => offsetPoly(p, 2.4)));
    for (let k = 0; k < 900 && boats.length < 22; k++) {
      const [gx, gy] = coast[Math.floor(rand() * coast.length)];
      if (onAny(gx, gy) || fAt(fInland, gx, gy) > .05 || gx < TX0 + 2 || gx > TX1 - 2 || gy < TY0 + 2 || gy > TY1 - 2 || boats.some(b => Math.hypot(b.gx - gx, b.gy - gy) < 6)) continue;
      boats.push({ gx, gy, rot: rand() * 7, ph: rand() * 7 });
    }
    const hullGeo = (() => { const sh = new THREE.Shape(); sh.moveTo(-.13, -.3); sh.lineTo(.13, -.3); sh.lineTo(.13, .18); sh.lineTo(0, .36); sh.lineTo(-.13, .18); sh.closePath();
      const g = new THREE.ExtrudeGeometry(sh, { depth: .1, bevelEnabled: false }); g.rotateX(Math.PI / 2); g.translate(0, .1, 0); return g; })();
    boats.forEach(b => {
      const g = new THREE.Group();
      g.add(shadowy(new THREE.Mesh(hullGeo, flat('#f4f4f0'))));
      b.red = rand() >= .5; const band = new THREE.Mesh(box(.27, .03, .5), flat(b.red ? '#c23b2e' : '#2f6fb0')); band.position.set(0, .02, -.03); g.add(band);
      const cab = shadowy(new THREE.Mesh(box(.16, .12, .14), flat('#ffffff'))); cab.position.set(0, .16, -.1); g.add(cab);
      const mast = new THREE.Mesh(box(.02, .22, .02), flat('#555')); mast.position.set(0, .28, .02); g.add(mast);
      const [x, z] = W(b.gx, b.gy); g.position.set(x, .04, z); g.rotation.y = b.rot; b.g = g; scene.add(g);
    });
  }

  // 漁船・桟橋の床と杭・橋脚を、Blender で一から作った形（tools/blender/harbor_mini.py → models/harbor/harbor_mini.glb）に差しかえる。
  // 置き場所・大きさ・ゆれはそのまま。?harbor=old で前の形
  if (new URLSearchParams(location.search).get('harbor') !== 'old') new GLTFLoader().loadAsync(new URL('./models/harbor/harbor_mini.glb', import.meta.url).href).then(gltf => {
    const src = {}; gltf.scene.traverse(o => { if (o.isMesh) src[o.name] = o; });
    if (['SM_Boat_Blue', 'SM_Boat_Red', 'SM_PierDeck', 'SM_PierPost', 'SM_Bridge'].some(k => !src[k])) throw new Error('部品が足りない');
    const mat = new THREE.MeshLambertMaterial({ vertexColors: true });
    boats.forEach(b => {
      b.g.clear();
      const m = shadowy(new THREE.Mesh((b.red ? src.SM_Boat_Red : src.SM_Boat_Blue).geometry, mat)); m.position.y = -.02; b.g.add(m);   // 船の水面（原点）を海面 .02 にそろえる
    });
    [['deck', 'SM_PierDeck'], ['post', 'SM_PierPost'], ['pier', 'SM_Bridge']].forEach(([k, n]) => {
      const im = harbor[k]; if (!im) return;
      im.geometry = src[n].geometry; im.material = mat; im.boundingSphere = null;
    });
    window.__harbor = true;
  }).catch(e => console.warn('海の小物の模型が読めなかった（前の形のまま）', e));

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

  // ---------- 乗り物の模型（Blender で作った模型。tools/blender/vehicles2_mini.py → models/vehicles2/<種類>.glb） ----------
  // 読めるまではコードの模型で、読めたら今いるコマも作り直す。読めなければコードの模型のまま。
  // ?train=… でふつうの電車、?vmodel=… で急行と船をコードの模型のままにできる（見比べ用）。
  // 模型は列車の拡大（carScale）の内側の寸法で書いてある。材質は Paint（塗り）/ Band（持ち主の色 × 頂点色の明るさ）/ Glass / Light / Dark（床下・台車）
  const VQ = new URLSearchParams(location.search);
  const VKINDS = ['train', 'noto', 'kaga', 'hakusan', 'kinpaku', 'ryusei', 'ship'].filter(k => k === 'train' ? !VQ.get('train') : !VQ.get('vmodel'));
  const VM = {}, vmats = {};
  const VSHINE = { kaga: ['#fff4c0', 40], hakusan: ['#ffffff', 50], kinpaku: ['#fff3b8', 90], ryusei: ['#ffffff', 90] };   // つやのある塗り
  const vmat = (k, part, color) => {
    const key = k + part + (part === 'Band' ? color : '');
    if (vmats[key]) return vmats[key];
    return vmats[key] = part === 'Light' ? new THREE.MeshBasicMaterial({ vertexColors: true })
      : part === 'Band' ? new THREE.MeshLambertMaterial({ color, vertexColors: true })
      : part === 'Glass' ? new THREE.MeshPhongMaterial({ vertexColors: true, specular: '#9fc4ff', shininess: 90 })
      : part === 'Paint' && VSHINE[k] ? new THREE.MeshPhongMaterial({ vertexColors: true, specular: VSHINE[k][0], shininess: VSHINE[k][1] })
      : new THREE.MeshLambertMaterial({ vertexColors: true });
  };
  function vehicleModel(k, color, g = new THREE.Group()) {
    for (const part in VM[k]) {
      const m = shadowy(new THREE.Mesh(VM[k][part], vmat(k, part, color)), part !== 'Glass' && part !== 'Light', false);
      m.userData.vboard = true; g.add(m);
    }
    return g;
  }
  if (VKINDS.length) vehicleModels(VKINDS).then(m => { Object.assign(VM, m); tokens.forEach(remakeToken); }).catch(() => {});   // 読めなければコードの模型のまま
  // コマの模型を作り直す（模型が読めたとき）
  function remakeToken(t) {
    if (t.onSea) { const s = makeShip(t.color); t.g.clear(); t.g.add(s); t.anim = s.userData.anim; return; }
    const c = makeCars(t.vehicle || null, t.color);
    t.g.clear(); [...c.lead.children].forEach(x => t.g.add(x));
    t.tail.clear(); [...c.tail.children].forEach(x => t.tail.add(x));
    t.anim = c.anim; t.gap = c.gap; placeTail(t);
  }

  // ---------- 列車のコマ ----------
  const tokens = [];
  function makeTrain(color) {
    if (VM.train) { const g = vehicleModel('train', color); g.scale.setScalar(1.2); return g; }
    const g = new THREE.Group();
    const add = (geo, mat, x, y, z) => { const m = shadowy(new THREE.Mesh(geo, mat), true, false); m.position.set(x, y, z); g.add(m); return m; };
    add(box(.4, .26, .84), flat(color), 0, .2, 0);
    add(box(.41, .05, .85), flat('#e0b13a'), 0, .13, 0);
    add(box(.42, .08, .66), flat('#1f2c44'), 0, .25, -.02);
    add(box(.3, .09, .03), flat('#1f2c44'), 0, .25, .42);
    // 屋根は持ち主の色（上から見てもだれの列車かわかるように）。まん中に灰色の冷房の機械
    add(box(.37, .05, .8), flat(new THREE.Color(color).lerp(new THREE.Color('#ffffff'), .18)), 0, .355, 0);
    add(box(.15, .035, .26), flat('#a3a9b2'), 0, .39, -.2);
    add(box(.15, .035, .16), flat('#a3a9b2'), 0, .39, .26);
    [-.2, 0, .2].forEach(z => add(box(.43, .055, .015), flat(color), 0, .25, z));            // 窓の間の柱
    { const pg = new THREE.Group(); pg.position.set(0, .38, .05); g.add(pg);                   // パンタグラフ（小さめ）
      [[.8, -.04], [-.8, .04]].forEach(([r, z]) => { const a = new THREE.Mesh(box(.014, .014, .13), flat('#3c4048')); a.rotation.x = r; a.position.set(0, .04, z); pg.add(a); });
      const bar = new THREE.Mesh(box(.2, .014, .022), flat('#3c4048')); bar.position.y = .08; pg.add(bar); }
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
    if (VM[kind]) vehicleModel(kind, color, g);   // Blender の模型
    else if (kind === 'noto') railcar(.92, flat('#c8352e'), flat('#f1c94a'), flat('#e8e2d6'), true);
    else if (kind === 'kaga') express(.92, shiny('#f3c534', '#fff4c0', 50), .5, false, shiny('#f3c534', '#fff4c0', 50));
    else if (kind === 'hakusan') express(1.0, shiny('#f4f6fa', '#ffffff', 60), .62, true, shiny('#f4f6fa', '#ffffff', 60), flat('#1f4aa8'));
    else if (kind === 'kinpaku') {
      const gold = shiny('#d29f22', '#fff3b8', 110);
      railcar(.92, gold, gold, shiny('#f2cf6a', '#fff6c8', 90), true);
    } else if (kind === 'ryusei') {
      express(1.0, shiny('#d9dee8', '#ffffff', 100), .66, true, shiny('#eef1f6', '#ffffff', 100), flat('#3a4f8f'));
    }
    if (kind === 'kinpaku') {
      // 金箔が舞う
      const sm = new THREE.MeshBasicMaterial({ color: '#ffe27a' });
      const sp = Array.from({ length: 10 }, (_, k) => { const m = new THREE.Mesh(sparkGeo, sm); g.add(m); return { m, ph: k / 10 * Math.PI * 2, r: .38 + (k % 3) * .08 }; });
      anim.push(t => sp.forEach(({ m, ph, r }) => { const a = t * 2.2 + ph; m.position.set(Math.cos(a) * r, .2 + ((t * .5 + ph) % 1) * .45, Math.sin(a) * r * 1.4); m.rotation.y = t * 4 + ph; }));
    }
    g.userData.anim = anim;
    return g;
  }
  // 九谷流星号の五色の光の尾（2両目のうしろ＝-z に伸びる）
  function addStarTrail(g, anim) {
    // 上から見えるように寝かせた帯と立てた帯の2枚。帯の濃いほう（テクスチャの上）が列車の側に来るよう +x に90°。立てた帯はその帯を z 軸のまわりに90°起こしたもの
    const tm = new THREE.MeshBasicMaterial({ map: trailTex, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    const L = 2.4, flatT = new THREE.Mesh(new THREE.PlaneGeometry(.34, L), tm), upT = new THREE.Mesh(new THREE.PlaneGeometry(.34, L), tm);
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
  // ---------- 2両編成 ----------
  // 先頭の車両と、うしろ向きにつないだ2両目（両はしに運転席）。2両目は先頭が通った線路の跡をたどってついてくる
  const CAR_L = .74, CAR_W = .92;                                  // 1両を少し短く・細く（2両で 1 マスほど）
  const BODY = { train: .84, noto: .92, kaga: .92, hakusan: 1.0, kinpaku: .92, ryusei: 1.0 };
  const carScale = g => { g.scale.set(1.2 * CAR_W, 1.2, 1.2 * CAR_L); return g; };
  function makeCars(kind, color) {
    const one = () => kind ? makeVehicle(kind, color) : makeTrain(color);
    const lead = carScale(one()), tail = carScale(new THREE.Group()), inner = one(), anim = [...(lead.userData.anim || []), ...(inner.userData.anim || [])];
    inner.scale.set(1, 1, 1); inner.rotation.y = Math.PI; tail.add(inner);
    if (kind === 'ryusei') addStarTrail(tail, anim);
    return { lead, tail, anim, gap: (BODY[kind || 'train'] * 1.2 * CAR_L) + .07 };
  }
  // ---------- 航路を行く船（白い船体に赤い船底、持ち主の色の煙突と屋根） ----------
  function makeShip(color) {
    const g = new THREE.Group(), body = new THREE.Group(), anim = [];
    g.scale.set(1 / (1.2 * CAR_W), 1 / 1.2, 1 / (1.2 * CAR_L));   // 列車の拡大（carScale）を打ち消して、ここの寸法そのままに
    g.add(body);
    const add = (geo, mat, x, y, z) => { const m = shadowy(new THREE.Mesh(geo, mat), true, false); m.position.set(x, y, z); body.add(m); return m; };
    if (VM.ship) vehicleModel('ship', color, body);   // Blender の模型
    else {
    const white = flat('#f6f4ee'), red = flat('#b8343b'), col = flat(color);
    add(box(.5, .1, .92), red, 0, .02, -.04);                       // 船底
    add(box(.54, .12, .96), white, 0, .13, -.04);                   // 船体
    const bow = add(new THREE.CylinderGeometry(.27, .27, .22, 3, 1), white, 0, .08, .44);   // とがった船首（三角柱）
    bow.rotation.y = Math.PI / 6; bow.scale.set(1, 1, 1.5);
    add(box(.55, .03, .97), col, 0, .2, -.04);                      // 持ち主の色の帯
    add(box(.4, .17, .46), white, 0, .3, -.12);                     // 客室
    add(box(.41, .06, .47), glassM, 0, .33, -.12);                  // 窓
    add(box(.44, .03, .5), col, 0, .4, -.12);                       // 屋根
    add(box(.26, .1, .18), white, 0, .46, .02);                     // 操舵室
    add(box(.27, .04, .19), glassM, 0, .47, .02);
    add(new THREE.CylinderGeometry(.06, .075, .2, 10), col, 0, .5, -.24);   // 煙突
    add(new THREE.CylinderGeometry(.062, .062, .04, 10), flat('#26282c'), 0, .61, -.24);
    }
    // 船のうしろの白い波
    const foam = new THREE.Mesh(new THREE.PlaneGeometry(.5, .9), new THREE.MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: .55, depthWrite: false }));
    foam.rotation.x = -Math.PI / 2; foam.position.set(0, -.02, -.9); g.add(foam);
    anim.push(t => { body.rotation.z = Math.sin(t * 2.1) * .05; body.rotation.x = Math.sin(t * 1.4) * .03; body.position.y = Math.sin(t * 2.6) * .015; foam.material.opacity = .35 + Math.sin(t * 5) * .15; });
    g.userData.anim = anim;
    return g;
  }
  // 航路に入ると船に乗りかえ、港で列車にもどる（急行カードの乗りかえは覚えておく）
  function setShip(i, on) {
    const t = tokens[i]; if (!t || !!t.onSea === on) return;
    t.onSea = on;
    if (on) { const s = makeShip(t.color); t.g.clear(); t.g.add(s); t.tail.clear(); t.anim = s.userData.anim; }
    else {
      const c = makeCars(t.vehicle, t.color);
      t.g.clear(); [...c.lead.children].forEach(x => t.g.add(x));
      t.tail.clear(); [...c.tail.children].forEach(x => t.tail.add(x));
      t.anim = c.anim; t.gap = c.gap; placeTail(t);
    }
    puff(t.g.position.clone().setY(t.g.position.y + .2), 10, .6);
  }
  const seaSeg = (a, b) => b === undefined ? low[a] : !!(nodes[a].sea && nodes[b].sea && (low[a] || low[b]));   // 桟橋から海へおりる坂からが船
  // 乗り物を替える（kind が null ならふだんの電車にもどす）
  function setVehicle(i, kind) {
    const t = tokens[i]; if (!t || (t.vehicle || null) === (kind || null)) return;
    if (t.onSea) { t.vehicle = kind || null; return; }   // 船の上では、港に着いてから乗りかえる
    const c = makeCars(kind || null, t.color);
    t.g.clear(); [...c.lead.children].forEach(x => t.g.add(x));
    t.tail.clear(); [...c.tail.children].forEach(x => t.tail.add(x));
    t.anim = c.anim; t.vehicle = kind || null; t.gap = c.gap; placeTail(t);
    puff(t.g.position.clone().setY(t.g.position.y + .3), 16, .7);
    puff(t.tail.position.clone().setY(t.tail.position.y + .3), 10, .6);
  }
  const ringGeo = new THREE.RingGeometry(.42, .56, 32);
  function setPlayers(list) {
    tokens.forEach(t => { scene.remove(t.g, t.tail, t.ring); t.tag.remove(); });
    tokens.length = 0;
    list.forEach((p, i) => {
      const { lead: g, tail, anim, gap } = makeCars(null, p.color);
      const ring = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: p.color, transparent: true, opacity: .9, depthWrite: false }));
      ring.rotation.x = -Math.PI / 2; ring.visible = false;
      const tag = document.createElement('div'); tag.className = 'ttag'; tag.style.background = p.color; tag.textContent = p.name[0];
      overlay.append(tag);
      scene.add(g, tail, ring);
      tokens.push({ g, tail, gap, trail: [], ring, tag, node: p.pos, pos: new THREE.Vector3(), hop: 0, color: p.color, anim, vehicle: null });
      placeToken(i, p.pos);
    });
  }
  // ---------- 線路の上を走る ----------
  // コマはいつもレールの中心線の上にいる。同じマスに何台かいるときは重なる
  const railY = id => low[id] ? SEA_SQ + .06 : LAND + (nodes[id].type === 'st' ? .2 : .16);
  const center = id => { const n = nodes[id], [x, z] = W(n.gx, n.gy); return new THREE.Vector3(x, railY(id), z); };
  const dirOf = (a, b) => { const p = center(a), q = center(b); return new THREE.Vector3(Math.sign(q.x - p.x), 0, Math.sign(q.z - p.z)); };
  const headingVec = yaw => new THREE.Vector3(Math.round(Math.sin(yaw)), 0, Math.round(Math.cos(yaw)));
  const yawOf = d => Math.atan2(d.x, d.z);
  const hasLink = (id, d) => adj[id].some(v => dirOf(id, v).dot(d) > .9);
  // 止まる場所はいつもマスの中心。同じマスに何台かいても並べずに重ねる
  const parkSpot = (i, id, head) => ({ pos: center(id), head: head.clone() });
  // 置くときの向き：うしろに線路がある向き（＝その線路から来た向き）
  function restHeading(t, id) {
    const links = adj[id].map(v => dirOf(id, v)), h = headingVec(t.g.rotation.y), both = d => hasLink(id, d) && hasLink(id, d.clone().negate());
    if (both(h)) return h;                                     // 通り抜けの線路に沿っている
    const thru = links.find(both); if (thru) return thru.clone();
    if (hasLink(id, h.clone().negate())) return h;
    return links.length ? links[0].clone().negate() : h;
  }
  function placeToken(i, id) {
    const t = tokens[i]; t.node = id; setShip(i, low[id]);
    const sp = parkSpot(i, id, restHeading(t, id));
    t.pos.copy(sp.pos); t.g.position.copy(t.pos); t.g.rotation.y = yawOf(sp.head);
    t.trail = backWalk(id, sp.pos, sp.head); placeTail(t);
  }
  // 止まっている列車のうしろの線路（2両目を置く跡）：うしろの線路をたどる。角では曲がる
  function backWalk(id, pos, head, len = 5) {
    const c = center(id), off = pos.clone().sub(c).setY(0), pts = [pos.clone()];
    let dir = head.clone().negate(), cur = id, p = pos.clone(), total = 0;
    if (Math.abs(off.x * head.z - off.z * head.x) > .1) { pts.push(pos.clone().addScaledVector(dir, len)); return pts; }   // 横の待避線：まっすぐうしろ
    if (off.dot(head) > .01) { pts.push(c.clone()); total += off.length(); p = c.clone(); }                               // 中心より前にいる
    const seen = new Set([id]);
    while (total < len) {
      let v = adj[cur].find(v => !seen.has(v) && dirOf(cur, v).dot(dir) > .9);
      if (v === undefined) v = adj[cur].find(v => !seen.has(v) && Math.abs(dirOf(cur, v).dot(dir)) < .1);
      if (v === undefined) { pts.push(p.clone().addScaledVector(dir, len - total)); break; }
      dir = dirOf(cur, v); const q = center(v); total += q.distanceTo(p); pts.push(q); p = q; seen.add(v); cur = v;
    }
    return railPolyline(pts);
  }
  // 跡の上で、先頭から道のり d の点（跡が短ければ、いちばんうしろの向きにまっすぐのばす）
  function trailAt(tr, d) {
    let acc = 0;
    for (let k = 1; k < tr.length; k++) {
      const sg = tr[k].distanceTo(tr[k - 1]);
      if (acc + sg >= d) return tr[k - 1].clone().lerp(tr[k], sg ? (d - acc) / sg : 0);
      acc += sg;
    }
    const a = tr.at(-1), b = tr.length > 1 ? tr.at(-2) : a.clone().setZ(a.z - 1), dir = a.clone().sub(b).setY(0).normalize();
    return a.clone().addScaledVector(dir, d - acc);
  }
  function placeTail(t) {
    if (!t.trail.length) return;
    const p = trailAt(t.trail, t.gap), f = trailAt(t.trail, t.gap - .3), b = trailAt(t.trail, t.gap + .3);
    t.tail.position.copy(p); t.tail.rotation.y = Math.atan2(f.x - b.x, f.z - b.z);
  }
  function pushTrail(t, p) {
    if (!t.trail.length || t.trail[0].distanceTo(p) > .01) t.trail.unshift(p.clone());
    let acc = 0;
    for (let k = 1; k < t.trail.length; k++) { acc += t.trail[k].distanceTo(t.trail[k - 1]); if (acc > 6) { t.trail.length = k + 1; break; } }
    placeTail(t);
  }
  // 逆向きに走り出すときは、2両目が先頭になる（前後を入れかえる。両はしに運転席があるので見た目はそのまま）
  function reverseCars(t) {
    if (t.onSea) { t.g.rotation.y += Math.PI; return; }   // 船はその場で向きを変える
    const tp = t.tail.position.clone(), back = [];
    let acc = 0;
    for (let k = 0; k < t.trail.length; k++) { if (k) acc += t.trail[k].distanceTo(t.trail[k - 1]); if (acc > t.gap) break; back.push(t.trail[k].clone()); }
    const ahead = trailAt(t.trail, -3);   // 先頭の前（向きのまま 3 先）
    t.trail = [tp, ...back.reverse(), ahead];
    t.g.position.copy(tp); t.pos.copy(tp); t.g.rotation.y = t.tail.rotation.y + Math.PI;
    placeTail(t);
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
    setShip(i, seaSeg(from, path[0]));
    const d0 = path[0] !== from ? dirOf(from, path[0]) : null;   // 最初に進む向き
    if (d0 && d0.dot(new THREE.Vector3(Math.sin(t.g.rotation.y), 0, Math.cos(t.g.rotation.y))) < -.5) reverseCars(t);   // 車体の向きと逆なら前後を入れかえる
    const spot = parkSpot(i, path.at(-1), endHead), end = spot.pos;
    // 通る点：いまの位置 → 出発マスの中心 → 途中のマスの中心 → 止まるマスの中心
    const wps = [t.g.position.clone()];
    const c0 = center(from);
    const off0 = wps[0].clone().sub(c0).setY(0);
    const beyond = d0 && off0.dot(d0) > .05 && Math.abs(off0.x * d0.z - off0.z * d0.x) < .1;   // もう進む向きの線路の上にいる（中心へもどらない）
    if (wps[0].distanceTo(c0) > .05 && !beyond) wps.push(c0);
    path.slice(0, -1).forEach(id => wps.push(center(id)));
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
        t.g.position.copy(p); t.pos.copy(p); pushTrail(t, p);
        if (dir.lengthSq() > 1e-8) {
          // 車体の向きは進んだ道のりに応じてなめらかに線路の向きへ（その場でくるっと回らない）
          const want = Math.atan2(dir.x, dir.z);
          let dy = want - yaw; dy = Math.atan2(Math.sin(dy), Math.cos(dy));
          yaw += dy * (1 - Math.exp(-(d - lastD) / .08));
          t.g.rotation.y = yaw;
        }
        lastD = d;
        while (next < path.length && (at[next] <= d + 1e-4 || s >= T)) { t.node = path[next]; setShip(i, seaSeg(path[next], path[next + 1])); onStep?.(next); next++; }
        if (s < T) requestAnimationFrame(tick);
        else { t.moving = false; t.g.position.copy(end); t.pos.copy(end); pushTrail(t, end); t.g.rotation.y = yawOf(spot.head); res(); }
      };
      requestAnimationFrame(tick);
    });
  }
  let curPlayer = -1;
  const setCurrent = i => { curPlayer = i; tokens.forEach((t, k) => { t.ring.visible = k === i; }); };

  // ---------- 厄介者：ふぶき小僧（わらの帽子と蓑をつけた雪ん子。three.js で組み立てた模型） ----------
  // 付いた人の列車のそばに浮かんでついて回る。登場・乗り移り・大ふぶきへの変身・いたずら・居眠りの動きがある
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
  // Blender で一から作ったふぶき小僧（tools/blender/fubuki_mini.py → models/fubuki/fubuki_mini.glb）に中身を差しかえる。
  // 胴・頭・腕の入れ物（動かす軸）はそのまま使い、軸の位置だけ模型に合わせる。顔は今の表情の絵を、頭のまん中からの向きで貼る。?fubuki=old で前の模型
  if (new URLSearchParams(location.search).get('fubuki') !== 'old') new GLTFLoader().loadAsync(new URL('./models/fubuki/fubuki_mini.glb', import.meta.url).href).then(gltf => {
    const src = {}; gltf.scene.traverse(o => { if (o.isMesh) src[o.name] = o; });
    if (!src.SM_Body_Cloth || !src.SM_Head_Face) throw new Error('部品が足りない');
    const part = { Body: IMP.body, Head: IMP.head, ArmL: IMP.armL, ArmR: IMP.armR };
    const cloth = new THREE.MeshLambertMaterial({ vertexColors: true });
    const straw = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
    Object.values(part).forEach(g => g.children.forEach(o => { if (o.isMesh && o !== IMP.ball) o.visible = false; }));
    for (const [name, o] of Object.entries(src)) {
      const [, p, kind] = name.match(/^SM_([A-Za-z]+)_([A-Za-z]+)/) || [];
      if (!part[p]) continue;
      if (p !== 'Body') part[p].position.copy(o.position);
      if (kind === 'Face') {
        const c = new THREE.Vector3(...o.userData.center), pos = o.geometry.attributes.position, uv = new Float32Array(pos.count * 2);
        for (let k = 0; k < pos.count; k++) {
          const x = pos.getX(k) - c.x, y = pos.getY(k) - c.y, z = pos.getZ(k) - c.z;
          uv[k * 2] = (Math.atan2(x, z) + .85) / 1.7; uv[k * 2 + 1] = (Math.atan2(y, Math.hypot(x, z)) + .75) / 1.5;
        }
        o.geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
      }
      const m = new THREE.Mesh(o.geometry, kind === 'Face' ? IMP.faceMat : kind === 'Straw' ? straw : cloth);
      m.castShadow = kind !== 'Face'; part[p].add(m);
    }
    if (src.SM_ArmR_Cloth?.userData.hand) IMP.ball.position.set(...src.SM_ArmR_Cloth.userData.hand);
    straw.color.copy(IMP.tint); IMP.straw = straw;   // 姿ごとのわらの色はこちらに掛ける
    window.__fubuki = true;
    // 姿ごとの小物（tools/blender/fubuki_props.py → models/fubuki/fubuki_props.glb）。名前 P_<姿>_<入れ物>_<材質>[_Spin]。
    // 入れ物（頭・左腕）の軸からの位置で作ってあるので、その入れ物に足す。今の姿の物だけ見せる（impTick）。_Spin は風車の羽根で、z 軸で回す
    return new GLTFLoader().loadAsync(new URL('./models/fubuki/fubuki_props.glb', import.meta.url).href).then(g2 => {
      const ice = new THREE.MeshPhongMaterial({ vertexColors: true, shininess: 90, specular: '#ffffff', emissive: '#16324a' });
      IMP.props = [];
      g2.scene.traverse(o => {
        const [, kind, p, mat, spin] = (o.isMesh && o.name.match(/^P_([a-z]+)_([A-Za-z]+)_([A-Za-z]+)(_Spin)?/)) || [];
        if (!part[p]) return;
        const m = new THREE.Mesh(o.geometry, mat === 'Ice' ? ice : cloth); m.position.copy(o.position); m.castShadow = true; m.visible = false;
        m.userData.kind = kind; if (spin) IMP.spin = m; part[p].add(m); IMP.props.push(m);
      });
      window.__fubukiProps = IMP.props.length;
    }).catch(e => console.warn('ふぶき小僧の小物が読めなかった（小物なし）', e));
  }).catch(e => console.warn('ふぶき小僧の模型が読めなかった（前の模型のまま）', e));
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
    if (IMP.props) { IMP.props.forEach(m => { m.visible = m.userData.kind === IMP.kind; }); if (IMP.spin) IMP.spin.rotation.z = -t * 9; }   // 姿ごとの小物と、回る風車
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
    const baseY = IMP.pos.y - .5;   // ついている列車の線路の高さ − .16（陸なら LAND、航路なら海面近く）
    const hgt = Math.max(0, IMP.g.position.y - baseY - .19);
    impShadow.position.set(IMP.g.position.x, baseY + .19, IMP.g.position.z); impShadow.scale.setScalar(IMP.scale * extra * Math.max(.3, 1 - hgt * .15)); impShadow.material.opacity = .35 / (1 + hgt * .5);
    IMP.g.scale.setScalar(IMP.scale * extra);
    IMP.g.rotation.y = Math.atan2(camera.position.x - IMP.g.position.x, camera.position.z - IMP.g.position.z) + spin;
    IMP.body.rotation.z = bodyTilt; IMP.armL.rotation.z = armL; IMP.armR.rotation.z = armR;
    IMP.head.rotation.z = Math.sin(t * 2.1) * .08;
  }

  // ---------- ばらまかれた物（お金の袋・カード・権利書）。駅の上でふわふわ回る ----------
  const dropMats = { money: lam('#f2c14e'), card: lam('#ffffff'), prop: lam('#d7263d') };
  const dropGeo = { money: new THREE.CylinderGeometry(.22, .22, .09, 20), card: new THREE.BoxGeometry(.28, .38, .04), prop: new THREE.CylinderGeometry(.08, .08, .42, 12) };
  const dropGroup = new THREE.Group(); scene.add(dropGroup);
  // Blender で一から作った小判・カード・権利書の巻物（tools/blender/drops_mini.py → models/drops/drops_mini.glb）に差しかえる。?drops=old で前の形
  let dropNew = false, lastDrops = [];
  if (new URLSearchParams(location.search).get('drops') !== 'old') new GLTFLoader().loadAsync(new URL('./models/drops/drops_mini.glb', import.meta.url).href).then(gltf => {
    const src = {}; gltf.scene.traverse(o => { if (o.isMesh) src[o.name] = o; });
    if (!src.SM_Money || !src.SM_Card || !src.SM_Prop) throw new Error('部品が足りない');
    const mat = new THREE.MeshLambertMaterial({ vertexColors: true });   // 面の向きはレシピで外向きにそろえてあるので片面
    Object.assign(dropGeo, { money: src.SM_Money.geometry, card: src.SM_Card.geometry, prop: src.SM_Prop.geometry });
    dropMats.money = dropMats.card = dropMats.prop = mat;
    dropNew = true; window.__drops = true; setDrops(lastDrops);
  }).catch(e => console.warn('ばらまかれた物の模型が読めなかった（前の形のまま）', e));
  function setDrops(list) {
    lastDrops = list;
    while (dropGroup.children.length) dropGroup.remove(dropGroup.children[0]);
    const per = {};
    list.forEach(d => {
      const n = nodes[d.st], k = per[d.st] = (per[d.st] || 0) + 1, [x, z] = W(n.gx, n.gy);
      const m = new THREE.Mesh(dropGeo[d.kind], dropMats[d.kind]); m.castShadow = true;
      if (!dropNew && d.kind === 'money') m.rotation.x = Math.PI / 2;
      if (!dropNew && d.kind === 'prop') m.rotation.z = Math.PI / 2;
      m.userData = { x: x + (k - 1) * (dropNew ? .36 : .3), z, y: railY(d.st) + .54, ph: Math.random() * 6 }; dropGroup.add(m);
    });
  }
  function dropTick(t) { dropGroup.children.forEach(m => { const u = m.userData; m.position.set(u.x, u.y + Math.sin(t * 2 + u.ph) * .08, u.z); m.rotation.y = t * 1.5 + u.ph; }); }

  // ---------- 目的地（光の柱と旗） ----------
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(.5, .5, 9, 24, 1, true), new THREE.MeshBasicMaterial({ color: '#ffd23f', transparent: true, opacity: .22, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending }));
  const flag = new THREE.Group();
  { const pole = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, 1.1, 6), flat('#5b4636')); pole.position.y = .55; flag.add(pole);
    const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.lineTo(.55, -.17); sh.lineTo(0, -.34);
    const f = new THREE.Mesh(new THREE.ShapeGeometry(sh), lam('#d7263d', { side: THREE.DoubleSide })); f.position.set(.02, 1.08, 0); flag.add(f); }
  // Blender で一から作った旗（tools/blender/flag_mini.py → models/flag/flag_mini.glb）に中身を差しかえる。布は頂点を毎コマずらしてはためかせる。?flag=old で前の旗
  let flagCloth = null, flagNew = false;
  const FQ = new URLSearchParams(location.search).get('flag');
  if (FQ !== 'old') new GLTFLoader().loadAsync(new URL('./models/flag/flag_mini.glb', import.meta.url).href).then(gltf => {
    const src = {}; gltf.scene.traverse(o => { if (o.isMesh) src[o.name] = o; });
    if (!src.SM_Pole || !src.SM_Cloth) throw new Error('部品が足りない');
    flag.clear();
    const pole = new THREE.Mesh(src.SM_Pole.geometry, new THREE.MeshLambertMaterial({ vertexColors: true }));
    const geo = src.SM_Cloth.geometry, pos = geo.attributes.position;
    const cloth = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }));
    pole.castShadow = cloth.castShadow = true; flag.add(pole, cloth);
    const { hoist = .034, width = .62 } = src.SM_Cloth.userData;
    flagCloth = { pos, rest: Float32Array.from(pos.array), hoist, width, geo };
    flagNew = true; window.__flag = true; if (destId >= 0) setDest(destId);
  }).catch(e => console.warn('旗の模型が読めなかった（前の旗のまま）', e));
  // 布：棒から離れるほど大きく、先へ流れる波でゆらす（前後と少し上下）
  function flagTick(t) {
    if (!flagCloth) return;
    const { pos, rest, hoist, width, geo } = flagCloth, a = pos.array;
    for (let k = 0; k < a.length; k += 3) {
      const x = rest[k], u = Math.max(0, (x - hoist) / width), ph = t * 5.2 - u * 7;
      a[k] = x - u * u * .03 * (1 + Math.sin(ph * .5));
      a[k + 1] = rest[k + 1] + Math.sin(ph + 1.3) * .012 * u;
      a[k + 2] = rest[k + 2] + (Math.sin(ph) * .06 + Math.sin(ph * 1.7 + .4) * .015) * u;
    }
    pos.needsUpdate = true; geo.computeVertexNormals();
  }
  const destRing = new THREE.Mesh(new THREE.RingGeometry(.7, .85, 40), new THREE.MeshBasicMaterial({ color: '#ffd23f', transparent: true, depthWrite: false }));
  destRing.rotation.x = -Math.PI / 2;
  scene.add(beam, flag, destRing);
  let destId = -1;
  function setDest(id) {
    destId = id; const n = nodes[id], [x, z] = W(n.gx, n.gy);
    beam.position.set(x, LAND + 4.5, z); if (flagNew) { flag.position.set(x + (FQ === 'left' ? -.42 : .42), LAND + .26, z + .42); flag.scale.setScalar(1.2); }   // 新しい旗は台ごとホームの手前右のすみに立てる（駅舎は手前に建たない）。布は +x へなびくので、右のすみなら駅の外へ出て、着いた駒を隠さない。?flag=left で前の左のすみ
    else flag.position.set(x + .35, stTop(id) - .15, z + .1); destRing.position.set(x, LAND + .22, z);
    labels.forEach((l, k) => l.el.classList.toggle('dest', k === id)); labelsDirty = true;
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
      m.position.set(x, railY(list[k]) + .14, z); m.userData.sel = list[k] === sel;
    });
    const M = new THREE.Matrix4(), pts = (path || []).slice(1);
    dots.count = Math.min(80, pts.length);
    pts.slice(0, 80).forEach((id, k) => { const n = nodes[id], [x, z] = W(n.gx, n.gy); M.makeTranslation(x, railY(id) + .04, z); dots.setMatrixAt(k, M); });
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
    layoutTrees(Q.trees, s); paintPaddies(s); paintTerrain(s); paintRoofs(s);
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
    camera.near = Math.max(.3, cam.dist * .06); camera.far = cam.dist * 6 + 300;   // 遠くから見ても深さの精度が足りるように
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
  // 箱（マス目の範囲）が、上のパネルと下のボタンのあいだの見える枠にちょうど収まる距離と位置を探す。
  // 斜めから見るので手前が大きく写る。四隅を実際にカメラで写して確かめる
  const fitCam = new THREE.PerspectiveCamera();
  function fitBox(gx0, gx1, gy0, gy1) {
    cam.track = null;
    const [x0, z0] = W(gx0, gy0), [x1, z1] = W(gx1, gy1), r = getViewRect(), Wd = canvas.clientWidth, Hd = canvas.clientHeight;
    const m = Math.min(16, (r.b - r.t) * .03), tgt = new THREE.Vector3((x0 + x1) / 2, LAND, (z0 + z1) / 2), v = new THREE.Vector3(), c = fitCam;
    c.fov = camera.fov; c.aspect = Wd / Hd; c.near = .1; c.far = 1e5;
    c.setViewOffset(Wd, Hd, Wd / 2 - (r.l + r.r) / 2, Hd / 2 - (r.t + r.b) / 2, Wd, Hd);
    const place = d => { c.position.set(tgt.x, tgt.y + Math.sin(cam.pitch) * d, tgt.z + Math.cos(cam.pitch) * d); c.lookAt(tgt); c.updateProjectionMatrix(); c.updateMatrixWorld(); };
    const px = (x, y, z) => { v.set(x, y, z).project(c); return [(v.x + 1) / 2 * Wd, (1 - v.y) / 2 * Hd]; };
    const bounds = d => {
      place(d); let L = 1e9, R = -1e9, T = 1e9, B = -1e9;
      [[x0, z0], [x1, z0], [x0, z1], [x1, z1]].forEach(([x, z]) => { const [a, b] = px(x, LAND, z); L = Math.min(L, a); R = Math.max(R, a); T = Math.min(T, b); B = Math.max(B, b); });
      return { L, R, T, B };
    };
    const ok = q => q.L >= r.l + m && q.R <= r.r - m && q.T >= r.t + m && q.B <= r.b - m;
    let d = MAX_D;
    for (let it = 0; it < 4; it++) {
      let lo = MIN_D, hi = MAX_D * 2;
      for (let k = 0; k < 28; k++) { const mid = (lo + hi) / 2; ok(bounds(mid)) ? hi = mid : lo = mid; }
      d = hi;
      const q = bounds(d), dy = (q.T + q.B) / 2 - (r.t + r.b) / 2, dx = (q.L + q.R) / 2 - (r.l + r.r) / 2;
      if (Math.abs(dy) < 1.5 && Math.abs(dx) < 1.5) break;
      const p0 = px(tgt.x, LAND, tgt.z), pz = px(tgt.x, LAND, tgt.z + 1)[1] - p0[1], pxx = px(tgt.x + 1, LAND, tgt.z)[0] - p0[0];
      if (pz) tgt.z += dy / pz; if (pxx) tgt.x += dx / pxx;
    }
    cam.want.copy(tgt); cam.wantDist = Math.min(MAX_D, Math.max(MIN_D, d));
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
    let hoverAt = null;   // 指していないときの駅さがしは、1フレームに1回だけ
    const hover = () => { const id = nodeAtScreen(...hoverAt); hoverAt = null; if (id !== last) { last = id; if (id >= 0) onHover?.(id); } };
    canvas.addEventListener('pointermove', e => {
      const old = ptrs.get(e.pointerId);
      if (!old) { if (!hoverAt) requestAnimationFrame(hover); hoverAt = [e.clientX, e.clientY]; return; }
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
  const calmMq = matchMedia('(prefers-reduced-motion: reduce)');   // 端末の「動きを減らす」設定
  // 駅名の札：カメラ・画面の大きさ・札の見た目（labelsDirty）が変わったときだけ置き直す。画面の大きさは1フレームに1回だけ測る
  const lastCam = new THREE.Matrix4(), lastProj = new THREE.Matrix4();
  let cw = 0, ch = 0, labelsDirty = true;
  const toScreen = (p, el, minK = .55, maxK = 1.15) => {
    v.copy(p).project(camera);
    const on = v.z < 1 && Math.abs(v.x) < 1.15 && Math.abs(v.y) < 1.2;
    const disp = on ? '' : 'none'; if (el.style.display !== disp) el.style.display = disp;
    if (!on) return;
    const k = Math.min(maxK, Math.max(minK, 22 / camera.position.distanceTo(p)));
    el.style.transform = `translate(${(v.x + 1) / 2 * cw}px,${(1 - v.y) / 2 * ch}px) translate(-50%,-100%) scale(${k.toFixed(3)})`;
  };
  let lastT = performance.now(), fpsAcc = 0, fpsN = 0, costAcc = 0;
  const api = { fps: 60, cost: 0 };   // cost：1フレームの処理にかかった時間（ms）
  function frame(now) {
    const dt = Math.min(.1, (now - lastT) / 1000); lastT = now;
    fpsAcc += dt; fpsN++;
    if (fpsAcc > 1) { api.fps = fpsN / fpsAcc; api.cost = costAcc / fpsN; fpsAcc = fpsN = costAcc = 0; }
    const work0 = performance.now();
    if (cam.track !== null && tokens[cam.track]) cam.want.copy(tokens[cam.track].pos).setY(LAND);
    const calm = calmMq.matches, k = calm ? 1 : 1 - Math.exp(-dt * 6);
    cam.target.lerp(cam.want, k); cam.dist += (cam.wantDist - cam.dist) * k;
    // ほとんど着いたら、ぴったり止める（止まっているあいだは札を置き直さずにすむ）
    if (cam.target.distanceToSquared(cam.want) < 1e-6) cam.target.copy(cam.want);
    if (Math.abs(cam.wantDist - cam.dist) < 1e-3) cam.dist = cam.wantDist;
    resize(); applyCamera(); camera.updateMatrixWorld();
    if (cw !== canvas.clientWidth || ch !== canvas.clientHeight) { cw = canvas.clientWidth; ch = canvas.clientHeight; labelsDirty = true; }
    if (Q.shadows) { sun.target.position.copy(cam.target); sun.position.copy(cam.target).add(new THREE.Vector3(-13, 16, 7)); }
    const t = now / 1000, ts = calm ? 0 : t;   // ts：景色の動き（波・雲・船・湯気）の時計。「動きを減らす」なら止める
    tokens.forEach((tk, i) => {
      if (i === curPlayer) { tk.ring.position.set(tk.g.position.x, tk.g.position.y + .07, tk.g.position.z); tk.ring.scale.setScalar(1 + Math.sin(t * 5) * .08); }
      toScreen(tk.g.position.clone().setY(tk.g.position.y + .75), tk.tag, .6, 1);
      tk.anim.forEach(f => f(t));
    });
    impTick(t, dt); dropTick(t);
    beam.material.opacity = .16 + Math.sin(t * 3) * .07; destRing.scale.setScalar(1 + (t % 1.2) * .35); destRing.material.opacity = 1 - (t % 1.2) / 1.2;
    flag.rotation.y = Math.sin(t * 1.5) * (flagNew ? .18 : .3); flagTick(t);
    waveTex.offset.set(ts * .012, Math.sin(ts * .4) * .02); waterU.uTime.value = ts; waterU.uAmp.value = 1 - .8 * smooth(22, 60, cam.dist);
    waves.material.opacity = .22 * (1 - smooth(18, 40, cam.dist));
    const mo = smooth(26, 46, cam.dist) * .9; mapTexts.forEach(m => { m.visible = mo > .01; m.material.opacity = mo; });
    boats.forEach(b => { b.g.position.y = .04 + Math.sin(ts * 1.6 + b.ph) * .025; b.g.rotation.z = Math.sin(ts * 1.3 + b.ph) * .06; b.g.rotation.x = Math.sin(ts * 1.1 + b.ph * 2) * .04; });
    steam.forEach(sp => { const u = (ts * .32 + sp.userData.ph) % 1; sp.position.set(sp.userData.x + Math.sin(ts + u * 4) * .08, LAND + .55 + u * 1.2, sp.userData.z); sp.scale.setScalar(.35 + u * .75); sp.material.opacity = Math.sin(u * Math.PI) * .8; });
    const co = Math.min(.85, Math.max(0, (cam.dist - 45) / 50));
    clouds.visible = co > .01; clouds.material.opacity = co;
    if (clouds.visible) {
      const M = new THREE.Matrix4(), q = new THREE.Quaternion();
      cloudData.forEach(([cx, cz, dx, dz, sc, y], i) => { const x = tx0 + ((cx - tx0 + ts * .35) % TW + TW) % TW; M.compose(new THREE.Vector3(x + dx, y, cz + dz), q, new THREE.Vector3(sc, sc * .6, sc)); clouds.setMatrixAt(i, M); });
      clouds.instanceMatrix.needsUpdate = true;
    }
    candPool.forEach(m => { if (m.visible) m.scale.setScalar((m.userData.sel ? 1.35 : 1) + Math.sin(t * 6) * .06); });
    if (snow.visible && !calm) {
      for (let i = 0; i < Q.snow; i++) {
        snowPos[i * 3 + 1] -= dt * (1.2 + (i % 7) * .12); snowPos[i * 3] += Math.sin(t + i) * dt * .2;
        if (snowPos[i * 3 + 1] < 0) snowPos[i * 3 + 1] += 14;
      }
      snowGeo.attributes.position.needsUpdate = true; 
    }
    if (snow.visible) snow.position.set(cam.target.x, LAND, cam.target.z);
    // 引いて見ているときは小さな駅の名前を隠す（大きな駅・目的地・独占駅は出す）
    const far = cam.dist > 34;
    const moved = labelsDirty || !lastCam.equals(camera.matrixWorld) || !lastProj.equals(camera.projectionMatrix);
    if (moved) { lastCam.copy(camera.matrixWorld); lastProj.copy(camera.projectionMatrix); labelsDirty = false; }
    if (moved) labels.forEach(l => { if (far && !l.big && !l.el.classList.contains('dest') && !l.el.classList.contains('mono') && !l.el.classList.contains('yen')) { if (l.el.style.display !== 'none') l.el.style.display = 'none'; return; } toScreen(l.pos, l.el); });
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
  function setBuyMark(id, m) { labelsDirty = true; const el = labels.get(id).el; el.classList.toggle('yen', m > 0); el.classList.toggle('yen2', m === 2); }
  function setStation(id, { pips, mono }) {
    labelsDirty = true;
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
    _debug: { cam, camera, tokens, W, LAND, renderer, scene, labels, LMK, IMP, season: () => season },
  });
}
