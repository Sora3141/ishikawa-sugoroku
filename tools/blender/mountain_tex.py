"""山の地面の絵（つなぎ目なしで並べられる 2 枚（森 2048、岩 1024））。board3d.js の丸を並べた森の絵はなぞらず一から作った。
  forest.png  上から見た山の森。杉（とがった円すいを段に重ね、上からは星形の枝の輪）と広葉樹（もこもこした丸い樹冠を数個よせた株）を
              すき間なく植え、北西の日で焼く。灰色（明るさだけ）。色は盤の頂点色（季節）がかける
  rock.png    急な斜面の岩肌。斜めに走る地層の段、節理の割れ目、崩れた小石。灰色
作り方: 1 枚ぶんの区画（0〜1）に模型を置き、同じものを上下左右と斜めの 8 つにも置いて（コレクションのインスタンス）、
真上から正投影で Cycles で撮る。区画のふちの影も隣の写しが落とすので、並べてもつなぎ目が出ない。
盤の光（日は -x・+z の側＝絵の左下から）に合わせて日を置く。仕上げに平均の明るさを盤の前の絵にそろえる。

  blender -b --factory-startup --python tools/blender/mountain_tex.py -- --out models/mountains [--only forest|rock] [--res 2048] [--samples 64]
"""
import math, os, sys
import numpy as np
import bpy, bmesh

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
OUT = os.path.abspath(arg("--out", "models/mountains")); os.makedirs(OUT, exist_ok=True)
ONLY = arg("--only", ""); RES = int(arg("--res", "0")) or None; SAMPLES = int(arg("--samples", "64"))
TARGET = {"forest": .62, "rock": .86}
SIZE = {"forest": 2048, "rock": 1024}   # 森の絵は盤で 6 単位、岩肌は 2 単位に貼る
RES0 = RES   # 仕上げの平均の明るさ（sRGB）。森は前の絵、岩は草の絵と同じくらい

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    try: sc.cycles.device = "GPU"
    except Exception: pass
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .66, .72, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
    cam = bpy.data.objects.new("CAM_Top", bpy.data.cameras.new("CAM_Top")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.0; cam.location = (.5, .5, 5); cam.data.clip_end = 20
    # 日：絵の左下（-x, -y）から、高さ 42°
    sun = bpy.data.objects.new("LGT_Sun", bpy.data.lights.new("LGT_Sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = 3.2; sun.data.angle = math.radians(6)
    el, az = math.radians(42), math.radians(225)          # 日の来る向き（+x から反時計回り）
    d = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))   # 地面から日へ
    sun.rotation_euler = (0, 0, 0)
    import mathutils
    sun.rotation_euler = mathutils.Vector(d).to_track_quat("Z", "Y").to_euler()
    return sc

def grey_mat(name, lo, hi, rough=.8):
    """物ごとに明るさがばらつく灰色（Object Info の Random）"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    oi = nt.nodes.new("ShaderNodeObjectInfo"); mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = lo; mr.inputs["To Max"].default_value = hi
    nt.links.new(oi.outputs["Random"], mr.inputs["Value"])
    # 頂点色（あれば）も掛ける：葉むらの中の明暗
    va = nt.nodes.new("ShaderNodeVertexColor"); va.layer_name = "Col"
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    nt.links.new(mr.outputs["Result"], mul.inputs[6]); nt.links.new(va.outputs["Color"], mul.inputs[7])
    nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])
    return m

def tile_instances(col):
    """区画 col を 3×3 に並べる（まん中は本物、まわり 8 つはインスタンス）"""
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0: continue
            e = bpy.data.objects.new(f"INST_{dx}_{dy}", None); e.instance_type = "COLLECTION"; e.instance_collection = col
            e.location = (dx, dy, 0); bpy.context.scene.collection.objects.link(e)

def ground(z=0, shade=.22):
    me = bpy.data.meshes.new("SM_Ground"); bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=2.0); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("SM_Ground", me); ob.location = (.5, .5, z); bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new("M_Ground"); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (shade, shade, shade, 1)
    ob.data.materials.append(m)

def render(name):
    global RES
    sc = bpy.context.scene
    RES = RES0 or SIZE[name]; sc.render.resolution_x = sc.render.resolution_y = RES
    raw = os.path.join(OUT, f"_{name}_raw.png"); sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(raw); a = np.array(img.pixels[:], dtype=np.float32).reshape(RES, RES, 4)[..., :3]
    # 画像の画素は線形。sRGB にして明るさだけにする
    lin = a.mean(axis=2)
    for _ in range(4): lin = np.clip(lin * (TARGET[name] / lin.mean()), 0, 1)   # 白飛びで減ったぶんも合わせる
    s = np.where(lin <= .0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - .055)
    out = bpy.data.images.new(name, RES, RES, alpha=False); out.colorspace_settings.name = "sRGB"
    px = np.ones((RES, RES, 4), np.float32); px[..., 0] = px[..., 1] = px[..., 2] = lin
    out.pixels.foreach_set(px.ravel()); out.filepath_raw = os.path.join(OUT, f"{name}.png"); out.file_format = "PNG"; out.save()
    try:   # 灰色 1 チャンネルにして軽くする（PIL があれば）
        from PIL import Image
        Image.open(out.filepath_raw).convert("L").save(out.filepath_raw, optimize=True)
    except ImportError:
        pass
    os.remove(raw)
    print(name, "mean", float(s.mean()), "min", float(s.min()), "max", float(s.max()), flush=True)

# ---------- 森 ----------
def sugi(bm, col, cx, cy, r, h, rng):
    """杉：枝の段（星形の輪）を下から上へ小さく重ねた円すい。上から見ると星の重なり"""
    tiers = 5
    for t in range(tiers):
        f = 1 - t / tiers
        rr = r * (.35 + .65 * f); z0 = h * (.25 + .7 * t / tiers); z1 = z0 + h * .32
        n = 9; rot = rng.uniform(0, 6.3)
        top = bm.verts.new((cx, cy, z1)); ring = []
        for k in range(n * 2):
            a = rot + k * math.pi / n; rk = rr * (1 if k % 2 == 0 else .62) * rng.uniform(.85, 1.1)
            ring.append(bm.verts.new((cx + rk * math.cos(a), cy + rk * math.sin(a), z0 + (0 if k % 2 == 0 else h * .06))))
        for k in range(n * 2):
            fc = bm.faces.new((ring[k], ring[(k + 1) % (n * 2)], top))
            for lp in fc.loops:   # 枝先は暗く、芯は明るく
                v = .72 if lp.vert is top else (.55 if k % 2 == 0 else .62)
                lp[col] = (v, v, v, 1)

def broad(bm, col, cx, cy, r, h, rng):
    """広葉樹：でこぼこした丸い樹冠を 3〜5 個よせた株"""
    for k in range(rng.integers(5, 9)):
        a = rng.uniform(0, 6.3); d = r * rng.uniform(.1, .65)
        rr = r * rng.uniform(.3, .5); x = cx + d * math.cos(a); y = cy + d * math.sin(a); z = h * rng.uniform(.75, 1.0)
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rr)
        for v in res["verts"]:
            n = v.co.normalized(); bump = 1 + .22 * (rng.random() - .5) + .12 * math.sin(7 * n.x + 3 * n.y) * math.sin(5 * n.z + 2)
            v.co = (x + v.co.x * bump, y + v.co.y * bump, z + v.co.z * bump * .7)
        for fc in {f for v in res["verts"] for f in v.link_faces}:
            for lp in fc.loops:
                up = max(0, (lp.vert.co.z - z) / rr); v = .7 + .3 * up
                lp[col] = (v, v, v, 1)

def build_forest():
    sc = reset(); rng = np.random.default_rng(7)
    ground(0, .3)
    col = bpy.data.collections.new("COL_ForestTile"); sc.collection.children.link(col)
    # 植える場所：すき間なく（近すぎる所は避けて）
    pts = []
    for _ in range(20000):
        if len(pts) >= 640: break
        p = rng.random(2); r = rng.uniform(.018, .034)
        ok = True
        for q, rq in pts:
            d = np.abs(p - q); d = np.minimum(d, 1 - d)
            if math.hypot(*d) < (r + rq) * .7: ok = False; break
        if ok: pts.append((p, r))
    groups = {}
    for p, r in pts:
        kind = "sugi" if rng.random() < .58 else "broad"
        g = (kind, int(rng.integers(0, 6)))
        groups.setdefault(g, []).append((p, r))
    mats = {"sugi": grey_mat("M_Sugi", .62, .82, .85), "broad": grey_mat("M_Broad", .42, .6, .9)}
    for (kind, gi), lst in groups.items():
        me = bpy.data.meshes.new(f"SM_{kind}_{gi}"); bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
        for p, r in lst:
            if kind == "sugi": sugi(bm, cl, p[0], p[1], r * 1.05, r * 2.6, rng)
            else: broad(bm, cl, p[0], p[1], r * 1.15, r * 1.6, rng)
        bm.to_mesh(me); bm.free()
        for poly in me.polygons: poly.use_smooth = kind == "broad"
        ob = bpy.data.objects.new(f"SM_{kind}_{gi}", me); ob.data.materials.append(mats[kind]); col.objects.link(ob)
    tile_instances(col)
    render("forest")

# ---------- 岩肌 ----------
def per_noise(n, freq, seed):
    """区画で周期的な値の雑音（格子の大きさ = freq）"""
    t = np.random.default_rng(seed).random((freq, freq))
    x = np.arange(n) / n * freq; xi = np.floor(x).astype(int); xf = x - xi; u = xf * xf * (3 - 2 * xf)
    a = t[np.ix_(xi % freq, xi % freq)]; b = t[np.ix_(xi % freq, (xi + 1) % freq)]
    c = t[np.ix_((xi + 1) % freq, xi % freq)]; d = t[np.ix_((xi + 1) % freq, (xi + 1) % freq)]
    U = u[None, :]; V = u[:, None]
    return a + (b - a) * U + (c - a) * V + (a - b - c + d) * U * V

def per_fbm(n, f0, seed, oct=5):
    s = 0; a = .5; nr = 0
    for o in range(oct): s = s + a * per_noise(n, f0 * 2 ** o, seed + o); nr += a; a *= .5
    return s / nr

def worley_edges(n, cells, seed, warp):
    """節理の割れ目：ボロノイの境目（F2-F1 が小さい所）。区画で周期的。warp で座標をゆがめる"""
    rng = np.random.default_rng(seed); P = rng.random((cells, 2))
    P = np.concatenate([P + [dx, dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    ys, xs = np.mgrid[0:n, 0:n] / n
    xs = xs + .09 * (warp - .5); ys = ys + .09 * (np.roll(warp, n // 3, 0) - .5)
    d = np.sqrt((xs[..., None] - P[:, 0]) ** 2 + (ys[..., None] - P[:, 1]) ** 2)
    d.sort(axis=2); return d[..., 1] - d[..., 0], d[..., 0]

def build_rock():
    sc = reset(); N = 384
    warp = per_fbm(N, 4, 3)
    ys, xs = np.mgrid[0:N, 0:N] / N
    strata = np.sin(2 * np.pi * (3 * ys + 1 * xs + 1.2 * (warp - .5)))   # 斜めに走る地層（傾きを整数にして区画のふちでずれないように）
    t = (strata * .5 + .5) * 5; steps = (np.floor(t) + np.clip((t - np.floor(t) - .75) * 4, 0, 1)) / 5   # 段々に（段の肩は少し丸く）
    edge, f1 = worley_edges(N, 14, 5, warp)
    crack = 1 - np.clip(edge / .012, 0, 1)                                  # 節理の割れ目（ゆがめて、まっすぐな線にしない）
    edge2, _ = worley_edges(N, 40, 6, warp)
    crack2 = 1 - np.clip(edge2 / .01, 0, 1)                                 # 細かいひび
    h = .8 * steps + .45 * per_fbm(N, 6, 11) + .18 * per_fbm(N, 24, 12) - .12 * crack - .05 * crack2
    h += .08 * per_fbm(N, 48, 21)
    h = (h - h.min()) / (h.max() - h.min())
    col = bpy.data.collections.new("COL_RockTile"); sc.collection.children.link(col)
    me = bpy.data.meshes.new("SM_Rock"); bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    V = [[bm.verts.new((i / N, j / N, h[j % N, i % N] * .05)) for i in range(N + 1)] for j in range(N + 1)]
    tone = .82 + .3 * (per_fbm(N, 6, 31) - .5) + .1 * (steps - .5) - .15 * crack
    for j in range(N):
        for i in range(N):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for lp in f.loops:
                x, y = lp.vert.co.x, lp.vert.co.y; t = float(tone[int(round(y * N)) % N, int(round(x * N)) % N])
                lp[cl] = (t, t, t, 1)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new("SM_Rock", me); ob.data.materials.append(grey_mat("M_Rock", .72, .72, .95)); col.objects.link(ob)
    # 崩れた小石
    rng = np.random.default_rng(9); bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    for _ in range(140):
        x, y = rng.random(2); r = rng.uniform(.004, .011); z = h[int(y * N) % N, int(x * N) % N] * .05
        res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
        for v in res["verts"]: v.co = (x + v.co.x * rng.uniform(.8, 1.2), y + v.co.y * rng.uniform(.8, 1.2), z + v.co.z * .6)
        tv = rng.uniform(.75, 1.0)
        for fc in {f for v in res["verts"] for f in v.link_faces}:
            for lp in fc.loops: lp[cl] = (tv, tv, tv, 1)
    me2 = bpy.data.meshes.new("SM_Scree"); bm.to_mesh(me2); bm.free()
    ob2 = bpy.data.objects.new("SM_Scree", me2); ob2.data.materials.append(grey_mat("M_Scree", .75, .75, .9)); col.objects.link(ob2)
    tile_instances(col)
    render("rock")

if ONLY in ("", "forest"): build_forest()
if ONLY in ("", "rock"): build_rock()
print("done", flush=True)
