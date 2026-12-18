"""駅の模型（ミニチュアのジオラマ風・試作）。board3d.js の駅の形はなぞらず一から作った。
盤の上での決まり（合わせるのはここだけ）:
  マスは 1×1、中心が原点。列車は駅ではレールの上 y=0.20 に乗る。線路はマスの中心から四方（つながっている向き）へ。
  駅舎は線路のない側のマスの外（中心から 0.66）に建ち、線路のほうを向く。大きな駅（給油駅）は屋根が金色で時計塔つき。
作り:
  base        石の台と、上一面の砂利（ホームのない所が線路の溝に見える）
  arm         線路 1 本分（中心から +x へ 0.5）：枕木 4 本とレール 2 本。つながっている向きごとに回して置く
  pside_*     線路のない向きのホーム（中心側の縁だけ線路ぎわ）
  pcorner_*   マスの四すみのホーム。線路ぎわの縁が A（z=0.19 の面）・B（x=0.19 の面）のどちらにあるかで 4 通り
              _top は上面の敷石だけ（独占すると持ち主の色に染める）、_trim は側面・笠石・白線・黄色い点字ブロック
  hall_n / hall_b      ふつうの駅舎 / 大きな駅舎（金色の屋根・時計塔）。+z が線路側、y=0 がホームの高さ（盤の 0.26）
  hall_nc / hall_bc    四方に線路がある駅の、角に建つ駅舎（ホームの上屋・駅名標などは付けない）
  駅舎の材質: Body（頂点色）/ Glass / Roof（頂点色、金色の屋根は金属）/ Light（光る）
単位は盤の座標（three.js の向き: x 右、y 上、z 手前）。書き出しの直前に Blender の向きに直す。

  blender -b --factory-startup --python tools/blender/station_mini.py -- --out models/station
"""
import math, os, random, sys
import bpy, bmesh
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/station")
os.makedirs(OUT, exist_ok=True)
random.seed(7)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

def T(x, y, z): return Matrix.Translation((x, y, z))
def R(deg, ax): return Matrix.Rotation(math.radians(deg), 4, ax)
def S(x, y, z): return Matrix.Diagonal((x, y, z, 1))
TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (x,y,z) → Blender (x,-z,y)

class B:
    """面ごとに色を持つ 1 つのメッシュ。three.js の向きで組み立てる"""
    def __init__(s):
        s.bm = bmesh.new(); s.cid = s.bm.faces.layers.int.new("cid"); s.cols = []
    def ci(s, h):
        if h not in s.cols: s.cols.append(h)
        return s.cols.index(h)
    def tag(s, faces, color):
        c = s.ci(color)
        for f in faces: f[s.cid] = c
    def box(s, c, size, color, bev=0.0, M=None, top_color=None, nobottom=True):
        """c=中心、size=(幅 x, 高さ y, 奥行き z)。M は中心まわりの回転など（中心へ動かす前にかける）"""
        m = T(*c) @ (M or Matrix.Identity(4)) @ S(*size)
        r = bmesh.ops.create_cube(s.bm, size=1.0, matrix=m)
        vs = r["verts"]; fs = list({f for v in vs for f in v.link_faces})
        s.tag(fs, color)
        if top_color:
            up = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
            for f in fs:
                f.normal_update()
                if f.normal.dot(up) > .9: f[s.cid] = s.ci(top_color)
        if nobottom:
            up = (m.to_3x3() @ Vector((0, 1, 0))).normalized()
            for f in list(fs):
                f.normal_update()
                if f.normal.dot(up) < -.9: bmesh.ops.delete(s.bm, geom=[f], context="FACES_ONLY"); fs.remove(f)
        if bev:
            es = list({e for f in fs for e in f.edges})
            res = bmesh.ops.bevel(s.bm, geom=es + vs, offset=bev, offset_type="OFFSET", segments=1, profile=.5, affect="EDGES", clamp_overlap=True)
            # 面取りでできた面は、となりの色を引きつぐ（なければ本体の色）
            for f in res["faces"]: f[s.cid] = s.ci(color)
        return fs
    def prism(s, pts, depth, M, color, bev=0.0):
        """xy 平面の多角形 pts を z 方向に depth だけ押し出し（中心 z=0）、M で動かす"""
        f0 = [s.bm.verts.new(M @ Vector((x, y, -depth / 2))) for x, y in pts]
        f1 = [s.bm.verts.new(M @ Vector((x, y, depth / 2))) for x, y in pts]
        fs = [s.bm.faces.new(f0[::-1]), s.bm.faces.new(f1)]
        n = len(pts)
        for i in range(n): fs.append(s.bm.faces.new((f0[i], f0[(i + 1) % n], f1[(i + 1) % n], f1[i])))
        bmesh.ops.recalc_face_normals(s.bm, faces=fs)
        s.tag(fs, color); return fs
    def cyl(s, c, r, h, color, seg=10, M=None, r2=None):
        """縦の円柱（c=中心）。M で寝かせる"""
        m = T(*c) @ (M or Matrix.Identity(4))
        res = bmesh.ops.create_cone(s.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=m @ R(-90, "X"))
        fs = list({f for v in res["verts"] for f in v.link_faces}); s.tag(fs, color); return fs
    def poly(s, vs, color):
        f = s.bm.faces.new([s.bm.verts.new(Vector(v)) for v in vs]); s.tag([f], color); return f
    def grid(s, x0, x1, z0, z1, y, nx, nz, colors, w=None):
        """上向きの格子の板。マスごとに colors から色を選ぶ（w: 重み）"""
        for i in range(nx):
            for j in range(nz):
                a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                c, d = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
                col = colors[(i + j) % len(colors)] if w is None else random.choices(colors, w)[0]
                s.poly([(a, y, d), (b, y, d), (b, y, c), (a, y, c)], col)

