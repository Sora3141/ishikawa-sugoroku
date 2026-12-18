"""盤の山々（石川の山・白山）の模型。board3d.js の丸い山（(1-d²)² の盛り上がり）はなぞらず一から作った。
盤の上での決まり（合わせるのはここだけ）:
  1 つの山は、足もとの円（半径 1）の中に収まり、頂が高さ 1。中心が原点、y が上、x・z が水平（three の向き）。
  盤は山ごとに 半径 R（マス）・高さ H をかけて置く（board3d.js の「起伏」の節）。円のふちで高さ 0 になり、平らな陸につながる。
作り:
  ふつうの山 6 種（yama_a〜f）と白山（hakusan）。山の形の骨組み（峰の位置と高さ）に、尾根の雑音（ridged）をゆがめてかけ、
  雨つぶの浸食（数万粒を斜面に流し、削って下に積もらせる）で沢と尾根を刻む。
    yama_a  ひとつ峰。片側が急、片側がゆるい
    yama_b  ふたつ峰（鞍部でつながる）
    yama_c  細長い山なみ（峰が 4 つ並ぶ）
    yama_d  どっしりした山塊（峰が 5 つ）
    yama_e  とがった岩の峰
    yama_f  低くて丸い里山（谷が深い）
    hakusan 白山。すそ野の広い成層火山。頂に 御前峰（いちばん高い）・剣ヶ峰・大汝峰が寄り集まり、間に火口（翠ヶ池など）。
            すそ野には溶岩の流れた尾根が放射状にのびる
書き出し:
  models/mountains/mountains_mini.glb   山ごとの SM_<名前>（頂点色＝くぼみの暗さ AO。色は盤が季節で決める）
  models/mountains/mountains_height.js  山ごとの高さの表（65×65、0〜65535）。盤が起伏を作るときに同期で読む
  models/mountains/mountains_mini.json  三角形の数など

  blender -b --factory-startup --python tools/blender/mountains_mini.py -- --out models/mountains
"""
import base64, json, math, os, sys
import numpy as np
import bpy, bmesh

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/mountains")
os.makedirs(OUT, exist_ok=True)

N = 193                      # 模型の格子（浸食はこの細かさで）
RN = 65                      # 盤に渡す高さの表
TRI = {"hakusan": 14000}     # 減らしたあとの三角形の数（ほかは DEF_TRI）
DEF_TRI = 4500
xs = np.linspace(-1, 1, N)
X, Z = np.meshgrid(xs, xs)   # [j(z), i(x)]
Rr = np.hypot(X, Z)
TH = np.arctan2(Z, X)

# ---------- 雑音 ----------
def lattice(seed, n):
    t = np.random.default_rng(seed).random((n + 2, n + 2))
    t[n:, :] = t[:2, :]; t[:, n:] = t[:, :2]   # 端をつなぐ（つなぎ目の筋が出ないように）
    return t

def vnoise(x, y, tab):
    n = tab.shape[0] - 2
    x = np.mod(x, n); y = np.mod(y, n)
    xi = np.floor(x).astype(int); yi = np.floor(y).astype(int); xf = x - xi; yf = y - yi
    u = xf * xf * (3 - 2 * xf); v = yf * yf * (3 - 2 * yf)
    a = tab[yi, xi]; b = tab[yi, xi + 1]; c = tab[yi + 1, xi]; d = tab[yi + 1, xi + 1]
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

def fbm(x, y, seed, octv=5):
    s = 0; a = .5; f = 1; nrm = 0
    for o in range(octv):
        s = s + a * vnoise(x * f + o * 17.3, y * f - o * 9.1, lattice(seed + o, 64)); nrm += a; f *= 2.03; a *= .5
    return s / nrm

def ridged(x, y, seed, octv=5):
    s = 0; a = .5; f = 1; nrm = 0; w = 1
    for o in range(octv):
        r = 1 - np.abs(vnoise(x * f + o * 5.7, y * f + o * 3.1, lattice(seed * 7 + o, 64)) * 2 - 1)
        r = r * r * w; w = np.clip(r * 1.6, 0, 1)
        s = s + a * r; nrm += a; f *= 2.1; a *= .5
    return s / nrm

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def smax(a, b, k=.08):
    h = np.clip(.5 + .5 * (a - b) / k, 0, 1); return a * h + b * (1 - h) + k * h * (1 - h)

