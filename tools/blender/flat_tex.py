"""平地の地面の絵（つなぎ目なしで並べられる絵）。board3d.js の丸いしみを並べた絵はなぞらず一から作った。
盤は木の台に作った「鉄道模型図」なので、地面は鉄道模型の情景の作り方（草を植毛したマット・砂をまいた浜）で考えた。
  grass.png  草地（1024、盤で 6 単位に 1 枚）。植毛した細かい草の毛（立ったり寝たり）と、ところどころのターフの粒の盛り上がり、
             うすい地面のむら。灰色（明るさだけ）。色は盤の季節の色（陸の色）がかける。山の起伏の地面と隣の県もこの絵
  paddy.png  田んぼ 1 枚（512、つなぎ目なし不要）。まわりの盛り上がったあぜ（草）、中は水を張った泥の面に苗の株の列。
             あぜは少し土の色（色つき）。田の色（季節）は盤がかける
  sand.png   砂浜と湖岸の砂（512、盤で 2 単位に 1 枚）。斜めの風紋、砂つぶ、小石。灰色。色は盤の砂の色がかける
  wave.png   海の白い波頭（512、盤で 9 単位に 1 枚）。沖から寄せる向きにそろった、ちぎれた泡の弧。白で、明るさを透明度にする
作り方は山の絵（mountain_tex.py）と同じ：1 枚ぶんの区画（0〜1）に模型を置き、上下左右と斜めの 8 つにも同じものを置いて、
真上から正投影で Cycles で撮る。日は盤と同じ絵の左下から。仕上げに平均の明るさ（とむらの強さ）を盤の前の絵にそろえる。

  blender -b --factory-startup --python tools/blender/flat_tex.py -- --out models/flat [--only grass|paddy|sand|wave] [--samples 48]
  そのあと python3 tools/blender/flat_tex.py --pack models/flat で、灰色の絵を 1 チャンネル・色の絵を RGB にして軽くする（PIL を使う）
"""
import math, os, sys
import numpy as np
if "--pack" in sys.argv:   # Blender の外で：PNG を軽くする
    from PIL import Image
    d = sys.argv[sys.argv.index("--pack") + 1]
    for n, m in (("grass", "L"), ("paddy", "RGB"), ("sand", "L"), ("wave", "LA")):
        p = os.path.join(d, n + ".png")
        if os.path.exists(p): Image.open(p).convert(m).save(p, optimize=True); print(n, m, os.path.getsize(p))
    sys.exit(0)
import bpy, bmesh, mathutils

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
OUT = os.path.abspath(arg("--out", "models/flat")); os.makedirs(OUT, exist_ok=True)
ONLY = arg("--only", ""); SAMPLES = int(arg("--samples", "48"))
# 仕上げ：平均の明るさ（sRGB）と、むらの強さ（sRGB の標準偏差）。前の絵に合わせた
LOOK = {"grass": (.92, .085), "paddy": (.93, .08), "sand": (.92, .06), "wave": (None, None)}
SIZE = {"grass": 1024, "paddy": 512, "sand": 512, "wave": 512}