def _gravel(s, x0, x1, z0, z1, y, nx, nz, colors):
    """砂利：少しでこぼこにした細かい三角形を、1 枚ずつ違う石の色で"""
    rnd = random.Random(5); V = {}
    for i in range(nx + 1):
        for j in range(nz + 1):
            edge = i in (0, nx) or j in (0, nz)
            V[i, j] = s.bm.verts.new((x0 + (x1 - x0) * (i + (0 if edge else rnd.uniform(-.3, .3))) / nx, y + (0 if edge else rnd.uniform(0, .004)),
                                      z0 + (z1 - z0) * (j + (0 if edge else rnd.uniform(-.3, .3))) / nz))
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]
            for tri in ((a, d, c), (a, c, b)) if (i + j) % 2 else ((a, d, b), (b, d, c)):
                f = s.bm.faces.new(tri); s.tag([f], rnd.choice(colors))
B.gravel = _gravel

def to_object(name, b, mat):
    if not b.bm.faces: return None
    b.bm.transform(TO_BLENDER)   # 面の向きは作るときに外向きにしてある（開いた板があるので、ここでまとめて直さない）
    me = bpy.data.meshes.new(name); b.bm.to_mesh(me); b.bm.free()
    a = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    ids = [v.value for v in me.attributes["cid"].data]
    for p in me.polygons:
        c = lin(b.cols[ids[p.index]])
        for li in p.loop_indices: a.data[li].color = c
    me.attributes.remove(me.attributes["cid"])
    for p in me.polygons: p.use_smooth = False
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat); me.validate()
    return ob

MATS = {}
def material(name, rough, metal=0.0, emit=False):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough; bsdf.inputs["Metallic"].default_value = metal
    ca = m.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    m.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    if emit:
        m.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = 1.0
    MATS[name] = m; return m

OBJS = []
def emit(piece, groups):
    """groups: {グループ名: (B, roughness, metal, 光るか)}"""
    for g, (b, rough, metal, em) in groups.items():
        ob = to_object(f"SM_{piece}_{g}", b, material(f"M_{g}_{rough}_{metal}", rough, metal, em))
        if ob: OBJS.append(ob)

