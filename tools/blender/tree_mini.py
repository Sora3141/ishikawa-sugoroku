"""木の模型（ミニチュアのジオラマ風・試作）。board3d.js の木の形はなぞらず一から作った。
盤の上での決まり（合わせるのはここだけ）:
  根元が原点（y=0 が地面）。盤ではこれを s=0.75〜1.3 倍して数千本（画質で 1000〜5600 本）並べる。
  今の針葉樹は高さ 1.1 くらい・幅 0.6、広葉樹は高さ 0.7 くらい・幅 0.6。
作り（北陸の木の実物の比率をもとに、盤では少し太らせる）:
  sugi_a / sugi_b    杉。まっすぐな赤茶の幹、細い尖塔形の樹冠（幅：高さ ≒ 1：3.3）。枝は垂れた段になって重なる
  matsu_a / matsu_b  黒松。曲がって傾いた灰褐色の幹と横に張る枝、枝先に平たい雲のような葉の塊（庭や海岸の松）
  broad_a / broad_b  広葉樹（ケヤキ・コナラ・桜のなかま）。低い所で分かれる幹、丸い葉の塊が集まった樹冠（幅：高さ ≒ 1：1.2）
材質:
  Bark   幹・枝（頂点色そのまま）
  Leaf   葉（頂点色は明るさと種類の色味だけ。季節の色は盤の instanceColor でかける。冬は上向きの面に雪）
  Twig   広葉樹の冬の枝先（冬だけ葉のかわりに出す）
単位は盤の座標（three.js の向き: x 右、y 上、z 手前）。書き出しの直前に Blender の向きに直す。

  blender -b --factory-startup --python tools/blender/tree_mini.py -- --out models/tree
"""
import math, os, random, sys
import bpy, bmesh
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/tree")
os.makedirs(OUT, exist_ok=True)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (x,y,z) → Blender (x,-z,y)

class B:
    """面ごとに色（線形の RGB）を持つ 1 つのメッシュ。three.js の向きで組み立てる"""
    def __init__(s):
        s.bm = bmesh.new(); s.col = {}
    def face(s, vs, col):
        f = s.bm.faces.new(vs); s.col[f] = col; return f
    def orient(s, faces, ref):
        """面を ref（点、または点を返す関数）から外向きにそろえる。開いた形が混じるので、面ごとに確かめる"""
        for f in faces:
            f.normal_update(); c = f.calc_center_median()
            r = ref(c) if callable(ref) else ref
            if f.normal.dot(c - r) < 0: f.normal_flip()

def shade(base, n, rnd, lo=.5, hi=1.0, jit=.07):
    """面の向きで明るさを変える（上は明るく、下は暗く）＋ばらつき"""
    k = lo + (hi - lo) * max(0.0, min(1.0, n.y * .5 + .5)) ** 1.2
    k *= 1 + rnd.uniform(-jit, jit)
    return tuple(c * k for c in base)

def color_faces(b, faces, base, rnd, **kw):
    for f in faces:
        f.normal_update(); b.col[f] = shade(base, f.normal, rnd, **kw)

