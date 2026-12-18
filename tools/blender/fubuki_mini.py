"""ふぶき小僧（盤の上を浮かんでついて回る雪ん子）。board3d.js の makeImp の形はなぞらず一から作った。
盤に合わせるのはここだけ:
  足もとの中心が原点、正面（カメラのほう）が three の +z（Blender の -y）。高さ 1 単位ほど。
  部品は 4 つ（three.js 側でそれぞれの軸のまわりに回す。骨は使わない）:
    Body  胴（原点＝足もと）。わら沓・着物・帯・蓑・首のちょう結び
    Head  頭（原点＝首。ここを軸にかしげる）。顔・髪・わら帽子とてっぺんの房
    ArmL / ArmR  腕（原点＝肩。腕はまっすぐ下へ。広げるのは three 側）。袖と手
  材質ごとに別のメッシュ: SM_<部品>_Cloth（頂点色そのまま）/ SM_<部品>_Straw（わら。姿ごとの色を three 側で掛ける）/ SM_Head_Face（表情の絵を貼る面）
  extras: SM_Head_Face.center（顔の絵の中心＝頭のまん中。首からの位置、three の向き）、SM_ArmR_Cloth.hand（雪玉を持つ所。肩から）
  顔の絵は今の表情の絵（board3d.js の faceTex）をそのまま使う。three 側で頭のまん中からの向きで UV を付ける（横 ±.85・縦 ±.75 ラジアン）。

  blender -b --factory-startup --python tools/blender/fubuki_mini.py -- --out models/fubuki
"""
import json, math, os, sys, random
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/fubuki")
os.makedirs(OUT, exist_ok=True)
rng = random.Random(11)
for _o in list(bpy.data.objects): bpy.data.objects.remove(_o)
V = Vector

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