# ---------------- 色 ----------------
STONE, STONE2, CONC = "#a29b8f", "#8e877b", "#c3bdb1"
PEBBLES = ["#6f6a63", "#7d776e", "#5e5953", "#8b857b", "#695e54", "#77726a"]
WOOD, WOOD_D, WOOD_L = "#7a5638", "#5a3d29", "#946b49"
PAVE = ["#f2f0eb", "#ebe8e1", "#efece6"]
COPING, WHITE, YELLOW, YELLOW_D = "#dcd8cf", "#fbfbf7", "#f2c21b", "#d9a90e"
RAIL_SIDE, RAIL_HEAD = "#7a5c48", "#c9ccd0"
WALL, WALL_D, KOSHI, TRIM, FRAME = "#efe7d5", "#e2d8c2", "#6f5a49", "#5b4030", "#ece8df"
ROOF_N, ROOF_N2, RIDGE_N = "#9b3d2b", "#8a3526", "#5e271d"
ROOF_B, ROOF_B2, RIDGE_B = "#d6a73c", "#c8982f", "#a8781f"
CANOPY, CANOPY_D, STEEL = "#5a676d", "#4a565b", "#e4e0d8"
SIGN_BLUE, INK, GREY_D = "#2b5ea8", "#2a2b2e", "#55595f"
GLASS = "#22344c"

# ---------------- 石の台と砂利 ----------------
b = B()
b.box((0, .025, 0), (1.07, .05, 1.07), STONE, .008)
b.box((0, .105, 0), (1.03, .11, 1.03), CONC, .004, top_color=PEBBLES[0])
emit("base", {"Body": (b, .95, 0, False)})
b = B(); b.gravel(-.19, .19, -.19, .19, .1605, 11, 11, PEBBLES)
emit("center", {"Body": (b, .95, 0, False)})

# ---------------- 線路 1 本分（中心から +x へ） ----------------
b = B()
b.gravel(.19, .5, -.19, .19, .1605, 9, 11, PEBBLES)
for x in (.06, .18, .30, .42):
    b.box((x, .1675, 0), (.05, .014, .34), WOOD_D if x == .30 else WOOD, .003, nobottom=True)
for z in (-.13, .13):
    b.box((.25, .177, z), (.5, .005, .034), RAIL_SIDE, nobottom=True)        # 足
    b.box((.25, .187, z), (.5, .016, .01), RAIL_SIDE, nobottom=True)          # 腹
    b.box((.25, .1965, z), (.5, .007, .022), RAIL_SIDE, top_color=RAIL_HEAD, nobottom=True)   # 頭（上は磨かれて明るい）
emit("arm", {"Body": (b, .6, .3, False)})

# ---------------- ホーム ----------------
H0, H1 = .16, .26          # ホームの下（砂利の高さ）と上
def top_piece(name, x0, x1, z0, z1):
    b = B()
    nx, nz = max(1, round((x1 - x0) / .078)), max(1, round((z1 - z0) / .078))
    b.grid(x0, x1, z0, z1, H1, nx, nz, PAVE)
    emit(name, {"Body": (b, .8, 0, False)})

def tactile(b, x0, x1, z0, z1):
    """黄色い点字ブロック（線路ぎわの警告ブロック）。長いほうの向きにタイルを並べ、1 枚に 2×2 の点"""
    along_x = (x1 - x0) >= (z1 - z0)
    L = (x1 - x0) if along_x else (z1 - z0); wdt = (z1 - z0) if along_x else (x1 - x0)
    n = max(1, round(L / (wdt * 2))); t = L / n
    for i in range(n):
        a0 = (x0 if along_x else z0) + i * t
        cx, cz = (a0 + t / 2, (z0 + z1) / 2) if along_x else ((x0 + x1) / 2, a0 + t / 2)
        sx, sz = (t - .0025, wdt) if along_x else (wdt, t - .0025)
        b.box((cx, H1 + .002, cz), (sx, .004, sz), YELLOW if i % 2 else YELLOW_D)

def edge(b, axis, at, a0, a1):
    """線路ぎわの縁。axis='x' なら面は x=at（-x 側が線路）、'z' なら z=at（-z 側が線路）。a0..a1 は縁の長さの範囲"""
    m = (a0 + a1) / 2; L = a1 - a0
    def bx(off, y, w, h, l, col, top=None):
        if axis == "x": b.box((at + off, y, m), (w, h, l), col, top_color=top, nobottom=True)
        else: b.box((m, y, at + off), (l, h, w), col, top_color=top, nobottom=True)
    bx(.012, H1 - .006, .03, .014, L, COPING)                       # 笠石（少し線路へ張り出す）
    bx(.012, H1 + .0012, .012, .0024, L, WHITE)                     # 白線
    bx(-.004, H1 - .045, .002, .06, L, "#8f897e")                     # 縁の影になる側面
    if axis == "x": tactile(b, at + .042, at + .066, a0 + (.04 if a0 > .2 else 0), a1)
    else: tactile(b, a0, a1, at + .042, at + .066)