def tube(b, pts, radii, sides, col, rnd, cap_top=True):
    """折れ線 pts に沿った、太さ radii の管（根元は開けたまま）。面は外向き"""
    rings = []
    for i, (p, r) in enumerate(zip(pts, radii)):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized(); c = d.cross(a)
        rings.append([b.bm.verts.new(p + (a * math.cos(2 * math.pi * k / sides) + c * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    fs = []
    for i in range(len(rings) - 1):
        A, Bn = rings[i], rings[i + 1]
        for k in range(sides):
            fs.append(b.face((A[k], A[(k + 1) % sides], Bn[(k + 1) % sides], Bn[k]), col))
    if cap_top and radii[-1] > 0:
        tip = b.bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * .6)
        for k in range(sides): fs.append(b.face((rings[-1][k], rings[-1][(k + 1) % sides], tip), col))
    def axis_ref(c):   # 面の中心にいちばん近い芯の点
        best = None
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]; d = p1 - p0; t = max(0, min(1, (c - p0).dot(d) / d.length_squared)); q = p0 + d * t
            if best is None or (c - q).length < (c - best).length: best = q
        return best
    b.orient(fs, axis_ref)
    for f in fs:   # 幹の色にばらつき
        b.col[f] = tuple(x * (1 + rnd.uniform(-.08, .08)) for x in col)
    return fs

def blob(b, c, r, sq, col, rnd, sub=1, bumps=.18, others=()):
    """葉の塊（でこぼこの球）。sq=(x,y,z) の押しつぶし。ほかの塊の中に埋もれる面は消す"""
    m = Matrix.Translation(c) @ Matrix.Diagonal((r * sq[0], r * sq[1], r * sq[2], 1))
    res = bmesh.ops.create_icosphere(b.bm, subdivisions=sub, radius=1.0, matrix=m)
    vs = res["verts"]
    for v in vs:
        d = v.co - c
        v.co = c + d * (1 + rnd.uniform(-bumps, bumps * .6))
    fs = list({f for v in vs for f in v.link_faces})
    dead = []
    def inside(q, oc, orad, osq):
        dd = q - oc; return (dd.x / osq[0]) ** 2 + (dd.y / osq[1]) ** 2 + (dd.z / osq[2]) ** 2 < (orad * .8) ** 2
    for f in fs:   # 頂点がぜんぶ同じ別の塊の中にある面だけ消す（外から見えない）
        if any(all(inside(v.co, *o) for v in f.verts) for o in others): dead.append(f)
    b.orient(fs, c)
    keep = [f for f in fs if f not in dead]
    for f in dead: b.col.pop(f, None)
    bmesh.ops.delete(b.bm, geom=dead, context="FACES")
    color_faces(b, keep, col, rnd)
    return keep

# ---------------- 色 ----------------
BARK_SUGI = lin("#6e4632")    # 杉：赤茶の縦に裂けた皮
BARK_MATSU = lin("#4f433b")   # 黒松：亀の甲のように割れた灰褐色
BARK_BROAD = lin("#6b665d")   # ケヤキ・コナラ：灰色
# 葉の頂点色は「明るさ × 種類の色味」だけ（季節の色は盤の instanceColor でかける）。1 に近いほど盤の色そのまま
LEAF_SUGI = (0.78, 0.92, 0.88)    # 杉：少し青みのある暗い緑
LEAF_MATSU = (0.86, 0.95, 0.78)   # 松：黄みの暗い緑
LEAF_BROAD = (1.0, 1.0, 0.97)

# ---------------- 杉 ----------------
def sugi(name, seed, H, Rmax, n):
    """杉：細い芯の円すいのまわりに、小さな葉の房（でこぼこの 20 面体）をらせんに積む。上ほど小さく、てっぺんは細くとがる"""
    rnd = random.Random(seed)
    bark, leaf = B(), B()
    yb = H * .2                       # 樹冠の下はし（森の杉は下枝が落ちて幹が見える）
    tube(bark, [Vector((0, 0, 0)), Vector((0, yb, 0)), Vector((0, H * .5, 0))], [.03, .024, .012], 6, BARK_SUGI, rnd, cap_top=False)
    R = lambda t: Rmax * (1 - t) ** .9 * (.8 + .2 * min(1, t / .12))
    # 芯：すき間から幹が透けないように、暗い細い円すい
    SEG = 7; ring = []
    for k in range(SEG):
        a = 2 * math.pi * k / SEG; ring.append(leaf.bm.verts.new((math.cos(a) * Rmax * .55, yb + .02, math.sin(a) * Rmax * .55)))
    apex = leaf.bm.verts.new((0, H * .97, 0)); bc = leaf.bm.verts.new((0, yb - .01, 0))
    core = []
    for k in range(SEG):
        core.append(leaf.face((ring[k], ring[(k + 1) % SEG], apex), None)); core.append(leaf.face((ring[(k + 1) % SEG], ring[k], bc), None))
    leaf.orient(core, Vector((0, (yb + H) / 2, 0)))
    color_faces(leaf, core, LEAF_SUGI, rnd, lo=.3, hi=.55)
    ga = math.pi * (3 - math.sqrt(5))   # 房をらせんにずらす角
    a0 = rnd.uniform(0, 6.3)
    for i in range(n):
        t = (i + rnd.uniform(-.3, .3)) / n * .93
        y = yb + (H - yb) * t
        r = R(t)
        a = a0 + i * ga
        cr = max(.045, r * .78) * rnd.uniform(.85, 1.15)   # 房の大きさ
        c = Vector((math.cos(a) * (r - cr * .7), y, math.sin(a) * (r - cr * .7)))
        res = bmesh.ops.create_icosphere(leaf.bm, subdivisions=0, radius=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((cr, cr * .8, cr, 1)) @ Matrix.Rotation(rnd.uniform(0, 6.3), 4, "Y"))
        for v in res["verts"]:
            d = v.co - c; v.co = c + d * rnd.uniform(.82, 1.12) - Vector((0, cr * .25 * max(0, d.y / cr), 0)) * 0   # 少しふぞろい
        fs = list({f for v in res["verts"] for f in v.link_faces})
        leaf.orient(fs, c)
        color_faces(leaf, fs, LEAF_SUGI, rnd, lo=.4, hi=1.0, jit=.1)
    # てっぺんの細い穂先
    tip = [Vector((0, H * .88, 0)), Vector((rnd.uniform(-.006, .006), H, rnd.uniform(-.006, .006)))]
    fs = tube(leaf, tip, [.026, .004], 5, LEAF_SUGI, rnd)
    color_faces(leaf, fs, LEAF_SUGI, rnd, lo=.5, hi=.95)
    return {"Bark": bark, "Leaf": leaf}

# ---------------- 黒松 ----------------
def matsu(name, seed, H):
    rnd = random.Random(seed)
    bark, leaf = B(), B()
    # 幹：根元からいったん傾き、上で戻る（海風に吹かれた松）
    lx, lz = rnd.uniform(.08, .14) * rnd.choice((-1, 1)), rnd.uniform(-.06, .06)
    trunk = [Vector((0, 0, 0)), Vector((lx * .35, H * .22, lz * .3)), Vector((lx * .8, H * .45, lz * .7)), Vector((lx * .9, H * .68, lz)), Vector((lx * .7, H * .86, lz * .8))]
    tube(bark, trunk, [.055, .044, .034, .025, .015], 6, BARK_MATSU, rnd)
    pads = []   # (中心, 半径)
    # 横に張る枝：幹の 4 か所から、ばらばらの向きへ。枝先に平たい葉の塊
    na = 5
    a0 = rnd.uniform(0, 2 * math.pi)
    for i in range(na):
        h = .4 + .095 * i + rnd.uniform(-.03, .03)
        p0 = trunk[0].lerp(trunk[-1], 0)   # 置きかえる
        # 幹の上の点（高さ h×H）
        y = H * h; j = 0
        while j < len(trunk) - 2 and trunk[j + 1].y < y: j += 1
        t = (y - trunk[j].y) / (trunk[j + 1].y - trunk[j].y); p0 = trunk[j].lerp(trunk[j + 1], t)
        a = a0 + i * 2 * math.pi / na * rnd.uniform(.85, 1.15) + (math.pi * .6 if i % 2 else 0)
        L = (.3 - .035 * i) * rnd.uniform(.85, 1.1)
        d = Vector((math.cos(a), 0, math.sin(a)))
        p1 = p0 + d * L * .55 + Vector((0, L * .12, 0)); p2 = p0 + d * L + Vector((0, L * .05, 0))
        tube(bark, [p0, p1, p2], [.016, .011, .006], 4, BARK_MATSU, rnd)
        pads.append((p2 + Vector((0, .035, 0)), (.2 - .016 * i) * rnd.uniform(.9, 1.1)))
        if i < 2:   # 下の 2 本は途中にも小さい塊
            pads.append((p0.lerp(p2, .5) + Vector((0, .03, 0)) + d.cross(Vector((0, 1, 0))) * .05, .13 * rnd.uniform(.85, 1.1)))
    pads.append((trunk[-1] + Vector((0, .03, 0)), .18 * rnd.uniform(.9, 1.1)))   # てっぺん
    for c, r in pads:
        fs = cushion(leaf, c, r, rnd)
        color_faces(leaf, fs, LEAF_MATSU, rnd, lo=.38, hi=1.0, jit=.09)
    return {"Bark": bark, "Leaf": leaf}

def cushion(b, c, r, rnd, seg=9):
    """松の葉の塊：下が平らで上がふくらんだ、ふちのぎざぎざした座布団"""
    rot = rnd.uniform(0, 2 * math.pi)
    sx, sz = rnd.uniform(.85, 1.15), rnd.uniform(.85, 1.15)
    def ring(rad, y, jit):
        out = []
        for k in range(seg):
            a = rot + 2 * math.pi * k / seg; rk = rad * (1 + rnd.uniform(-jit, jit))
            out.append(b.bm.verts.new(c + Vector((math.cos(a) * rk * sx, y + rnd.uniform(-.006, .006), math.sin(a) * rk * sz))))
        return out
    h = r * .6
    bot = ring(r * .55, -h * .35, .1)
    mid = ring(r, -h * .05, .22)
    upr = ring(r * .62, h * .55, .15)
    top = b.bm.verts.new(c + Vector((0, h, 0)))
    bc = b.bm.verts.new(c + Vector((0, -h * .4, 0)))
    fs = []
    for k in range(seg):
        k2 = (k + 1) % seg
        fs.append(b.face((bot[k2], bot[k], bc), None))
        fs.append(b.face((bot[k], bot[k2], mid[k2], mid[k]), None))
        fs.append(b.face((mid[k], mid[k2], upr[k2], upr[k]), None))
        fs.append(b.face((upr[k], upr[k2], top), None))
    b.orient(fs, c)
    return fs

# ---------------- 広葉樹 ----------------
def broad(name, seed, H, W):
    rnd = random.Random(seed)
    bark, leaf, twig = B(), B(), B()
    fork = H * rnd.uniform(.3, .36)
    base = [Vector((0, 0, 0)), Vector((rnd.uniform(-.01, .01), fork * .5, 0)), Vector((rnd.uniform(-.015, .015), fork, rnd.uniform(-.015, .015)))]
    tube(bark, base, [.05, .038, .032], 7, BARK_BROAD, rnd, cap_top=False)
    cy = H - W * .42   # 樹冠の中心の高さ
    limbs = []
    n = 3; a0 = rnd.uniform(0, 2 * math.pi)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rnd.uniform(-.3, .3)
        d = Vector((math.cos(a), 0, math.sin(a)))
        p0 = base[-1]; p1 = p0 + d * W * .12 + Vector((0, (cy - fork) * .55, 0)); p2 = p0 + d * W * .26 + Vector((0, (cy - fork) * 1.05, 0))
        tube(bark, [p0, p1, p2], [.026, .018, .01], 5, BARK_BROAD, rnd)
        limbs.append((p1, p2, d))
    # 樹冠：まん中の大きな塊のまわりに塊を 5〜6 個。上が高く、下は平らぎみ
    cl = [(Vector((0, cy + W * .08, 0)), W * .3, (1, .85, 1))]
    m = 7; b0 = rnd.uniform(0, 2 * math.pi)
    for i in range(m):
        a = b0 + 2 * math.pi * i / m + rnd.uniform(-.25, .25)
        rr = W * rnd.uniform(.27, .32)
        up = rnd.uniform(-.09, .05) * W if i % 2 else rnd.uniform(.02, .12) * W
        cl.append((Vector((math.cos(a) * W * .27, cy + up, math.sin(a) * W * .27)), W * rnd.uniform(.19, .23), (1, .8, 1)))
    cl.append((Vector((rnd.uniform(-.05, .05) * W, cy + W * .3, rnd.uniform(-.05, .05) * W)), W * .2, (1, .8, 1)))
    for i, (c, r, sq) in enumerate(cl):
        blob(leaf, c, r, sq, LEAF_BROAD, rnd, others=[o for j, o in enumerate(cl) if j != i])
    # 冬の枝先：太い枝から細い枝を 6 本ずつ、上と外へ
    for p1, p2, d in limbs:
        for k in range(6):
            a = math.atan2(d.z, d.x) + rnd.uniform(-1.1, 1.1)
            dd = Vector((math.cos(a), rnd.uniform(.7, 1.4), math.sin(a))).normalized()
            L = W * rnd.uniform(.16, .26)
            q0 = p1.lerp(p2, rnd.uniform(.3, 1.0))
            tube(twig, [q0, q0 + dd * L * .5 + Vector((0, .01, 0)), q0 + dd * L], [.01, .006, .002], 3, BARK_BROAD, rnd)
    return {"Bark": bark, "Leaf": leaf, "Twig": twig}

# ---------------- Blender へ ----------------
MATS = {}
def material(name, rough):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new("MAT_tree_" + name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    ca = m.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    m.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = m; return m

OBJS = []
def to_object(name, b, mat):
    if not b.bm.faces: return None
    cols = [b.col.get(f) or (1, 0, 1) for f in b.bm.faces]
    b.bm.transform(TO_BLENDER)   # 面の向きは作るときに外向きにしてある（まとめては直さない）
    me = bpy.data.meshes.new(name); b.bm.to_mesh(me); b.bm.free()
    a = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    for p in me.polygons:
        c = cols[p.index] + (1.0,)
        for li in p.loop_indices: a.data[li].color = c
    for p in me.polygons: p.use_smooth = False
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat); me.validate()
    OBJS.append(ob); return ob

def emit(name, parts):
    for g, b in parts.items():
        to_object(f"SM_{name}_{g}", b, material(g, .9 if g != "Bark" else .8))

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
emit("sugi_a", sugi("sugi_a", 11, 1.32, .2, 22))
emit("sugi_b", sugi("sugi_b", 12, 1.18, .19, 20))
emit("matsu_a", matsu("matsu_a", 21, 1.0))
emit("matsu_b", matsu("matsu_b", 22, .9))
emit("broad_a", broad("broad_a", 31, .9, .8))
emit("broad_b", broad("broad_b", 32, .8, .74))

# ---------------- 書き出し ----------------
bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "tree_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="ACTIVE", export_yup=True, export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
for o in OBJS:
    o.data.calc_loop_triangles()
    print("##TR##", o.name, len(o.data.loop_triangles))
print("##TR## size", os.path.getsize(path + ".glb"))