# ---------- 山の骨組み ----------
def peak(cx, cz, hgt, w, sx=1., sz=1., rot=0., p=1.6):
    """峰ひとつ。とがり具合 p（大きいほど丸い肩）"""
    c, s = math.cos(rot), math.sin(rot)
    dx, dz = X - cx, Z - cz
    u = (dx * c + dz * s) / sx; v = (-dx * s + dz * c) / sz
    d = np.hypot(u, v) / (w * 1.35)
    return hgt * np.exp(-d ** p * 2.2)

def dome(hgt=.5, p=1.6):
    return hgt * np.clip(1 - Rr * Rr, 0, 1) ** p

def skeleton(name):
    if name != "hakusan":
        return smax(dome(), skel1(name) , .15)
    return skel1(name)

def skel1(name):
    if name == "yama_a":
        return smax(peak(.08, -.05, 1, .55, 1, .8, .4, 1.3), peak(-.3, .25, .55, .45, 1.2, .8, .7, 1.4))
    if name == "yama_b":
        return smax(peak(-.25, -.08, 1, .45, 1, .8, .3, 1.35), smax(peak(.3, .1, .86, .45, .9, 1, -.2, 1.35), peak(0, .0, .62, .6, 1.4, .6, .2, 1.5)))
    if name == "yama_c":
        h = peak(0, 0, .55, .85, 1.25, .38, .5, 1.6)
        for cx, cz, hh in [(-.55, -.25, .78), (-.18, -.08, 1), (.2, .1, .9), (.55, .27, .72)]:
            h = smax(h, peak(cx, cz, hh, .32, 1, .9, .5, 1.3))
        return h
    if name == "yama_d":
        h = peak(0, 0, .7, .8, 1, 1, 0, 2.2)
        for cx, cz, hh in [(0, -.05, 1), (-.32, .18, .85), (.3, .25, .82), (.22, -.35, .78), (-.3, -.3, .74)]:
            h = smax(h, peak(cx, cz, hh, .3, 1, 1, 0, 1.3), .1)
        return h
    if name == "yama_e":
        return smax(peak(.05, 0, 1, .5, 1, .85, .9, 1.05), peak(-.25, .2, .62, .35, 1, 1, 0, 1.2))
    if name == "yama_f":
        return smax(peak(0, 0, 1, .7, 1.1, .9, .2, 2.0), peak(.35, -.25, .7, .45, 1, 1, 0, 1.8), .12)
    if name == "hakusan":
        sk = .86 * (1 - smooth(0, 1, Rr)) ** 1.15                              # すそ野の広い円すい（上ほどゆるく、頂は広い）
        lobes = 1 + .14 * np.cos(7 * TH + 2.2 * fbm(X * 2, Z * 2, 91)) * smooth(.2, .5, Rr) * smooth(1, .6, Rr)   # 溶岩の尾根
        h = sk * lobes
        top = peak(0, -.04, .16, .42, 1.15, 1, .3, 2.6) + .78                  # 頂の広い台地（御前峰・大汝峰・剣ヶ峰が乗る）
        h = smax(h, top * smooth(.55, .2, Rr), .06)
        h = smax(h, peak(.03, .04, 1.0, .2, 1, 1, 0, 1.7), .05)                 # 御前峰
        h = smax(h, peak(.12, -.06, .975, .16, 1, 1, 0, 1.7), .05)              # 剣ヶ峰
        h = smax(h, peak(-.07, -.2, .97, .18, 1, 1, 0, 1.7), .05)               # 大汝峰（北）
        h = smax(h, peak(.14, .2, .8, .14, 1, 1, 0, 1.6), .05)                  # 別山へつづく南の尾根
        for cx, cz, dep, w in [(.04, -.08, .07, .045), (-.02, -.06, .05, .035), (.09, -.1, .04, .03)]:   # 翠ヶ池・紺屋ヶ池・油ヶ池
            h = h - dep * np.exp(-((X - cx) ** 2 + (Z - cz) ** 2) / (w * w))
        return h
    raise ValueError(name)

ROUGH = {"yama_a": .5, "yama_b": .5, "yama_c": .55, "yama_d": .45, "yama_e": .65, "yama_f": .35, "hakusan": .14}

def build(name, seed):
    h = skeleton(name)
    # ゆがめた尾根の雑音（谷と尾根の筋）。高いところほど強く
    wx = (fbm(X * 1.6 + 3, Z * 1.6, seed) - .5) * .5; wz = (fbm(X * 1.6, Z * 1.6 + 5, seed + 1) - .5) * .5
    r = ridged((X + wx) * 2.4 + 10, (Z + wz) * 2.4 + 4, seed + 2)
    k = ROUGH[name]
    h = h * (1 - k * .45 + k * .9 * r) + .03 * (fbm(X * 9, Z * 9, seed + 3) - .5) * h
    # ふちで 0 に
    h = h * smooth(1.0, .78, Rr + .06 * (fbm(X * 3, Z * 3, seed + 4) - .5))
    h = np.maximum(h, 0)
    h = erode(h / h.max(), seed, 30000 if name != "hakusan" else 30000)
    h = h * smooth(1.0, .82, Rr)
    return h / h.max()