def trim_piece(name, x0, x1, z0, z1, edges):
    b = B()
    b.box(((x0 + x1) / 2, (H0 + H1 - .004) / 2, (z0 + z1) / 2), (x1 - x0, H1 - .004 - H0, z1 - z0), CONC, .003, top_color=PAVE[1])
    for e in edges: edge(b, *e)
    emit(name, {"Body": (b, .75, 0, False)})

top_piece("pside_top", .19, .5, -.19, .19)
trim_piece("pside_trim", .19, .5, -.19, .19, [("x", .19, -.19, .19)])
top_piece("pcorner_top", .19, .5, .19, .5)
for tag, es in (("0", []), ("A", [("z", .19, .19, .5)]), ("B", [("x", .19, .19, .5)]), ("AB", [("z", .19, .19, .5), ("x", .19, .19, .5)])):
    if tag == "AB": es = [("z", .19, .19, .5), ("x", .19, .23, .5)]   # 角で重ならないように
    trim_piece(f"pcorner{tag}_trim", .19, .5, .19, .5, es)

# ---------------- 駅舎 ----------------
def glyphs(b, cx, cy, z, w, h, n, col, nz=1):
    """看板の字（遠目に漢字に見える短い線の組）。z は板の表、nz は表の向き（+1 で +z 向き）"""
    cw = w / n
    for i in range(n):
        x = cx - w / 2 + cw * (i + .5)
        strokes = [(0, .3, .8, .12), (0, -.05, .7, .12), (0, -.35, .85, .12), (-.1, 0, .12, .8), (.2, 0, .12, .75)]
        for sx, sy, sw, sh in random.sample(strokes, 3):
            b.box((x + sx * cw * .5, cy + sy * h * .5, z + nz * .0012), (sw * cw * .75, sh * h, .0024), col)

def sign_board(b, cx, cy, z, w, h, nz, n=3, band=SIGN_BLUE):
    """駅名の看板（白い板・下に色の帯・字）。z は壁の面"""
    t = .008
    b.box((cx, cy, z + nz * t / 2), (w + .008, h + .008, t), GREY_D, .002)
    b.box((cx, cy, z + nz * (t + .001)), (w, h, .002), WHITE)
    b.box((cx, cy - h * .36, z + nz * (t + .0022)), (w, h * .22, .0016), band)
    glyphs(b, cx, cy + h * .1, z + nz * (t + .002), w * .7, h * .5, n, INK, nz)

def window(b, glass, cx, cy, z, w, h, nz, col=FRAME, mull=True):
    """壁の窓：枠・ガラス・まん中の桟・下の水切り。z は壁の面"""
    f = .007
    for dx, dy, sw, sh in ((0, h / 2, w + f, f), (0, -h / 2, w + f, f), (-w / 2, 0, f, h), (w / 2, 0, f, h)):
        b.box((cx + dx, cy + dy, z + nz * .004), (sw, sh, .008), col)
    if mull: b.box((cx, cy, z + nz * .004), (f * .7, h, .006), col)
    b.box((cx, cy - h / 2 - .007, z + nz * .007), (w + .016, .006, .014), col)
    glass.box((cx, cy, z + nz * .001), (w, h, .004), GLASS)

