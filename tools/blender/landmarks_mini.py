"""ほかの名所の模型（ミニチュアのジオラマ風・試作）。board3d.js の名所の形はなぞらず一から作った。
盤の上での決まり（合わせるのはここだけ）:
  模型は足もとの中心が原点、地面（見附島は海面）が y=0、正面（駅のほう）が +z。千枚田は扇のかなめが原点で、+z が海（下り）。
  盤の 1 単位 ≒ 18 m（家・駅舎）。名所は目印なので、1 つずつ縮尺を決めて少し大きめにした（K）。ここでは m で組み、書き出す前に縮める。
作り（実物の比率と特徴を優先）:
  castle    金沢城。石垣の上に、菱櫓（三重三階）・五十間長屋（二階・石落とし）・橋爪門続櫓（三重）。白い漆喰の壁、
            腰はなまこ壁（黒い平瓦に白い目地の斜め格子）、鉛瓦の白っぽい屋根、出格子窓、千鳥破風。前に内堀と芝。K=1/39
  pagoda    那谷寺の三重塔。奇岩の岩山の上の石の基壇に、素木（すがい）の塔、こけら葺きの茶色い屋根（反りが強い）、組物、
            二・三重の縁と高欄、相輪（九輪・水煙・宝珠）。うしろに杉、横にもみじ（葉の色は季節でかわる）。K=1/15
  senmaida  白米千枚田。海へ下る扇の斜面に、波打つ等高線の細い田が 9 段。田の面（Paddy）とあぜ・法面（Bank）は盤の季節の色。段のはしの土手と丘のうしろ（Back）は平らな地面に置くときだけ使う。盤の単位で直接組む
  mitsuke   見附島（軍艦島）。細長い船の形（舳先は陸へとがって低く、船尾の海側が高い）の珪藻土の崖（白っぽい地層の縞・波の削ったくぼみ）、上は松の森、根もとは波の削った岩だな。K=1/33
  wakura    和倉温泉の大きな旅館。高さのちがう 3 棟（20・15・11 階）の客室棟に、海向きのベランダの帯、いちばん高い棟の屋上に瓦の楼、
            前に黒瓦の入母屋の玄関棟と車寄せ。K=1/60
  rokkozaki 狼煙の禄剛埼灯台。白い石造りの太く低い塔、回廊と手すり、灯ろう（灯りのガラス）、黒いドーム、
            正面に三角の破風の入口（菊の紋）。岬の芝の上。K=1/15
材質: Body（頂点色そのまま）/ Roof（頂点色そのまま・つや）/ Glass / Light（灯り）/ Leaf（明るさだけ。色は季節で盤がかける）/
      Paddy・Bank（明るさだけ。千枚田の田とあぜ。色は盤の季節の色を写す）。冬の雪はページのシェーダーで上向きの面を白くする。

  blender -b --factory-startup --python tools/blender/landmarks_mini.py -- --out models/landmarks
"""
import json, math, os, sys, random
import bpy, bmesh
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/landmarks")
os.makedirs(OUT, exist_ok=True)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (x,y,z) → Blender (x,-z,y)
UP = Vector((0, 1, 0))
V = lambda x, y, z: Vector((x, y, z))
Ry = lambda a: Matrix.Rotation(a, 4, "Y")
T = lambda x, y, z: Matrix.Translation((x, y, z))