# ---------- 雨つぶの浸食（たくさんの粒をいっしょに流す） ----------
def erode(h, seed, drops, steps=48):
    rng = np.random.default_rng(seed + 100)
    h = h.copy() * 60.0                       # 格子 1 目 = 1 として高さをそろえる（山の高さ ≒ 格子 60 目）
    G = N - 1
    inertia, cap_k, min_slope, dep_k, ero_k, evap, g = .05, 6.0, .01, .3, .3, .03, 4.0
    B = 2500                                  # 同じ目を一度にたくさんの粒が削らないよう、少しずつ流す
    for batch in range(max(1, drops // B)):
        n = B
        px = rng.uniform(2, G - 2, n); pz = rng.uniform(2, G - 2, n)
        dx = np.zeros(n); dz = np.zeros(n); vel = np.ones(n); water = np.ones(n); sed = np.zeros(n); alive = np.ones(n, bool)
        for _ in range(steps):
            xi = np.clip(px.astype(int), 0, G - 1); zi = np.clip(pz.astype(int), 0, G - 1); fx = px - xi; fz = pz - zi
            h00 = h[zi, xi]; h10 = h[zi, xi + 1]; h01 = h[zi + 1, xi]; h11 = h[zi + 1, xi + 1]
            gx = (h10 - h00) * (1 - fz) + (h11 - h01) * fz; gz = (h01 - h00) * (1 - fx) + (h11 - h10) * fx
            hold = h00 * (1 - fx) * (1 - fz) + h10 * fx * (1 - fz) + h01 * (1 - fx) * fz + h11 * fx * fz
            dx = dx * inertia - gx * (1 - inertia); dz = dz * inertia - gz * (1 - inertia)
            l = np.hypot(dx, dz); ok = l > 1e-9
            dx = np.where(ok, dx / np.maximum(l, 1e-9), 0); dz = np.where(ok, dz / np.maximum(l, 1e-9), 0)
            nx = px + dx; nz = pz + dz
            alive &= ok & (nx > 1) & (nx < G - 1) & (nz > 1) & (nz < G - 1)
            nxi = np.clip(nx.astype(int), 0, G - 1); nzi = np.clip(nz.astype(int), 0, G - 1); nfx = nx - nxi; nfz = nz - nzi
            hnew = (h[nzi, nxi] * (1 - nfx) * (1 - nfz) + h[nzi, nxi + 1] * nfx * (1 - nfz) + h[nzi + 1, nxi] * (1 - nfx) * nfz + h[nzi + 1, nxi + 1] * nfx * nfz)
            dh = hnew - hold
            cap = np.maximum(-dh, min_slope) * vel * water * cap_k
            dep = np.where((sed > cap) | (dh > 0), np.where(dh > 0, np.minimum(dh, sed), (sed - cap) * dep_k), 0)
            ero = np.where((sed <= cap) & (dh <= 0), np.minimum((cap - sed) * ero_k, -dh), 0)
            amt = (dep - ero) * alive
            sed = sed - amt
            dlt = np.zeros_like(h)
            for wgt, zz, xx in (((1 - fx) * (1 - fz), zi, xi), (fx * (1 - fz), zi, xi + 1), ((1 - fx) * fz, zi + 1, xi), (fx * fz, zi + 1, xi + 1)):
                np.add.at(dlt, (zz, xx), amt * wgt)
            h += np.clip(dlt, -.6, .6)
            vel = np.minimum(np.sqrt(np.maximum(vel * vel + dh * -g, 0)), 4) * alive
            water *= (1 - evap)
            px, pz = nx, nz
        if batch % 6 == 5:   # 浸食でできたとげを少しならす
            h = .9 * h + .1 * (np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1)) / 4
    return np.maximum(h / 60.0, 0)

# ---------- くぼみの暗さ（AO もどき：まわりの平均より低いほど暗い・尾根は明るい） ----------
def cavity(h):
    acc = np.zeros_like(h); w = 0
    for rad in (2, 5, 10):
        b = h.copy()
        for _ in range(rad):
            b = (b + np.roll(b, 1, 0) + np.roll(b, -1, 0) + np.roll(b, 1, 1) + np.roll(b, -1, 1)) / 5
        acc += (h - b) / rad ** .5; w += 1
    c = acc / w * 18
    return np.clip(.86 + c, .55, 1.12)

# ---------- メッシュ ----------
def to_mesh(name, h):
    ao = cavity(h)
    bm = bmesh.new(); col = bm.loops.layers.color.new("Col")
    vid = -np.ones((N, N), int); verts = []
    keep = Rr < 1.0
    for j in range(N):
        for i in range(N):
            if keep[j, i] or (j > 0 and keep[j - 1, i]) or (i > 0 and keep[j, i - 1]) or (j < N - 1 and keep[j + 1, i]) or (i < N - 1 and keep[j, i + 1]):
                vid[j, i] = len(verts)
                # Blender は z が上。three の (x, y, z) → Blender (x, -z, y)
                verts.append(bm.verts.new((X[j, i], -Z[j, i], max(h[j, i], 0) if Rr[j, i] < 1 else 0)))
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    for j in range(N - 1):
        for i in range(N - 1):
            q = [vid[j, i], vid[j, i + 1], vid[j + 1, i + 1], vid[j + 1, i]]
            if min(q) < 0: continue
            if max(h[j, i], h[j, i + 1], h[j + 1, i + 1], h[j + 1, i]) < 1e-4: continue
            # 上から見て反時計回り（Blender の -z 反転で上向きになる順）
            f = bm.faces.new([verts[q[0]], verts[q[3]], verts[q[2]], verts[q[1]]])
    # 頂点色（くぼみの暗さ）を角ごとに
    idx = {}
    for j in range(N):
        for i in range(N):
            if vid[j, i] >= 0: idx[vid[j, i]] = (j, i)
    for f in bm.faces:
        for lp in f.loops:
            j, i = idx[lp.vert.index]; a = float(ao[j, i]) / 1.12
            lp[col] = (a, a, a, 1)
    me = bpy.data.meshes.new("SM_" + name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new("SM_" + name, me); bpy.context.collection.objects.link(ob)
    # ふち（高さ 0）を動かさずに三角形を減らす
    tgt = TRI.get(name, DEF_TRI); now = len(me.polygons) * 2
    mod = ob.modifiers.new("dec", "DECIMATE"); mod.decimate_type = "COLLAPSE"; mod.ratio = min(1, tgt / now); mod.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier="dec"); ob.select_set(False)
    mat = bpy.data.materials.get("M_Mountain") or bpy.data.materials.new("M_Mountain")
    ob.data.materials.append(mat)
    return ob, len(ob.data.polygons)

def raster(h):
    # 193 → 65（3 目ごと。193 = 64*3 + 1）
    r = h[::3, ::3]
    assert r.shape == (RN, RN)
    q = np.clip(np.round(r * 65535), 0, 65535).astype("<u2")
    return base64.b64encode(q.tobytes()).decode()

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
KINDS = ["yama_a", "yama_b", "yama_c", "yama_d", "yama_e", "yama_f", "hakusan"]
info = {"n": RN, "kinds": {}}; rasters = {}
for k, name in enumerate(KINDS):
    h = build(name, 11 + k * 13)
    ob, nf = to_mesh(name, h)
    ob.location.x = (k - 3) * 2.3
    rasters[name] = raster(h)
    info["kinds"][name] = {"tris": nf}
    np.save(os.path.join(OUT, f"_{name}.npy"), h) if "--npy" in argv else None
    print(name, "tris", nf, flush=True)

# 書き出し（位置は原点に戻す）
for ob in bpy.data.objects: ob.location.x = 0
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "mountains_mini.glb"), export_format="GLB", export_yup=True,
                          export_apply=True, export_normals=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                          export_materials="PLACEHOLDER", export_texcoords=False)
with open(os.path.join(OUT, "mountains_height.js"), "w") as f:
    f.write("// tools/blender/mountains_mini.py が書き出した山の高さの表（65×65、行＝z、列＝x、-1〜1。0〜65535 ＝ 高さ 0〜1）。手で直さない\n")
    f.write("export const MOUNTAIN_HEIGHTS = " + json.dumps({"n": RN, "kinds": rasters}) + ";\n")
info["total_tris_one_each"] = sum(v["tris"] for v in info["kinds"].values())
json.dump(info, open(os.path.join(OUT, "mountains_mini.json"), "w"), ensure_ascii=False, indent=1)
print("done", info, flush=True)