def gable_roof(rb, b, W, D, y0, pitch, oh_x, oh_z, cz, col1, col2, ridge, rows=9, fascia=WHITE, gable_wall=WALL):
    """切妻屋根（棟は x 方向）。瓦の段を 1 段ずつ傾けた板で並べる。y0 は軒桁の高さ（壁の上）"""
    half = D / 2 + oh_z; run = half; rise = math.tan(math.radians(pitch)) * D / 2
    ytop = y0 + rise; L = math.hypot(half, math.tan(math.radians(pitch)) * half)
    Wr = W + 2 * oh_x
    for sgn in (-1, 1):
        ang = sgn * pitch       # +z 側の面は手前へ下がる
        for i in range(rows):
            t0, t1 = i / rows, (i + 1.15) / rows
            tm = (t0 + min(t1, 1)) / 2
            d = sgn * half * tm; y = ytop - math.tan(math.radians(pitch)) * half * tm
            rb.box((0, y + .006, cz + d), (Wr, .012, L * (min(t1, 1) - t0)), col1 if i % 2 else col2, M=R(ang, "X"))
        # 破風板（白い縁）を妻の両はしに
        for sx in (-1, 1):
            b.box((sx * (Wr / 2 + .003), ytop - rise * .5 - .004 - (math.tan(math.radians(pitch)) * oh_z) * .5, cz + sgn * half / 2), (.008, .022, L), fascia, M=R(ang, "X"))
        b.box((0, y0 - math.tan(math.radians(pitch)) * oh_z - .006, cz + sgn * (half - .004)), (Wr, .016, .008), fascia)   # 鼻隠し
    rb.box((0, ytop + .014, cz), (Wr + .01, .022, .034), ridge, .004)                            # 棟
    for sx in (-1, 1): rb.box((sx * (Wr / 2 + .004), ytop + .018, cz), (.012, .034, .042), ridge, .003)   # 鬼瓦
    for sx in (-1, 1):   # 妻壁（三角）
        b.prism([(-D / 2, 0), (D / 2, 0), (0, rise)], .012, T(sx * (W / 2 - .006), y0, cz) @ R(90, "Y"), gable_wall)
    return ytop

def hip_roof(rb, b, W, D, y0, rise, oh, cz, col, ridge, fascia=WHITE):
    """寄棟屋根（金属の屋根。縦の継ぎ目つき）"""
    w, d = W / 2 + oh, D / 2 + oh; y = y0 - oh * rise / (D / 2); top = y0 + rise
    rl = max(.01, w - d)
    bot = [(-w, y, -d), (w, y, -d), (w, y, d), (-w, y, d)]; R0, R1 = (-rl, top, cz), (rl, top, cz)
    bot = [(x, yy, z + cz) for x, yy, z in bot]
    rb.poly([bot[3], bot[2], R1, R0], col)          # 手前
    rb.poly([bot[1], bot[0], R0, R1], col)          # 奥
    rb.poly([bot[2], bot[1], R1], col)              # 右
    rb.poly([bot[0], bot[3], R0], col)              # 左
    rb.poly([bot[0], bot[1], bot[2], bot[3]], fascia)   # 軒裏
    # 継ぎ目（手前と奥の面に、縦の細い棒）
    for sgn in (-1, 1):
        for i in range(-int(w / .045), int(w / .045) + 1):
            x = i * .045
            if abs(x) > w - .01: continue
            xr = max(-rl, min(rl, x)); zb = sgn * d
            p0 = Vector((x, y + .002, zb + cz)); p1 = Vector((xr if abs(x) <= rl else x * (rl / abs(x)) if rl > 0 else 0, top + .001, cz))
            if abs(x) > rl:   # 隅棟より外は、隅棟に当たるまで
                k = (w - abs(x)) / (w - rl) if w > rl else 0
                p1 = Vector((x, y + (top - y) * k + .001, zb * (1 - k) + cz))
            mid = (p0 + p1) / 2; L = (p1 - p0).length
            if L < .01: continue
            ang = math.degrees(math.atan2(p1.y - p0.y, abs(p1.z - p0.z)))
            rb.box(tuple(mid), (.004, .004, L), ridge, M=R(sgn * ang, "X"))
    rb.box((0, top + .006, cz), (2 * rl + .02, .012, .016), ridge)
    b.box((0, y - .008, cz), (2 * w, .016, 2 * d), fascia)
    return top