def shade(h, k):
    """色 h を k 倍の明るさに（sRGB のまま）"""
    h = h.lstrip("#"); c = [min(255, max(0, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(c)

class B:
    """面ごとに色を持つ 1 つのメッシュ（three.js の向き）。hint を渡すと面をその向きにそろえる"""
    def __init__(s):
        s.bm = bmesh.new(); s.cid = s.bm.faces.layers.int.new("cid"); s.cols = []
    def ci(s, h):
        if h not in s.cols: s.cols.append(h)
        return s.cols.index(h)
    def face(s, pts, color, hint=None):
        q = []
        for p in pts:
            p = Vector(p)
            if not q or (p - q[-1]).length > 1e-7: q.append(p)
        if len(q) > 2 and (q[0] - q[-1]).length < 1e-7: q.pop()
        if len(q) < 3: return None
        if hint is not None:
            n = Vector((0, 0, 0))
            for i in range(len(q)): n += q[i].cross(q[(i + 1) % len(q)])
            if n.dot(Vector(hint)) < 0: q.reverse()
        f = s.bm.faces.new([s.bm.verts.new(p) for p in q]); f[s.cid] = s.ci(color); return f
    def box(s, c, size, color, M=None, top=True, bottom=False, top_color=None, colors=None):
        """c=中心、size=(x, y, z)。M は中心まわりの回転"""
        m = Matrix.Translation(c) @ (M or Matrix.Identity(4))
        x, y, z = (v / 2 for v in size)
        P = lambda a, b, d: m @ V(a * x, b * y, d * z)
        q = [((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)),
             ((1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)), ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1))]
        for i, f in enumerate(q): s.face([P(*v) for v in f], (colors or [color] * 4)[i])
        if top: s.face([P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1)], top_color or color)
        if bottom: s.face([P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1)], color)
    def ring(s, lo, hi, color, cols=None):
        """2 つの輪（上から見て同じ回り）をつなぐ側面。外向き"""
        n = len(lo); c = sum(lo + hi, Vector((0, 0, 0))) / (2 * n)
        for i in range(n):
            j = (i + 1) % n; mid = (lo[i] + lo[j] + hi[i] + hi[j]) / 4
            s.face([lo[i], lo[j], hi[j], hi[i]], cols(i) if cols else color, hint=V(mid.x - c.x, 0, mid.z - c.z))
    def cap(s, pts, color, up=True):
        s.face(pts, color, hint=(0, 1 if up else -1, 0))
    def cyl(s, c, r0, h, color, seg=12, r1=None, top=True, bottom=False, top_color=None):
        cx, cy, cz = c; r1 = r0 if r1 is None else r1
        rg = lambda y, r: [V(cx + r * math.cos(2 * math.pi * i / seg), y, cz - r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        lo, hi = rg(cy, r0), rg(cy + h, r1)
        s.ring(lo, hi, color)
        if top and r1 > 1e-6: s.cap(hi, top_color or color)
        if bottom: s.cap(lo, color, up=False)
    def cone(s, c, r, h, color, seg=10, ycut=None):
        cx, cy, cz = c
        lo = [V(cx + r * math.cos(2 * math.pi * i / seg), cy, cz - r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
        top = V(cx, cy + h, cz)
        for i in range(seg):
            j = (i + 1) % seg; m = (lo[i] + lo[j]) / 2
            s.face([lo[i], lo[j], top], color, hint=V(m.x - cx, r / h * 2, m.z - cz))
    def blob(s, c, r, color, rng, seg=8, rows=4, amp=.18, sy=1.0, cols=None):
        """でこぼこの球（木の葉・岩）。cols を渡すと面ごとに色をえらぶ"""
        cx, cy, cz = c
        pts = []
        for j in range(rows + 1):
            ph = -math.pi / 2 + math.pi * j / rows
            row = []
            for i in range(seg):
                th = 2 * math.pi * i / seg + (j % 2) * math.pi / seg
                k = 1 + (rng.random() - .5) * amp * 2 if 0 < j < rows else 1
                row.append(V(cx + r * k * math.cos(ph) * math.cos(th), cy + r * sy * k * math.sin(ph), cz - r * k * math.cos(ph) * math.sin(th)))
            pts.append(row)
        for j in range(rows):
            for i in range(seg):
                i2 = (i + 1) % seg
                q = [pts[j][i], pts[j][i2], pts[j + 1][i2], pts[j + 1][i]]
                m = sum(q, Vector((0, 0, 0))) / 4
                s.face(q, cols(m) if cols else color, hint=m - V(cx, cy, cz))

class Face:
    """壁の一面。n＝外向き、half＝中心から面までの距離。u は面を外から見て右、v は上。M で全体を動かす"""
    def __init__(s, b, n, half, cx=0.0, cz=0.0, y0=0.0, M=None):
        s.b = b; s.n = Vector(n); s.u = UP.cross(s.n); s.c = V(cx, y0, cz) + s.n * half; s.M = M or Matrix.Identity(4)
    def P(s, u, v, off=0.0): return s.M @ (s.c + s.u * u + UP * v + s.n * off)
    def N(s): return (s.M.to_3x3() @ s.n)
    def rect(s, u0, u1, v0, v1, color, off=0.0, b=None):
        (b or s.b).face([s.P(u0, v0, off), s.P(u1, v0, off), s.P(u1, v1, off), s.P(u0, v1, off)], color, hint=s.N())
    def slab(s, u0, u1, v0, v1, dep, color, b=None, bottom=False, top=True, off=0.0, front=None):
        b = b or s.b; o1 = off + dep; n = s.N(); u = s.M.to_3x3() @ s.u
        b.face([s.P(u0, v0, o1), s.P(u1, v0, o1), s.P(u1, v1, o1), s.P(u0, v1, o1)], front or color, hint=n)
        b.face([s.P(u1, v0, off), s.P(u1, v1, off), s.P(u1, v1, o1), s.P(u1, v0, o1)], color, hint=u)
        b.face([s.P(u0, v0, off), s.P(u0, v0, o1), s.P(u0, v1, o1), s.P(u0, v1, off)], color, hint=-u)
        if top: b.face([s.P(u0, v1, off), s.P(u0, v1, o1), s.P(u1, v1, o1), s.P(u1, v1, off)], color, hint=(0, 1, 0))
        if bottom: b.face([s.P(u0, v0, off), s.P(u1, v0, off), s.P(u1, v0, o1), s.P(u0, v0, o1)], color, hint=(0, -1, 0))

def walls4(b, a, d, y0, h, color, M=None):
    F = [Face(b, (0, 0, 1), d, y0=y0, M=M), Face(b, (0, 0, -1), d, y0=y0, M=M), Face(b, (1, 0, 0), a, y0=y0, M=M), Face(b, (-1, 0, 0), a, y0=y0, M=M)]
    for f, hw in zip(F, (a, a, d, d)): f.rect(-hw, hw, 0, h, color)
    return F, (a, a, d, d)

# ---- 屋根（和風。軒の反り・軒先の厚み・軒裏つき）
def slope(b, M, W, Wt, z0, z1, y0, y1, cols, step=.5, flare=0.0, th=0.0, fascia="#3a3a3a", soffit=None, wall=None):
    """+z 向きの斜面を M で置く。軒先 (±W, y0, z0) → 上の端 (±Wt, y1, z1)。瓦は軒から上へ流れる列（cols を交互）。
    flare＝隅の反り上がり、th＝軒先の厚み、soffit＝軒裏の色（wall=(半幅, z, y) まで）"""
    n = max(2, round(2 * W / step))
    def lo(a):
        x = -W + 2 * W * a; t = abs(2 * a - 1)
        return V(x, y0 + flare * t ** 3, z0 + flare * .3 * t ** 3)
    hi = lambda a: V(-Wt + 2 * Wt * a, y1, z1)
    nrm = M.to_3x3() @ V(0, z0 - z1, y1 - y0 if abs(y1 - y0) > 1e-6 else 1).normalized()
    for k in range(n):
        a0, a1 = k / n, (k + 1) / n
        b.face([M @ lo(a0), M @ lo(a1), M @ hi(a1), M @ hi(a0)], cols[k % len(cols)], hint=nrm)
        if th > 0:
            d = V(0, th, 0)
            b.face([M @ (lo(a0) - d), M @ (lo(a1) - d), M @ lo(a1), M @ lo(a0)], fascia, hint=M.to_3x3() @ V(0, 0, 1))
    if soffit and wall:
        wa, wz, wy = wall; d = V(0, th, 0)
        b.face([M @ (lo(1) - d), M @ (lo(0) - d), M @ V(-wa, wy, wz), M @ V(wa, wy, wz)], soffit, hint=M.to_3x3() @ V(0, -1, 0))

def jroof(b, M, a, d, y0, ov, rise, kind, cols, ridge, gable="#f2efe6", flare=.0, th=.3, fascia="#3a3a3a", soffit="#5a4a3c", step=.5, f=.5, top=None):
    """壁 (±a, ±d) の上（高さ y0）に屋根。rise＝軒から棟までの高さ。kind: hip（寄棟）/ iri（入母屋）/ gable（切妻）/ pyr（宝形）/ skirt（下の重の裳の屋根。top=(半幅, 半奥行き) まで）。
    棟は x 方向（a ≥ d のとき）。M で置く"""
    A, D = a + ov, d + ov
    ye = y0 - ov * .25; yr = ye + rise
    R = [M @ Ry(k * math.pi / 2) for k in range(4)]
    kw = dict(step=step, flare=flare, th=th, fascia=fascia, soffit=soffit)
    if kind == "skirt":
        ta, td = top
        slope(b, R[0], A, ta, D, td, ye, yr, cols, wall=(a, d, y0), **kw); slope(b, R[2], A, ta, D, td, ye, yr, cols, wall=(a, d, y0), **kw)
        slope(b, R[1], D, td, A, ta, ye, yr, cols, wall=(d, a, y0), **kw); slope(b, R[3], D, td, A, ta, ye, yr, cols, wall=(d, a, y0), **kw)
        return yr
    if kind == "pyr":
        for k in range(4): slope(b, R[k], A, 0, A, 0, ye, yr, cols, wall=(a, a, y0), **kw)
        return yr
    if kind == "hip":
        r = max(A - D, 0)
        for k in (0, 2): slope(b, R[k], A, r, D, 0, ye, yr, cols, wall=(a, d, y0), **kw)
        for k in (1, 3): slope(b, R[k], D, 0, A, r, ye, yr, cols, wall=(d, a, y0), **kw)
        if r > 0: b.box((M @ V(0, yr + .12, 0)), (2 * r + .3, .35, .45), ridge, M=Matrix(M.to_3x3()).to_4x4())
        return yr
    if kind == "iri":
        y1 = ye + rise * f; a1, d1 = A - f * D, D - f * D
        for k in (0, 2):
            slope(b, R[k], A, a1, D, d1, ye, y1, cols, wall=(a, d, y0), **kw)
            slope(b, R[k], a1, a1, d1, 0, y1, yr, cols, step=step)
        for k in (1, 3):
            slope(b, R[k], D, d1, A, a1, ye, y1, cols, wall=(d, a, y0), **kw)
            b.face([R[k] @ V(-d1, y1, a1 - .05), R[k] @ V(d1, y1, a1 - .05), R[k] @ V(0, yr, a1 - .05)], gable, hint=R[k].to_3x3() @ V(0, 0, 1))
            b.face([R[k] @ V(-d1 - .1, y1, a1), R[k] @ V(d1 + .1, y1, a1), R[k] @ V(d1 + .1, y1 + .25, a1), R[k] @ V(-d1 - .1, y1 + .25, a1)], fascia, hint=R[k].to_3x3() @ V(0, 0, 1))
        b.box((M @ V(0, yr + .12, 0)), (2 * a1 + .3, .4, .5), ridge, M=Matrix(M.to_3x3()).to_4x4())
        return yr
    if kind == "gable":
        for k in (0, 2): slope(b, R[k], A, A, D, 0, ye, yr, cols, wall=(a, d, y0), **kw)
        for k in (1, 3):
            b.face([R[k] @ V(-d, y0, a), R[k] @ V(d, y0, a), R[k] @ V(0, yr - .2, a)], gable, hint=R[k].to_3x3() @ V(0, 0, 1))
        b.box((M @ V(0, yr + .12, 0)), (2 * A + .2, .4, .5), ridge, M=Matrix(M.to_3x3()).to_4x4())
        return yr

def namako(f, u0, u1, v0, v1, b, dark="#33383f", light="#eeeae0", s=.9):
    """なまこ壁：白い地に、45°に傾けた黒い平瓦（菱形にならぶ目地が白く残る）"""
    f.rect(u0, u1, v0, v1, light, .02, b)
    g = .09; h = s / 2 - g
    nu = int((u1 - u0) / s); nv = int((v1 - v0) / s * 2)
    for j in range(nv):
        v = v0 + s / 2 * (j + .5) + (v1 - v0 - s / 2 * nv) / 2
        for i in range(nu + 1):
            u = u0 + s * (i + (.5 if j % 2 else 0)) + (u1 - u0 - s * nu) / 2
            q = [(u, v - h), (u + h, v), (u, v + h), (u - h, v)]
            q = [(min(max(x, u0 + .03), u1 - .03), min(max(y, v0 + .03), v1 - .03)) for x, y in q]
            b.face([f.P(x, y, .05) for x, y in q], dark, hint=f.N())

def grid_wall(b, p0, p1, p2, p3, nu, nv, pick, hint, bond=True):
    """4 隅 (左下・右下・右上・左上) の面を石積みのます目に。pick(i, j) が色"""
    L = lambda a, c, t: a + (c - a) * t
    for j in range(nv):
        v0, v1 = j / nv, (j + 1) / nv
        cuts = [0.0] + [(i + (.5 if bond and j % 2 else 0)) / nu for i in range(1, nu + (1 if bond and j % 2 else 0))] + [1.0]
        cuts = sorted(set(min(1.0, c) for c in cuts))
        for i in range(len(cuts) - 1):
            u0, u1 = cuts[i], cuts[i + 1]
            P = lambda u, v: L(L(p0, p1, u), L(p3, p2, u), v)
            b.face([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)], pick(i, j), hint=hint)

# ================= 金沢城 =================
PLASTER = "#f3f0e7"; LEAD = ["#b9c2be", "#a9b3af"]; LEAD_R = "#c9d0cc"; WOODK = "#3b3430"; SOFF = "#e9e5da"

def castle():
    body, roof, glass = B(), B(), B()
    rng = random.Random(3)
    STONE = ["#a39a8a", "#968c7c", "#b0a796", "#8c8374", "#a89c86", "#9b9282"]   # 戸室石（少し赤み・黄み）
    def stone_base(x0, x1, z0, z1, y0, h, bat):
        """石垣：上ですぼまる台形の台。ます目の石積み"""
        lo = [V(x0, y0, z1), V(x1, y0, z1), V(x1, y0, z0), V(x0, y0, z0)]
        hi = [V(x0 + bat, y0 + h, z1 - bat), V(x1 - bat, y0 + h, z1 - bat), V(x1 - bat, y0 + h, z0 + bat), V(x0 + bat, y0 + h, z0 + bat)]
        for i in range(4):
            j = (i + 1) % 4; L = (lo[j] - lo[i]).length
            m = (lo[i] + lo[j]) / 2; c = V((x0 + x1) / 2, 0, (z0 + z1) / 2)
            grid_wall(body, lo[i], lo[j], hi[j], hi[i], max(2, round(L / 1.6)), max(2, round(h / .9)), lambda a, b_: rng.choice(STONE), V(m.x - c.x, 0, m.z - c.z))
        body.cap(hi, "#8f8a7c")
    # 地面：芝と内堀
    body.box((0, -.6, 3), (64, 1.6, 34), "#6f8c4b", top_color="#7a9752")
    body.box((0, .25, 15), (58, .1, 6.5), "#3e6670", top=True)          # 堀の水
    body.box((0, .32, 11.6), (58, .25, .4), "#8d8676")                    # 堀の縁石
    stone_base(-30, 28, -9, 9, .2, 7, 1.6)
    stone_base(-27.5, -12.5, -6.8, 6.8, 7.2, 3.2, .9)   # 菱櫓の台（一段高い）

    def tower(cx, y0, floors, name):
        """三重の櫓。floors＝[(半幅, 半奥行き, 高さ)]。各重に屋根、いちばん上は入母屋"""
        y = y0; M0 = T(cx, 0, 0)
        for k, (a, d, h) in enumerate(floors):
            F, hw = walls4(body, a, d, y, h, PLASTER, M=M0)
            for fc, w in zip(F, hw):
                if k == 0: namako(fc, -w, w, .15, min(2.2, h * .45), body)
                elif k == 1 and name == "hishi": namako(fc, -w, w, .15, 1.2, body)
                n = max(1, round(w * 2 / 4.2)) if fc.n.z else max(1, round(w * 2 / 4.6))
                for i in range(n):   # 出格子窓（黒い格子に白い縦の桟）
                    u = -w + 2 * w * (i + .5) / n; wv = .75
                    fc.slab(u - wv, u + wv, h * .5, h * .5 + 1.2, .35, PLASTER, b=body, bottom=True, front="#2c2a28")
                    for t in range(4): fc.rect(u - wv + (t + .5) * 2 * wv / 4 - .07, u - wv + (t + .5) * 2 * wv / 4 + .07, h * .5, h * .5 + 1.2, PLASTER, .42)
                    roof.face([fc.P(u - wv - .15, h * .5 + 1.2, .3), fc.P(u + wv + .15, h * .5 + 1.2, .3), fc.P(u + wv + .15, h * .5 + 1.45, .55), fc.P(u - wv - .15, h * .5 + 1.45, .55)], LEAD[0], hint=fc.N() + UP)
            body.cap([M0 @ V(-a, y + h, d), M0 @ V(a, y + h, d), M0 @ V(a, y + h, -d), M0 @ V(-a, y + h, -d)], "#55504a")
            y += h
            if k < len(floors) - 1:
                na, nd, _ = floors[k + 1]
                yr = jroof(roof, M0, a, d, y, 1.7, 1.6, "skirt", LEAD, LEAD_R, flare=.35, th=.35, fascia=PLASTER, soffit=SOFF, top=(na, nd))
                if k == 0 and name == "hishi":   # 二重目の屋根の正面に千鳥破風
                    for sgn in (1, -1):
                        Md = M0 @ T(0, y - .4, sgn * (d + .2)) @ Ry(math.pi / 2 if sgn > 0 else -math.pi / 2)
                        jroof(roof, Md, 1.6, 2.6, .3, .5, 1.7, "gable", LEAD, LEAD_R, gable=PLASTER, th=.25, fascia=PLASTER, soffit=SOFF)
                y = yr - .1
            else:
                yr = jroof(roof, M0, a, d, y, 1.8, 3.0, "iri", LEAD, LEAD_R, gable=PLASTER, flare=.45, th=.4, fascia=PLASTER, soffit=SOFF)
                for sx in (-1, 1):   # 棟のはしの鯱（鉛瓦の色）
                    roof.box((cx + sx * (a + 1.8 - .5 * (d + 1.8)), yr + .7, 0), (.35, 1.0, .5), LEAD_R)
        return y
    tower(-20, 10.4, [(6.2, 5.6, 5.0), (4.8, 4.4, 4.0), (3.6, 3.3, 3.4)], "hishi")     # 菱櫓（台の上）
    tower(20.5, 7.2, [(5.4, 5.0, 4.6), (4.2, 3.9, 3.8), (3.2, 3.0, 3.2)], "tsuzuki")   # 橋爪門続櫓
    # 五十間長屋（二階建て、上に切妻。前に石落とし）
    a, d, y0, h = 6.3, 4.0, 7.2, 8.0
    CX, L = .65, 14.45   # 菱櫓と続櫓のあいだをつなぐ
    F = [Face(body, (0, 0, 1), d, cx=CX, cz=-.8, y0=y0), Face(body, (0, 0, -1), d, cx=CX, cz=-.8, y0=y0)]
    for fc in F:
        fc.rect(-L, L, 0, h, PLASTER)
        namako(fc, -L, L, .15, 2.3, body)
        for i in range(5):
            u = -L + 2 * L * (i + .5) / 5
            for vv in (3.1, 6.0):
                fc.slab(u - .7, u + .7, vv, vv + 1.1, .3, PLASTER, b=body, bottom=True, front="#2c2a28")
                for t in range(4): fc.rect(u - .7 + (t + .5) * .35 - .06, u - .7 + (t + .5) * .35 + .06, vv, vv + 1.1, PLASTER, .36)
        for u in (-L * .55, L * .55):   # 石落とし（壁から出っぱった袴）
            fc.slab(u - 1.3, u + 1.3, 2.3, 4.6, .9, PLASTER, b=body, bottom=True)
            roof.face([fc.P(u - 1.5, 4.6, .8), fc.P(u + 1.5, 4.6, .8), fc.P(u + 1.5, 5.1, 1.4), fc.P(u - 1.5, 5.1, 1.4)], LEAD[1], hint=fc.N() + UP)
    body.cap([V(CX - L, y0 + h, -.8 + d), V(CX + L, y0 + h, -.8 + d), V(CX + L, y0 + h, -.8 - d), V(CX - L, y0 + h, -.8 - d)], "#55504a")
    jroof(roof, T(CX, 0, -.8), L, d, y0 + h, 1.6, 3.4, "gable", LEAD, LEAD_R, gable=PLASTER, th=.35, fascia=PLASTER, soffit=SOFF)
    return body, roof, glass

# ================= 那谷寺の三重塔 =================
def pagoda():
    body, roof, leaf = B(), B(), B()
    rng = random.Random(7)
    WOODP = "#7a573a"; WOODD = "#4b3424"; SHINGLE = ["#5b4637", "#4f3d31"]; BRONZE = "#6f6a4c"; GOLDISH = "#a48a45"
    ROCK = ["#8c877c", "#7d786d", "#9a958a", "#6f6b62", "#86806f"]; MOSS = "#5f7440"
    # 奇岩の岩山（ゆがんだ台）
    rows = [(0, 7.6), (1.2, 7.2), (2.4, 6.2), (3.3, 4.8), (3.6, 3.6)]
    seg = 14; rings = []
    for y, r in rows:
        rings.append([V(r * (1 + (rng.random() - .5) * .22) * math.cos(2 * math.pi * i / seg), y + (rng.random() - .5) * .3 * (y < 3.5), -r * (1 + (rng.random() - .5) * .22) * math.sin(2 * math.pi * i / seg)) for i in range(seg)])
    for k in range(len(rings) - 1):
        body.ring(rings[k], rings[k + 1], None, cols=lambda i: MOSS if rng.random() < .28 else rng.choice(ROCK))
    body.cap([V(p.x, 3.6, p.z) for p in rings[-1]], "#8a8478")
    sk = [V(p.x * 1.02, -1.5, p.z * 1.02) for p in rings[0]]
    body.ring(sk, rings[0], ROCK[3])
    # 正面の石段
    for k in range(8):   # 岩山の上へ出っぱった石段
        z = 8.6 - k * .52; y = .3 + (k + 1) * .44
        body.box((0, (y - .6) / 2, z), (1.8, y + .6, .56), "#a8a397", top_color="#b8b3a6")
    # 石の基壇
    body.box((0, 3.6 + .35, 0), (5.2, .7, 5.2), "#a29d90", top_color="#b2ad9f")
    y = 4.3
    tiers = [(1.5, 2.6, 1.0), (1.27, 2.2, .9), (1.07, 2.0, .8)]
    for k, (a, h, ov) in enumerate(tiers):
        F, hw = walls4(body, a, a, y, h, WOODP)
        for fc in F:
            for u in (-a, -a / 3, a / 3, a):   # 柱
                fc.rect(u - .09, u + .09, 0, h, WOODD, .04)
            fc.rect(-a, a, h - .35, h - .15, WOODD, .05)       # 頭貫
            if k == 0: fc.rect(-a / 3 + .1, a / 3 - .1, 0, h * .78, "#3a2a1f", .02)   # 扉
            else: fc.rect(-a / 3 + .1, a / 3 - .1, .2, h * .7, "#3a2a1f", .02)
        if k > 0:   # 縁と高欄
            body.box((0, y - .08, 0), (2 * a + 1.0, .16, 2 * a + 1.0), WOODD)
            for sgn, axis in ((1, "z"), (-1, "z"), (1, "x"), (-1, "x")):
                cx, cz = (0, sgn * (a + .45)) if axis == "z" else (sgn * (a + .45), 0)
                sz = (2 * a + .9, .1, .1) if axis == "z" else (.1, .1, 2 * a + .9)
                body.box((cx, y + .5, cz), sz, "#5e432d")
        # 組物（軒下の段々）
        body.box((0, y + h + .15, 0), (2 * a + .5, .3, 2 * a + .5), WOODD)
        body.box((0, y + h + .45, 0), (2 * a + 1.1, .3, 2 * a + 1.1), "#5a4130", top=False)
        yr = jroof(roof, T(0, 0, 0), a + .5, a + .5, y + h + .6, ov, .8 if k < 2 else 1.1, "pyr", SHINGLE, WOODD, flare=.5, th=.35, fascia=WOODD, soffit="#4e3a2b", step=.35)
        y = y + h + .6 + (.45 if k < 2 else 0)
    # 相輪
    top = y + 1.0
    body.box((0, top + .15, 0), (.9, .3, .9), BRONZE)
    body.cyl((0, top + .3, 0), .4, .35, BRONZE, seg=10, r1=.2)
    body.cyl((0, top + .6, 0), .07, 3.2, BRONZE, seg=6)
    for i in range(9): body.cyl((0, top + 1.0 + i * .22, 0), .28 - i * .012, .08, BRONZE, seg=10, bottom=True)
    for sgn in (1, -1): body.box((sgn * .22, top + 3.3, 0), (.06, .55, .25), GOLDISH)
    body.blob((0, top + 3.9, 0), .14, GOLDISH, rng, seg=6, rows=3, amp=0)
    # うしろの杉、横のもみじ
    for x, z, h in ((-4.5, -5.8, 11), (-1.5, -7.0, 13), (2.8, -6.2, 10.5), (5.6, -4.0, 9)):
        gy = 2.2
        body.cyl((x, gy - 1, z), .25, 2.5, "#4a3a2e", seg=6, top=False)
        for t in range(4):
            leaf_c = ["#2e4a2c", "#355432"][t % 2]
            body.cone((x, gy + 1.2 + t * h * .17, z), 2.1 - t * .42, h * .32, leaf_c, seg=9)
    for x, z in ((-5.2, 2.6), (5.0, 3.2), (6.2, -1.0)):
        gy = 1.6
        body.cyl((x, gy - 1, z), .22, 2.6, "#4a3a2e", seg=6, top=False)
        for dx, dy, dz, r in ((0, 3.0, 0, 1.9), (1.0, 2.5, .6, 1.3), (-.9, 2.6, -.4, 1.4), (.2, 3.8, -.3, 1.2)):
            leaf.blob((x + dx, gy + dy, z + dz), r, "#ffffff", rng, seg=7, rows=4, amp=.2, sy=.8, cols=lambda m: rng.choice(["#ffffff", "#e0e0e0", "#cfcfcf"]))
    return body, roof, leaf

# ================= 白米千枚田（盤の単位で直接） =================
def senmaida():
    paddy, bank, body, back = B(), B(), B(), B()   # back：段のはしの土手と丘のうしろの円すい（平らな地面に置くときだけ使う。斜面では盤の起伏が代わり）
    rng = random.Random(11)
    NR = 9; H = .32; SK = -.4
    rad = lambda t, th: .34 + t * .152 + .03 * math.sin(3.1 * th + 1.7 * t) + .016 * math.sin(7.3 * th + 2.1 * t)
    span = lambda t: .78 + .035 * t
    top = lambda t: H * (1 - t / (NR - 1)) if t < NR else SK
    P = lambda r, th, y: V(r * math.sin(th), y, r * math.cos(th))
    out = lambda th: P(1, th, 0)
    for t in range(NR):
        s = span(t); y = top(t); yn = top(t + 1) if t < NR - 1 else SK
        M = 36
        ths = [-s + 2 * s * i / M for i in range(M + 1)]
        # 田の区切り（あぜ）
        cuts = [-s]; a = -s
        while True:
            a += (.12 + rng.random() * .14) / (rad(t, 0) + .07)
            if a > s - .04: break
            cuts.append(a)
        cuts.append(s)
        for c0, c1 in zip(cuts, cuts[1:]):
            tt = [c0] + [x for x in ths if c0 < x < c1] + [c1]
            k = rng.choice(["#ffffff", "#ececec", "#dedede", "#f5f5f5"])
            for x0, x1 in zip(tt, tt[1:]):
                paddy.face([P(rad(t, x0), x0, y), P(rad(t, x1), x1, y), P(rad(t + 1, x1) - .014, x1, y), P(rad(t + 1, x0) - .014, x0, y)], k, hint=(0, 1, 0))
        for c in cuts[1:-1]:   # あぜ（田と田のあいだの細い土手）
            d = V(math.cos(c), 0, -math.sin(c)) * .007
            p0, p1 = P(rad(t, c), c, y), P(rad(t + 1, c), c, y)
            bank.face([p0 - d, p1 - d, p1 + d, p0 + d], "#e8e8e8", hint=(0, 1, 0))
            bank.face([p0 - d + UP * .0, p1 - d, p1 - d + UP * .012, p0 - d + UP * .012], "#cfcfcf", hint=-d)
            bank.face([p0 + d, p1 + d, p1 + d + UP * .012, p0 + d + UP * .012], "#cfcfcf", hint=d)
            bank.face([p0 - d + UP * .012, p1 - d + UP * .012, p1 + d + UP * .012, p0 + d + UP * .012], "#ffffff", hint=(0, 1, 0))
        # 外側のあぜ（縁）と法面（つぎの段へ下りる草の斜面）
        for x0, x1 in zip(ths, ths[1:]):
            r0, r1 = rad(t + 1, x0), rad(t + 1, x1)
            bank.face([P(r0 - .014, x0, y + .012), P(r1 - .014, x1, y + .012), P(r1, x1, y + .012), P(r0, x0, y + .012)], "#ffffff", hint=(0, 1, 0))
            bank.face([P(r0 - .014, x0, y), P(r1 - .014, x1, y), P(r1 - .014, x1, y + .012), P(r0 - .014, x0, y + .012)], "#d8d8d8", hint=-out((x0 + x1) / 2))
            # 法面は少し寝かせる（下の段の内側の端まで）
            bank.face([P(r0, x0, y + .012), P(r1, x1, y + .012), P(r1 + .01, x1, yn), P(r0 + .01, x0, yn)], "#bdbdbd" if (t % 2) else "#b2b2b2", hint=out((x0 + x1) / 2))
        # 段のはし（横の土手）
        for sg in (-1, 1):
            th = sg * s; dirv = V(math.cos(th), 0, -math.sin(th)) * sg
            push = dirv * ((y - SK) * .9)
            q = [P(rad(t, th), th, y + .012), P(rad(t + 1, th) + .01, th, y + .012), P(rad(t + 1, th) + .01, th, SK) + push, P(rad(t, th), th, SK) + push]
            back.face(q, "#a9a9a9", hint=dirv + UP)
    # いちばん上の段の内側（山へつづく土手。これも back）
    s = span(0); ths = [-s + 2 * s * i / 36 for i in range(37)]
    hill = top(0) + .03
    for x0, x1 in zip(ths, ths[1:]):
        back.face([V(0, hill, 0), P(rad(0, x0), x0, top(0) + .012), P(rad(0, x1), x1, top(0) + .012)], "#c8c8c8", hint=(0, 1, 0))
    # 丘のうしろ：かなめから後ろへ、寝かせた半分の円すい（段のはしの土手とつなぐ）
    apex, Rb = V(0, hill, 0), (hill - SK) * .9
    arc = [-s - (2 * math.pi - 2 * s) * i / 16 for i in range(17)]
    for x0, x1 in zip(arc, arc[1:]):
        p0, p1 = P(Rb, x0, SK), P(Rb, x1, SK)
        back.face([apex, p0, p1], "#b4b4b4", hint=(p0 + p1) / 2 + UP * .5)
    for sg in (-1, 1):
        th = sg * s; dirv = V(math.cos(th), 0, -math.sin(th)) * sg; push = dirv * ((top(0) - SK) * .9)
        q0, q1, q2 = P(rad(0, th), th, top(0) + .012), P(rad(0, th), th, SK) + push, P(Rb, th, SK)
        back.face([apex, q0, q1], "#a9a9a9", hint=dirv + UP)
        back.face([apex, q1, q2], "#a9a9a9", hint=dirv + UP)
    return paddy, bank, body, back

# ================= 見附島 =================
def mitsuke():
    """細長い「軍艦」。幅 10 m・長さ 42 m。舳先（+z、陸側）は細くとがって低く、船尾（−z、海側）へ高くなる（頂 30 m）。
    崖の縞はその場所の高さに対する割合で積む（どこでも同じ数の地層が見える）。根もとは波の削ったくぼみと岩だな"""
    body = B(); rng = random.Random(5)
    seg, X, Z = 48, 5.0, 21.0
    def foot(i, sc=1.0, jit=.0):
        t = 2 * math.pi * i / seg; c, s = math.cos(t), -math.sin(t)          # s>0 が舳先（+z）
        x = X * math.copysign(abs(c) ** .7, c) * (1 - .88 * max(0, s) ** 1.4) * (1 - .12 * max(0, -s) ** 3)   # 舷はまっすぐ、舳先はとがる
        z = Z * s
        k = 1 + (rng.random() - .5) * jit
        return x * sc * k, z * (1 - (1 - sc) * .35) * (1 + (rng.random() - .5) * jit * .25)
    def H(z):   # 崖の上のふちの高さ（船尾が高く、舳先へ下がる）
        pts = [(-1.0, 27.5), (-.62, 30.0), (-.2, 28.5), (.3, 24.5), (.72, 20.0), (1.0, 16.5)]
        u = max(-1.0, min(1.0, z / Z))
        for (u0, h0), (u1, h1) in zip(pts, pts[1:]):
            if u <= u1:
                t = (u - u0) / (u1 - u0); t = t * t * (3 - 2 * t); return h0 + (h1 - h0) * t
        return pts[-1][1]
    # 地層（高さの割合, 横の大きさ）。いちばん下は波の削ったくぼみ（ノッチ）
    layers = [(0.0, 1.0), (.05, .9), (.11, .99), (.24, .985), (.38, .975), (.52, .965), (.66, .955), (.8, .945), (.91, .93), (1.0, .915)]
    TUFF = ["#cdbf9c", "#d9ccab", "#b8a680", "#e2d7ba", "#c6b48e", "#d6c8a5", "#bfae88", "#ded2b3", "#c9b994"]
    groove = [rng.random() < .3 for i in range(seg)]   # 縦の浸食の溝（暗い筋）
    base = [foot(i) for i in range(seg)]
    rings = []
    for li, (f, sc) in enumerate(layers):
        row = []
        for i in range(seg):
            x, z = foot(i, sc, .07 if li else 0)
            y = f * H(base[i][1]) + ((rng.random() - .5) * .6 if 0 < li < len(layers) - 1 else 0)
            row.append(V(x, max(0.0, y) if li else -.2, z))
        rings.append(row)
    for k in range(len(rings) - 1):
        col = "#8a7d66" if k == 0 else TUFF[k % len(TUFF)]   # ノッチは濡れて暗い
        body.ring(rings[k], rings[k + 1], None, cols=lambda i, col=col, k=k: col if k == 0 else (shade(col, .8) if groove[i] else shade(col, .96 + rng.random() * .06)))
    # 上の松の森（ふちが崖から少しはみ出し、まん中へ盛り上がる）
    GR = ["#3c6233", "#365a2e", "#47703a", "#2f5129", "#40693a"]
    top = rings[-1]
    lip = [V(p.x * 1.06, p.y - .4, p.z * 1.02) for p in top]
    body.ring([V(p.x, p.y - .3, p.z) for p in top], lip, None, cols=lambda i: rng.choice(GR))
    prev = lip
    for dy, sx, sz in ((1.3, .9, .97), (2.4, .62, .9), (3.0, .3, .8)):
        nxt = [V(p.x * sx * (1 + (rng.random() - .5) * .14), p.y + .4 + dy + (rng.random() - .5) * .7, p.z * sz) for p in lip]
        body.ring(prev, nxt, None, cols=lambda i: rng.choice(GR)); prev = nxt
    body.cap(prev, GR[0])
    for i in range(0, seg, 2):   # 崖のふちの松の頭
        p = lip[i]; body.blob((p.x * .96, p.y + .9, p.z * .98), 1.2 + rng.random() * .9, GR[1], rng, seg=6, rows=3, amp=.25, sy=.65, cols=lambda m: rng.choice(GR))
    for k in range(9):   # 森の上に頭を出す松
        z = Z * (-.8 + 1.4 * rng.random()); x = (rng.random() - .5) * X * .6 * (1 - .7 * max(0, z / Z))
        body.blob((x, H(z) + 3.2 + rng.random(), z), 1.6 + rng.random() * .8, GR[3], rng, seg=7, rows=3, amp=.3, sy=.55, cols=lambda m: rng.choice(GR))
    # 根もとの波の削った岩だな（船尾と舷に広く、舳先は細く）
    shelf = [V(*(lambda p: (p[0], .3, p[1]))(foot(i, 1.0, .15))) for i in range(seg)]
    shelf = [V(p.x * 1.55 + math.copysign(.8, p.x), p.y, p.z * 1.12 - (1.5 if p.z < 0 else 0)) for p in shelf]
    body.ring([V(p.x * 1.04, -1.5, p.z * 1.03) for p in shelf], shelf, "#5f584d")
    body.face(shelf, "#74695b", hint=(0, 1, 0))
    for k in range(9):   # まわりの小さな岩
        a = rng.random() * 2 * math.pi
        x, z = (X * 2.3 + 1.5) * math.cos(a), (Z * 1.25 + 1) * math.sin(a)
        body.blob((x, .1, z), .8 + rng.random() * 1.1, "#6a6256", rng, seg=6, rows=3, amp=.3, sy=.6)
    return (body,)

# ================= 和倉温泉の旅館 =================
def wakura():
    body, roof, glass = B(), B(), B()
    rng = random.Random(9)
    FH = 3.2
    def tower(cx, cz, w, d, N, wall, crown):
        a, dd = w / 2, d / 2; H = 4.5 + FH * (N - 1) + 1.2
        F, hw = walls4(body, a, dd, 0, H, wall, M=T(cx, 0, cz))
        for fc, hwid in zip(F, hw):
            if fc.n.z != 0:   # 長い面：階ごとのベランダの帯
                fc.rect(-hwid, hwid, 0, 4.5, shade(wall, .85), .03)
                fc.rect(-hwid + 1, hwid - 1, .4, 3.6, "#3d4d58", .05, glass)
                for k in range(1, N):
                    v = 4.5 + FH * (k - 1)
                    fc.slab(-hwid + .4, hwid - .4, v + .05, v + .45, 1.1, shade(wall, 1.03), b=body, bottom=True)
                    fc.rect(-hwid + .6, hwid - .6, v + 1.0, v + FH - .5, "#62798a", .05, glass)
                    fc.rect(-hwid + .4, hwid - .4, v + .45, v + 1.45, "#b9c9d2", 1.05, glass)   # ガラスの手すり
                    for u in range(int(-hwid) + 4, int(hwid) - 2, 4): fc.rect(u - .12, u + .12, v + .45, v + FH, shade(wall, .92), 1.0)
            else:   # 妻側：縦に並ぶ小窓
                for k in range(1, N):
                    v = 4.5 + FH * (k - 1)
                    for u in (-hwid * .5, hwid * .5): fc.rect(u - .8, u + .8, v + .9, v + 2.3, "#3b4b57", .05, glass)
        body.cap([V(cx - a, H, cz + dd), V(cx + a, H, cz + dd), V(cx + a, H, cz - dd), V(cx - a, H, cz - dd)], "#9c9c98")
        body.box((cx, H + .5, cz), (w + .3, 1.0, d + .3), shade(wall, .95), top=False)   # パラペット
        body.box((cx, H + .5, cz), (w - .6, .9, d - .6), "#8f918e")
        if crown:   # 屋上の瓦の楼
            body.box((cx, H + 2.2, cz), (w * .45, 3.4, d * .5), shade(wall, .97))
            jroof(roof, T(cx, 0, cz), w * .225, d * .25, H + 3.9, 1.8, 3.2, "iri", ["#353a42", "#2d3138"], "#262a30", gable="#3d3530", flare=.4, th=.35, soffit="#5b4a3c")
        else:
            for k in range(3): body.box((cx - w * .25 + k * w * .25, H + 1.6, cz - d * .1), (2.6, 2.0, 2.6), "#a3a6a8")
        return H
    tower(-24.5, -3, 24, 16, 15, "#e8dcc6", False)
    tower(1.5, 0, 28, 18, 20, "#efe6d4", True)
    tower(25, 2.2, 21, 16, 11, "#f2ede3", False)
    # 前の玄関棟（二階、黒瓦の入母屋）と車寄せ
    F, hw = walls4(body, 14, 4.5, 0, 6.5, "#efe8da", M=T(0, 0, 14))
    for fc, w in zip(F, hw):
        fc.rect(-w, w, 0, .6, "#6a5a4c", .03)
        if fc.n.z > 0:
            fc.rect(-w + 1.5, w - 1.5, .8, 3.2, "#3d4d58", .03, glass)
            for u in range(-12, 13, 2): fc.rect(u - .12, u + .12, .8, 3.2, "#4a3a2e", .05)
            fc.rect(-w + 1.5, w - 1.5, 4.0, 5.8, "#4a3a2e", .03)
    jroof(roof, T(0, 0, 14), 14, 4.5, 6.5, 1.8, 3.4, "iri", ["#353a42", "#2d3138"], "#262a30", gable="#3d3530", flare=.4, th=.35, soffit="#5b4a3c")
    body.box((0, 3.6, 21.5), (8, .5, 5.5), "#3a3631")                      # 車寄せのひさし
    for x in (-3.6, 3.6): body.box((x, 1.7, 23.6), (.5, 3.4, .5), "#3a3631")
    # 足もと：海ぞいの石畳と植え込み
    body.box((0, -.5, 6), (80, 1.1, 36), "#b7b1a3", top_color="#c3bdaf")
    for k in range(9):
        x = -36 + k * 9 + rng.random() * 2
        body.blob((x, 1.4, 22.5), 1.6, "#3f6634", rng, seg=6, rows=3, amp=.25, sy=.8)
    return body, roof, glass

# ================= 禄剛埼灯台 =================
def rokkozaki():
    body, glass, light = B(), B(), B()
    rng = random.Random(4)
    WH = "#f6f5ef"
    body.cyl((0, -1.5, 0), 7.5, 1.6, "#6f8f48", seg=20, top_color="#7a9a50")   # 岬の芝
    body.box((0, .12, 5.5), (1.6, .12, 4.5), "#c9c3b4")                          # 小道
    body.cyl((0, 0, 0), 2.7, .8, "#dedbd2", seg=16)                               # 石の台
    body.cyl((0, .8, 0), 2.25, 8.0, WH, seg=16, r1=1.9)                           # 塔（白い石造り）
    for k in range(1, 8): body.cyl((0, .8 + k * 1.0, 0), 2.25 - (2.25 - 1.9) * k / 8 + .02, .05, "#e6e4dc", seg=16, top=False)   # 石の目地
    for a in (math.pi * .75, math.pi * .25):   # 小窓
        x, z = math.cos(a) * 2.07, -math.sin(a) * 2.07
        body.box((x, 5.2, z), (.45, 1.0, .45), "#3d4248", M=Ry(a))
    body.cyl((0, 8.8, 0), 2.35, .3, "#e4e2da", seg=16, bottom=True)              # 軒の帯
    body.cyl((0, 9.1, 0), 2.75, .25, "#d7d5cd", seg=20, bottom=True)             # 回廊の床
    for i in range(20):   # 手すり
        a = 2 * math.pi * i / 20
        body.box((2.6 * math.cos(a), 9.85, -2.6 * math.sin(a)), (.08, 1.0, .08), "#2f3337")
    rr = [V(2.6 * math.cos(2 * math.pi * i / 20), 10.35, -2.6 * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    body.ring(rr, [V(p.x, p.y + .1, p.z) for p in rr], "#2f3337")
    body.ring([V(p.x * .97, p.y + .1, p.z * .97) for p in rr], [V(p.x * .97, p.y, p.z * .97) for p in rr], "#2f3337")
    body.cyl((0, 9.35, 0), 1.6, .6, WH, seg=16)                                   # 灯ろうの腰
    light.cyl((0, 9.95, 0), 1.5, 1.9, "#ffffff", seg=16, top=False)              # 灯ろうのガラス（中の灯り）
    for i in range(8):
        a = 2 * math.pi * i / 8
        body.box((1.52 * math.cos(a), 10.9, -1.52 * math.sin(a)), (.09, 1.9, .09), "#2a2d31")
    body.cyl((0, 11.85, 0), 1.75, .15, "#2a2d31", seg=16, bottom=True)
    dome = [(11.95, 1.7), (12.35, 1.55), (12.7, 1.2), (12.95, .7), (13.05, .25)]
    rgs = [[V(r * math.cos(2 * math.pi * i / 16), y, -r * math.sin(2 * math.pi * i / 16)) for i in range(16)] for y, r in dome]
    for k in range(len(rgs) - 1): body.ring(rgs[k], rgs[k + 1], "#2d3134")
    body.cap(rgs[-1], "#2d3134")
    body.blob((0, 13.35, 0), .28, "#2d3134", rng, seg=6, rows=3, amp=0)
    body.cyl((0, 13.5, 0), .04, .9, "#2d3134", seg=4)
    # 正面の入口（三角の破風、菊の紋）
    a, d, h = 1.7, 1.5, 3.2; zc = 2.2 + d - .4
    F, hw = walls4(body, a, d, .8, h, WH, M=T(0, 0, zc))
    F[0].rect(-.6, .6, 0, 2.2, "#3a4046", .03)
    F[0].rect(-a - .1, a + .1, h - .3, h, "#e7e5dd", .08)
    for sg in (-1, 1):
        body.face([V(0, .8 + h + 1.2, zc + d + .12), V(sg * (a + .3), .8 + h, zc + d + .12), V(sg * (a + .3), .8 + h, zc - d), V(0, .8 + h + 1.2, zc - d)], "#e9e7df", hint=(sg, 1.4, 0))
    body.face([V(-a - .3, .8 + h, zc + d + .12), V(a + .3, .8 + h, zc + d + .12), V(0, .8 + h + 1.2, zc + d + .12)], WH, hint=(0, 0, 1))
    body.cyl((0, .8 + h + .45, zc + d + .13), .22, .06, "#b8953c", seg=12)
    body.blob((0, .8 + h + .45, zc + d + .2), .2, "#b8953c", rng, seg=8, rows=2, amp=0, sy=.3)
    return body, glass, light

# ---------------- 書き出し ----------------
def to_object(name, b, mat, K):
    if not b.bm.faces: b.bm.free(); return None
    b.bm.transform(Matrix.Diagonal((K, K, K, 1)))
    b.bm.transform(TO_BLENDER)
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
def material(name, rough, metal=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough; bsdf.inputs["Metallic"].default_value = metal
    ca = m.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    m.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = m; return m

ROUGH = {"Body": (.82, 0), "Roof": (.4, .12), "Glass": (.15, .3), "Light": (.5, 0), "Leaf": (.85, 0), "Paddy": (.3, 0), "Bank": (.9, 0), "Back": (.9, 0)}
OBJS, META = [], {}
def emit(name, groups, parts, K):
    tris = 0; bbox = [1e9, -1e9, 1e9, -1e9, 1e9, -1e9]
    for g, b in zip(groups, parts):
        ob = to_object(f"SM_{name}_{g}", b, material(f"M_{g}", *ROUGH[g]), K)
        if not ob: continue
        OBJS.append(ob); ob.data.calc_loop_triangles(); tris += len(ob.data.loop_triangles)
        for v in ob.data.vertices:   # Blender (x, -z, y) → three
            x, y, z = v.co.x, v.co.z, -v.co.y
            bbox = [min(bbox[0], x), max(bbox[1], x), min(bbox[2], y), max(bbox[3], y), min(bbox[4], z), max(bbox[5], z)]
    META[name] = {"K": round(K, 5), "tris": tris, "box": [round(v, 3) for v in bbox]}
    print("##LM##", name, tris, META[name]["box"])

emit("castle", ("Body", "Roof", "Glass"), castle(), 1 / 39)
emit("pagoda", ("Body", "Roof", "Leaf"), pagoda(), 1 / 15)
emit("senmaida", ("Paddy", "Bank", "Body", "Back"), senmaida(), 1.0)
emit("mitsuke", ("Body",), mitsuke(), 1 / 33)
emit("wakura", ("Body", "Roof", "Glass"), wakura(), 1 / 60)
emit("rokkozaki", ("Body", "Glass", "Light"), rokkozaki(), 1 / 15)

bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "landmarks_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="ACTIVE", export_yup=True, export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
json.dump(META, open(path + ".json", "w"), ensure_ascii=False, indent=1)
print("##LM## size", os.path.getsize(path + ".glb"))
