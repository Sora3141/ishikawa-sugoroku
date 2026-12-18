"""町の家・ビルの模型（ミニチュアのジオラマ風・試作）。board3d.js の家の形はなぞらず一から作った。
盤の上での決まり（合わせるのはここだけ）:
  家・蔵・ビルは盤が決めた足もと（幅 w × 奥行き d）と向きに建つ。模型は足もとの中心が原点、地面が y=0、正面が +z。
  縮尺は 1 単位 = 18 m（駅舎の壁の高さ 0.24 ≒ 4.3 m と合わせた）。ここでは m で組み立て、書き出しの前に縮める。
作り（北陸の町と村を、実物の比率で）:
  machiya   金沢の町家。2 階建て・平入り（棟が正面と平行）、黒い釉薬瓦の切妻、1 階は紅殻の木虫籠（細かい格子）とのれんの入口、
            1 階の上に瓦の庇、2 階は低く（つし 2 階）漆喰の壁に格子窓、両はしに袖壁。横は下見板張り
  azuma     妻入りの農家（東立ちの「枠の内」）。正面に大きな切妻、白い漆喰の壁を太い黒い梁と柱が格子に区切る。1 階は板張りに庇
  modern    今の 2 階建て。寄棟の屋根（瓦か金属板）、明るい外壁、ベランダ、玄関のひさし、アルミの窓
  hiraya    平屋の切妻。下は板張り、上は漆喰。玄関に庇
  irimoya   入母屋の大きな屋根の農家（平屋）。白い漆喰に柱、正面に縁側のガラス戸と下屋
  kura      土蔵。白い漆喰、腰はなまこ壁、置き屋根、黒い窓の扉
  b_<型>_<階>  ビル。office（窓の帯）/ apt（ベランダのマンション）/ shop（ます目の窓・袖看板・1 階の店）× 3・5・7・9・11 階
材質: Body（頂点色そのまま）/ Wall（頂点色は明るさ、色は盤で 1 軒ずつかける：外壁・下見板）/ Roof（同じく：瓦の色）/ Glass
冬の雪はページのシェーダーで上向きの面を白くする（屋根・庇・屋上）。

  blender -b --factory-startup --python tools/blender/house_mini.py -- --out models/house
"""
import json, math, os, sys
import bpy, bmesh
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/house")
os.makedirs(OUT, exist_ok=True)
K = 1 / 18   # m → 盤の単位

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

TO_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # three (x,y,z) → Blender (x,-z,y)
UP = Vector((0, 1, 0))

# ---- 色（sRGB）。Wall / Roof の色は明るさだけ（盤で色をかける）
PLASTER = "#eee8da"; PLASTER_W = "#f5f2ea"; WOOD_D = "#33251b"; WOOD = "#5b4231"; BENGARA = "#6a2b1f"
STONE = "#6a6863"; GLASS = "#2f3d48"; GLASS_L = "#5d7384"; ALU = "#b9bdbf"; NOREN = "#1d3657"; DOOR = "#6b4a33"
NAMAKO = "#2c3036"; CONC = "#a9aaa6"; CONC_D = "#8b8d8b"; ROOFTOP = "#8f918e"; RAIL = "#d8dad8"
W1, W2 = "#ffffff", "#e2e2e2"           # 外壁・下見板の明るさ（2 段の交互）
R1, R2, RR, RF = "#ffffff", "#d9d9d9", "#c4c4c4", "#b0b0b0"   # 瓦の段 / 棟 / 鼻先