def hall(piece, big=False, corner=False):
    rnd = random.Random(11 if big else 3)
    body, glass, roofb, light = B(), B(), B(), B()
    if big: W, D, zb, zf, H = .80, .44, -.30, .14, .40
    else:   W, D, zb, zf, H = .58, .34, -.20, .14, .24
    cz = (zb + zf) / 2
    # --- 土台（盤の地面 y=-0.26 から、ホームの高さまで）。駅前は石段
    PW, Pz0, Pz1 = W + .1, zb - .1, .16
    body.box((0, -.13, (Pz0 + Pz1) / 2), (PW, .26, Pz1 - Pz0), STONE, .006, top_color=CONC)
    for i in range(4):   # 駅前へ下りる石段
        h = .26 * (i + 1) / 5
        body.box((0, -.26 + h / 2, Pz0 - .025 - .022 * (3 - i)), (.24 if not big else .32, h, .022), STONE2 if i % 2 else STONE, .002, top_color=CONC)
    # --- 壁：下は板張りの腰壁、上は漆喰。四すみの柱、腰の見切り
    body.box((0, H / 2, cz), (W, H, D), WALL)
    for z in (zb - .002, zf + .002):
        body.box((0, .04, z), (W + .004, .08, .006), KOSHI)
        for i in range(1, 4): body.box((0, .02 * i, z + (.003 if z > 0 else -.003)), (W + .004, .002, .002), WOOD_D)
    for x in (-W / 2 - .002, W / 2 + .002):
        body.box((x, .04, cz), (.006, .08, D + .004), KOSHI)
    for sx in (-1, 1):
        for z in (zb, zf):
            body.box((sx * W / 2, H / 2, z), (.018, H, .018), TRIM)
    for z in (zb - .004, zf + .004): body.box((0, .083, z), (W + .01, .008, .006), TRIM)
    if big:   # 2 階の床の帯
        for z in (zb - .004, zf + .004): body.box((0, .2, z), (W + .01, .012, .008), TRIM)
        for x in (-W / 2 - .004, W / 2 + .004): body.box((x, .2, cz), (.008, .012, D + .01), TRIM)
    # --- 駅前の側（-z）：入口のガラス戸と玄関のひさし、駅名の看板、窓
    ew = .2 if big else .15
    for i in range(4):
        x = -ew / 2 + ew * (i + .5) / 4
        glass.box((x, .068, zb - .002), (ew / 4 - .006, .13, .004), GLASS)
        body.box((x - ew / 8, .068, zb - .004), (.005, .136, .006), FRAME)
    body.box((ew / 2, .068, zb - .004), (.005, .136, .006), FRAME)
    body.box((0, .136, zb - .004), (ew + .01, .006, .006), FRAME)
    pw, pd, py = ew + .08, .09, .17 if not big else .19
    body.box((0, py, zb - pd / 2), (pw, .014, pd), WOOD_D, .002, top_color="#6b6f74")      # 玄関のひさし（平らな屋根）
    for sx in (-1, 1): body.box((sx * (pw / 2 - .012), py / 2, zb - pd + .012), (.012, py, .012), TRIM)
    sign_board(body, 0, py + .033, zb - pd + .004, pw - .02, .04, -1, 3 if not big else 4)
    for x in ([-.2, -.14, .14, .2] if not big else [-.3, -.22, .22, .3]):
        window(body, glass, x, .14 if not big else .13, zb - .001, .045, .07, -1)
    if big:
        for x in (-.3, -.2, -.1, 0, .1, .2, .3): window(body, glass, x, .3, zb - .001, .05, .07, -1)
    # --- 妻側の窓
    for sx in (-1, 1):
        for z in ((cz - .07, cz + .07) if big else (cz,)):
            gx = sx * (W / 2 + .001)
            glass.box((gx, .14 if not big else .13, z), (.004, .07, .045), GLASS)
            body.box((gx + sx * .004, .14 - .042 if not big else .13 - .042, z), (.01, .006, .055), FRAME)
            if big:
                glass.box((gx, .3, z), (.004, .07, .05), GLASS)
    # --- ホームの側（+z）：改札口（中が暗い間口と、自動改札の機械）、窓、時刻表、自販機
    gx0 = -.06 if not big else -.08
    gw = .16 if not big else .22
    body.box((gx0, .075, zf + .001), (gw, .15, .004), "#3a3631")             # 改札口の奥の暗がり
    body.box((gx0, .154, zf + .004), (gw + .012, .01, .008), TRIM)
    for sx in (-1, 1): body.box((gx0 + sx * (gw / 2 + .003), .075, zf + .004), (.008, .15, .008), TRIM)
    for i in range(3 if not big else 4):   # 自動改札（低い灰色の台、上に青い光）
        x = gx0 - gw / 2 + gw * (i + .5) / (3 if not big else 4)
        body.box((x, .03, zf + .02), (.014, .06, .05), "#c9ccd1", .002)
        light.box((x, .061, zf + .03), (.012, .002, .016), "#7fc7ff")
    body.box((gx0 + gw / 2 + .04, .12, zf + .002), (.05, .06, .004), WHITE)    # 時刻表
    for k in range(5): body.box((gx0 + gw / 2 + .04, .135 - k * .01, zf + .0045), (.04, .002, .001), "#8a8f96")
    body.box((gx0 - gw / 2 - .035, .17, zf + .003), (.03, .03, .004), "#2f3237")   # 時計（四角い）
    body.box((gx0 - gw / 2 - .035, .17, zf + .0055), (.022, .022, .001), WHITE)
    for x in ((.2,) if not big else (.2, .3)):
        window(body, glass, x, .13, zf + .001, .05, .06, 1)
    if big:
        for x in (-.3, -.2, .0, .1, .2, .3): window(body, glass, x, .3, zf + .001, .05, .07, 1)
    # --- 屋根
    if big:
        top = hip_roof(roofb, body, W, D, H, .14, .05, cz, ROOF_B, RIDGE_B)
    else:
        top = gable_roof(roofb, body, W, D, H, 27, .045, .05, cz, ROOF_N, ROOF_N2, RIDGE_N)
    # --- 大きな駅：時計塔（右はし、屋根を突きぬける）
    if big:
        tx, tz, tw = .30, cz - .02, .15
        body.box((tx, .33, tz), (tw, .66, tw), WALL)
        for sx in (-1, 1):
            for sz in (-1, 1): body.box((tx + sx * tw / 2, .33, tz + sz * tw / 2), (.016, .66, .016), TRIM)
        body.box((tx, .66, tz), (tw + .03, .02, tw + .03), TRIM, .003)          # 軒
        body.box((tx, .455, tz), (tw + .012, .012, tw + .012), TRIM)
        for ang in (0, 90, 180, 270):    # 4 面の時計
            Mr = R(ang, "Y")
            def P(x, y, z): v = Mr @ Vector((x, y, z)); return (tx + v.x, v.y, tz + v.z)
            body.cyl(P(0, .56, tw / 2 + .003), .05, .006, TRIM, 20, M=Mr @ R(90, "X"))
            light.cyl(P(0, .56, tw / 2 + .007), .042, .004, "#fff9ea", 20, M=Mr @ R(90, "X"))
            for k in range(12):
                a = math.radians(k * 30); body.box(P(math.sin(a) * .035, .56 + math.cos(a) * .035, tw / 2 + .0095), (.004, .007 if k % 3 == 0 else .004, .002), INK, M=Mr @ R(-k * 30, "Z"))
            body.box(P(.008, .56 + .012, tw / 2 + .011), (.004, .03, .002), INK, M=Mr @ R(-35, "Z"))   # 短い針
            body.box(P(-.01, .56 + .002, tw / 2 + .012), (.003, .04, .002), INK, M=Mr @ R(75, "Z"))    # 長い針
        # 塔の窓（前と後ろ）
        for nz in (1, -1):
            window(body, glass, tx, .52 - .14, tz + nz * (tw / 2 + .001), .04, .07, nz, mull=False)
        # 四角すいの屋根と、てっぺんの飾り
        r = (tw + .04) / 2 * math.sqrt(2)
        roofb.cyl((tx, .67 + .075, tz), r, .15, ROOF_B, 4, M=R(45, "Y"), r2=.004)
        roofb.cyl((tx, .67 + .17, tz), .006, .06, RIDGE_B, 6)
        roofb.cyl((tx, .67 + .205, tz), .012, .012, RIDGE_B, 8)
    if corner:
        emit(piece, {"Body": (body, .78, 0, False), "Glass": (glass, .12, .1, False), "Roof": (roofb, .35 if big else .6, .55 if big else 0, False), "Light": (light, 1, 0, True)})
        return
    # --- ホームの上屋（駅舎の前から線路ぎわの手前まで、片流れ）
    cw = W + .3 if not big else W + .26
    z0, z1 = zf, .41
    y0, y1 = (.205, .175) if not big else (.215, .185)
    if big: y0, y1 = .23, .2
    pitch = math.degrees(math.atan2(y0 - y1, z1 - z0)); Lc = math.hypot(z1 - z0, y0 - y1)
    body.box((0, (y0 + y1) / 2 + .008, (z0 + z1) / 2), (cw, .008, Lc), "#c9ccce", M=R(pitch, "X"), top_color=CANOPY, nobottom=False)
    for i in range(-int(cw / .1), int(cw / .1) + 1):   # 折板の筋
        body.box((i * .1 * .5, (y0 + y1) / 2 + .0135, (z0 + z1) / 2), (.005, .004, Lc), CANOPY_D, M=R(pitch, "X"))
    body.box((0, y1 + .002, z1 + .002), (cw + .004, .02, .008), WHITE)          # 鼻先の白い板
    body.box((0, y1 - .006, z1 - .01), (cw, .01, .012), "#9aa0a6")              # 雨どい
    nposts = 4 if not big else 5
    for i in range(nposts):
        x = -cw / 2 + .05 + (cw - .1) * i / (nposts - 1)
        body.box((x, y1 / 2, z1 - .03), (.012, y1, .012), STEEL, .001)              # 柱
        body.box((x, y1 - .004, (z0 + z1 - .03) / 2), (.008, .01, z1 - .03 - z0), STEEL)   # はり
        body.box((x, y1 - .03, z1 - .045), (.004, .05, .004), STEEL, M=R(-45, "X"))   # 方杖
    for x in (-cw * .22, cw * .22):   # 蛍光灯
        light.box((x, y1 - .016, (z0 + z1) / 2 + .03), (.07, .004, .008), "#fffbe8")
        body.box((x, y1 - .011, (z0 + z1) / 2 + .03), (.076, .006, .012), "#d9dbde")
    # 駅名標（線路のほうを向く。白い板・下に青い帯・字）
    nx = cw / 2 - .08
    body.box((nx - .05, .055, .385), (.008, .11, .008), GREY_D)
    body.box((nx + .05, .055, .385), (.008, .11, .008), GREY_D)
    sign_board(body, nx, .1, .385, .12, .045, 1, 3)
    # 吊りの案内板（上屋の下、のりば番号）
    body.box((-cw * .05, y1 - .035, .36), (.08, .022, .006), INK)
    body.box((-cw * .05, y1 - .035, .3635), (.074, .016, .001), "#f0f0ea")
    glyphs(body, -cw * .05, y1 - .035, .3635, .05, .012, 3, INK)
    for sx in (-1, 1): body.box((-cw * .05 + sx * .03, y1 - .014, .36), (.002, .02, .002), GREY_D)
    # ベンチ（青い座面）2 台、ごみ箱、自販機
    for bx in (-cw * .3, cw * .12):
        for dx in (-.03, .03): body.box((bx + dx, .012, .3), (.006, .024, .03), GREY_D)
        body.box((bx, .027, .3), (.09, .008, .032), "#2f6db3", .002)
        body.box((bx, .048, .315), (.09, .03, .006), "#2f6db3", .002)
    body.box((cw * .3, .022, .32), (.028, .044, .028), "#8d949b", .003, top_color=GREY_D)
    vx = -W / 2 - .045 if not big else -W / 2 - .05
    body.box((vx, .05, zf + .03), (.05, .1, .04), "#c7362f", .003, top_color="#a42b25")
    light.box((vx, .064, zf + .0505), (.04, .03, .002), "#f3f6ff")
    body.box((vx, .03, zf + .0505), (.034, .01, .002), "#2c2c2c")
    emit(piece, {"Body": (body, .78, 0, False), "Glass": (glass, .12, .1, False), "Roof": (roofb, .35 if big else .6, .55 if big else 0, False), "Light": (light, 1, 0, True)})

hall("hall_n"); hall("hall_nc", corner=True); hall("hall_b", big=True); hall("hall_bc", big=True, corner=True)

# ---------------- 書き出し ----------------
bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "station_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="ACTIVE", export_yup=True, export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
for o in OBJS:
    o.data.calc_loop_triangles()
    print("##ST##", o.name, len(o.data.loop_triangles))
print("##ST## size", os.path.getsize(path + ".glb"))