def shade(h, k):
    h = h.lstrip("#"); c = [min(255, max(0, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(c)

# 色（sRGB）
SKIN, HAIR = "#ffe3cc", "#2b2f3a"
INDIGO, COLLAR, OBI, OBI2 = "#34466e", "#efe8da", "#b0343c", "#d9a441"
CORD, TIE = "#c8323a", "#6e4a24"
STRAW = ["#e2bb6e", "#c99a52", "#d8ad5d", "#b58940", "#ecc983", "#a97a37"]
STRAW_IN = "#7a5a2c"

# 方向：a＝正面（-y）からの方位（上から見て左回り）、e＝仰角
def D(a, e): return V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))

class Mesh:
    def __init__(s):
        s.bm = bmesh.new(); s.cl = s.bm.loops.layers.float_color.new("Color")
    def face(s, vs, cols, smooth=True):
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.smooth = smooth
        for l, c in zip(f.loops, cols): l[s.cl] = lin(c)
        return f
    def grid(s, P, C, nu, nv, closed=True, keep=None, smooth=True):
        """P(i, j)→点、C(i, j)→色。i は周（左回り）、j は下から上。外向きの面"""
        iu = nu if closed else nu + 1
        vs = [[s.bm.verts.new(P(i, j)) for j in range(nv + 1)] for i in range(iu)]
        for i in range(nu):
            i2 = (i + 1) % iu
            for j in range(nv):
                if keep and not keep(i, j): continue
                q = [(i, j), (i2, j), (i2, j + 1), (i, j + 1)]
                s.face([vs[a][b] for a, b in q], [C(a, b) for a, b in q], smooth)
    def tube(s, pts, rad, col, seg=8, caps=True):
        """点の列に沿った管。rad は数か関数（0..1）"""
        n = len(pts); rings = []
        for k, p in enumerate(pts):
            t = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
            u = t.cross(V((0, 0, 1))) if abs(t.z) < .95 else t.cross(V((1, 0, 0)))
            u.normalize(); w = t.cross(u)
            r = rad(k / (n - 1)) if callable(rad) else rad
            rings.append([s.bm.verts.new(p + (u * math.cos(2 * math.pi * m / seg) + w * math.sin(2 * math.pi * m / seg)) * r) for m in range(seg)])
        cc = col if callable(col) else (lambda k: col)
        for k in range(n - 1):
            for m in range(seg):
                m2 = (m + 1) % seg
                s.face([rings[k][m], rings[k][m2], rings[k + 1][m2], rings[k + 1][m]], [cc(k)] * 2 + [cc(k + 1)] * 2)
        if caps:
            s.face(list(reversed(rings[0])), [cc(0)] * seg); s.face(rings[-1], [cc(n - 1)] * seg)
    def blade(s, pts, w0, w1, side, cols):
        """わら一束（細長い帯。根もと w0 → 先 w1。side は帯の横の向き）。両面は three 側で"""
        n = len(pts); L, R = [], []
        for k, p in enumerate(pts):
            w = (w0 + (w1 - w0) * k / (n - 1)) / 2
            L.append(s.bm.verts.new(p - side * w)); R.append(s.bm.verts.new(p + side * w))
        for k in range(n - 1):
            s.face([L[k], R[k], R[k + 1], L[k + 1]], [cols[k], cols[k], cols[k + 1], cols[k + 1]])

def lathe(m, prof, C, nu=40, sy=1.0, skip=None, smooth=True):
    """prof＝[(r, z), …] 下から上。C(a, z)→色。skip(a) で正面のすきまをあける"""
    def P(i, j):
        a = 2 * math.pi * i / nu; r, z = prof[j]
        return V((math.sin(a) * r, -math.cos(a) * r * sy, z))
    m.grid(P, lambda i, j: C(2 * math.pi * i / nu, prof[j][1]), nu, len(prof) - 1,
           keep=(lambda i, j: not skip(2 * math.pi * (i + .5) / nu)) if skip else None, smooth=smooth)

def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi

# ---------------- 頭（首 N を原点にする） ----------------
N = V((0, 0, .50)); HC = V((0, .005, .69))                 # 首・頭のまん中
def head_r(d):
    """頭の形：少し横に広い大福。下のほっぺをふくらませ、顔はやや平ら"""
    rx = .192 * (1 + .07 * math.exp(-((d.z + .35) / .3) ** 2)); ry = .178 if d.y < 0 else .186; rz = .183 if d.z > 0 else .172
    return 1 / math.sqrt((d.x / rx) ** 2 + (d.y / ry) ** 2 + (d.z / rz) ** 2)

def sphere_grid(m, R, C, nu, nv, keep=None, e0=-math.pi / 2, e1=math.pi / 2):
    def P(i, j):
        d = D(2 * math.pi * i / nu, e0 + (e1 - e0) * j / nv); return HC + d * R(d, i, j)
    m.grid(P, C, nu, nv, keep=keep)

head = Mesh()
sphere_grid(head, lambda d, i, j: head_r(d), lambda i, j: SKIN, 44, 30)
# 髪（わら帽子の下。前は顔の絵に前髪があるので上だけ）
def hair_ok(a, e): return e > .42 if abs(wrap(a)) < .95 else e > -.25
nuH, nvH = 44, 30
head_hair = lambda: sphere_grid(head, lambda d, i, j: head_r(d) * 1.025, lambda i, j: HAIR, nuH, nvH,
                                keep=lambda i, j: hair_ok(2 * math.pi * (i + .5) / nuH, -math.pi / 2 + math.pi * (j + .5) / nvH))
head_hair()

# 顔の絵を貼る面（頭の表面のすぐ外。横 ±.85・縦 ±.75）
face = Mesh()
def faceP(i, j):
    a = -.85 + 1.7 * i / 24; e = -.75 + 1.5 * j / 20; d = D(a, e); return HC + d * head_r(d) * 1.006
face.grid(faceP, lambda i, j: "#ffffff", 24, 20, closed=False)

# わら帽子：頭をつつみ、てっぺんへすぼまって結んだ房になる。正面に顔の穴
hood = Mesh()
FD = D(0, -.08)                                             # 顔の穴の向き
OPEN = .99                                                  # 顔の穴の大きさ（ラジアン）
PEAK = .06
def hood_pt(d, extra=0.0):
    s = max(0.0, d.z)
    ang = math.acos(max(-1, min(1, d.dot(FD))))
    loose = min(1.0, max(0.0, (ang - OPEN) / .7)); loose = loose * loose * (3 - 2 * loose)   # 顔のまわりはぴったり、うしろはふっくら
    r = head_r(d) + .012 + .016 * loose + extra + .0035 * math.sin(math.atan2(d.x, -d.y) * 30)
    p = d * r
    p.x *= 1 - .3 * s ** 4; p.y *= 1 - .3 * s ** 4
    p.z += PEAK * s ** 6
    return HC + p
def hood_keep(a, e):
    d = D(a, e)
    if math.acos(max(-1, min(1, d.dot(FD)))) < OPEN: return False
    back = abs(wrap(a)) > 2.0
    return e > (-1.0 if back else -.62)
nuS, nvS = 72, 34
col_cache = [rng.choice(STRAW) for _ in range(nuS + 1)]
def hood_col(i, j):
    c = col_cache[i % nuS]; e = -math.pi / 2 + math.pi * j / nvS
    return shade(c, .82 + .18 * max(0, math.sin(e)))
hood.grid(lambda i, j: hood_pt(D(2 * math.pi * i / nuS, -math.pi / 2 + math.pi * j / nvS)), hood_col, nuS, nvS,
          keep=lambda i, j: hood_keep(2 * math.pi * (i + .5) / nuS, -math.pi / 2 + math.pi * (j + .5) / nvS))
# 顔の穴のふち（わらを巻いた太いへり）
u = FD.cross(V((0, 0, 1))).normalized(); w = u.cross(FD).normalized()
# 円の下側で切れるので、上側だけの弧にする（始まりが途中なら並べ直す）
pts = []
for k in range(145):
    t = 2 * math.pi * k / 144 - math.pi / 2
    d = (FD * math.cos(OPEN) + (u * math.cos(t) + w * math.sin(t)) * math.sin(OPEN)).normalized()
    if math.asin(d.z) > -.62: pts.append(hood_pt(d, .002))
hood.tube(pts, .014, lambda k: STRAW[(k // 3) % 3 * 2 % len(STRAW)], seg=8)
# 下のふち（あごの横からうなじ）にもへり
low = []
for k in range(nuS + 1):
    a = 2 * math.pi * k / nuS
    back = abs(wrap(a)) > 2.0
    e = (-1.0 if back else -.62) + .03
    if not hood_keep(a, e): continue
    low.append((wrap(a), hood_pt(D(a, e), .002)))
low.sort(key=lambda x: x[0] if x[0] > 0 else x[0] + 2 * math.pi)
hood.tube([p for _, p in low], .013, lambda k: shade(STRAW[1], .85), seg=6)
# てっぺんの結び目と房
top = HC + V((0, 0, head_r(V((0, 0, 1))) + .036 + PEAK))
tie_z = top.z - .045
tie_r = None
for k in range(200):   # 結び目の高さでの帽子の半径
    e = math.pi / 2 - k * .005; p = hood_pt(D(0, e))
    if p.z <= tie_z: tie_r = math.hypot(p.x - HC.x, p.y - HC.y); break
ring = [V((HC.x + math.cos(t) * (tie_r + .006), HC.y + math.sin(t) * (tie_r + .006), tie_z)) for t in [2 * math.pi * k / 24 for k in range(25)]]
hood.tube(ring, .011, TIE, seg=6, caps=False)
for k in range(30):
    ph = 2 * math.pi * k / 30 + rng.uniform(-.1, .1); L = rng.uniform(.11, .16); out = rng.uniform(.55, .95)
    p0 = V((HC.x, HC.y, top.z - .03)); pts = []
    for s in range(5):
        t = s / 4
        pts.append(p0 + V((math.cos(ph) * out * L * t, math.sin(ph) * out * L * t, L * (.9 * t - .75 * t * t))))
    side = V((-math.sin(ph), math.cos(ph), 0))
    c = rng.choice(STRAW)
    hood.blade(pts, .022, .006, side, [shade(c, .85 + .15 * s / 4) for s in range(5)])

# ---------------- 胴（原点＝足もと） ----------------
body, bstraw = Mesh(), Mesh()
# わら沓（編み目の段）
for sx in (-1, 1):
    c0 = V((sx * .06, -.012, .056))
    def bootP(i, j, c0=c0):
        a = 2 * math.pi * i / 20; e = -math.pi / 2 + math.pi * j / 12; d = D(a, e)
        p = c0 + V((d.x * .05, d.y * .066, d.z * .062))
        p.z = max(p.z, .004); return p
    bstraw.grid(bootP, lambda i, j: shade(STRAW[1], .78 if j % 2 else 1.0), 20, 12)
    bstraw.tube([V((sx * .06 + math.cos(t) * .043, -.008 + math.sin(t) * .05, .105)) for t in [2 * math.pi * k / 20 for k in range(21)]], .012, STRAW[3], seg=6, caps=False)
    body.tube([V((sx * .058, 0, .1)), V((sx * .055, 0, .18))], .034, "#ece6da", seg=10)
# 着物（藍。えりは白く V の字）
def kimono_col(a, z):
    a = abs(wrap(a))
    if z > .40 and a < (z - .40) * 5.5: return COLLAR
    if a < .06 and z < .40: return shade(INDIGO, .72)          # 前の合わせ目
    return INDIGO
lathe(body, [(.0, .13), (.122, .13), (.13, .16), (.132, .22), (.125, .3), (.112, .38), (.096, .44), (.075, .48), (.05, .51), (.04, .53), (.0, .535)], kimono_col, nu=40, sy=.9)
# 帯（赤に金の細い帯締め）
lathe(body, [(.126, .245), (.134, .255), (.136, .28), (.134, .305), (.126, .315)], lambda a, z: OBI2 if abs(z - .28) < .006 else OBI, nu=40, sy=.9)
# 蓑：3 段。下ほど長く広い。前はあいている。下地の殻＋わらの束
TIERS = [  # (上の z, 上の半径, 下の z, 下の半径, 前のすきま)
    (.43, .115, .10, .262, 1.05),
    (.49, .095, .22, .238, .9),
    (.535, .062, .345, .205, .62),
]
for zt, rt, zb, rb, gap in TIERS:
    skip = lambda a, g=gap: abs(wrap(a)) < g / 2
    prof = [(rt - .006 + (rb - rt) * t ** .8 - .012 * t, zt + (zb - zt) * t + .02 * t) for t in [1 - k / 5 for k in range(6)]]
    lathe(bstraw, prof, lambda a, z: STRAW_IN, nu=48, sy=.92, skip=skip)
    n = int(2 * math.pi * rb / .017)
    for k in range(n):
        a = 2 * math.pi * (k + rng.uniform(-.3, .3)) / n
        if abs(wrap(a)) < gap / 2 + .03: continue
        zb2 = zb - rng.uniform(0, .035); rb2 = rb + rng.uniform(-.008, .012)
        pts = []
        for s in range(5):
            t = s / 4
            r = rt + (rb2 - rt) * t ** .8 + .012 * math.sin(math.pi * t)
            z = zt + (zb2 - zt) * t
            pts.append(V((math.sin(a) * r, -math.cos(a) * r * .92, z)))
        side = V((math.cos(a), math.sin(a) * .92, 0)).normalized()
        c = rng.choice(STRAW)
        bstraw.blade(pts, .03, .008, side, [shade(c, .7 + .3 * s / 4) for s in range(5)])
# 首のちょう結び（赤いひも）
bc = V((0, -.088, .505))
for sx in (-1, 1):
    loop = [bc + V((sx * (.03 + .028 * math.cos(t)), -.004 * math.sin(t), .016 * math.sin(t))) for t in [2 * math.pi * k / 16 for k in range(17)]]
    body.tube(loop, .0075, CORD, seg=6, caps=False)
    tail = [bc + V((sx * .008 * s, -.006 * s, -.018 * s)) for s in range(5)]
    body.tube(tail, .0065, CORD, seg=6)
body.tube([bc + V((0, .004, 0)), bc + V((0, -.006, 0))], .011, CORD, seg=8)

# ---------------- 腕（原点＝肩。まっすぐ下） ----------------
arms = {}
for name, sx in (("ArmL", 1), ("ArmR", -1)):
    sh = V((sx * .15, -.035, .45)); m = Mesh()
    # 袖（つつ袖。袖口に向けて少し広がる）。袖口の内側は暗く
    prof = [(.0, -.165), (.046, -.165), (.054, -.156), (.054, -.12), (.048, -.06), (.042, -.02), (.034, .015), (.018, .035), (.0, .04)]
    m.grid(lambda i, j: sh + V((math.sin(2 * math.pi * i / 20) * prof[j][0], -math.cos(2 * math.pi * i / 20) * prof[j][0], prof[j][1])),
           lambda i, j: shade(INDIGO, .45) if j == 0 else (COLLAR if j in (1, 2) else INDIGO), 20, len(prof) - 1)
    # 手（まるい手。親指の出っぱり）
    m.grid(lambda i, j: sh + V((0, -.005, -.19)) + D(2 * math.pi * i / 16, -math.pi / 2 + math.pi * j / 12) * .04, lambda i, j: SKIN, 16, 12)
    m.grid(lambda i, j: sh + V((sx * -.022, -.028, -.175)) + D(2 * math.pi * i / 10, -math.pi / 2 + math.pi * j / 8) * .016, lambda i, j: SKIN, 10, 8)
    arms[name] = (m, sh)

# ---------------- 書き出し ----------------
def three(v): return [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]
MATS = {}
def material(name):
    if name in MATS: return MATS[name]
    mt = bpy.data.materials.new("M_" + name); mt.use_nodes = True
    bsdf = mt.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = .85
    ca = mt.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    mt.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = mt; return mt
OBJS, META = [], {"tris": {}}
def emit(name, m, origin, mat, extras=None):
    bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=1e-6)
    m.bm.transform(__import__("mathutils").Matrix.Translation(-origin))
    me = bpy.data.meshes.new(name); m.bm.to_mesh(me); m.bm.free()
    me.color_attributes.active_color_name = "Color"
    ob = bpy.data.objects.new(name, me); ob.location = origin
    bpy.context.scene.collection.objects.link(ob); me.materials.append(material(mat))
    for k, v in (extras or {}).items(): ob[k] = v
    me.calc_loop_triangles(); META["tris"][name] = len(me.loop_triangles)
    OBJS.append(ob); return ob

ZERO = V((0, 0, 0))
emit("SM_Body_Cloth", body, ZERO, "Cloth")
emit("SM_Body_Straw", bstraw, ZERO, "Straw")
emit("SM_Head_Cloth", head, N, "Cloth")
emit("SM_Head_Straw", hood, N, "Straw")
emit("SM_Head_Face", face, N, "Face", {"center": three(HC - N)})
for name, (m, sh) in arms.items():
    emit(f"SM_{name}_Cloth", m, sh, "Cloth", {"hand": three(V((0, -.012, -.235)))} if name == "ArmR" else None)

# 大きさ
zs = [ (o.matrix_world @ v.co).z for o in OBJS for v in o.data.vertices ]
META["height"] = round(max(zs), 3); META["total_tris"] = sum(META["tris"].values())
META["pivots"] = {o.name: three(o.location) for o in OBJS}
bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "fubuki_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="NAME", export_vertex_color_name="Color", export_all_vertex_colors=False,
                          export_yup=True, export_apply=True, export_extras=True, export_texcoords=False, export_normals=True)
bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
json.dump(META, open(path + ".json", "w"), ensure_ascii=False, indent=1)
print("##IMP##", json.dumps(META), os.path.getsize(path + ".glb"))