class B:
    """面ごとに色を持つ 1 つのメッシュ。three.js の向き（x 右・y 上・z 手前）で、面は作るときに外向きにする"""
    def __init__(s):
        s.bm = bmesh.new(); s.cid = s.bm.faces.layers.int.new("cid"); s.cols = []
    def ci(s, h):
        if h not in s.cols: s.cols.append(h)
        return s.cols.index(h)
    def face(s, pts, color):
        if len(pts) < 3: return None
        f = s.bm.faces.new([s.bm.verts.new(Vector(p)) for p in pts]); f[s.cid] = s.ci(color); return f
    def box(s, c, size, color, top=True, bottom=False, M=None, top_color=None):
        """c=中心、size=(x, y, z)。M は中心まわりの回転。底・上は省ける"""
        m = Matrix.Translation(c) @ (M or Matrix.Identity(4))
        x, y, z = (v / 2 for v in size)
        P = lambda a, b, d: m @ Vector((a * x, b * y, d * z))
        q = [((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)),      # +z
             ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)),  # -z
             ((1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)),      # +x
             ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1))]  # -x
        for f in q: s.face([P(*v) for v in f], color)
        if top: s.face([P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1)], top_color or color)
        if bottom: s.face([P(-1, -1, -1), P(1, -1, -1), P(1, -1, 1), P(-1, -1, 1)], color)
    def cyl(s, c, r, h, color, seg=8):
        cx, cy, cz = c
        ring = lambda y: [Vector((cx + r * math.cos(2 * math.pi * i / seg), y, cz - r * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
        lo, hi = ring(cy), ring(cy + h)
        for i in range(seg):
            j = (i + 1) % seg; s.face([lo[i], lo[j], hi[j], hi[i]], color)
        s.face(hi, color)

class Face:
    """壁の一面。n＝外向き、half＝中心から面までの距離。u は面を外から見て右、v は上"""
    def __init__(s, b, n, half, cx=0.0, cz=0.0):
        s.b = b; s.n = Vector(n); s.u = UP.cross(s.n); s.c = Vector((cx, 0, cz)) + s.n * half
    def P(s, u, v, off=0.0): return s.c + s.u * u + UP * v + s.n * off
    def rect(s, u0, u1, v0, v1, color, off=0.0, b=None):
        if 0 < off < .1: off *= 3   # 重ねて貼る板：縮めたあとも奥行きの差が残るように少し浮かせる
        (b or s.b).face([s.P(u0, v0, off), s.P(u1, v0, off), s.P(u1, v1, off), s.P(u0, v1, off)], color)
    def slab(s, u0, u1, v0, v1, dep, color, b=None, bottom=False, top=True, off=0.0, front_color=None):
        """面から dep だけ出っぱった箱（裏はなし）"""
        b = b or s.b; o1 = off + dep
        b.face([s.P(u0, v0, o1), s.P(u1, v0, o1), s.P(u1, v1, o1), s.P(u0, v1, o1)], front_color or color)
        b.face([s.P(u1, v0, off), s.P(u1, v1, off), s.P(u1, v1, o1), s.P(u1, v0, o1)], color)
        b.face([s.P(u0, v0, off), s.P(u0, v0, o1), s.P(u0, v1, o1), s.P(u0, v1, off)], color)
        if top: b.face([s.P(u0, v1, off), s.P(u0, v1, o1), s.P(u1, v1, o1), s.P(u1, v1, off)], color)
        if bottom: b.face([s.P(u0, v0, off), s.P(u1, v0, off), s.P(u1, v0, o1), s.P(u0, v0, o1)], color)
    def bands(s, u0, u1, v0, v1, step, b, off=0.0, c=(W1, W2)):
        """下見板：横の帯を 2 色交互に"""
        n = max(1, round((v1 - v0) / step))
        for i in range(n): s.rect(u0, u1, v0 + (v1 - v0) * i / n, v0 + (v1 - v0) * (i + 1) / n, c[i % 2], off, b)
    def window(s, u0, u1, v0, v1, glass, body, bars=0, frame=ALU, sill=True, hbar=False):
        """窓：ガラスに枠。bars は縦の格子の本数"""
        s.rect(u0, u1, v0, v1, GLASS, .02, glass)
        f = .06
        for a, bb, c, d in ((u0 - f, u1 + f, v1, v1 + f), (u0 - f, u0, v0, v1), (u1, u1 + f, v0, v1)):
            s.rect(a, bb, c, d, frame, .03, body)
        if sill: s.slab(u0 - f, u1 + f, v0 - f, v0, .08, frame, body)
        for i in range(bars):
            u = u0 + (u1 - u0) * (i + 1) / (bars + 1); s.rect(u - .035, u + .035, v0, v1, frame, .04, body)
        if hbar: s.rect(u0, u1, (v0 + v1) / 2 - .03, (v0 + v1) / 2 + .03, frame, .04, body)

def walls(b, a, d, h, color=PLASTER):
    """4 枚の壁（上と底なし）。x は ±a、z は ±d"""
    F = [Face(b, (0, 0, 1), d), Face(b, (0, 0, -1), d), Face(b, (1, 0, 0), a), Face(b, (-1, 0, 0), a)]
    for f, hw in zip(F, (a, a, d, d)): f.rect(-hw, hw, 0, h, color)
    return F

# ---- 屋根
def slope(b, rot, E, stop, hw, h0, tanp, rows, t, fascia=True, extra=()):
    """+z の向きの斜面（rot で y まわりに回す）。z＝E（軒先）から z＝stop（棟）まで、高さ y＝h0+(E−z)·tanp。
    hw(z) はその高さでの斜面の半分の幅（棟に向かって細くなる）。瓦は軒先から棟へ流れる列（明暗交互、約 0.45 m おき）。
    rows は使わない（古い呼び方のなごり）。fascia で軒先の厚み"""
    Rm = Matrix.Rotation(rot, 4, "Y")
    y = lambda z: h0 + (E - z) * tanp
    W = hw(E)
    def zc(x):   # 列の上の端（棟か、隅棟の線）
        x = abs(x)
        if x <= hw(stop) + 1e-9: return stop
        lo, hi = stop, E
        for _ in range(40):
            m = (lo + hi) / 2
            if hw(m) >= x: hi = m
            else: lo = m
        return hi
    n = max(2, round(2 * W / .45))
    xs = {-W + 2 * W * i / n for i in range(n + 1)}
    for z in (stop,) + tuple(extra):   # 折れ目は列の境目に入れる
        w = hw(z)
        if w > 1e-6: xs |= {w, -w}
    xs = sorted(xs)
    for i in range(len(xs) - 1):
        x1, x2 = xs[i], xs[i + 1]
        if x2 - x1 < 1e-4: continue
        z1, z2 = zc(x1), zc(x2)
        p = [(x1, y(E), E), (x2, y(E), E)]
        if E - z2 > 1e-6: p.append((x2, y(z2), z2))
        if E - z1 > 1e-6: p.append((x1, y(z1), z1))
        if len(p) >= 3: b.face([Rm @ Vector(v) for v in p], R1 if i % 2 == 0 else R2)
    if fascia:
        b.face([Rm @ Vector(v) for v in ((-W, h0 - t, E), (W, h0 - t, E), (W, h0, E), (-W, h0, E))], RF)

def verge(b, x, E, h0, tanp, t, rot=0.0, z0=0.0):
    """切妻の妻側の端（けらば）の厚み。x の面（符号で向き）、z は E（軒先）から z0（棟）まで、前後両方"""
    Rm = Matrix.Rotation(rot, 4, "Y"); sg = 1 if x > 0 else -1
    for sz in (1, -1):
        yE, yR = h0, h0 + (E - z0) * tanp
        p = [(x, yE - t, sz * E), (x, yR - t, sz * z0), (x, yR, sz * z0), (x, yE, sz * E)]
        if sg * sz < 0: p = p[::-1]
        b.face([Rm @ Vector(v) for v in p], RF)

def soffit(b, X, Z, y, rot=0.0):
    Rm = Matrix.Rotation(rot, 4, "Y")
    b.face([Rm @ Vector(v) for v in ((-X, y, -Z), (X, y, -Z), (X, y, Z), (-X, y, Z))], WOOD_D)

def gable_roof(b, A, E, h0, pitch, t=.22, rows=6, rot=0.0, ridge=True, oni=True):
    """切妻（棟は x の向き。rot で回す）。A＝棟の向きの半分の長さ（けらばまで）、E＝軒先までの半分の奥行き"""
    tp = math.tan(math.radians(pitch))
    for r in (0, math.pi): slope(b, rot + r, E, 0, lambda z: A, h0, tp, rows, t)
    Rm = Matrix.Rotation(rot, 4, "Y")
    for x in (A, -A): verge(b, x, E, h0, tp, t, rot)
    soffit(b, A, E, h0 - t, rot)
    top = h0 + E * tp
    if ridge:
        _ridge(b, Rm, A, top, oni)
    return top

def _ridge(b, Rm, L, top, oni, hgt=.32, wid=.42):
    b.box(tuple(Rm @ Vector((0, top + hgt / 2 - .05, 0))), (2 * L - .1, hgt, wid), RR, M=Rm)
    if oni:
        for sx in (1, -1):
            b.box(tuple(Rm @ Vector((sx * (L - .12), top + .3, 0))), (.18, .55, .55), RR, M=Rm)

def hip_roof(b, A, E, h0, pitch, t=.2, rows=5, inset=None, ridge=True, oni=False):
    """寄棟（inset なし）と入母屋（inset＝妻の引っこみ）。棟は x の向き。A＝x の半分、E＝z の半分（軒先まで）"""
    tp = math.tan(math.radians(pitch))
    if inset is None:
        top = h0 + E * tp; L = max(A - E, .05)
        hwz = lambda z: max(A - (E - z), L)
        for r in (0, math.pi): slope(b, r, E, 0, hwz, h0, tp, rows, t)
        hwx = lambda x: max(E - (A - x), 0)
        for r in (math.pi / 2, -math.pi / 2): slope(b, r, A, A - E, hwx, h0, tp, rows, t)
    else:   # 入母屋：下は寄棟、z＝E−inset の高さから上は x＝±(A−inset) に立つ妻
        d = inset; top = h0 + E * tp; L = A - d
        hwz = lambda z: A - (E - z) if z > E - d else L
        for r in (0, math.pi): slope(b, r, E, 0, hwz, h0, tp, rows, t, extra=(E - d,))
        hwx = lambda x: E - (A - x)
        for r in (math.pi / 2, -math.pi / 2): slope(b, r, A, A - d, hwx, h0, tp, max(2, rows // 2), t)
        yb = h0 + d * tp   # 妻の下の高さ
        for sx in (1, -1):   # 妻（板張りの三角）と、その下の小さな棚
            p = [(sx * L, yb, E - d), (sx * L, yb, -(E - d)), (sx * L, top, 0)]
            if sx < 0: p = p[::-1]
            b.face([Vector(v) for v in p], WOOD_D)
            for sz in (1, -1):   # けらば
                q = [(sx * (L + .05), yb, sz * (E - d)), (sx * (L + .05), top, 0), (sx * (L + .05), top + t, 0), (sx * (L + .05), yb + t, sz * (E - d))]
                if sx * sz > 0: q = q[::-1]
                b.face([Vector(v) for v in q], RF)
    soffit(b, A, E, h0 - t)
    if ridge: _ridge(b, Matrix.Identity(4), L if inset is not None else max(A - E, .05) + .15, top, oni)
    return top

def pent(b, f, u0, u1, v, out, pitch=20, t=.14):
    """壁から出る庇（瓦）。f＝面、v＝付け根の高さ、out＝出の長さ"""
    tp = math.tan(math.radians(pitch)); y0 = v - out * tp
    P = lambda u, o, y: f.P(u, 0, o) + UP * y
    b.face([P(u0, out, y0), P(u1, out, y0), P(u1, 0, v), P(u0, 0, v)], R1)
    b.face([P(u0, out, y0 - t), P(u1, out, y0 - t), P(u1, out, y0), P(u0, out, y0)], RF)
    b.face([P(u1, out, y0 - t), P(u1, 0, v - t), P(u1, 0, v), P(u1, out, y0)], RF)
    b.face([P(u0, out, y0 - t), P(u0, out, y0), P(u0, 0, v), P(u0, 0, v - t)], RF)
    b.face([P(u0, out, y0 - t), P(u0, 0, v - t), P(u1, 0, v - t), P(u1, out, y0 - t)], WOOD_D)

# ---------------- 家 ----------------
# 足もとの目安（m）。盤の足もと（幅 .30〜.44・奥行き .26〜.38 単位）の真ん中くらい
HW, HD = 6.8, 5.8   # 幅（x）× 奥行き（z）
MODELS = {}

def new(): return B(), B(), B(), B()   # body, wall, roof, glass

def machiya():
    body, wall, roof, glass = new()
    a, d, H = HW / 2 - .1, HD / 2, 5.4      # 2 階の軒の高さ（つし 2 階で低め）
    E, A, pitch = d + .55, a + .3, 24
    tp = math.tan(math.radians(pitch)); h0 = H - .55 * tp + .07   # 壁の上の端が屋根の面とぴったり重なってちらつかないよう、屋根を少し上げる
    F = walls(body, a, d, H, PLASTER)
    fr, bk, rt, lt = F
    for f in (rt, lt, bk): f.bands(-d if f is not bk else -a, d if f is not bk else a, 0, H - .9, .55, wall, .01)
    for f in (rt, lt):   # 妻の三角（漆喰）
        f.b.face([f.P(-d, H), f.P(d, H), f.P(0, h0 + E * tp - .22)], PLASTER)
    # 正面 1 階：石の土台、紅殻の木虫籠、のれんの入口
    fr.rect(-a, a, 0, .35, STONE, .015)
    fr.rect(-a + .1, 1.0, .35, 2.75, "#24170f", .03)
    n = 26
    for i in range(n):
        u = -a + .2 + (1.0 - (-a + .2)) * (i + .5) / n
        fr.rect(u - .05, u + .05, .4, 2.7, BENGARA, .06)
    fr.rect(-a + .1, 1.0, 2.6, 2.75, BENGARA, .07); fr.rect(-a + .1, 1.0, .35, .45, BENGARA, .07)
    fr.rect(1.2, a - .2, .35, 2.5, GLASS_L, .02, glass)                       # 入口のガラス戸
    for u in (1.2, 2.0, a - .2): fr.rect(u - .05, u + .05, .35, 2.5, WOOD_D, .03)
    fr.rect(1.15, a - .15, 2.5, 2.8, WOOD_D, .03)
    fr.rect(1.3, a - .3, 1.75, 2.5, NOREN, .07)                               # のれん
    fr.rect(2.15, 2.45, 2.0, 2.3, PLASTER_W, .075)
    fr.slab(-a - .05, a + .05, 2.8, 3.05, .25, WOOD_D)                         # 1 階と 2 階の間の梁
    pent(roof, fr, -a - .1, a + .1, 3.25, 1.0, 22)                             # 瓦の庇
    # 2 階：低い漆喰の壁に、格子の窓 2 つ、両はしに袖壁
    for u0, u1 in ((-2.4, -.6), (.6, 2.4)): fr.window(u0, u1, 3.75, 4.85, glass, body, bars=7, frame="#3a281c", sill=False)
    for sx in (1, -1):
        fr.slab(sx * a - .35 if sx > 0 else -a, sx * a if sx > 0 else -a + .35, 3.05, H, .55, PLASTER_W, top=True, front_color=PLASTER_W)
    gable_roof(roof, A, E, h0, pitch, rows=7)
    return body, wall, roof, glass

def azuma():
    body, wall, roof, glass = new()
    a, d, H = HW / 2 - .1, HD / 2, 5.0
    pitch = 27; tp = math.tan(math.radians(pitch)); E, A = a + .5, d + .45   # 棟は z の向き（妻が正面）
    h0 = H - .5 * tp + .07
    F = walls(body, a, d, H, PLASTER_W); fr, bk, rt, lt = F
    for f in (rt, lt, bk):
        hw = a if f is bk else d
        f.bands(-hw, hw, 0, 2.6, .5, wall, .01)
        f.rect(-hw, hw, 2.6, 2.85, WOOD_D, .02)
    top = h0 + E * tp
    for f in (fr, bk):   # 妻の三角
        f.b.face([f.P(-a, H), f.P(a, H), f.P(0, top - .25)], PLASTER_W)
    # 正面：1 階は板張り、玄関と窓、上に庇。2 階から上は「枠の内」（白壁を黒い梁と柱が区切る）
    fr.bands(-a, a, 0, 2.6, .5, wall, .01)
    fr.rect(-a, a, 0, .3, STONE, .02)
    fr.window(-2.6, -.6, 1.0, 2.1, glass, body, bars=5, frame="#3a281c")
    fr.rect(.6, 2.4, .3, 2.4, GLASS_L, .02, glass)
    for u in (.6, 1.5, 2.4): fr.rect(u - .05, u + .05, .3, 2.4, WOOD_D, .03)
    pent(roof, fr, -a - .1, a + .1, 2.95, .9, 20)
    hy = lambda u: H + (a - abs(u)) * (top - .25 - H) / a   # 妻の三角の上の線
    for y0, y1 in ((2.85, 3.1), (4.1, 4.3), (H - .1, H + .15), (6.3, 6.5)):
        uu = a if y1 <= H + .2 else max(0, (top - .25 - y1) / (top - .25 - H) * a) - .05
        if uu > .2: fr.rect(-uu, uu, y0, y1, WOOD_D, .03)
    for u in (-a + .1, -1.7, 0, 1.7, a - .1):
        y1 = min(hy(abs(u) + .12), top - .4)
        fr.rect(u - .12, u + .12, 2.85, y1, WOOD_D, .035)
    for u0, u1 in ((-1.25, -.45), (.45, 1.25)): fr.window(u0, u1, 3.35, 3.95, glass, body, bars=3, frame="#3a281c", sill=False)
    # 横に下屋（片流れ）
    pent(roof, rt, -d, d, 2.9, 1.3, 18)
    gable_roof(roof, A, E, h0, pitch, rows=7, rot=math.pi / 2)
    return body, wall, roof, glass

def modern():
    body, wall, roof, glass = new()
    a, d, H = HW / 2 - .15, HD / 2 - .05, 5.7
    pitch = 22; tp = math.tan(math.radians(pitch)); E, A = d + .55, a + .55; h0 = H - .55 * tp + .07
    F = walls(body, a, d, H, W1); fr, bk, rt, lt = F
    for f, hw in zip(F, (a, a, d, d)):
        f.rect(-hw, hw, .35, H, W1, .01, wall)
        f.rect(-hw, hw, 0, .35, CONC_D, .01)
        f.slab(-hw, hw, 2.85, 3.0, .06, "#d8d6d0")   # 階の境の帯
    fr.window(-a + .4, -.4, .45, 2.4, glass, body, bars=1)          # 1 階の掃き出し窓
    fr.rect(.7, 1.6, .35, 2.4, DOOR, .02); fr.rect(1.4, 1.5, 1.2, 1.35, ALU, .03)   # 玄関
    fr.slab(.4, 1.9, 2.45, 2.55, .9, "#e9e7e2", bottom=True)        # 玄関のひさし
    fr.window(2.2, a - .4, 1.3, 2.2, glass, body)
    fr.window(-a + .5, -.3, 3.3, 5.0, glass, body, bars=1)          # 2 階
    fr.slab(-a + .3, -.1, 3.1, 3.22, 1.0, "#cfcfcb", bottom=True)    # ベランダの床と手すり
    for u0, u1 in ((-a + .3, -.1),):
        f2 = Face(body, (0, 0, 1), d + 1.0)
        f2.rect(u0, u1, 3.1, 4.1, "#d9dad6", .0)
        f2.rect(u0, u1, 4.05, 4.15, ALU, .03)
    for sx in (-a + .3, -.1):
        p = lambda o, y: fr.P(sx, y, o)
        q = [p(0, 3.1), p(1.0, 3.1), p(1.0, 4.1), p(0, 4.1)]
        body.face(q if sx < -1 else q[::-1], "#d9dad6")
    fr.window(.7, 1.9, 3.8, 4.9, glass, body)
    fr.window(2.3, a - .5, 3.8, 4.9, glass, body)
    for f, hw in ((rt, d), (lt, d), (bk, a)):
        f.window(-hw * .55, -hw * .1, 1.0, 2.1, glass, body)
        f.window(hw * .15, hw * .6, 3.7, 4.8, glass, body)
    hip_roof(roof, A, E, h0, pitch, rows=6)
    return body, wall, roof, glass

def hiraya():
    body, wall, roof, glass = new()
    a, d, H = HW / 2 - .2, HD / 2 - .1, 3.0
    pitch = 25; tp = math.tan(math.radians(pitch)); E, A = d + .6, a + .35; h0 = H - .6 * tp + .07
    F = walls(body, a, d, H, PLASTER); fr, bk, rt, lt = F
    for f, hw in zip(F, (a, a, d, d)):
        f.bands(-hw, hw, .25, 1.3, .35, wall, .01); f.rect(-hw, hw, 0, .25, STONE, .015)
        f.rect(-hw, hw, 1.3, 1.4, WOOD_D, .02)
    for f in (rt, lt): f.b.face([f.P(-d, H), f.P(d, H), f.P(0, h0 + E * tp - .22)], PLASTER)
    fr.window(-a + .5, -.8, 1.4, 2.4, glass, body, bars=6, frame="#3a281c")
    fr.rect(.3, 1.7, .25, 2.3, GLASS_L, .02, glass)
    for u in (.3, 1.0, 1.7): fr.rect(u - .05, u + .05, .25, 2.3, WOOD_D, .03)
    pent(roof, fr, .0, 2.0, 2.55, .8, 20)
    fr.window(2.1, a - .3, 1.5, 2.3, glass, body, bars=4, frame="#3a281c")
    for f, hw in ((rt, d), (lt, d), (bk, a)): f.window(-hw * .4, hw * .2, 1.5, 2.3, glass, body, bars=3, frame="#3a281c")
    gable_roof(roof, A, E, h0, pitch, rows=6)
    return body, wall, roof, glass

def irimoya():
    body, wall, roof, glass = new()
    a, d, H = HW / 2 - .15, HD / 2 - .1, 3.3
    pitch = 28; tp = math.tan(math.radians(pitch)); E, A = d + .75, a + .75; h0 = H - .75 * tp + .07
    F = walls(body, a, d, H, PLASTER_W); fr, bk, rt, lt = F
    for f, hw in zip(F, (a, a, d, d)):
        f.bands(-hw, hw, 0, .9, .3, wall, .01)
        n = 5 if hw == a else 4
        for i in range(n + 1):   # 柱
            u = -hw + 2 * hw * i / n; f.rect(u - .1, u + .1, .9, H, WOOD_D, .02)
        f.rect(-hw, hw, H - .3, H, WOOD_D, .02); f.rect(-hw, hw, .9, 1.0, WOOD_D, .02)
    # 正面：縁側のガラス戸と下屋
    fr.rect(-a + .3, a - 1.6, .45, 2.5, GLASS_L, .03, glass)
    for i in range(7):
        u = -a + .3 + (a - 1.6 - (-a + .3)) * i / 6; fr.rect(u - .04, u + .04, .45, 2.5, ALU, .04)
    fr.slab(-a, a, .35, .5, .7, WOOD, top=True)   # 縁側
    fr.rect(a - 1.3, a - .3, .5, 2.3, DOOR, .03)
    pent(roof, fr, -a - .2, a + .2, 2.85, 1.1, 18)
    for f, hw in ((rt, d), (lt, d), (bk, a)): f.window(-hw * .45, hw * .25, 1.4, 2.3, glass, body, bars=4, frame="#3a281c")
    hip_roof(roof, A, E, h0, pitch, rows=6, inset=E * .42, oni=True)
    return body, wall, roof, glass

def kura():
    body, wall, roof, glass = new()
    a, d, H = 2.0, 2.75, 5.2       # 2 間 × 3 間くらい。棟は z の向き
    pitch = 27; tp = math.tan(math.radians(pitch)); E, A = a + .35, d + .35; h0 = H + .45 - .35 * tp + .07
    F = walls(body, a, d, H, PLASTER_W); fr, bk, rt, lt = F
    for f, hw in zip(F, (a, a, d, d)):   # 腰のなまこ壁：白い目地に、斜めに置いた黒い平瓦
        f.rect(-hw, hw, 0, 1.7, PLASTER_W, .01)
        s = .5; h = s * .42
        j = 0; v = .3
        while v + h < 1.6:
            off = (s / 2) if j % 2 else 0
            u = -hw + .15 + off + h
            while u + h < hw - .1:
                f.b.face([f.P(u - h, v, .07), f.P(u, v - h, .07), f.P(u + h, v, .07), f.P(u, v + h, .07)], NAMAKO)
                u += s
            v += s / 2; j += 1
        f.rect(-hw, hw, 1.7, 1.82, "#d9d4c8", .03)
        f.rect(-hw, hw, H, H + .45, "#202226", .01)   # 置き屋根の下の暗いすき間
    for f in (fr, bk): f.b.face([f.P(-a, H + .45), f.P(a, H + .45), f.P(0, h0 + E * tp - .2)], PLASTER_W)
    # 正面（妻側）：2 階の窓（黒い観音扉）と、入口の厚い扉
    fr.slab(-.55, .55, 3.4, 4.3, .18, "#25272b")
    fr.rect(-.4, .4, 3.5, 4.2, "#3b3f45", .2)
    fr.slab(-.9, .9, 0, 2.6, .35, "#25272b")
    fr.rect(-.7, .7, .1, 2.45, "#3b3f45", .36)
    pent(roof, fr, -1.2, 1.2, 2.95, .8, 18)
    for f in (rt, lt): f.slab(-.4, .4, 3.4, 4.1, .15, "#25272b")
    gable_roof(roof, A, E, h0, pitch, rows=6, rot=math.pi / 2)
    return body, wall, roof, glass

# ---------------- ビル ----------------
BW, BD = 7.6, 6.8   # ビルの足もと（m）
F1, FH = 4.5, 3.4   # 1 階の高さ、2 階から上の階の高さ

def rooftop(body, a, d, Ht, big):
    body.box((0, Ht + .02, 0), (2 * a - .3, .04, 2 * d - .3), ROOFTOP, top=True)
    for sx, sz, w, dd in ((0, d - .15, 2 * a, .3), (0, -d + .15, 2 * a, .3), (a - .15, 0, .3, 2 * d - .6), (-a + .15, 0, .3, 2 * d - .6)):   # 手すり壁
        body.box((sx, Ht + .5, sz), (w, 1.0, dd), CONC, top=True, top_color="#bfc0bc")
    body.box((a * .3, Ht + 1.3, -d * .25), (a * .8, 2.6, d * .7), "#c9cbc8", top_color="#a9aba8")   # 機械室（階段室）
    if big: body.cyl((-a * .45, Ht, -d * .35), .9, 2.0, "#e4e6e3", 10)               # 高置水槽
    for i in range(2): body.box((-a * .5 + i * 1.3, Ht + .45, d * .35), (.9, .9, .7), "#d4d6d3")   # 室外機

def office(N):
    body, wall, roof, glass = new()
    a, d = BW / 2, BD / 2; Ht = F1 + FH * (N - 1)
    F = [Face(body, (0, 0, 1), d), Face(body, (0, 0, -1), d), Face(body, (1, 0, 0), a), Face(body, (-1, 0, 0), a)]
    for f, hw in zip(F, (a, a, d, d)):
        f.rect(-hw, hw, 0, F1, CONC_D)
        front = f.n.z > .5
        if front:
            f.rect(-hw + .5, hw - .5, .1, F1 - .6, GLASS_L, .02, glass)   # 1 階のガラスのロビー
            for i in range(5): u = -hw + .5 + (2 * hw - 1) * i / 4; f.rect(u - .06, u + .06, .1, F1 - .6, ALU, .03)
            f.slab(-1.6, 1.6, F1 - .6, F1 - .35, 1.4, "#e6e7e3", bottom=True)
        else:
            f.window(-hw * .6, hw * .2, 1.4, 3.2, glass, body, sill=False)
        for k in range(N - 1):
            y = F1 + FH * k
            f.rect(-hw, hw, y, y + 1.25, W1, 0, wall)                 # 腰の帯（外壁の色）
            f.rect(-hw, hw, y + 1.25, y + FH, GLASS, 0, glass)          # 窓の帯
            nm = 5 if hw > 3.5 else 4
            for i in range(nm + 1):
                u = -hw + 2 * hw * i / nm; f.rect(u - .06, u + .06, y + 1.25, y + FH, ALU, .02)
            f.rect(-hw, hw, y + 2.25, y + 2.3, ALU, .02)
        f.rect(-hw, hw, Ht - .01, Ht + 1.0, W2, 0, wall)
    rooftop(body, a, d, Ht, N >= 5)
    return body, wall, roof, glass

def apt(N):
    body, wall, roof, glass = new()
    a, d = BW / 2, BD / 2; Ht = F1 + FH * (N - 1)
    F = [Face(body, (0, 0, 1), d), Face(body, (0, 0, -1), d), Face(body, (1, 0, 0), a), Face(body, (-1, 0, 0), a)]
    fr, bk, rt, lt = F
    for f, hw in zip(F, (a, a, d, d)):
        f.rect(-hw, hw, 0, Ht + 1.0, W1, 0, wall)
        f.rect(-hw, hw, 0, .6, CONC_D, .01)
    fr.rect(-a + .4, -.5, .6, 3.0, GLASS_L, .02, glass); fr.slab(-a + .2, -.3, 3.0, 3.2, 1.2, "#e6e7e3", bottom=True)   # エントランス
    fr.rect(.3, a - .3, .6, 3.4, "#4a4d50", .02)                    # 駐輪場の暗がり
    units = 2
    for k in range(N - 1):
        y = F1 + FH * k
        for i in range(units):
            u0 = -a + 2 * a * i / units + .15; u1 = -a + 2 * a * (i + 1) / units - .15
            fr.rect(u0 + .3, u1 - .3, y + .2, y + 2.4, GLASS, .02, glass)        # はき出し窓
            fr.rect((u0 + u1) / 2 - .04, (u0 + u1) / 2 + .04, y + .2, y + 2.4, ALU, .03)
        fr.slab(-a, a, y - .15, y + .1, 1.3, "#e9e8e3", bottom=True)              # ベランダの床
        fr.slab(-a, a, y + .1, y + 1.2, .08, "#dedfdb", off=1.22, top=True, front_color="#d2d4d0")   # 手すりの壁
        fr.rect(-a, a, y + 1.12, y + 1.22, ALU, 1.31)
        for i in range(units + 1):   # 仕切り
            u = -a + 2 * a * i / units
            u = min(max(u, -a + .05), a - .05)
            p = [fr.P(u, y + .1, 0), fr.P(u, y + .1, 1.25), fr.P(u, y + 2.6, 1.25), fr.P(u, y + 2.6, 0)]
            body.face(p if u < 0 else p[::-1], "#d0d2ce")
        for f, hw in ((rt, d), (lt, d)): f.window(-hw * .4, hw * .1, y + 1.0, y + 2.2, glass, body, sill=False)
        for f, hw in ((rt, d), (lt, d)): f.rect(-hw, hw, y - .12, y + .02, W2, .03, wall)   # 床の線
        bk.rect(-a, a, y + 1.0, y + 2.3, "#55585a", .02)                           # 裏の廊下
        bk.slab(-a, a, y + .1, y + 1.15, .9, W2, wall, off=0, front_color=W2)
    rooftop(body, a, d, Ht, N >= 7)
    return body, wall, roof, glass

SIGNS = ["#c8382e", "#2e62b0", "#e2a81c"]
def shop(N, sign):
    body, wall, roof, glass = new()
    a, d = BW / 2, BD / 2; Ht = F1 + FH * (N - 1)
    F = [Face(body, (0, 0, 1), d), Face(body, (0, 0, -1), d), Face(body, (1, 0, 0), a), Face(body, (-1, 0, 0), a)]
    fr, bk, rt, lt = F
    for f, hw in zip(F, (a, a, d, d)):
        f.rect(-hw, hw, F1, Ht + 1.0, W1, 0, wall)
        f.rect(-hw, hw, 0, F1, CONC_D)
        cols = 3 if hw < 3.5 else 4
        for k in range(N - 1):
            y = F1 + FH * k
            for i in range(cols):
                uc = -hw + 2 * hw * (i + .5) / cols
                f.rect(uc - .55, uc + .55, y + .9, y + 2.6, GLASS, .015, glass)
                f.rect(uc - .62, uc + .62, y + .82, y + .9, "#cfcfcb", .03)
        f.rect(-hw, hw, Ht + .9, Ht + 1.0, "#cfcfcb", .02)
    # 1 階の店：ガラスの店先と、色つきのテント
    fr.rect(-a + .3, a - .3, .1, F1 - 1.2, GLASS_L, .02, glass)
    for u in (-a + .3, 0, a - .3): fr.rect(u - .08, u + .08, .1, F1 - 1.2, ALU, .03)
    fr.rect(-a, a, F1 - 1.2, F1, sign, .03)
    fr.rect(-a + .8, a - .8, F1 - .95, F1 - .25, PLASTER_W, .04)
    for i in range(4): fr.rect(-a + 1.2 + i * 1.3, -a + 1.9 + i * 1.3, F1 - .8, F1 - .4, "#333333", .05)
    # 袖看板（縦長、右の角から前へ）
    hs = min(Ht - F1 - .5, 9.0)
    p0 = fr.P(a - .4, 0, 0)
    body.box((p0.x, F1 + .5 + hs / 2, p0.z + .55), (.35, hs, 1.1), sign, top=True, bottom=True)
    for k in range(int(hs // 1.4)):
        for sx in (1, -1):
            yy = F1 + 1.1 + k * 1.4
            body.face([Vector(v) for v in (((p0.x + sx * .18, yy, p0.z + .85), (p0.x + sx * .18, yy, p0.z + .25), (p0.x + sx * .18, yy + .9, p0.z + .25), (p0.x + sx * .18, yy + .9, p0.z + .85))[:: sx])], PLASTER_W)
    rooftop(body, a, d, Ht, N >= 7)
    return body, wall, roof, glass

# ---------------- 書き出し ----------------
def to_object(name, b, mat):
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

GROUPS = (("Body", .8, 0), ("Wall", .85, 0), ("Roof", .4, .1), ("Glass", .15, .2))
OBJS, META = [], {}
def emit(name, parts, foot, height):
    tris = 0
    for (g, rough, metal), b in zip(GROUPS, parts):
        ob = to_object(f"SM_{name}_{g}", b, material(f"M_{g}", rough, metal))
        if ob:
            OBJS.append(ob); ob.data.calc_loop_triangles(); tris += len(ob.data.loop_triangles)
    META[name] = {"w": round(foot[0] * K, 4), "d": round(foot[1] * K, 4), "h": round(height * K, 4), "tris": tris}
    print("##HS##", name, tris)

emit("machiya", machiya(), (HW, HD), 0)
emit("azuma", azuma(), (HW, HD), 0)
emit("modern", modern(), (HW, HD), 0)
emit("hiraya", hiraya(), (HW, HD), 0)
emit("irimoya", irimoya(), (HW, HD), 0)
emit("kura", kura(), (4.0, 5.5), 0)
for N in (3, 5, 7, 9, 11):
    Ht = F1 + FH * (N - 1) + 1.0
    emit(f"b_office_{N}", office(N), (BW, BD), Ht)
    emit(f"b_apt_{N}", apt(N), (BW, BD), Ht)
    for i, sgn in enumerate(SIGNS): emit(f"b_shop{i}_{N}", shop(N, sgn), (BW, BD), Ht)

bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "house_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="ACTIVE", export_yup=True, export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
json.dump(META, open(path + ".json", "w"), ensure_ascii=False, indent=1)
print("##HS## size", os.path.getsize(path + ".glb"))