def reset(sun_on=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    try: sc.cycles.device = "GPU"
    except Exception: pass
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.62, .66, .72, 1) if sun_on else (0, 0, 0, 1); bg.inputs[1].default_value = .9 if sun_on else 0
    cam = bpy.data.objects.new("CAM_Top", bpy.data.cameras.new("CAM_Top")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = "ORTHO"; cam.data.ortho_scale = 1.0; cam.location = (.5, .5, 5); cam.data.clip_end = 20
    if sun_on:   # 日：絵の左下（-x, -y）から、高さ 40°
        sun = bpy.data.objects.new("LGT_Sun", bpy.data.lights.new("LGT_Sun", "SUN")); sc.collection.objects.link(sun)
        sun.data.energy = 3.2; sun.data.angle = math.radians(6)
        el, az = math.radians(40), math.radians(225)
        d = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
        sun.rotation_euler = mathutils.Vector(d).to_track_quat("Z", "Y").to_euler()
    return sc

def vcol_mat(name, rough=.85, emit=False):
    """頂点色（Col）をそのまま色にする材質。emit なら光らせる（波頭）"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    va = nt.nodes.new("ShaderNodeVertexColor"); va.layer_name = "Col"
    if emit:
        out = nt.nodes["Material Output"]; em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(va.outputs["Color"], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
    else:
        bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
        nt.links.new(va.outputs["Color"], bsdf.inputs["Base Color"])
    return m

def tile_instances(col):
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx == 0 and dy == 0: continue
            e = bpy.data.objects.new(f"INST_{dx}_{dy}", None); e.instance_type = "COLLECTION"; e.instance_collection = col
            e.location = (dx, dy, 0); bpy.context.scene.collection.objects.link(e)

def add(col, name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me); ob.data.materials.append(mat); col.objects.link(ob); return ob

def srgb(l): return np.where(l <= .0031308, l * 12.92, 1.055 * np.power(np.clip(l, 0, 1), 1 / 2.4) - .055)
def linear(s): return np.where(s <= .04045, s / 12.92, np.power((s + .055) / 1.055, 2.4))

def render(name, mode="L"):
    sc = bpy.context.scene; R = SIZE[name]
    sc.render.resolution_x = sc.render.resolution_y = R
    raw = os.path.join(OUT, f"_{name}_raw.png"); sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(raw); a = np.array(img.pixels[:], dtype=np.float32).reshape(R, R, 4)[..., :3]
    os.remove(raw)
    mean, std = LOOK[name]
    path = os.path.join(OUT, f"{name}.png")
    def save(px):   # px は sRGB の値（下の行から）。そのまま 8 ビットで書く
        im = bpy.data.images.new(name, R, R, alpha=True); im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(px.astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save()
    px = np.ones((R, R, 4), np.float32)
    if mode == "A":   # 白、明るさを透明度に
        px[..., 3] = np.clip(srgb(a.mean(axis=2)) * 1.15, 0, 1); save(px)
        print(name, "alpha mean", float(px[..., 3].mean()), flush=True); return
    s = srgb(a); lum = s.mean(axis=2); k = std / max(1e-6, lum.std())
    if mode == "L":
        out = np.clip(mean + (lum - lum.mean()) * k, 0, 1); px[..., 0] = px[..., 1] = px[..., 2] = out
    else:   # 色つき：明るさのむらを合わせ、色あいは残す
        px[..., :3] = np.clip(mean + (s - lum.mean()) * k, 0, 1); out = px[..., :3].mean(axis=2)
    save(px)
    print(name, "mean", float(out.mean()), "std", float(out.std()), flush=True)

# ---------- 周期的な雑音（区画のふちでつながる） ----------
def per_noise(n, freq, seed):
    t = np.random.default_rng(seed).random((freq, freq))
    x = np.arange(n) / n * freq; xi = np.floor(x).astype(int); xf = x - xi; u = xf * xf * (3 - 2 * xf)
    a = t[np.ix_(xi % freq, xi % freq)]; b = t[np.ix_(xi % freq, (xi + 1) % freq)]
    c = t[np.ix_((xi + 1) % freq, xi % freq)]; d = t[np.ix_((xi + 1) % freq, (xi + 1) % freq)]
    U = u[None, :]; V = u[:, None]
    return a + (b - a) * U + (c - a) * V + (a - b - c + d) * U * V

def per_fbm(n, f0, seed, oct=4):
    s = 0; a = .5; nr = 0
    for o in range(oct): s = s + a * per_noise(n, f0 * 2 ** o, seed + o); nr += a; a *= .5
    return s / nr

def sample(f, x, y):
    n = f.shape[0]; return float(f[int(y * n) % n, int(x * n) % n])

def heightfield(col, name, N, h, tone, zs, mat, tint=None):
    """区画いっぱいの地面（高さ h・明るさ tone は N×N の表。tint(x, y)→色の掛け算）"""
    bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    V = [[bm.verts.new((i / N, j / N, h[j % N, i % N] * zs)) for i in range(N + 1)] for j in range(N + 1)]
    for j in range(N):
        for i in range(N):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for lp in f.loops:
                x, y = lp.vert.co.x, lp.vert.co.y; t = float(tone[int(round(y * N)) % N, int(round(x * N)) % N])
                c = tint(x, y) if tint else (1, 1, 1)
                lp[cl] = (t * c[0], t * c[1], t * c[2], 1)
    return add(col, name, bm, mat)

def fibers(bm, cl, rng, n, area, length, width, tone, zf=lambda x, y: 0.0, lean=1.0):
    """植毛した草の毛：細い三角の板を立てる。向きも傾きもばらばら（寝ているものも）"""
    for _ in range(n):
        x, y = area(rng)
        L = rng.uniform(*length); a = rng.uniform(0, 2 * math.pi); tilt = rng.uniform(0, 1.2) * lean
        z0 = zf(x, y); top = (x + math.cos(a) * math.sin(tilt) * L, y + math.sin(a) * math.sin(tilt) * L, z0 + math.cos(tilt) * L)
        sx, sy = -math.sin(a) * width, math.cos(a) * width
        f = bm.faces.new((bm.verts.new((x - sx, y - sy, z0)), bm.verts.new((x + sx, y + sy, z0)), bm.verts.new(top)))
        t = tone(x, y, rng)
        for lp in f.loops:
            v = t * (.7 if lp.vert.co.z < z0 + 1e-6 else 1.0)   # 根もとは暗い
            lp[cl] = (v, v, v, 1)

def lumps(bm, cl, rng, n, area, rad, tone, zf=lambda x, y: 0.0, flat=.6, sub=1):
    """ターフの粒・小石：でこぼこした小さな玉"""
    for _ in range(n):
        x, y = area(rng); r = rng.uniform(*rad)
        res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        sx, sy = rng.uniform(.8, 1.25), rng.uniform(.8, 1.25); z0 = zf(x, y)
        for v in res["verts"]:
            b = 1 + .25 * (rng.random() - .5)
            v.co = (x + v.co.x * sx * b, y + v.co.y * sy * b, z0 + v.co.z * flat * b)
        t = tone(x, y, rng)
        for fc in {f for v in res["verts"] for f in v.link_faces}:
            for lp in fc.loops:
                up = max(0, (lp.vert.co.z - z0) / r); v = t * (.75 + .25 * up)
                lp[cl] = (v, v, v, 1)

anywhere = lambda rng: tuple(rng.random(2))

# ---------- 草地 ----------
def build_grass():
    sc = reset(); rng = np.random.default_rng(3); N = 192
    col = bpy.data.collections.new("COL_GrassTile"); sc.collection.children.link(col)
    patch = per_fbm(N, 3, 1)                     # 大きなむら（草の濃いところ・うすいところ）
    mid = per_fbm(N, 10, 17)                     # 中くらいのむら（草の濃い固まり）
    fine = per_fbm(N, 24, 5)
    h = .5 * patch + .3 * mid + .2 * fine
    tone = .42 + .22 * (patch - .5) + .3 * (mid - .5) + .12 * (fine - .5)
    heightfield(col, "SM_GrassGround", N, h, tone, .004, vcol_mat("M_Ground", .95))
    zf = lambda x, y: sample(h, x, y) * .004
    bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    fibers(bm, cl, rng, 90000, anywhere, (.003, .008), .0007,
           lambda x, y, r: (.5 + .25 * sample(patch, x, y) + .35 * sample(mid, x, y)) * r.uniform(.75, 1.1), zf)
    add(col, "SM_Flock", bm, vcol_mat("M_Flock", .9), smooth=False)
    # ターフの粒（ところどころに固まって）：むらの濃いところに多く
    bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    def clumped(r):
        while True:
            x, y = r.random(2)
            if r.random() < (1 - sample(mid, x, y)) ** 3 * 4: return x, y
    lumps(bm, cl, rng, 1400, clumped, (.003, .009), lambda x, y, r: r.uniform(.5, .72), zf, .45)
    add(col, "SM_Turf", bm, vcol_mat("M_Turf", .95))
    tile_instances(col)
    render("grass")

# ---------- 田んぼ ----------
def build_paddy():
    sc = reset(); rng = np.random.default_rng(8); N = 128
    col = bpy.data.collections.new("COL_Paddy"); sc.collection.children.link(col)
    E = .075   # あぜの幅
    ys, xs = (np.mgrid[0:N, 0:N] + .5) / N
    d = np.minimum(np.minimum(xs, 1 - xs), np.minimum(ys, 1 - ys))          # ふちからの近さ
    wob = per_fbm(N, 6, 2)
    bank = np.clip((E + .012 * (wob - .5) - d) / .025 + .5, 0, 1); bank = bank * bank * (3 - 2 * bank)
    mud = per_fbm(N, 10, 4)
    h = bank * (.8 + .2 * wob) + .05 * mud
    tone = .5 + .08 * (mud - .5) + bank * .2
    soil = (1.0, .9, .74)
    heightfield(col, "SM_PaddyGround", N, h, tone, .03, vcol_mat("M_Mud", .4),
                tint=lambda x, y: tuple(1 + (c - 1) * sample(bank, x, y) for c in soil))
    zf = lambda x, y: sample(h, x, y) * .03
    # あぜの草
    bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    def on_bank(r):
        while True:
            x, y = r.random(2)
            if sample(bank, x, y) > .6: return x, y
    fibers(bm, cl, rng, 9000, on_bank, (.008, .016), .0018, lambda x, y, r: r.uniform(.65, .95), zf)
    add(col, "SM_BankGrass", bm, vcol_mat("M_BankGrass", .9), smooth=False)
    # 苗の株の列（行は y 方向にまっすぐ、株の間は少しばらつく）
    bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    rows, per = 13, 15; m0 = E + .05
    for i in range(rows):
        for j in range(per):
            cx = m0 + (1 - 2 * m0) * (i + .5) / rows + rng.normal(0, .003)
            cy = m0 + (1 - 2 * m0) * (j + .5) / per + rng.normal(0, .004)
            for _ in range(9):
                fibers(bm, cl, rng, 1, lambda r: (cx + r.normal(0, .002), cy + r.normal(0, .002)), (.022, .036), .0022,
                       lambda x, y, r: r.uniform(.85, 1.05), lambda x, y: 0.0, lean=.7)
    add(col, "SM_Rice", bm, vcol_mat("M_Rice", .8), smooth=False)
    render("paddy", "RGB")

# ---------- 砂 ----------
def build_sand():
    sc = reset(); rng = np.random.default_rng(12); N = 256
    col = bpy.data.collections.new("COL_SandTile"); sc.collection.children.link(col)
    warp = per_fbm(N, 3, 7)
    ys, xs = np.mgrid[0:N, 0:N] / N
    rip = np.sin(2 * np.pi * (7 * ys + 2 * xs + 1.4 * (warp - .5)))         # 斜めの風紋（傾きを整数にしてふちでずれない）
    rip = np.sign(rip) * np.abs(rip) ** .7
    grain = per_fbm(N, 64, 9, 2)
    h = .5 * rip * (.6 + .4 * per_fbm(N, 4, 3)) + .25 * grain + .5 * per_fbm(N, 2, 13)
    tone = .78 + .1 * (grain - .5) + .06 * (per_fbm(N, 5, 21) - .5)
    heightfield(col, "SM_Sand", N, h, tone, .006, vcol_mat("M_Sand", .95))
    zf = lambda x, y: sample(h, x, y) * .006
    bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    lumps(bm, cl, rng, 90, anywhere, (.004, .01), lambda x, y, r: r.choice([.7, .85, 1.0, 1.1]), zf, .35)
    add(col, "SM_Pebbles", bm, vcol_mat("M_Pebble", .7))
    tile_instances(col)
    render("sand")

# ---------- 波頭 ----------
def build_wave():
    sc = reset(sun_on=False); rng = np.random.default_rng(21)
    col = bpy.data.collections.new("COL_WaveTile"); sc.collection.children.link(col)
    bm = bmesh.new(); cl = bm.loops.layers.color.new("Col")
    # 波頭：沖から寄せる向き（絵の上→下）にそろった、ゆるく長い弧の細い泡の線。両はしは細く、ところどころ切れる
    pts = []
    for _ in range(2000):
        if len(pts) >= 34: break
        p = rng.random(2)
        if all(abs(((p[1] - q[1]) + .5) % 1 - .5) > .035 or abs(((p[0] - q[0]) + .5) % 1 - .5) > .2 for q in pts): pts.append(p)
    for cx, cy in pts:
        L = rng.uniform(.1, .22); sag = rng.uniform(.008, .02); w0 = rng.uniform(.003, .0055); bright = rng.uniform(.6, 1.0)
        n = 40; ph = rng.uniform(0, 6.3); tilt = rng.uniform(-.12, .12); prev = None
        for k in range(n + 1):
            t = k / n; u = t - .5
            x = cx + u * L; y = cy + tilt * u * L - sag * (1 - 4 * u * u) + .002 * math.sin(ph + t * 9)
            w = w0 * math.sin(math.pi * t) ** .5 * (.6 + .4 * math.sin(ph + t * 13))
            if math.sin(ph * 3 + t * 23) < -.85: w = 0
            pa = bm.verts.new((x, y - w * .4, 0)); pb = bm.verts.new((x, y + w, 0))
            if prev and w > 0 and prev[2] > 0:
                f = bm.faces.new((prev[0], pa, pb, prev[1]))
                for lp in f.loops: v = bright * (1.0 if lp.vert in (pb, prev[1]) else .6); lp[cl] = (v, v, v, 1)
            prev = (pa, pb, w)
    add(col, "SM_Foam", bm, vcol_mat("M_Foam", emit=True), smooth=False)
    tile_instances(col)
    sc.cycles.samples = 16
    render("wave", "A")

for nm, fn in (("grass", build_grass), ("paddy", build_paddy), ("sand", build_sand), ("wave", build_wave)):
    if ONLY in ("", nm): fn()
print("done", flush=True)
