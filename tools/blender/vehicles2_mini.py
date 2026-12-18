"""乗り物の模型 3 版目（2026-12-18、一から）：ふつうの電車・急行 5 種・航路の船。

blender -b --factory-startup --python tools/blender/vehicles2_mini.py -- --out models/vehicles2 [--preview <glb>]

- 盤の座標（three：x 右・y 上・z 前）で、コマの原点（レールの上 0.035）を 0 にして組む。レールの上は y=-0.035、レールは x=±0.13
- 列車は盤が (1.104, 1.2, 0.888) に拡大する（carScale）ので、書き出す前にその逆をかける。船は拡大が打ち消されるのでそのまま
- 車体は「断面を前後に並べた曲面」。断面は 正規化した半分の形（下のまん中→横→屋根のまん中）を、
  z ごとの 半幅 HW・下 Yb・上 Yt・丸み R（楕円へ寄せる量）で変形する。鼻はこの 4 つの関数で作る
- 面ごとの頂点色。材質（三.js 側でかけ直す）: Paint（車体の塗り）/ Band（持ち主の色。頂点色は明るさだけ）/ Glass / Light / Dark（床下・台車・機器）
- 窓・前照灯・運転席の窓は、車体の曲面のパラメータ (z, t) の上に描いた形を、法線の向きに少し浮かせた板（decal）
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[argv.index("--out") + 1] if "--out" in argv else "models/vehicles2"
PREVIEW = argv[argv.index("--preview") + 1] if "--preview" in argv else None
ONLY = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
CAR_S = (1.2 * .92, 1.2, 1.2 * .74)
RAIL = -0.035          # レールの上
GAUGE = 0.13           # レールの中心の x
GROUPS = ("Paint", "Band", "Glass", "Light", "Dark")
KUTANI = ["#1f4aa8", "#2f9e5a", "#f2c230", "#7b4bb0", "#d6453d"]   # 紺青・緑・黄・紫・赤

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

def smooth(a, b, x):   # a→b で 0→1 のなめらかな段
    if b == a: return 1.0 if x >= b else 0.0
    u = min(1, max(0, (x - a) / (b - a))); return u * u * (3 - 2 * u)

def interp(pts, x):    # 点を、行き過ぎない 3 次の曲線（pchip）でなめらかにつなぐ
    if x <= pts[0][0]: return pts[0][1]
    if x >= pts[-1][0]: return pts[-1][1]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; n = len(pts)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]; d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [d[0]] + [0.0] * (n - 2) + [d[-1]]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    for i in range(n - 1):
        if x <= xs[i + 1]:
            t = (x - xs[i]) / h[i]
            h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
            return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]

# ---------------- 部品をためる入れ物 ----------------
class Kit:
    def __init__(s):
        s.bm = {g: bmesh.new() for g in GROUPS}
        s.cols = {g: [] for g in GROUPS}
        s.cid = {g: s.bm[g].faces.layers.int.new("cid") for g in GROUPS}
        s.vcache = {}
        s.dy = 0.0   # これより後に足す物を上下にずらす（船の上の部屋）

    def v(s, g, p):
        if s.dy: p = Vector((p[0], p[1] + s.dy, p[2]))
        key = (g, round(p[0], 6), round(p[1], 6), round(p[2], 6))
        if key not in s.vcache: s.vcache[key] = s.bm[g].verts.new(p)
        return s.vcache[key]

    def face(s, g, pts, col, out=None):
        vs = []
        for p in pts:
            q = s.v(g, Vector(p))
            if not vs or vs[-1] is not q: vs.append(q)
        if len(vs) > 1 and vs[0] is vs[-1]: vs.pop()
        if len(vs) < 3 or len(set(vs)) < len(vs): return
        if out is not None:
            n = Vector()
            for a, b in zip(vs, vs[1:] + vs[:1]): n += a.co.cross(b.co)
            if n.dot(Vector(out)) < 0: vs.reverse()
        try: f = s.bm[g].faces.new(vs)
        except ValueError: return
        if col not in s.cols[g]: s.cols[g].append(col)
        f[s.cid[g]] = s.cols[g].index(col)

    def box(s, g, c, size, col, rot=None):
        c = Vector(c); hx, hy, hz = (v / 2 for v in size)
        M = rot or Matrix.Identity(3)
        P = lambda x, y, z: c + M @ Vector((x, y, z))
        for ax in range(3):
            for sg in (-1, 1):
                q = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    l = [0, 0, 0]; l[ax] = sg; l[(ax + 1) % 3] = a; l[(ax + 2) % 3] = b
                    q.append(P(l[0] * hx, l[1] * hy, l[2] * hz))
                o = [0, 0, 0]; o[ax] = sg
                s.face(g, q, col, M @ Vector(o))

    def bar(s, g, p, q, w, h, col, up=(0, 1, 0)):   # p→q に渡す細い角材
        p, q = Vector(p), Vector(q); d = q - p
        z = d.normalized(); x = Vector(up).cross(z)
        if x.length < 1e-6: x = Vector((1, 0, 0)).cross(z)
        x.normalize(); y = z.cross(x)
        M = Matrix((x, y, z)).transposed()
        s.box(g, (p + q) / 2, (w, h, d.length), col, M)

    def cyl(s, g, c, r, h, col, axis="x", n=16, cap=True, col_cap=None, r2=None):
        c = Vector(c); r2 = r if r2 is None else r2
        def P(a, t, rr):
            u, v = math.cos(a) * rr, math.sin(a) * rr
            return c + (Vector((t, u, v)) if axis == "x" else Vector((u, t, v)) if axis == "y" else Vector((u, v, t)))
        A = [2 * math.pi * k / n for k in range(n)]
        for k in range(n):
            a0, a1 = A[k], A[(k + 1) % n]; am = (a0 + a1) / 2
            o = P(am, 0, 1) - c
            s.face(g, [P(a0, -h / 2, r), P(a1, -h / 2, r), P(a1, h / 2, r2), P(a0, h / 2, r2)], col, o)
        if cap:
            ax = Vector((1, 0, 0)) if axis == "x" else Vector((0, 1, 0)) if axis == "y" else Vector((0, 0, 1))
            s.face(g, [P(a, h / 2, r2) for a in A], col_cap or col, ax)
            s.face(g, [P(a, -h / 2, r) for a in A], col_cap or col, -ax)

    def export(s, name, scale, objs):
        tris = 0
        S = Matrix.Diagonal((1 / scale[0], 1 / scale[1], 1 / scale[2], 1))
        for g in GROUPS:
            b = s.bm[g]
            if not b.faces: b.free(); continue
            b.transform(S); b.transform(TO_BLENDER)
            me = bpy.data.meshes.new(f"SM_{name}_{g}"); b.to_mesh(me); b.free()
            a = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
            ids = [v.value for v in me.attributes["cid"].data]
            for p in me.polygons:
                cc = lin(s.cols[g][ids[p.index]])
                for li in p.loop_indices: a.data[li].color = cc
            me.attributes.remove(me.attributes["cid"])
            for p in me.polygons: p.use_smooth = False
            ob = bpy.data.objects.new(f"SM_{name}_{g}", me); bpy.context.scene.collection.objects.link(ob)
            me.materials.append(material(g, name)); me.validate()
            me.calc_loop_triangles(); tris += len(me.loop_triangles)
            objs.append(ob)
        return tris

MATS = {}
def material(g, kind):
    key = g + kind
    if key in MATS: return MATS[key]
    rough, metal = {"Glass": (.12, .1), "Light": (.4, 0), "Dark": (.7, .1), "Band": (.45, 0)}.get(g, (.4, 0))
    if g == "Paint" and kind in ("kinpaku", "ryusei"): rough, metal = .3, .25
    m = bpy.data.materials.new(f"MAT_{kind}_{g}"); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough; bsdf.inputs["Metallic"].default_value = metal
    ca = m.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    m.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    if g == "Light":
        m.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = 2
    MATS[key] = m; return m

# ---------------- 断面を並べた車体 ----------------
def ell(t):
    a = -math.pi / 2 + math.pi * t
    return (math.cos(a), (1 + math.sin(a)) / 2)

class Hull:
    """prof: 正規化した半分の断面 [(x,y)]、下のまん中 (0,0) から屋根のまん中 (0,1) まで。
    HW, Yb, Yt, R は z の関数。rake(z, yn) は前後の面の傾き（z のずれ）"""
    def __init__(s, prof, HW, Yb, Yt, R=lambda z: 0, rake=None):
        s.prof, s.HW, s.Yb, s.Yt, s.R, s.rake = prof, HW, Yb, Yt, R, rake
        L = [0]
        for a, b in zip(prof, prof[1:]): L.append(L[-1] + math.dist(a, b))
        s.L = [l / L[-1] for l in L]

    def pn(s, t):   # 断面の上の t（0..1）の正規化した点
        for k in range(len(s.L) - 1):
            if t <= s.L[k + 1] or k == len(s.L) - 2:
                u = (t - s.L[k]) / max(1e-9, s.L[k + 1] - s.L[k]); a, b = s.prof[k], s.prof[k + 1]
                return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)

    def tn(s, yn):   # 横の面の上で、正規化の高さ yn にあたる t（窓の帯などを高さで決める）
        best, bt = 9, 0
        for k in range(401):
            t = k / 400; y = s.pn(t)[1]
            if s.pn(t)[0] > .3 and abs(y - yn) < best: best, bt = abs(y - yn), t
        return bt

    def P(s, z, t):
        if t > 1:   # 1 を越えたら左の側（屋根のまん中をまたぐ形を一続きに描ける）
            p = s.P(z, 2 - t); p.x = -p.x; return p
        px, py = s.pn(t); ex, ey = ell(t); r = s.R(z)
        x = px + (ex - px) * r; y = py + (ey - py) * r
        zz = z + (s.rake(z, y) if s.rake else 0)
        return Vector((s.HW(z) * x, s.Yb(z) + (s.Yt(z) - s.Yb(z)) * y, zz))

    def N(s, z, t):
        e = 1e-4
        dz = s.P(z + e, t) - s.P(z - e, t); dt = s.P(z, t + e) - s.P(z, max(0, t - e))
        n = dt.cross(dz)
        return n.normalized() if n.length > 1e-12 else Vector((0, 1, 0))

    def skin(s, kit, zs, ts, paint, ycuts=()):
        """paint(zc, tc, yc) → (群, 色)。右側を作って左に写す。ycuts の高さで面を水平に切る（喫水線をまっすぐに）"""
        V = [[s.P(z, t) for t in ts] for z in zs]
        def split(poly, y):   # 水平の面 y で、下と上の 2 つに切る
            lo, hi = [], []
            for a, b in zip(poly, poly[1:] + poly[:1]):
                (lo if a.y < y else hi).append(a)
                if (a.y < y) != (b.y < y):
                    m = a.lerp(b, (y - a.y) / (b.y - a.y)); lo.append(m); hi.append(m.copy())
            return [p for p in (lo, hi) if len(p) >= 3]
        for i in range(len(zs) - 1):
            for j in range(len(ts) - 1):
                pieces = [[V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]]]
                for y in ycuts: pieces = [r for q in pieces for r in split(q, y)]
                for q in pieces:
                    c = sum(q, Vector()) / len(q)
                    g, col = paint((zs[i] + zs[i + 1]) / 2, (ts[j] + ts[j + 1]) / 2, c.y)
                    kit.face(g, q, col)
                    kit.face(g, [Vector((-p.x, p.y, p.z)) for p in reversed(q)], col)
        return V

    def cap(s, kit, z, ts, xs, paint, out):
        """端の面：断面の行ごとの帯を、x の区切り xs（右側の正の値）で切る。paint(x, y) → (群, 色)"""
        R = [s.P(z, t) for t in ts]
        cuts = sorted(set([0.0] + [x for x in xs if x > 0] + [-x for x in xs if x > 0]), reverse=True)
        for j in range(len(ts) - 1):
            a, b = R[j], R[j + 1]
            a2, b2 = Vector((-a.x, a.y, a.z)), Vector((-b.x, b.y, b.z))
            def on(p, p2, x):   # p→p2 の上で x のところ
                if abs(p.x - p2.x) < 1e-9: return p.copy()
                u = min(1, max(0, (p.x - x) / (p.x - p2.x))); return p.lerp(p2, u)
            pts = [x for x in cuts if x < max(a.x, b.x) - 1e-6 and x > -max(a.x, b.x) + 1e-6]
            xs_ = [max(a.x, b.x)] + pts + [-max(a.x, b.x)]
            for x0, x1 in zip(xs_, xs_[1:]):
                q = [on(a, a2, x0), on(a, a2, x1), on(b, b2, x1), on(b, b2, x0)]
                c = sum(q, Vector()) / 4
                g, col = paint(c.x, c.y)
                kit.face(g, q, col, out)

    def decal(s, kit, g, col, zc, tc, dz, dt, h=.0025, bulge=0.0, n=4, segs=28, ex=2.5, mirror=True, rings=3):
        """曲面の (zc, tc) を中心に、(dz, dt) の超楕円を法線の向きに h 浮かせて貼る。bulge で中をふくらませる"""
        def pt(r, a):
            ca, sa = math.cos(a), math.sin(a)
            k = (abs(ca) ** ex + abs(sa) ** ex) ** (-1 / ex)
            z = zc + dz * r * k * ca; t = min(2.0, max(0.0, tc + dt * r * k * sa))
            p = s.P(z, t) + s.N(z, t) * (h + bulge * (1 - r * r)); return p
        A = [2 * math.pi * k / segs for k in range(segs)]
        Rs = [k / rings for k in range(1, rings + 1)]
        ctr = pt(0, 0); nrm = s.N(zc, tc)
        for side in ((1, -1) if mirror else (1,)):
            m = lambda p: Vector((p.x * side, p.y, p.z))
            ns = Vector((nrm.x * side, nrm.y, nrm.z))
            for k in range(segs):
                a0, a1 = A[k], A[(k + 1) % segs]
                kit.face(g, [m(ctr), m(pt(Rs[0], a0)), m(pt(Rs[0], a1))], col, ns)
                for r0, r1 in zip(Rs, Rs[1:]):
                    kit.face(g, [m(pt(r0, a0)), m(pt(r1, a0)), m(pt(r1, a1)), m(pt(r0, a1))], col, ns)

def grid(*ranges):
    """(a, b, n) の区間を n 等分した点と、ばらの点を合わせて並べる"""
    out = set()
    for r in ranges:
        if isinstance(r, (int, float)): out.add(round(r, 6))
        else:
            a, b, n = r
            for k in range(n + 1): out.add(round(a + (b - a) * k / n, 6))
    return sorted(out)

# ---------------- 足まわり（台車・車輪・床下） ----------------
def bogie(kit, zc, wr=.046, wb=.105, skirt=None):
    yc = RAIL + wr
    for dzw in (-wb / 2, wb / 2):
        for sx in (-1, 1):
            kit.cyl("Dark", (sx * GAUGE, yc, zc + dzw), wr, .022, "#2a2c30", "x", 16, col_cap="#3a3d42")
        kit.box("Dark", (0, yc, zc + dzw), (2 * GAUGE - .03, .012, .012), "#26282b")   # 車軸
    for sx in (-1, 1):   # 台車の枠（車輪の外）
        kit.box("Dark", (sx * (GAUGE + .022), yc + .004, zc), (.016, .034, wb + .06), "#33363b")
        kit.box("Dark", (sx * (GAUGE + .03), yc - .004, zc), (.008, .018, .03), "#55595f")   # 軸ばね
    kit.box("Dark", (0, yc + .028, zc), (2 * GAUGE + .02, .02, .05), "#2f3236")          # まくらばり

def underfloor(kit, z0, z1, y0, y1, hw, parts):
    """床下の機器箱 parts = [(z 中心, 長さ, 幅の比, 色)]"""
    for zc, ln, wr, col in parts:
        kit.box("Dark", (0, (y0 + y1) / 2, zc), (2 * hw * wr, y1 - y0, ln), col)

def pantograph(kit, z0, ytop):
    y = ytop + .008
    kit.box("Dark", (0, y, z0), (.13, .01, .09), "#4a4e55")                       # 台わく
    for sx in (-1, 1): kit.cyl("Dark", (sx * .055, y - .006, z0), .007, .016, "#c8ccd2", "y", 8)   # がいし
    a = Vector((0, y + .006, z0 + .035)); b = Vector((0, y + .075, z0 - .03)); c = Vector((0, y + .118, z0 + .02))
    kit.bar("Dark", a, b, .02, .007, "#5a5f66")       # 下わく
    kit.bar("Dark", b, c, .012, .006, "#5a5f66")      # 上わく
    kit.bar("Dark", (-.075, c.y, c.z), (.075, c.y, c.z), .012, .008, "#3a3d42")   # すり板
    for sx in (-1, 1): kit.bar("Dark", (sx * .075, c.y, c.z), (sx * .09, c.y - .012, c.z), .008, .006, "#3a3d42")
    kit.cyl("Dark", (0, y + .012, z0 + .03), .008, .05, "#6a6f77", "x", 8)       # ばねの筒

def roof_ac(kit, zc, y, w=.15, l=.12, col="#b9bec6"):
    kit.box("Paint", (0, y + .016, zc), (w, .032, l), col)
    kit.box("Dark", (0, y + .033, zc), (w * .8, .004, l * .7), "#7d838c")        # 上のすのこ
    for sx in (-1, 1): kit.cyl("Dark", (sx * w * .22, y + .033, zc), .022, .004, "#4c5158", "y", 12)   # 扇風機

# ---------------- ふつうの電車（地方の 3 扉の近郊電車。単色の塗りが持ち主の色） ----------------
BOX_PROF = [(0, 0), (.93, 0), (.985, .02), (1, .06), (1, .74), (.985, .84), (.95, .9), (.84, .955), (.6, .99), (0, 1)]

def emu():
    k = Kit(); L = .746; zf, zr = L / 2, -L / 2
    HW = lambda z: .20; Yb = lambda z: .07; Yt = lambda z: .37
    rake = lambda z, y: (-.028 * smooth(.25, 1, y)) if z > zf - 1e-6 else 0
    H = Hull(BOX_PROF, HW, Yb, Yt, lambda z: 0, rake)
    yS, yW = .42, .74   # 窓の下・上（正規化）
    tS, tW, tR = H.tn(yS), H.tn(yW), H.tn(.86)
    tR2 = .9
    doors = [-.235, 0.0, .235]; dw = .062
    wins = [(-.33, -.275), (-.195, -.04), (.04, .195), (.275, .33)]
    zs = grid((zr, zf, 40), *[d + s * dw / 2 for d in doors for s in (-1, 1)], *[w for p in wins for w in p])
    ts = grid((0, 1, 26), tS, tW, H.tn(.12), H.tn(.18), tR, tR2, 0.965)
    def paint(z, t, y):
        yn = (y - .07) / .30
        if t > .965: return ("Band", "#ffffff")                     # 屋根のまん中の持ち主の色（上から見てだれのかわかる）
        if t > tR2: return ("Paint", "#9aa0a8")                       # 灰色の屋根
        if t > tR: return ("Band", "#e6e6e6")                         # 肩の丸みまで塗る
        door = next((d for d in doors if abs(z - d) < dw / 2), None)
        if door is not None:
            if abs(z - door) > dw / 2 - .006 or yn < .05: return ("Band", "#8a8a8a")    # 扉のふち
            if .44 < yn < .76 and abs(z - door) < dw / 2 - .012: return ("Glass", "#1b2432")
            return ("Band", "#dcdcdc")
        if tS <= t <= tW:
            if any(a <= z <= b for a, b in wins): return ("Glass", "#1d2738")
            return ("Dark", "#1a1c20")   # 窓の帯は黒（今どきの近郊電車）
        if yn < .12: return ("Band", "#9a9a9a")    # すその影
        return ("Band", "#ffffff")
    H.skin(k, zs, ts, paint)
    # 前：上は黒い顔、窓 2 枚と貫通扉。下は持ち主の色、前照灯と尾灯
    def front(x, y):
        yn = (y - .07) / .30; ax = abs(x)
        if yn > .9: return ("Paint", "#9aa0a8")
        if .4 < yn < .86:
            if ax < .045: return ("Dark", "#22252a") if not (.5 < yn < .8 and ax < .03) else ("Glass", "#202a3a")
            if .05 < ax < .175 and .46 < yn < .84: return ("Glass", "#223047")
            return ("Dark", "#14161a")
        if ax < .045: return ("Band", "#d0d0d0")
        return ("Band", "#ffffff")
    H.cap(k, zf, ts, [.03, .045, .05, .175, .185], front, (0, 0, 1))
    H.cap(k, zr, ts, [.06], lambda x, y: ("Band", "#c8c8c8") if (y - .07) / .3 < .9 else ("Paint", "#9aa0a8"), (0, 0, -1))
    # 前のこまかい物（顔の面に沿わせる）
    fz = lambda y: zf - .028 * smooth(.25, 1, (y - .07) / .3) + .003
    for sx in (-1, 1):
        y = .07 + .30 * .3
        k.box("Light", (sx * .14, y, fz(y)), (.05, .022, .006), "#fff3c4")               # 前照灯
        k.box("Light", (sx * .09, y, fz(y)), (.022, .018, .006), "#ff4a3a")              # 尾灯
    k.box("Light", (0, .07 + .3 * .82, fz(.07 + .3 * .82) + .002), (.07, .02, .006), "#ffb648")   # 行き先
    k.box("Dark", (0, .05, zf - .01), (.36, .05, .03), "#3a3d42")                         # スカート
    k.box("Dark", (0, .035, zf + .008), (.30, .03, .02), "#2c2f34")
    k.box("Dark", (0, .045, zf + .03), (.03, .03, .03), "#55595f")                        # 連結器
    k.box("Dark", (0, .2, zr - .012), (.17, .26, .024), "#2c2e33")                        # ほろ
    for z in (-.21, .21): bogie(k, z)
    underfloor(k, -.12, .12, .03, .07, .2, [(-.08, .09, .8, "#3a3d43"), (.06, .12, .75, "#43474e")])
    roof_ac(k, .13, .37); roof_ac(k, -.04, .37, .13, .09)
    pantograph(k, -.2, .37)
    for sx in (-1, 1): k.box("Paint", (sx * .19, .366, 0), (.008, .008, L - .02), "#80868e")   # 雨どい
    return k, CAR_S

# ---------------- のと急行（赤い気動車。両はしに運転台、貫通扉、床下にエンジン） ----------------
def noto(kind="noto"):
    k = Kit(); L = .817; zf, zr = L / 2, -L / 2
    gold = kind == "kinpaku"
    prof = [(0, 0), (.92, 0), (.98, .025), (1, .07), (1, .7), (.98, .82), (.92, .9), (.75, .96), (.45, .993), (0, 1)]
    HW = lambda z: .2; Yb = lambda z: .075; Yt = lambda z: .365
    if gold:   # 観光の気動車：前を大きく傾けた展望の窓
        rake = lambda z, y: (-.07 * smooth(.3, 1, y) ** 1.3) if z > zf - 1e-6 else 0
    else:
        rake = lambda z, y: (-.012 * smooth(.4, 1, y)) if z > zf - 1e-6 else 0
    H = Hull(prof, HW, Yb, Yt, lambda z: 0, rake)
    if gold: yS, yW = .34, .80
    else: yS, yW = .44, .72
    tS, tW, tR = H.tn(yS), H.tn(yW), H.tn(.84)
    tB0, tB1 = H.tn(.27), H.tn(.33)    # 持ち主の色の帯
    tC0, tC1 = H.tn(.36), H.tn(.39)    # 細い線（のと＝白、金箔＝朱）
    doors = [-.33, .33]; dw = .058
    if gold: wins = [(-.28, -.12), (-.1, .06), (.08, .24)]
    else: wins = [(-.285, -.215), (-.2, -.13), (-.115, -.045), (-.03, .04), (.055, .125), (.14, .21), (.225, .29)]
    zs = grid((zr, zf, 44), *[d + s * dw / 2 for d in doors for s in (-1, 1)], *[w for p in wins for w in p])
    ts = grid((0, 1, 26), tS, tW, tR, tB0, tB1, tC0, tC1, .965)
    BODY = "#c9a84a" if gold else "#c42a2c"
    LOW = "#16120e" if gold else "#c42a2c"     # 金箔はすそを黒うるし
    LINE = "#c0392b" if gold else "#f4f1ea"
    ROOF = "#d8c79a" if gold else "#8e949b"
    def paint(z, t, y):
        yn = (y - .075) / .29
        if t > .965: return ("Band", "#ffffff")       # 屋根のまん中の持ち主の色
        if t > tR: return ("Paint", ROOF)
        door = next((d for d in doors if abs(z - d) < dw / 2), None)
        if door is not None:
            if abs(z - door) > dw / 2 - .005: return ("Dark", "#3a2a20" if gold else "#5a1416")
            if .46 < yn < .74 and abs(z - door) < dw / 2 - .011: return ("Glass", "#1b2432")
            return ("Paint", BODY if not gold else "#b8973e")
        if tS <= t <= tW:
            if any(a <= z <= b for a, b in wins): return ("Glass", "#2a3a52" if gold else "#1d2738")
            return ("Paint", "#121010") if gold else ("Paint", BODY)
        if tB0 <= t <= tB1: return ("Band", "#ffffff")
        if tC0 <= t <= tC1: return ("Paint", LINE)
        if yn < .27: return ("Paint", LOW)
        return ("Paint", BODY)
    H.skin(k, zs, ts, paint)
    def front(x, y):
        yn = (y - .075) / .29; ax = abs(x)
        if yn > .9: return ("Paint", ROOF)
        if gold:
            if .34 < yn < .86 and ax < .175: return ("Glass", "#2b3d58")
            if yn < .27: return ("Paint", LOW)
            if .27 < yn < .33: return ("Band", "#ffffff")
            return ("Paint", BODY)
        if ax < .05:   # 貫通扉
            if .48 < yn < .78 and ax < .035: return ("Glass", "#1b2432")
            return ("Paint", "#b0262a") if ax < .044 else ("Dark", "#3a1012")
        if .46 < yn < .8 and .06 < ax < .175: return ("Glass", "#1d2738")
        if .42 < yn < .84 and ax < .19: return ("Dark", "#1a1416")      # 窓のまわりの黒
        if .27 < yn < .33: return ("Band", "#ffffff")
        if .36 < yn < .39: return ("Paint", LINE)
        return ("Paint", BODY)
    H.cap(k, zf, ts, [.035, .044, .05, .06, .175, .19], front, (0, 0, 1))
    H.cap(k, zr, ts, [.05], lambda x, y: ("Paint", ROOF) if (y - .075) / .29 > .9 else ("Paint", BODY if (y - .075) / .29 > .27 else LOW), (0, 0, -1))
    fz = lambda y: zf + rake(zf, (y - .075) / .29) + .003
    if gold:
        for sx in (-1, 1):
            y = .075 + .29 * .2
            k.box("Light", (sx * .145, y, fz(y)), (.05, .02, .006), "#fff3c4")
            k.box("Light", (sx * .095, y, fz(y)), (.02, .016, .006), "#ff4a3a")
    else:
        for sx in (-1, 1):
            y = .075 + .29 * .88
            k.cyl("Light", (sx * .12, y, fz(y) - .002), .018, .012, "#fff3c4", "z", 14, col_cap="#fff3c4")   # 屋根の下の前照灯
            k.cyl("Dark", (sx * .12, y, fz(y) - .01), .024, .012, "#2a2a2a", "z", 14)
            y = .075 + .29 * .2
            k.box("Light", (sx * .13, y, fz(y)), (.03, .02, .006), "#ff4a3a")             # 尾灯
        k.box("Light", (0, .075 + .29 * .87, fz(.075 + .29 * .87) + .006), (.06, .018, .006), "#ffffff")   # 種別の表示
        for sx in (-1, 1): k.bar("Dark", (sx * .04, .1, zf + .012), (sx * .04, .3, zf + .01), .006, .006, "#c9c9c9")   # 手すり
    k.box("Dark", (0, .045, zf - .015), (.36, .05, .03), "#2b2d31")
    k.box("Dark", (0, .045, zf + .025), (.03, .03, .03), "#55595f")
    k.box("Dark", (0, .2, zr - .012), (.17, .25, .024), "#2c2e33")
    for z in (-.25, .25): bogie(k, z)
    # 床下：エンジン・変速機・燃料タンク・ラジエーター
    underfloor(k, -.15, .15, .02, .075, .2, [(-.07, .13, .72, "#3b3e44"), (.07, .08, .6, "#2f3237"), (.155, .05, .8, "#4b4f56")])
    k.cyl("Dark", (0, .045, -.17), .025, .07, "#2d3035", "z", 12)
    # 屋根：排気管・ラジエーター・冷房
    k.cyl("Dark", (.07, .39, zr + .13), .012, .06, "#2a2c30", "y", 10)
    k.cyl("Dark", (.07, .425, zr + .13), .013, .01, "#151618", "y", 10)
    roof_ac(k, .02, .365, .16, .13, "#c3c7cc" if not gold else "#e3d4a8")
    for z in (-.18, .2): k.cyl("Dark", (0, .37, z), .028, .012, "#6d727a", "y", 14)   # 換気
    for sx in (-1, 1): k.box("Paint", (sx * .19, .36, 0), (.008, .008, L - .02), "#5a5f66" if not gold else "#7a6420")
    if gold:   # 黒うるしの帯に金の細い線
        for sx in (-1, 1): k.box("Paint", (sx * .2005, .075 + .29 * .255, 0), (.002, .006, L - .02), "#e8c860")
    return k, CAR_S

# ---------------- かが特急（丸いボンネットの黄色い特急） ----------------
def kaga():
    k = Kit(); L = .817; zf, zr = L / 2, -L / 2
    prof = [(0, 0), (.9, 0), (.975, .03), (1, .08), (1, .66), (.975, .8), (.92, .89), (.76, .955), (.45, .992), (0, 1)]
    zc0 = zf - .23    # 運転台のはじまり
    def HWf(z):
        if z < zf - .14: return .2
        u = (z - (zf - .14)) / .14
        return .2 * math.sqrt(max(0, 1 - u ** 2.4)) * .9 + .2 * .1 * (1 - u)
    Ytp = [(zc0 + .02, .37), (zf - .19, .366), (zf - .115, .27), (zf - .09, .254), (zf - .05, .245), (zf - .015, .215), (zf, .16)]
    Ybp = [(zf - .15, .07), (zf - .04, .08), (zf, .12)]
    Yt = lambda z: interp(Ytp, z); Yb = lambda z: interp(Ybp, z)
    R = lambda z: .4 * smooth(zf - .16, zf - .02, z)
    H = Hull(prof, HWf, Yb, Yt, R)
    yS, yW = .46, .72
    tS, tW, tR = H.tn(yS), H.tn(yW), H.tn(.86)
    tB0, tB1 = H.tn(.25), H.tn(.31)
    tC0, tC1 = H.tn(.33), H.tn(.4)
    wins = [(zr + .05 + .056 * i, zr + .05 + .056 * i + .042) for i in range(9)]
    dz0 = zc0 - .05
    zs = grid((zr, zf - .2, 28), (zf - .2, zf, 40), dz0, dz0 - .045, *[w for p in wins for w in p])
    ts = grid((0, 1, 30), tS, tW, tR, tB0, tB1, tC0, tC1, .965)
    def paint(z, t, y):
        yb, yt = Yb(z), Yt(z); yn = (y - .07) / .30
        if t > .965 and z < zc0: return ("Band", "#ffffff")
        if t > tR and z < zc0: return ("Paint", "#9aa0a6")
        if dz0 - .045 < z < dz0:   # 運転台うしろの扉
            if abs(z - (dz0 - .0225)) > .018: return ("Paint", "#8a6a10")
            if .48 < yn < .72: return ("Glass", "#1b2432")
            return ("Paint", "#eec53a")
        if tS <= t <= tW and z < zc0:
            if any(a <= z <= b for a, b in wins): return ("Glass", "#1e2a3c")
            return ("Paint", "#8c1f22")    # 窓の帯はえんじ
        if tB0 <= t <= tB1: return ("Band", "#ffffff")
        if tC0 <= t <= tC1: return ("Paint", "#8c1f22")
        if z > zf - .16 and t > .55: return ("Paint", "#f2c731")
        return ("Paint", "#f0c22c")
    H.skin(k, zs, ts, paint)
    H.cap(k, zr, ts, [.05], lambda x, y: ("Paint", "#f0c22c"), (0, 0, -1))
    # 運転席の窓（ボンネットのうしろの傾いた面）と横の小窓
    zw = zf - .152    # 運転台の前の傾いた面のまん中
    H.decal(k, "Dark", "#3a1416", zw, 1, .034, .44, h=.002, ex=6, rings=3, mirror=False, segs=64)
    H.decal(k, "Glass", "#34496c", zw, 1, .028, .41, h=.0035, ex=6, rings=3, mirror=False, segs=64)
    for t in (.88, 1.12):   # 窓の柱
        p = H.P(zw, t); n = H.N(zw, t)
        k.box("Paint", p + n * .004, (.008, .006, .05), "#f0c22c", Matrix.Rotation(math.atan2(n.z, n.y), 3, "X"))
    H.decal(k, "Glass", "#1f2b40", zc0 + .02, tS + (tW - tS) * .5, .025, (tW - tS) * .45, h=.002, ex=4, mirror=True)
    # ボンネットの上の前照灯、鼻の左右の灯り、鼻先の飾り
    yb = Yt(zf - .06)
    k.cyl("Paint", (0, yb + .006, zf - .06), .028, .02, "#f0c22c", "y", 16)
    k.cyl("Light", (0, yb + .022, zf - .045), .016, .018, "#fff3c4", "z", 14, col_cap="#fff6d0")
    H.decal(k, "Light", "#ff5a3a", zf - .05, .2, .012, .025, h=.003, ex=3)   # 尾灯（すその左右）
    k.box("Dark", (0, .035, zf - .04), (.28, .03, .05), "#2b2d31")      # スカート
    k.box("Dark", (0, .2, zr - .012), (.17, .26, .024), "#2c2e33")
    for z in (-.27, .2): bogie(k, z)
    underfloor(k, -.17, .12, .03, .07, .2, [(-.1, .1, .75, "#3a3d43"), (.04, .12, .7, "#44484f")])
    roof_ac(k, -.2, .37, .15, .1); roof_ac(k, -.02, .37, .15, .1)
    k.cyl("Dark", (0, .372, .09), .03, .01, "#6d727a", "y", 14)
    for sx in (-1, 1): k.box("Paint", (sx * .19, .366, -.05), (.008, .008, L - .26), "#9a8a40")
    return k, CAR_S

# ---------------- 新幹線の形（白山号・九谷流星号） ----------------
def shinkansen(kind):
    k = Kit(); L = .888; zf, zr = L / 2, -L / 2
    ryu = kind == "ryusei"
    if ryu:   # 丸い筒の車体に、長くとがった鼻（低く平たく伸びる）
        prof = [(0, 0), (.82, 0), (.95, .06), (1, .2), (1, .55), (.95, .76), (.82, .9), (.55, .98), (0, 1)]
        NL = .40; R0 = .25
        HWf = lambda z: .2 if z < zf - NL else .2 * (1 - smooth(zf - NL, zf + .02, z) ** 1.05 * .93)
        Ytp = [(zf - NL, .355), (zf - NL * .55, .3), (zf - NL * .3, .22), (zf - NL * .1, .155), (zf, .115)]
        Ybp = [(zf - NL * .4, .06), (zf - NL * .1, .075), (zf, .095)]
    else:     # 箱に近い断面、長い鼻は上から見ると丸く、横から見るとなだらかに下がって先は低い
        prof = [(0, 0), (.9, 0), (.97, .04), (1, .12), (1, .58), (.97, .76), (.88, .88), (.66, .965), (.35, .995), (0, 1)]
        NL = .31; R0 = 0
        HWf = lambda z: .21 if z < zf - NL else .21 * (1 - .62 * smooth(zf - NL, zf + .01, z) ** 1.7)
        Ytp = [(zf - NL, .355), (zf - NL * .78, .345), (zf - NL * .5, .29), (zf - NL * .22, .19), (zf, .13)]
        Ybp = [(zf - NL * .5, .06), (zf - NL * .1, .068), (zf, .09)]
    Yt = lambda z: interp(Ytp, z) if z > zf - NL else .355
    Yb = lambda z: interp(Ybp, z) if z > zf - NL * .5 else .06
    R = lambda z: R0 + (1 - R0) * .8 * smooth(zf - NL * .8, zf, z)
    H = Hull(prof, HWf, Yb, Yt, R)
    yS, yW = .52, .66
    tS, tW, tR = H.tn(yS), H.tn(yW), H.tn(.83)
    wins = [(zr + .03 + .052 * i, zr + .03 + .052 * i + .036) for i in range(int((L - NL - .1) / .052))]
    door = (zf - NL - .065, zf - NL - .025)
    zs = grid((zr, zf - NL, 28), (zf - NL, zf, 40), *door, *[w for p in wins for w in p])
    if ryu:
        lines = [(H.tn(.30 + .028 * i), H.tn(.30 + .028 * (i + 1))) for i in range(5)]
        tl = [t for p in lines for t in p]
        tI = H.tn(.3)
        ts = grid((0, 1, 34), tS, tW, tR, *tl, .965)
    else:
        tBlue, tCu0, tCu1, tO0, tO1 = H.tn(.34), H.tn(.37), H.tn(.4), H.tn(.44), H.tn(.48)
        ts = grid((0, 1, 34), tS, tW, tR, tBlue, tCu0, tCu1, tO0, tO1, .965)
    WHITE = "#ccd1d9" if ryu else "#f3f3ef"
    def paint(z, t, y):
        if t > .965 and z < zf - NL * .6: return ("Band", "#ffffff")
        if door[0] < z < door[1] and t < tW + .02:
            if abs(z - sum(door) / 2) > .015: return ("Dark", "#5c6068")
            return ("Glass", "#1b2432") if tS < t < tW else ("Paint", WHITE)
        if tS <= t <= tW and z < zf - NL:
            if any(a <= z <= b for a, b in wins): return ("Glass", "#1b2638")
            return ("Paint", "#2b3550" if ryu else "#e9e9e4")
        if ryu:
            for i, (a, b) in enumerate(lines):
                if a <= t <= b: return ("Paint", KUTANI[i])
            if t < tI: return ("Paint", "#1f2e5e")      # すそは藍
            return ("Paint", WHITE)
        if t < tBlue: return ("Paint", "#2f86c8")       # 下は空色
        if tCu0 <= t <= tCu1: return ("Paint", "#b8733e")   # 銅色の線
        if tO0 <= t <= tO1: return ("Band", "#ffffff")
        return ("Paint", WHITE)
    H.skin(k, zs, ts, paint)
    H.cap(k, zf, ts, [], lambda x, y: ("Paint", "#2f86c8" if not ryu else "#1f2e5e"), (0, 0, 1))
    H.cap(k, zr, ts, [.05], lambda x, y: ("Paint", WHITE), (0, 0, -1))
    # 運転席の窓（鼻の上）
    if ryu:
        zc = zf - NL * .58
        H.decal(k, "Dark", "#1a1d24", zc, 1, .07, .13, h=.002, ex=2.2, mirror=False, segs=36)
        H.decal(k, "Glass", "#25344e", zc, 1, .058, .1, h=.003, bulge=.012, ex=2.2, mirror=False, segs=36)   # ふくらんだ風防
        H.decal(k, "Light", "#fff3c4", zf - NL * .22, .52, .028, .045, h=.003, ex=2.5)
    else:
        zc = zf - NL * .55
        H.decal(k, "Dark", "#1a1d24", zc, 1, .07, .2, h=.002, ex=3, mirror=False, segs=40)
        H.decal(k, "Glass", "#22314a", zc + .004, 1, .058, .17, h=.0032, ex=3, mirror=False, segs=40)
        H.decal(k, "Light", "#fff3c4", zf - NL * .25, .5, .035, .03, h=.003, ex=3)        # 細い前照灯
    for z in (-.32, .13): bogie(k, z, wr=.043)
    # 台車のまわりの黒いすそ（車輪をおおう）
    for z in (-.32, .13):
        for sx in (-1, 1): k.box("Dark", (sx * .19, .06, z), (.012, .03, .17), "#2d3036")
    underfloor(k, -.2, .05, .03, .06, .2, [(-.08, .2, .85, "#3a3e45")])
    k.box("Dark", (0, .2, zr - .012), (.18, .25, .024), "#2c2e33")
    if not ryu:
        pantograph(k, -.12, .355)
        k.box("Paint", (0, .37, -.12), (.03, .03, .16), WHITE)   # パンタグラフの横のカバー（低い）
    else:
        # 流星：屋根のパンタは T 字の一本足（翼のような形）
        k.bar("Dark", (0, .36, -.12), (0, .45, -.12), .016, .03, "#5a5f66")
        k.bar("Dark", (-.08, .455, -.12), (.08, .455, -.12), .012, .03, "#3a3d42")
        k.box("Paint", (0, .368, -.12), (.07, .02, .09), WHITE)
    return k, CAR_S

# ---------------- 航路の船（島へ渡る旅客船。船首の操舵室、うしろに煙突） ----------------
def ship():
    k = Kit()
    zs0, zb = -.5, .46   # 船尾・船首
    hull_prof = [(0, 0), (.45, 0), (.82, .12), (.97, .3), (1, .5), (1, 1)]
    def HW(z):
        if z < -.12: return .25
        u = (z + .12) / (zb + .12); return .25 * math.sqrt(max(0, 1 - u ** 2.2)) * .97 + .008
    Ytp = [(zs0, .15), (0, .15), (.25, .17), (zb, .22)]
    Ybp = [(zs0, -.02), (-.35, -.05), (.25, -.05), (zb, .02)]
    Yt = lambda z: interp(Ytp, z); Yb = lambda z: interp(Ybp, z)
    R = lambda z: .35 * smooth(.2, zb, z)
    H = Hull(hull_prof, HW, Yb, Yt, R, rake=lambda z, y: .07 * (y - .2) * smooth(.15, zb, z))
    tB0, tB1 = H.tn(.72), H.tn(.84)     # 持ち主の色の帯は舷の反りに沿わせる（断面の行）
    zs = grid((zs0, .05, 20), (.05, zb, 40))
    ts = grid((0, .5, 40), (.5, 1, 16), tB0, tB1)
    WL = .03
    def paint(z, t, y):
        if y < WL: return ("Paint", "#a7343a")            # 船底の赤
        if y < WL + .012: return ("Paint", "#1f2226")     # 喫水の黒い線
        if tB0 <= t <= tB1: return ("Band", "#ffffff")   # 持ち主の色の帯
        if y > Yt(z) - .015: return ("Paint", "#d9dbe0")
        return ("Paint", "#f6f5f0")
    H.skin(k, zs, ts, paint, ycuts=(WL, WL + .012))
    H.cap(k, zs0, ts, [], lambda x, y: ("Paint", "#a7343a") if y < WL else ("Band", "#ffffff") if .095 < y < .12 else ("Paint", "#eeede7"), (0, 0, -1))
    # 甲板（木）
    deck = [H.P(z, 1.0) for z in grid((zs0, zb, 30))]
    for a, b in zip(deck, deck[1:]):
        k.face("Paint", [Vector((a.x - .0, a.y - .012, a.z)), Vector((-a.x, a.y - .012, a.z)), Vector((-b.x, b.y - .012, b.z)), Vector((b.x, b.y - .012, b.z))], "#9b7a55", (0, 1, 0))
    # 舷のへり（ブルワーク）
    for z0, z1 in zip(grid((zs0, zb - .01, 30)), grid((zs0, zb - .01, 30))[1:]):
        for sx in (-1, 1):
            a, b = H.P(z0, 1.0), H.P(z1, 1.0)
            k.face("Paint", [Vector((sx * a.x, a.y, a.z)), Vector((sx * b.x, b.y, b.z)), Vector((sx * b.x, b.y + .025, b.z)), Vector((sx * a.x, a.y + .025, a.z))], "#f6f5f0", (sx, 0, 0))
            k.face("Paint", [Vector((sx * (a.x - .006), a.y, a.z)), Vector((sx * (b.x - .006), b.y, b.z)), Vector((sx * (b.x - .006), b.y + .025, b.z)), Vector((sx * (a.x - .006), a.y + .025, a.z))], "#e4e3dd", (-sx, 0, 0))
    k.dy = -.05
    # 1 階の客室（角の丸い箱、窓の帯）
    rr = [(0, 0), (.95, 0), (1, .08), (1, .85), (.92, 1), (0, 1)]
    cab = Hull(rr, lambda z: .2, lambda z: .19, lambda z: .315, lambda z: 0,
               rake=lambda z, y: (-.03 * y) if z > .1 else 0)
    czs = grid((-.32, .12, 22))
    cts = grid((0, 1, 10), cab.tn(.35), cab.tn(.75))
    win1 = [(-.3 + .055 * i, -.3 + .055 * i + .04) for i in range(8)]
    czs = grid((-.32, .12, 10), *[w for p in win1 for w in p])
    def cpaint(z, t, y):
        yn = (y - .19) / .125
        if .35 < yn < .75 and any(a <= z <= b for a, b in win1): return ("Glass", "#1f2c40")
        if .35 < yn < .75: return ("Paint", "#2a3442")
        return ("Paint", "#f8f7f2")
    cab.skin(k, czs, cts, cpaint)
    cab.cap(k, .12, cts, [.06, .14], lambda x, y: ("Glass", "#1f2c40") if .35 < (y - .19) / .125 < .75 and abs(x) < .17 else ("Paint", "#f8f7f2"), (0, 0, 1))
    cab.cap(k, -.32, cts, [.05], lambda x, y: ("Glass", "#1f2c40") if .35 < (y - .19) / .125 < .7 and abs(x) < .04 else ("Paint", "#f8f7f2"), (0, 0, -1))
    k.box("Band", (0, .322, -.1), (.43, .014, .48), "#ffffff")                  # 2 階の甲板（持ち主の色の屋根）
    # 2 階：操舵室（前に傾いた窓、左右に張り出し）
    br = Hull(rr, lambda z: .15, lambda z: .33, lambda z: .425, lambda z: 0,
              rake=lambda z, y: (.025 * y) if z > .05 else 0)
    bzs = grid((-.1, .05, 6)); bts = grid((0, 1, 8), br.tn(.45), br.tn(.85))
    br.skin(k, bzs, bts, lambda z, t, y: ("Glass", "#1c2a3e") if .45 < (y - .33) / .095 < .85 and z > -.07 else ("Paint", "#f8f7f2"))
    br.cap(k, .05, bts, [.13], lambda x, y: ("Glass", "#1c2a3e") if .4 < (y - .33) / .095 < .88 and abs(x) < .13 else ("Paint", "#f8f7f2"), (0, 0, 1))
    br.cap(k, -.1, bts, [], lambda x, y: ("Paint", "#f0efea"), (0, 0, -1))
    k.box("Paint", (0, .432, -.02), (.33, .012, .2), "#e8e7e2")                 # 操舵室の屋根
    k.box("Paint", (0, .432, .085), (.3, .006, .03), "#d4d3cd")                 # ひさし
    for sx in (-1, 1): k.box("Paint", (sx * .19, .39, .02), (.08, .012, .07), "#f8f7f2")   # 張り出し（ウイング）
    # マスト・レーダー・灯
    k.bar("Dark", (0, .438, -.05), (0, .56, -.07), .012, .012, "#e8e8e8")
    k.bar("Dark", (-.06, .52, -.065), (.06, .52, -.065), .008, .008, "#e8e8e8")
    k.box("Dark", (0, .5, -.03), (.12, .008, .015), "#2a2c30")                  # レーダー
    k.box("Light", (0, .565, -.07), (.012, .012, .012), "#fff6d0")
    for sx, c in ((-1, "#e03a30"), (1, "#2fbf5a")): k.box("Light", (sx * .228, .402, .02), (.01, .012, .02), c)   # 舷灯
    # 煙突（持ち主の色、白い帯、黒い頭。少しうしろへ傾ける）
    tilt = Matrix.Rotation(-.18, 3, "X")
    fz, fy = -.24, .41
    for (y0, y1, g, c) in ((-.08, .04, "Band", "#ffffff"), (.04, .062, "Paint", "#f4f4f0"), (.062, .1, "Band", "#ffffff"), (.1, .12, "Dark", "#1a1b1e")):
        k.box(g, Vector((0, fy, fz)) + tilt @ Vector((0, (y0 + y1) / 2, -.0)), (.11, y1 - y0, .13), c, tilt)
    # 2 階の手すり
    for z0, z1 in ((-.33, .12),):
        for sx in (-1, 1): k.bar("Dark", (sx * .21, .37, z0), (sx * .21, .37, z1), .005, .005, "#eeeeee")
        k.bar("Dark", (-.21, .37, z0), (.21, .37, z0), .005, .005, "#eeeeee")
        for z in grid((z0, z1, 8)):
            for sx in (-1, 1): k.bar("Dark", (sx * .21, .325, z), (sx * .21, .37, z), .004, .004, "#eeeeee")
    # 救命いかだの筒・浮き輪・前甲板の巻き上げ機と係船柱
    for z in (-.28, -.2):
        for sx in (-1, 1): k.cyl("Paint", (sx * .17, .345, z), .018, .05, "#f2f2ee", "z", 10, col_cap="#d84a2a")
    for sx in (-1, 1): k.cyl("Paint", (sx * .201, .26, -.05), .016, .006, "#e2462e", "x", 12)
    k.dy = 0.0
    k.box("Dark", (0, .175, .25), (.08, .04, .05), "#2f6a4a")                    # 巻き上げ機
    for sx in (-1, 1): k.cyl("Dark", (sx * .07, .17, .33), .009, .03, "#2a2c30", "y", 8)   # 係船柱
    k.bar("Dark", (0, .21, zb + .005), (0, .32, zb + .03), .006, .006, "#dddddd")   # 旗ざお
    k.box("Band", (0, .3, zb + .045), (.003, .03, .045), "#ffffff")              # 持ち主の色の旗
    k.bar("Dark", (0, .16, zs0 + .01), (0, .26, zs0 - .02), .005, .005, "#dddddd")   # 船尾の旗ざお
    for sx in (-1, 1): k.box("Dark", (sx * .06, .13, zb - .02), (.02, .03, .006), "#2a2c30", Matrix.Rotation(sx * .9, 3, "Y"))   # 錨
    return k, (1, 1, 1)

KINDS = {
    "train": emu, "noto": lambda: noto("noto"), "kaga": kaga, "hakusan": lambda: shinkansen("hakusan"),
    "kinpaku": lambda: noto("kinpaku"), "ryusei": lambda: shinkansen("ryusei"), "ship": ship,
}
META = {}
for name, fn in KINDS.items():
    if ONLY and name not in ONLY: continue
    kit, scale = fn()
    objs = []
    META[name] = kit.export(name, (1, 1, 1) if PREVIEW else scale, objs)
    print("##V2##", name, META[name])
if PREVIEW:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=PREVIEW, use_selection=True, export_format="GLB", export_vertex_color="ACTIVE", export_yup=True, export_apply=True)
else:
    for name in META:
        bpy.ops.object.select_all(action="DESELECT")
        for o in bpy.context.scene.objects:
            if o.name.startswith(f"SM_{name}_"): o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"), use_selection=True, export_format="GLB", export_vertex_color="ACTIVE", export_yup=True, export_apply=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "vehicles2_mini.blend"))
    json.dump(META, open(os.path.join(OUT, "vehicles2_mini.json"), "w"), indent=1)
