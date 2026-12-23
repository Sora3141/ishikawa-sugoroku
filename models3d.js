// Blender で作った模型を盤に入れる（盤 board3d.js が作ったものを、あとから差しかえる）
// 作り方は tools/blender/*_mini.py（それぞれの模型のレシピ）。
// どれも読めなければ盤のコードの形のまま。?<名前>=old でその部分だけ前の形にできる（squares・station・trees・houses・landmarks・lake・tsuzumi）
//   鼓門・線路・マス・駅・木・町の家とビル・ほかの名所・湖（水面と岸のヨシと石）
// 乗り物は board3d.js の中で入れている。
import * as THREE from './vendor/three.module.js';
import { GLTFLoader } from './vendor/addons/loaders/GLTFLoader.js';
import { mergeGeometries } from './vendor/addons/utils/BufferGeometryUtils.js';
import { nodes, adj, BIG } from './data.js';

export function applyModels(board) {
  const Q = new URLSearchParams(location.search);
  const { renderer, scene, W, LAND, LMK } = board._debug;
  // 今の季節（盤の setSeason を包んで覚えておく）
  let SEASON = board._debug.season?.() || '夏';
  { const ss = board.setSeason; board.setSeason = x => { SEASON = x; return ss(x); }; }
  let lakeCenter = null, lakeEdge = null;   // 湖のまん中と岸の一点（試作ページのカメラ用のなごり）

  // 鼓門：コードの模型を、Blender で作った模型（models/tsuzumimon/tsuzumimon_mini.glb）に差しかえる（?tsuzumi=old でコードのまま）
  // 2 本の木の格子の柱・ブロックの受け・反った格天井の屋根。置き場所は今の鼓門と同じ（名所の台の中で z = 0.3）
  if (Q.get('tsuzumi') !== 'old') new GLTFLoader().loadAsync(new URL('./models/tsuzumimon/tsuzumimon_mini.glb', import.meta.url).href).then(gltf => {
    const code = scene.getObjectByName('TsuzumimonCode');
    if (!code) return console.warn('鼓門のコードの模型が見つからない');
    const m = gltf.scene; m.name = 'Tsuzumimon';
    m.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; const t = o.material.map; if (t) t.anisotropy = 8; o.material.roughness = .75; } });
    m.position.set(0, 0, .3);
    code.parent.add(m); code.parent.remove(code);
  }).catch(e => console.warn('鼓門の模型が読めなかった（コードの形のまま）', e));

  // 線路：砂利の台・レール・枕木の 3 種類の箱を、Blender で作った 1 区間の部品（models/rail/rail_mini.glb）にまとめて差しかえる
  // 区間の位置と向きは、今の砂利の台（長さ 1.6・高さ 0.07・幅 0.44 の箱）の置き方をそのまま使う
  new GLTFLoader().loadAsync(new URL('./models/rail/rail_mini.glb', import.meta.url).href).then(gltf => {
    let src; gltf.scene.traverse(o => { if (o.isMesh) src = o; });
    const isBox = (o, w, h, d) => { const p = o.geometry?.parameters; return o.isInstancedMesh && p && Math.abs(p.width - w) < 1e-6 && Math.abs(p.height - h) < 1e-6 && Math.abs(p.depth - d) < 1e-6; };
    let bed, rails, ties;
    scene.traverse(o => { if (isBox(o, 1.6, .07, .44)) bed = o; else if (isBox(o, 1.6, .05, .05)) rails = o; else if (isBox(o, .11, .05, .52)) ties = o; });
    if (!bed || !rails || !ties) return console.warn('線路の箱が見つからない');
    const map = src.material.map; map.anisotropy = 8;
    const track = new THREE.InstancedMesh(src.geometry, new THREE.MeshStandardMaterial({ map, roughness: .85 }), bed.count);
    const M = new THREE.Matrix4(), down = new THREE.Matrix4().makeTranslation(0, -.035, 0);   // 台の中心 → 地面
    for (let i = 0; i < bed.count; i++) { bed.getMatrixAt(i, M); track.setMatrixAt(i, down.clone().multiply(M)); }
    track.receiveShadow = true;
    bed.parent.add(track); bed.visible = rails.visible = ties.visible = false;
    window.__track = { track, tris: src.geometry.index.count / 3 * bed.count };
  }).catch(e => console.warn('線路の部品が読めなかった（今の線路のまま）', e));

  // マス：色つきの箱と下の台を、Blender で作った角の丸い形（models/square/square_mini.glb）に差しかえる
  // 置き場所（インスタンスの行列）・種類ごとの色・上面の記号の絵は今のものをそのまま使う（カードの格上げの並べ直しもそのまま効く）
  if (Q.get('squares') !== 'old') new GLTFLoader().loadAsync(new URL('./models/square/square_mini.glb', import.meta.url).href).then(gltf => {   // ?squares=old で今のマスのまま（見比べ用）
    const meshes = []; gltf.scene.traverse(o => { if (o.isMesh) meshes.push(o); });
    const inBody = o => { for (let p = o; p; p = p.parent) if (p.name === 'SM_Square_Body') return true; return false; };
    const bodyParts = meshes.filter(inBody), baseMesh = meshes.find(o => !inBody(o));
    const topPart = bodyParts.find(o => o.material.name === 'M_Square_top'), sidePart = bodyParts.find(o => o !== topPart);
    const strip = g => { const c = g.clone(); for (const k in c.attributes) if (!['position', 'normal', 'uv'].includes(k)) c.deleteAttribute(k); return c; };
    const bodyGeo = mergeGeometries([strip(sidePart.geometry), strip(topPart.geometry)], true);   // グループ 0 = 横と縁、1 = 上面
    const shade = sidePart.material.map, baseShade = baseMesh.material.map;
    [shade, baseShade].forEach(t => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; });
    const isBox = (o, w, h, d) => { const p = o.geometry?.parameters; return o.isInstancedMesh && p && Math.abs(p.width - w) < 1e-6 && Math.abs(p.height - h) < 1e-6 && Math.abs(p.depth - d) < 1e-6; };
    let n = 0;
    scene.traverse(o => {
      if (isBox(o, .72, .12, .72) && Array.isArray(o.material)) {   // 種類ごとのマス
        const side = o.material[0], top = o.material[2];
        const sideM = new THREE.MeshStandardMaterial({ map: shade, roughness: .4 }); sideM.color = side.color;
        const topM = new THREE.MeshStandardMaterial({ map: top.map, roughness: .3 });
        o.geometry = bodyGeo; o.material = [sideM, topM]; o.castShadow = true; n++;
      } else if (isBox(o, .86, .05, .86)) {                         // 下の台
        const m = new THREE.MeshStandardMaterial({ map: baseShade, roughness: .75 }); m.color = o.material.color;
        o.geometry = strip(baseMesh.geometry); o.material = m;
      }
    });
    window.__squares = { kinds: n, trisBody: bodyGeo.index.count / 3, trisBase: baseMesh.geometry.index.count / 3 };
  }).catch(e => console.warn('マスの形が読めなかった（今のマスのまま）', e));

  // ---- 駅
  // 1 つの駅は、石の台（上一面が砂利）＋つながっている向きごとの線路＋ホームのかたまりでできている。
  // ホームは四すみ（いつもある）と、線路のない向き（中心側の縁だけ線路ぎわ）。線路ぎわの縁に笠石・白線・黄色い点字ブロック。
  // 駅舎は今と同じ場所（線路のない側のマスの外、四方に線路がある駅は奥の角に小さく）で、線路のほうを向く。大きな駅は金色の屋根と時計塔。
  // 同じ形はまとめて InstancedMesh で並べる。ホームの上面は、今のホームの色（独占すると持ち主の色）をそのまま写す
  async function stations() {
    let gl;
    try { gl = await new GLTFLoader().loadAsync(new URL('./models/station/station_mini.glb', import.meta.url).href); }
    catch (e) { console.warn('駅の模型が読めなかった（今の駅のまま）', e); return; }
    const t0 = performance.now(), src = {};
    gl.scene.traverse(o => { if (o.isMesh) src[o.name.replace(/^SM_/, '')] = o; });
    // 今の駅の部品（石の台・ホーム・黄色い線・土台・駅舎・屋根・時計塔・塔の屋根・枕木・レール）は、石の台から続けて scene に足されている
    const isBox = (o, w, h, d) => { const p = o.geometry?.parameters; return o.isInstancedMesh && p && Math.abs(p.width - w) < 1e-6 && Math.abs(p.height - h) < 1e-6 && Math.abs(p.depth - d) < 1e-6; };
    const i0 = scene.children.findIndex(o => isBox(o, 1.08, .08, 1.08));
    const olds = scene.children.slice(i0, i0 + 10);
    if (i0 < 0 || !isBox(olds[1], 1, .14, 1) || !isBox(olds[4], .62, .42, .48)) return console.warn('今の駅の部品が見つからない');
    const plat = olds[1];
    const ST = nodes.filter(n => n.type === 'st');
    const has = (n, d) => adj[n.id].some(v => nodes[v].gx - n.gx === d[0] && nodes[v].gy - n.gy === d[1]);
    const DIRS = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    const rotY = a => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), a);
    const angOf = d => Math.atan2(-d[1], d[0]);   // 部品の +x をこの向きへ
    const place = {};   // 部品名 → [[位置, 回転, 大きさ, 駅の番号]]
    const put = (name, p, q, s, si) => (place[name] ||= []).push([p, q, s, si]);
    const BIGS = new Set(BIG);
    ST.forEach((n, si) => {
      const [x, z] = W(n.gx, n.gy), c = new THREE.Vector3(x, LAND, z), one = 1;
      put('base', c, rotY(0), one, si); put('center', c, rotY(0), one, si);
      DIRS.forEach(d => {
        if (has(n, d)) put('arm', c, rotY(angOf(d)), one, si);
        else { put('pside_trim', c, rotY(angOf(d)), one, si); put('pside_top', c, rotY(angOf(d)), one, si); }
      });
      for (let k = 0; k < 4; k++) {   // 四すみ。+x+z のすみを k×90° 回す。A は +x 向きの線路ぎわ、B は +z 向きの線路ぎわ
        const a = k * Math.PI / 2, A = [Math.round(Math.cos(a)), Math.round(-Math.sin(a))], Bd = [Math.round(Math.sin(a)), Math.round(Math.cos(a))];
        const tag = (has(n, A) ? 'A' : '') + (has(n, Bd) ? 'B' : '') || '0';
        put(`pcorner${tag}_trim`, c, rotY(a), one, si); put('pcorner_top', c, rotY(a), one, si);
      }
      // 駅舎：手前（カメラ側）には建てない。奥 → 右 → 左、どれもふさがっていれば奥の角
      const side = [[0, -1], [1, 0], [-1, 0]].find(d => !has(n, d));
      const sd = side ? { dx: side[0], dz: side[1], off: .66, k: 1 } : { dx: -.72, dz: -.72, off: .92, k: .72, corner: true };
      const big = BIGS.has(n.name), ang = Math.atan2(-sd.dx, -sd.dz);
      put(`hall_${big ? 'b' : 'n'}${sd.corner ? 'c' : ''}`, new THREE.Vector3(x + sd.dx * sd.off, LAND + .26 * sd.k, z + sd.dz * sd.off), rotY(ang), sd.k, si);
    });
    const MAT = {
      Body: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .8 }),
      Top: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .85 }),
      Glass: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .12, metalness: .3 }),
      Roof: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .6 }),
      RoofB: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .38, metalness: .35 }),
      Light: new THREE.MeshBasicMaterial({ vertexColors: true }),
    };
    const tops = [];   // [InstancedMesh, 駅の番号の並び]
    let tris = 0;
    const M = new THREE.Matrix4(), S = new THREE.Vector3();
    for (const name in place) {
      const list = place[name];
      for (const g of ['Body', 'Glass', 'Roof', 'Light']) {
        const s = src[`${name}_${g}`]; if (!s) continue;
        const mat = name.endsWith('_top') ? MAT.Top : g === 'Roof' && name.startsWith('hall_b') ? MAT.RoofB : MAT[g];
        const im = new THREE.InstancedMesh(s.geometry, mat, list.length);
        list.forEach(([p, q, k], i) => { M.compose(p, q, S.set(k, k, k)); im.setMatrixAt(i, M); });
        im.castShadow = g !== 'Light' && g !== 'Glass' && !name.endsWith('_top'); im.receiveShadow = true;
        if (name.endsWith('_top')) { list.forEach((_, i) => im.setColorAt(i, new THREE.Color(1, 1, 1))); tops.push([im, list.map(e => e[3])]); }
        scene.add(im); tris += s.geometry.index.count / 3 * list.length;
      }
    }
    olds.forEach(o => { o.visible = false; });
    // ホームの上面の色を、今のホーム（独占の色が差される）から写す
    let ver = -1; const col = new THREE.Color();
    const sync = () => {
      if (!plat.instanceColor || plat.instanceColor.version === ver) return; ver = plat.instanceColor.version;
      for (const [im, idx] of tops) { idx.forEach((si, i) => { plat.getColorAt(si, col); im.setColorAt(i, col); }); im.instanceColor.needsUpdate = true; }
    };
    sync();
    const render0 = renderer.render;
    renderer.render = function (s, c) { if (s === scene) sync(); return render0.call(this, s, c); };
    window.__station = { tris, ms: Math.round(performance.now() - t0), counts: Object.fromEntries(Object.entries(place).map(([k, v]) => [k, v.length])) };
  }

  // ---- 木
  // 今の木（針葉樹＝回転体・広葉樹＝20 面体・幹＝円柱の 3 つの InstancedMesh）は、季節・画質が変わるたびに盤が並べ直す。
  // その並び（場所・向き・大きさ・季節の色）を写して、杉・黒松・広葉樹の模型を並べる。
  //   針葉樹 → 低い所（ふもと・平地）は黒松が多め、山は杉。広葉樹 → そのまま。どれも形違い 2 本からまぜる
  //   色：葉は今の木の色（季節の色＋ばらつき）をそのままかける。冬だけは、杉と松は緑のまま上向きの面に雪を積もらせ、広葉樹は葉を落として枝だけにする
  async function trees() {
    let gl;
    try { gl = await new GLTFLoader().loadAsync(new URL('./models/tree/tree_mini.glb', import.meta.url).href); }
    catch (e) { console.warn('木の模型が読めなかった（今の木のまま）', e); return; }
    const src = {};
    gl.scene.traverse(o => { if (o.isMesh) src[o.name.replace(/^SM_/, '')] = o; });
    const ims = scene.children.filter(o => o.isInstancedMesh);
    const con = ims.find(o => o.geometry.type === 'LatheGeometry');
    const brd = ims.find(o => o.geometry.type === 'IcosahedronGeometry' && Math.abs(o.geometry.parameters.radius - .3) < 1e-6);
    const trk = ims.find(o => o.geometry.type === 'CylinderGeometry' && Math.abs(o.geometry.parameters.radiusTop - .045) < 1e-6 && Math.abs(o.geometry.parameters.height - .24) < 1e-6);
    if (!con || !brd || !trk) return console.warn('今の木が見つからない');
    const N = con.instanceMatrix.count;
    const snow = { value: 0 };
    const snowy = m => {   // 上向きの面ほど白く（冬の雪）。平らな陰影なので枝の段の上だけに積もる
      m.onBeforeCompile = sh => {
        sh.uniforms.uSnow = snow;
        sh.vertexShader = 'varying float vUpN;\n' + sh.vertexShader.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
  #ifdef USE_INSTANCING
    vUpN = normalize(mat3(instanceMatrix) * objectNormal).y;
  #else
    vUpN = objectNormal.y;
  #endif`);
        sh.fragmentShader = 'uniform float uSnow;\nvarying float vUpN;\n' + sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.93, .95, .98), uSnow * .92 * smoothstep(.5, .85, vUpN));`);
      };
      m.customProgramCacheKey = () => 'tree-snow';
      return m;
    };
    const MAT = {
      Bark: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .85, flatShading: true }),
      Leaf: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9, flatShading: true })),
      Twig: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .85, flatShading: true })),
    };
    MAT.Leaf.color.setScalar(1.35);   // 頂点色（明るさ）× 盤の葉の色。暗くなりすぎないよう少し持ち上げる
    const KINDS = ['sugi_a', 'sugi_b', 'matsu_a', 'matsu_b', 'broad_a', 'broad_b'];
    const mesh = {};   // 種類 → { Bark, Leaf, Twig }
    let tris = 0;
    for (const k of KINDS) {
      mesh[k] = {};
      for (const g of ['Bark', 'Leaf', 'Twig']) {
        const s = src[`${k}_${g}`]; if (!s) continue;
        const im = new THREE.InstancedMesh(s.geometry, MAT[g], N);
        im.count = 0; im.castShadow = true; im.receiveShadow = true;
        if (g === 'Leaf') im.setColorAt(0, new THREE.Color());
        mesh[k][g] = im; scene.add(im);
      }
    }
    const hash = (x, z, k) => { const v = Math.sin(x * 12.9898 + z * 78.233 + k * 37.719) * 43758.5453; return v - Math.floor(v); };
    const M = new THREE.Matrix4(), P = new THREE.Vector3(), R = new THREE.Quaternion(), S = new THREE.Vector3(), col = new THREE.Color();
    const WINTER = { sugi: ['#3b5636', '#41593a', '#36502f'], matsu: ['#34512f', '#3a5733', '#2f4a2b'] };   // 冬の杉・松の葉（雪の下の緑）
    let key = '';
    const sync = () => {
      const k = `${con.instanceMatrix.version}/${brd.instanceMatrix.version}/${con.count}/${brd.count}/${SEASON}`;
      if (k === key) return; key = k;
      const winter = SEASON === '冬'; snow.value = winter ? 1 : 0;
      const n = {}; KINDS.forEach(t => { n[t] = 0; });
      const put = (kind, x, gy, z, q, s, c) => {
        const i = n[kind]++, m = mesh[kind];
        M.compose(P.set(x, gy, z), q, S.set(s, s, s));
        for (const g in m) m[g].setMatrixAt(i, M);
        if (c) m.Leaf.setColorAt(i, c);
      };
      for (let i = 0; i < con.count; i++) {   // 針葉樹：今の位置は 地面 + .14s − .03
        con.getMatrixAt(i, M); M.decompose(P, R, S);
        const s = S.x, gy = P.y - .14 * s + .03, h = gy - LAND;
        const pine = hash(P.x, P.z, 1) < (h < .08 ? .5 : h < .3 ? .25 : .08), v = hash(P.x, P.z, 2) < .5 ? 'a' : 'b';
        if (winter) col.set(WINTER[pine ? 'matsu' : 'sugi'][i % 3]).offsetHSL(0, 0, (hash(P.x, P.z, 3) - .5) * .06);
        else con.getColorAt(i, col);
        put(`${pine ? 'matsu' : 'sugi'}_${v}`, P.x, gy - .015, P.z, R, s * (pine ? .95 : 1), col);
      }
      for (let i = 0; i < brd.count; i++) {   // 広葉樹：今の位置は 地面 + .42s − .03
        brd.getMatrixAt(i, M); M.decompose(P, R, S);
        const s = S.x, gy = P.y - .42 * s + .03;
        brd.getColorAt(i, col);
        put(`broad_${hash(P.x, P.z, 2) < .5 ? 'a' : 'b'}`, P.x, gy - .015, P.z, R, s, col);
      }
      tris = 0;
      for (const t of KINDS) for (const g in mesh[t]) {
        const im = mesh[t][g];
        im.count = g === 'Leaf' && t.startsWith('broad') && winter ? 0 : g === 'Twig' && !winter ? 0 : n[t];
        im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true;
        im.computeBoundingSphere();
        tris += im.geometry.index.count / 3 * im.count;
      }
      window.__trees = { tris, counts: { ...n }, season: SEASON };
    };
    [con, brd, trk].forEach(o => { o.visible = false; });
    sync();
    const render0 = renderer.render;
    renderer.render = function (s, c) { if (s === scene) sync(); return render0.call(this, s, c); };
  }

  // ---- 町の家・蔵・ビル
  // 今の家（壁の箱・寄棟の屋根・切妻の屋根）・蔵・ビル（箱と屋上の箱）は、町並みの節で続けて scene に足されている。
  // その置き場所・向き・大きさ（足もと）を写して、Blender の模型を並べる。高さは模型の実物の比率のまま（階の高さを伸ばさない）。
  //   2 階建ての切妻 → 家の混んだ町なかは町家、まばらな所は妻入りの農家。2 階建ての寄棟 → 今の 2 階建て
  //   平屋の切妻 → 平屋、平屋の寄棟 → 入母屋の農家。ビルは高さに近い階数（3〜11 階）の、事務所・マンション・店のビル
  //   色：外壁（板張り・吹きつけ）と瓦は 1 軒ずつ場所から決める（黒い釉薬瓦が多い）。冬は上向きの面（屋根・庇・屋上）に雪
  async function houses() {
    let gl, meta;
    try {
      [gl, meta] = await Promise.all([new GLTFLoader().loadAsync(new URL('./models/house/house_mini.glb', import.meta.url).href),
        fetch(new URL('./models/house/house_mini.json', import.meta.url)).then(r => r.json())]);
    } catch (e) { console.warn('家の模型が読めなかった（今の家のまま）', e); return; }
    const t0 = performance.now(), src = {};
    gl.scene.traverse(o => { if (o.isMesh) src[o.name.replace(/^SM_/, '')] = o; });
    const ch = scene.children;
    const isBox = (o, w, h, d) => { const p = o?.geometry?.parameters; return o?.isInstancedMesh && p && Math.abs(p.width - w) < 1e-6 && Math.abs(p.height - h) < 1e-6 && Math.abs(p.depth - d) < 1e-6; };
    const i0 = ch.findIndex((o, i) => isBox(o, 1, 1, 1) && [].concat(o.material).length === 6 && ch[i + 1]?.geometry?.attributes.position.count === 18 && ch[i + 2]?.geometry?.type === 'ExtrudeGeometry');
    if (i0 < 0) return console.warn('今の家が見つからない');
    const [hb, hr0, hr1, kb, tb, tt] = ch.slice(i0, i0 + 6);
    if (!isBox(kb, 1, 1, 1) || !isBox(tb, 1, 1, 1) || !isBox(tt, 1, 1, 1)) return console.warn('今の蔵・ビルが見つからない');

    const hash = (x, z, k) => { const v = Math.sin(x * 12.9898 + z * 78.233 + k * 37.719) * 43758.5453; return v - Math.floor(v); };
    const pick = (arr, r) => arr[Math.floor(r * arr.length) % arr.length];
    const M = new THREE.Matrix4(), M2 = new THREE.Matrix4(), P = new THREE.Vector3(), R = new THREE.Quaternion(), S = new THREE.Vector3(), P2 = new THREE.Vector3();
    const flip = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI);
    const place = {};   // 模型 → [[位置, 回転, 大きさ, 外壁の色, 瓦の色]]
    const put = (name, p, q, s, wall, roof) => (place[name] ||= []).push([p.clone(), q.clone(), s.clone(), wall, roof]);
    const TILE = ['#343941', '#3a4049', '#2f343b', '#414751', '#373c44'];   // 北陸の黒い釉薬瓦
    const roofTrad = r => r < .85 ? pick(TILE, r / .85) : r < .93 ? '#59606a' : '#7b3b2b';            // ときどき銀黒・赤瓦
    const roofModern = r => r < .45 ? pick(TILE, r / .45) : pick(['#4f565f', '#4f565f', '#5a3d2e', '#38546b', '#3e5a48'], (r - .45) / .55);
    const WOOD = ['#4a3527', '#3a2b21', '#5b4532', '#2f2a27', '#6b5440', '#7a6650', '#55473b'];                     // 下見板（焼き杉・こげ茶）
    const PAINT = ['#f1ece2', '#e6dfd0', '#d9cfbd', '#cfd3d4', '#e9e4da', '#c7b49a', '#f6f4ef', '#dcd6cb'];   // 今の家の外壁

    // 家：壁の箱（位置は 地面 + 高さ/2）。屋根は寄棟（hr0）か切妻（hr1）を、家の順に 1 つずつ使っている
    const pos = [];
    for (let i = 0; i < hb.count; i++) { hb.getMatrixAt(i, M); M.decompose(P, R, S); pos.push([P.x, P.z]); }
    const grid = new Map(), cell = (x, z) => Math.floor(x / 1.6) + ',' + Math.floor(z / 1.6);
    pos.forEach(([x, z], i) => { const k = cell(x, z); grid.has(k) ? grid.get(k).push(i) : grid.set(k, [i]); });
    const crowd = (x, z) => { let n = 0; const cx = Math.floor(x / 1.6), cz = Math.floor(z / 1.6);
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const j of grid.get((cx + a) + ',' + (cz + b)) || []) if (Math.hypot(pos[j][0] - x, pos[j][1] - z) < 1.7) n++;
      return n; };
    let n0 = 0;
    for (let i = 0; i < hb.count; i++) {
      hb.getMatrixAt(i, M); M.decompose(P, R, S);
      let hip = false;
      if (n0 < hr0.count) { hr0.getMatrixAt(n0, M2); P2.setFromMatrixPosition(M2); if (Math.abs(P2.x - P.x) < 1e-4 && Math.abs(P2.z - P.z) < 1e-4) { hip = true; n0++; } }
      const two = S.y > .33, town = crowd(P.x, P.z) >= 6, r = hash(P.x, P.z, 1);
      const mix = (...l) => { let a = 0; for (let k = 0; k < l.length; k += 2) { a += l[k + 1]; if (r < a) return l[k]; } return l[l.length - 2]; };
      const kind = two ? (hip ? (town ? mix('machiya', .2, 'modern', .8) : mix('modern', .8, 'azuma', .2))
                              : (town ? mix('machiya', .75, 'azuma', .15, 'modern', .1) : mix('azuma', .55, 'modern', .25, 'machiya', .2)))
                       : (hip ? (town ? mix('hiraya', .4, 'modern', .3, 'irimoya', .3) : mix('irimoya', .5, 'modern', .25, 'hiraya', .25))
                              : (town ? mix('hiraya', .7, 'modern', .3) : mix('hiraya', .55, 'irimoya', .2, 'modern', .25)));
      const m = meta[kind], sx = S.x / m.w, sz = S.z / m.d, sy = (sx + sz) / 2;
      const q = hash(P.x, P.z, 2) < .5 ? R.clone() : R.clone().multiply(flip);
      const wall = kind === 'modern' ? pick(PAINT, hash(P.x, P.z, 3)) : pick(WOOD, hash(P.x, P.z, 3));
      const roof = (kind === 'modern' ? roofModern : roofTrad)(hash(P.x, P.z, 4));
      put(kind, P2.set(P.x, P.y - S.y / 2, P.z), q, S.set(sx, sy, sz), wall, roof);
    }
    // 蔵（位置は 地面 + .16）
    for (let i = 0; i < kb.count; i++) {
      kb.getMatrixAt(i, M); M.decompose(P, R, S);
      const m = meta.kura;
      put('kura', P2.set(P.x, P.y - S.y / 2, P.z), R, S.set(S.x / m.w, (S.x / m.w + S.z / m.d) / 2, S.z / m.d), '#ffffff', roofTrad(hash(P.x, P.z, 4) * .9));
    }
    // ビル：高さに近い階数の模型（階の高さはそのまま）。足もとは幅と奥行きに合わせる
    const FLOORS = [3, 5, 7, 9, 11];
    const BWALL = { office: ['#e9e7e1', '#d4d9de', '#c9c3b6', '#b9c0c7', '#e2d8c6'], apt: ['#efe9dd', '#e5ddd0', '#d9d2c4', '#f2efe8', '#e0d5c2'], shop: ['#d8cfc0', '#c6b8a3', '#e4e0d8', '#b7a996', '#cfc9bf'] };
    for (let i = 0; i < tb.count; i++) {
      tb.getMatrixAt(i, M); M.decompose(P, R, S);
      const r = hash(P.x, P.z, 5), type = r < .4 ? 'office' : r < .7 ? 'apt' : 'shop';
      const fl = FLOORS.reduce((b, f) => Math.abs(meta[`b_office_${f}`].h - S.y) < Math.abs(meta[`b_office_${b}`].h - S.y) ? f : b, 3);
      const name = `b_${type === 'shop' ? 'shop' + Math.floor(hash(P.x, P.z, 6) * 3) : type}_${fl}`, m = meta[name];
      const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.floor(hash(P.x, P.z, 7) * 4) * Math.PI / 2);
      const quarter = Math.floor(hash(P.x, P.z, 7) * 4) % 2;   // 90° 回すときは幅と奥行きを入れかえる
      const [w, d] = quarter ? [S.z, S.x] : [S.x, S.z];
      put(name, P2.set(P.x, P.y - S.y / 2, P.z), q, S.set(w / m.w, 1, d / m.d), pick(BWALL[type], hash(P.x, P.z, 8)), '#ffffff');
    }

    const snow = { value: 0 };
    const snowy = m => {   // 上向きの面ほど白く（冬の雪）
      m.onBeforeCompile = sh => {
        sh.uniforms.uSnow = snow;
        sh.vertexShader = 'varying float vUpN;\n' + sh.vertexShader.replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>
  #ifdef USE_INSTANCING
    vUpN = normalize(mat3(instanceMatrix) * objectNormal).y;
  #else
    vUpN = objectNormal.y;
  #endif`);
        sh.fragmentShader = 'uniform float uSnow;\nvarying float vUpN;\n' + sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.93, .95, .98), uSnow * .94 * smoothstep(.55, .8, vUpN));`);
      };
      m.customProgramCacheKey = () => 'house-snow';
      return m;
    };
    const MAT = {
      Body: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .82, flatShading: true })),
      Wall: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .88, flatShading: true })),
      Roof: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .38, metalness: .15, flatShading: true })),   // 釉薬瓦のつや
      Glass: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .12, metalness: .35, flatShading: true })),
    };
    const col = new THREE.Color(), SC = new THREE.Vector3();
    let tris = 0;
    for (const name in place) {
      const list = place[name];
      for (const g of ['Body', 'Wall', 'Roof', 'Glass']) {
        const s = src[`${name}_${g}`]; if (!s) continue;
        const im = new THREE.InstancedMesh(s.geometry, MAT[g], list.length);
        list.forEach(([p, q, sc, wall, roof], i) => {
          im.setMatrixAt(i, M.compose(p, q, sc));
          if (g === 'Wall') im.setColorAt(i, col.set(wall));
          if (g === 'Roof') im.setColorAt(i, col.set(roof));
        });
        im.castShadow = g !== 'Glass'; im.receiveShadow = true;
        im.computeBoundingSphere();
        scene.add(im); tris += s.geometry.index.count / 3 * list.length;
      }
    }
    [hb, hr0, hr1, kb, tb, tt].forEach(o => { o.visible = false; });
    // 冬の雪（季節が変わったら）
    const render0 = renderer.render;
    renderer.render = function (s, c) { if (s === scene) snow.value = SEASON === '冬' ? 1 : 0; return render0.call(this, s, c); };
    window.__houses = { tris, ms: Math.round(performance.now() - t0), counts: Object.fromEntries(Object.entries(place).map(([k, v]) => [k, v.length])) };
  }

  // ---- ほかの名所
  // 今の名所は名所の節で scene に足されている。金沢城・三重塔・見附島・和倉温泉は Group（場所は LMK の at、向きは駅向き）、
  // 千枚田は あぜ（1×1×.25 の箱）と田（1×.012×.19 の箱）の InstancedMesh 2 本、灯台は白い円すい台（.11/.17/.9）を最初に持つ Group。
  // 新しい模型は同じ場所・向きに置き、今の部品は隠す（足もとの影と見附島の白い泡はそのまま）。
  // 千枚田の田とあぜの色は、今の田とあぜの季節の色を毎フレーム写す。三重塔のもみじは季節で色をかえる。冬は上向きの面に雪
  async function landmarks() {
    let gl;
    try { gl = await new GLTFLoader().loadAsync(new URL('./models/landmarks/landmarks_mini.glb', import.meta.url).href); }
    catch (e) { console.warn('名所の模型が読めなかった（今の名所のまま）', e); return; }
    const src = {};
    gl.scene.traverse(o => { if (o.isMesh) { const [, name, g] = o.name.match(/^SM_([a-z]+)_([A-Za-z]+)/) || []; if (name) (src[name] ||= {})[g] = o.geometry; } });
    const snow = { value: 0 };
    const snowy = (m, key) => {
      m.onBeforeCompile = sh => {
        sh.uniforms.uSnow = snow;
        sh.vertexShader = 'varying float vUpN;\n' + sh.vertexShader.replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n  vUpN = normalize(mat3(modelMatrix) * objectNormal).y;');
        sh.fragmentShader = 'uniform float uSnow;\nvarying float vUpN;\n' + sh.fragmentShader.replace('#include <color_fragment>', `#include <color_fragment>
    diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.93, .95, .98), uSnow * .94 * smoothstep(.55, .8, vUpN));`);
      };
      m.customProgramCacheKey = () => 'lm-snow-' + key;
      return m;
    };
    const MAT = {
      Body: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .82, flatShading: true }), 'b'),
      Roof: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .4, metalness: .12, flatShading: true }), 'r'),
      Glass: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .15, metalness: .3, flatShading: true }),
      Light: new THREE.MeshStandardMaterial({ vertexColors: true, color: '#fff2b0', emissive: '#ffe58a', emissiveIntensity: .9, roughness: .5 }),
      Leaf: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .85, flatShading: true }), 'l'),
      Paddy: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .3, flatShading: true }),
      Bank: snowy(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9, flatShading: true }), 'k'),
    };
    MAT.Back = MAT.Bank;   // 千枚田の段のはしの土手と丘のうしろ（平らな地面に置くときだけ見せる）
    const add = (name, pos, rotY) => {
      if (!src[name]) return null;
      const g = new THREE.Group(); g.position.copy(pos); g.rotation.y = rotY;
      for (const k in src[name]) { const m = new THREE.Mesh(src[name][k], MAT[k]); m.castShadow = k !== 'Paddy' && k !== 'Light'; m.receiveShadow = true; g.add(m); }
      scene.add(g); return g;
    };
    const hideOld = (g, keep = () => false) => g.traverse(o => { if (o.isMesh && !keep(o)) o.visible = false; });
    const groupAt = at => { const [x, z] = W(...at); return scene.children.find(o => o.isGroup && Math.abs(o.position.x - x) < 1e-6 && Math.abs(o.position.z - z) < 1e-6); };
    const done = [];
    for (const [key, name] of [['castle', 'castle'], ['pagoda', 'pagoda'], ['mitsuke', 'mitsuke'], ['wakura', 'wakura']]) {
      const g = LMK[key] && groupAt(LMK[key].at);
      if (!g) { console.warn('今の名所が見つからない', key); continue; }
      hideOld(g, o => o.material?.transparent);   // 見附島の白い泡は残す
      if (key === 'mitsuke') g.children.forEach(o => { if (o.material?.transparent) { o.scale.set(1.05, 1.95, 1); o.position.z = -.05; } });   // 細長い島に合わせて泡ものばす
      add(name, g.position, g.rotation.y); done.push(name);
    }
    // 灯台（狼煙の駅のそばの Group。正面の入口を駅に向ける）
    const lh = scene.children.find(o => o.isGroup && o.children[0]?.geometry?.parameters?.radiusBottom === .17 && o.children[0].geometry.parameters.height === .9);
    if (lh) {
      const st = nodes.find(n => n.name === '狼煙'), [sx, sz] = st ? W(st.gx, st.gy) : [lh.position.x, lh.position.z + 1];
      hideOld(lh); add('rokkozaki', lh.position, Math.atan2(sx - lh.position.x, sz - lh.position.z)); done.push('rokkozaki');
    } else console.warn('今の灯台が見つからない');
    // 千枚田：扇のかなめと海の向きは LMK.senmaida（board3d.js で起伏の前に決める）。縦は斜面に合わせて ky 倍
    const isBox = (o, w, h, d) => { const p = o?.geometry?.parameters; return o?.isInstancedMesh && p && Math.abs(p.width - w) < 1e-6 && Math.abs(p.height - h) < 1e-6 && Math.abs(p.depth - d) < 1e-6; };
    const ti = scene.children.findIndex((o, i) => isBox(o, 1, .012, .19) && isBox(scene.children[i - 1], 1, 1, .25));
    let tops = null, banks = null;
    if (ti > 0 && LMK.senmaida) {
      tops = scene.children[ti]; banks = scene.children[ti - 1];
      const S = LMK.senmaida, [ax, az] = W(S.cx, S.cy);
      let pos, rot = Math.atan2(Math.cos(S.th), Math.sin(S.th));
      if (S.slope) pos = new THREE.Vector3(ax, LAND + .02, az);   // 斜面：いちばん下の段を平地の高さに、かなめを扇の中心に
      else {   // 平らな場所（?senmaida=old）：前と同じく、今の田の並びから下りの向きと高さを割り出す
        const M = new THREE.Matrix4(), P = new THREE.Vector3(), ps = [];
        for (let i = 0; i < tops.count; i++) { tops.getMatrixAt(i, M); P.setFromMatrixPosition(M); ps.push(P.clone()); }
        const ys = ps.map(p => p.y), y0 = Math.min(...ys), y1 = Math.max(...ys), lo = new THREE.Vector3(), hi = new THREE.Vector3();
        let wl = 0, wh = 0;
        ps.forEach(p => { const t = (p.y - y0) / (y1 - y0 || 1); lo.addScaledVector(p, 1 - t); wl += 1 - t; hi.addScaledVector(p, t); wh += t; });
        lo.divideScalar(wl); hi.divideScalar(wh);
        const dir = new THREE.Vector3(lo.x - hi.x, 0, lo.z - hi.z).normalize(), [bx, bz] = W(...S.at);
        pos = new THREE.Vector3(bx, y0 - .004, bz).addScaledVector(dir, -.55 * 1.6); rot = Math.atan2(dir.x, dir.z);
      }
      tops.visible = banks.visible = false;
      const sg = add('senmaida', pos, rot); sg.scale.y = S.ky || 1; done.push('senmaida');
      if (S.slope) sg.children.forEach(m => { if (m.material === MAT.Back && m.geometry === src.senmaida.Back) m.visible = false; });   // 斜面では盤の起伏（森の丘）が土手の代わり。模型の土手の角がのぞかないように隠す
    } else console.warn('今の千枚田が見つからない');
    // 季節：雪・もみじ・千枚田の色
    const LEAF = { 春: '#a7cf72', 夏: '#4e8a3c', 秋: '#cf4a2a', 冬: '#7d6a58' }, c = new THREE.Color();
    const render0 = renderer.render;
    renderer.render = function (s, cm) {
      if (s === scene) {
        snow.value = SEASON === '冬' ? 1 : 0;
        MAT.Leaf.color.set(LEAF[SEASON] || LEAF.夏);
        if (tops?.instanceColor) { tops.getColorAt(0, c); MAT.Paddy.color.copy(c); MAT.Bank.color.copy(banks.material.color); }
      }
      return render0.call(this, s, cm);
    };
    window.__landmarks = { done, tris: done.reduce((a, n) => a + Object.values(src[n]).reduce((b, g) => b + g.index.count / 3, 0), 0) };
  }

  // ---- 湖
  function lake(onlyCenter = false) {
    const waters = [], shores = [];
    scene.traverse(o => {
      if (!o.isMesh || o.geometry?.type !== 'ShapeGeometry') return;
      if (Math.abs(o.position.y - (LAND + .015)) < 1e-4) waters.push(o);
      else if (Math.abs(o.position.y - (LAND + .008)) < 1e-4) shores.push(o);
    });
    // 空の映り込み用の環境（上は青、地平線は白っぽい）。部屋の映り込みだと水が灰色になるので水だけこれを使う
    const sky = document.createElement('canvas'); sky.width = 64; sky.height = 32;
    { const x = sky.getContext('2d'), g = x.createLinearGradient(0, 0, 0, 32); g.addColorStop(0, '#5c9fd6'); g.addColorStop(.45, '#b9dcf3'); g.addColorStop(.5, '#eef7fc'); g.addColorStop(1, '#7c8f7a'); x.fillStyle = g; x.fillRect(0, 0, 64, 32); }
    const skyTex = new THREE.CanvasTexture(sky); skyTex.mapping = THREE.EquirectangularReflectionMapping; skyTex.colorSpace = THREE.SRGBColorSpace;
    const skyEnv = new THREE.PMREMGenerator(renderer).fromEquirectangular(skyTex).texture;
    const uTime = { value: 0 }, t0 = performance.now(), calm = matchMedia('(prefers-reduced-motion: reduce)');   // 時計は水を描くときだけ進める

    const outlines = [];
    waters.forEach(w => {
      const pts = w.geometry.parameters.shapes.getPoints().map(p => w.localToWorld(new THREE.Vector3(p.x, p.y, 0)));
      outlines.push(pts); if (onlyCenter) return;
      // 岸からの近さの絵：湖の形を白く塗ってぼかす（ふちで 0.5、奥ほど 1）
      let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
      pts.forEach(p => { x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); z0 = Math.min(z0, p.z); z1 = Math.max(z1, p.z); });
      const pad = 1.5; x0 -= pad; z0 -= pad; x1 += pad; z1 += pad;
      const PX = 48, cw = Math.ceil((x1 - x0) * PX), ch = Math.ceil((z1 - z0) * PX);
      const c = document.createElement('canvas'); c.width = cw; c.height = ch; const g = c.getContext('2d');
      g.fillStyle = '#000'; g.fillRect(0, 0, cw, ch); g.filter = `blur(${Math.round(PX * 1.1)}px)`; g.fillStyle = '#fff';
      g.beginPath(); pts.forEach((p, i) => { const u = (p.x - x0) * PX, v = (p.z - z0) * PX; i ? g.lineTo(u, v) : g.moveTo(u, v); }); g.closePath(); g.fill();
      const mask = new THREE.CanvasTexture(c); mask.colorSpace = THREE.NoColorSpace; mask.flipY = false;
      const m = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: .12, metalness: 0, envMap: skyEnv, envMapIntensity: .55 });
      m.onBeforeCompile = sh => {
        Object.assign(sh.uniforms, { uMask: { value: mask }, uBox: { value: new THREE.Vector4(x0, z0, x1 - x0, z1 - z0) }, uTime });
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp;')
          .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWp = (modelMatrix * vec4(transformed, 1.0)).xyz;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uMask; uniform vec4 uBox; uniform float uTime; varying vec3 vWp;')
          .replace('#include <color_fragment>', `#include <color_fragment>
            float dm = texture2D(uMask, (vWp.xz - uBox.xy) / uBox.zw).r;
            float deep = smoothstep(.5, .98, dm);
            vec3 shallow = vec3(.36, .64, .56), mid = vec3(.1, .38, .52), abyss = vec3(.02, .13, .27);
            vec3 wc = mix(shallow, mid, smoothstep(0., .45, deep)); wc = mix(wc, abyss, smoothstep(.45, 1., deep));
            float foam = (1. - smoothstep(.5, .53, dm)) * (.55 + .45 * sin(vWp.x * 9. + vWp.z * 7. + uTime * 1.6));
            diffuseColor.rgb = mix(wc, vec3(.93, .96, .95), clamp(foam, 0., 1.) * .75);`)
          .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
            { vec2 p = vWp.xz * 1.6; float t = uTime;
              vec2 g = vec2(cos(p.x * 1.7 + t * 1.3) + .7 * cos(p.x * .93 + p.y * 1.21 - t * 1.1) + .4 * cos(p.x * 3.1 - p.y * 2.3 + t * 2.1),
                            cos(p.y * 1.9 - t * 1.2) + .7 * cos(p.y * .87 - p.x * 1.13 + t * .9) + .4 * cos(p.y * 2.9 + p.x * 2.7 - t * 1.9)) * .05;
              normal = normalize(normal + (viewMatrix * vec4(g.x, 0.0, g.y, 0.0)).xyz); }`);
      };
      w.material = m; w.onBeforeRender = () => { if (!calm.matches) uTime.value = (performance.now() - t0) / 1000; };
    });
    // 岸の砂は、湿った土っぽい色に
    // 岸：今の太い砂の帯は道路のように見えるので隠し、細い泥の帯（湖の形を外へ 0.09 広げたもの）に替える
    if (!onlyCenter) {
      shores.forEach(s => { s.visible = false; });
      const mud = new THREE.MeshStandardMaterial({ color: '#8d8458', roughness: .95 });
      outlines.forEach(pts => {
        const n = pts.length, sh = new THREE.Shape();
        const ccw = pts.reduce((a, p, i) => { const q = pts[(i + 1) % n]; return a + p.x * q.z - q.x * p.z; }, 0) > 0;
        pts.forEach((p, i) => {
          const a = pts[(i + n - 1) % n], b = pts[(i + 1) % n], d = b.clone().sub(a).normalize();
          let nx = d.z, nz = -d.x; if (!ccw) { nx = -nx; nz = -nz; }   // 外向き
          const x = p.x + nx * .09, z = p.z + nz * .09; i ? sh.lineTo(x, -z) : sh.moveTo(x, -z);
        });
        const m = new THREE.Mesh(new THREE.ShapeGeometry(sh), mud); m.rotation.x = -Math.PI / 2; m.position.y = LAND + .01; m.receiveShadow = true; scene.add(m);
      });
    }
    // 河北潟（いちばん大きい湖）のまん中と、岸の一点（カメラの見比べ用）
    const area = pts => { let a = 0; pts.forEach((p, i) => { const q = pts[(i + 1) % pts.length]; a += p.x * q.z - q.x * p.z; }); return a / 2; };
    const big = outlines.slice().sort((a, b) => Math.abs(area(b)) - Math.abs(area(a)))[0];
    if (big) {
      lakeCenter = big.reduce((s, p) => s.add(p), new THREE.Vector3()).divideScalar(big.length).setY(LAND);
      const south = big.reduce((a, p) => p.z > a.z ? p : a);   // 手前（カメラ側）の岸
      lakeEdge = south.clone().setY(LAND).add(new THREE.Vector3(0, 0, -.6));
    }
    if (onlyCenter) return;

    // ヨシと石を岸に沿って並べる（線路・マスのそばはよける）
    const inside = (pts, x, z) => { let ins = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const a = pts[i], b = pts[j]; if ((a.z > z) !== (b.z > z) && x < (b.x - a.x) * (z - a.z) / (b.z - a.z) + a.x) ins = !ins; } return ins; };
    const segs = []; nodes.forEach(n => adj[n.id].forEach(v => { if (v > n.id) { const [ax, az] = W(n.gx, n.gy), [bx, bz] = W(nodes[v].gx, nodes[v].gy); segs.push([ax, az, bx, bz]); } }));
    const nearTrack = (x, z) => segs.some(([ax, az, bx, bz]) => { const dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))); return Math.hypot(ax + dx * t - x, az + dz * t - z) < .62; });
    let sd = 23; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
    const reedsAt = [], rocksAt = [];
    outlines.forEach(pts => pts.forEach((a, i) => {
      const b = pts[(i + 1) % pts.length], len = a.distanceTo(b);
      for (let s = 0; s < len; s += .07) {
        const p = a.clone().lerp(b, s / len), dir = b.clone().sub(a).normalize();
        let nx = -dir.z, nz = dir.x; if (!inside(pts, p.x + nx * .05, p.z + nz * .05)) { nx = -nx; nz = -nz; }   // 湖の内向き
        if (rnd() < .75) { const o = -.1 + rnd() * .32; const x = p.x + nx * o, z = p.z + nz * o; if (!nearTrack(x, z)) reedsAt.push([x, z, o > 0]); }
        if (rnd() < .06) { const o = -.12 + rnd() * .1; const x = p.x + nx * o, z = p.z + nz * o; if (!nearTrack(x, z)) rocksAt.push([x, z]); }
      }
    }));
    new GLTFLoader().loadAsync(new URL('./models/lakeside/lakeside_mini.glb', import.meta.url).href).then(gltf => {
      const get = n => { let m; gltf.scene.traverse(o => { if (o.isMesh && (o.name === n || o.parent?.name === n)) m = o; }); return m; };
      const R = get('SM_Reeds'), S = get('SM_Rock');
      const reedM = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .8, side: THREE.DoubleSide });
      const rockM = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9, flatShading: true });
      const reeds = new THREE.InstancedMesh(R.geometry, reedM, reedsAt.length), rocks = new THREE.InstancedMesh(S.geometry, rockM, rocksAt.length);
      const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), sc = new THREE.Vector3();
      reedsAt.forEach(([x, z, wet], i) => { q.setFromAxisAngle(up, rnd() * 6.28); const k = 1.1 + rnd() * .8; sc.set(k, k * (.8 + rnd() * .5), k); M.compose(new THREE.Vector3(x, LAND + (wet ? .005 : .008), z), q, sc); reeds.setMatrixAt(i, M); });
      rocksAt.forEach(([x, z], i) => { q.setFromAxisAngle(up, rnd() * 6.28); const k = 1 + rnd() * 1.2; sc.set(k, k, k); M.compose(new THREE.Vector3(x, LAND + .008, z), q, sc); rocks.setMatrixAt(i, M); });
      reeds.castShadow = rocks.castShadow = rocks.receiveShadow = true;
      scene.add(reeds, rocks);
      // 季節でヨシの色を変える（秋は枯れ色、冬は白っぽく）
      // 緑に色を掛けても枯れ色にはならないので、頂点の色の明るさを残したまま、季節の色へ寄せる
      const dry = { 春: ['#8fbf55', .25], 夏: ['#ffffff', 0], 秋: ['#c49a52', .8], 冬: ['#cdbf9c', .85] };
      const uDry = { value: new THREE.Color() }, uAmt = { value: 0 };
      reedM.onBeforeCompile = sh => {
        Object.assign(sh.uniforms, { uDry, uAmt });
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uDry; uniform float uAmt;')
          .replace('#include <color_fragment>', `#include <color_fragment>
            float lum = dot(diffuseColor.rgb, vec3(.3, .59, .11));
            diffuseColor.rgb = mix(diffuseColor.rgb, uDry * (.45 + 2.2 * lum), uAmt);`);
      };
      const tint = s => { const [c, a] = dry[s] || dry.夏; uDry.value.set(c); uAmt.value = a; };
      const setSeason = board.setSeason; board.setSeason = s => { setSeason(s); tint(s); };
      tint(SEASON);
      window.__lake = { lakes: waters.length, reeds: reedsAt.length, rocks: rocksAt.length, tris: reedsAt.length * R.geometry.index.count / 3 + rocksAt.length * S.geometry.index.count / 3 };
    }).catch(e => console.warn('湖岸の小物が読めなかった', e));
  }


  if (Q.get('station') !== 'old') stations();
  if (Q.get('trees') !== 'old') trees();
  if (Q.get('houses') !== 'old') houses();
  if (Q.get('landmarks') !== 'old') landmarks();
  if (Q.get('lake') !== 'old') lake();
}
