"""ばらまかれた物（借金の取り立てなどで駅にばらまかれ、ふわふわ回る）。board3d.js の前の形（金の円柱・白い板・赤い円柱）はなぞらず一から作った。
盤に合わせるのはここだけ:
  どれも原点が形のまん中。three 側で y 軸のまわりに回して上下にゆらす。
  前の大きさに合わせる: お金 高さ .44・幅 .30（前は直径 .44 の円板）、カード .28×.38、権利書 長さ .42・太さ .16（前は .16×.42 の円柱を横に）
  部品は 3 つ（それぞれ 1 メッシュ、頂点色だけ）:
    SM_Money  小判（立てて、表が three の +z）。打ち目（横の筋）と上下の刻印
    SM_Card   カード（立てて、表が +z）。表はクリーム地にむらさきのふちと金の星、裏はむらさき地に金のひし形
    SM_Prop   権利書の巻物（横に寝かせ、軸は three の x）。赤いひもで結ぶ

  blender -b --factory-startup --python tools/blender/drops_mini.py -- --out models/drops
"""
import json, math, os, sys
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/drops")
os.makedirs(OUT, exist_ok=True)
for _o in list(bpy.data.objects): bpy.data.objects.remove(_o)
V = Vector

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

def shade(h, k):
    h = h.lstrip("#"); c = [min(255, max(0, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(c)

GOLD, GOLD_HI, GOLD_D = "#f2c14e", "#ffe08a", "#b8841c"
MURA, MURA_L = "#6b4a8a", "#a587c4"
CREAM, PAPER, PAPER_D = "#fbf3dc", "#f4e6c0", "#d9c38e"
RED, RED_D = "#d7263d", "#9e1a2c"
LACQ = "#3a1f18"

class Mesh:
    def __init__(s):
        s.bm = bmesh.new(); s.cl = s.bm.loops.layers.float_color.new("Color")
    def v(s, p): return s.bm.verts.new(p)
    def face(s, vs, cols, smooth=True):
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.smooth = smooth
        if isinstance(cols, str): cols = [cols] * len(vs)
        for l, c in zip(f.loops, cols): l[s.cl] = lin(c)
        return f
    def bridge(s, A, B, ca, cb, closed=True, smooth=True):
        n = len(A)
        for k in range(n if closed else n - 1):
            k2 = (k + 1) % n
            s.face([A[k], A[k2], B[k2], B[k]], [ca, ca, cb, cb], smooth)
    def fan(s, ring, center, col, flip=False, smooth=False):
        c = s.v(center); n = len(ring)
        for k in range(n):
            f = [c, ring[k], ring[(k + 1) % n]]
            s.face(f[::-1] if flip else f, col, smooth)
    def box(s, c, half, col):
        """軸にそろった箱（c＝まん中、half＝半分の大きさ）"""
        x, y, z = half; P = [s.v(c + V((sx * x, sy * y, sz * z))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            s.face([P[i] for i in q], col, smooth=False)
    def lathe_x(s, prof, col, seg=16, x0=0.0):
        """x 軸まわりの回転体。prof＝[(r, x), …]、col(x)→色"""
        rings = [[s.v(V((x0 + x, math.cos(2 * math.pi * m / seg) * r, math.sin(2 * math.pi * m / seg) * r))) for m in range(seg)] for r, x in prof]
        for k in range(len(prof) - 1):
            s.bridge(rings[k], rings[k + 1], col(prof[k][1]), col(prof[k + 1][1]))
        if prof[0][0] > 1e-4: s.fan(rings[0], V((x0 + prof[0][1], 0, 0)), col(prof[0][1]), flip=False)
        if prof[-1][0] > 1e-4: s.fan(rings[-1], V((x0 + prof[-1][1], 0, 0)), col(prof[-1][1]), flip=True)

# 表は Blender の -y（three の +z）。xz 面に立てる
def ring_xz(m, pts, y): return [m.v(V((x, y, z))) for x, z in pts]

# ---------------- 小判 ----------------
money = Mesh()
A, B, T = .15, .22, .022            # 半径（横・縦）と半分の厚み
NS = 48
ell = lambda s: [(math.cos(2 * math.pi * k / NS) * A * s, math.sin(2 * math.pi * k / NS) * B * s) for k in range(NS)]
# 断面：ふちが少し盛り上がり、まん中の地は平ら（表と裏）
prof = [(.80, -T), (.90, -T - .006), (.97, -T - .006), (1.0, -T + .006), (1.0, T - .006), (.97, T + .006), (.90, T + .006), (.80, T)]
cols = [GOLD, GOLD_HI, GOLD_HI, GOLD, GOLD, GOLD_HI, GOLD_HI, GOLD]
rings = [ring_xz(money, ell(s), y) for s, y in prof]
for k in range(len(rings) - 1):
    money.bridge(rings[k + 1], rings[k], cols[k + 1], cols[k])
money.fan(rings[0], V((0, -T, 0)), GOLD, flip=True, smooth=False)
money.fan(rings[-1], V((0, T, 0)), GOLD, flip=False, smooth=False)
# 打ち目：横の筋（地の上の細い盛り上がり）と、上下の四角い刻印・まん中の丸い刻印
for side in (-1, 1):
    y = side * (T + .002)
    for j in range(-6, 7):
        z = j * .024
        if abs(j) <= 1 or abs(j) >= 6: continue          # まん中と端は刻印のために空ける
        w = A * .78 * math.sqrt(max(0, 1 - (z / (B * .8)) ** 2))
        money.box(V((0, y, z)), (w, .002, .0045), GOLD_D)
    for z in (.135, -.135):
        money.box(V((0, side * (T + .003), z)), (.035, .003, .026), shade(GOLD_D, 1.1))
        money.box(V((0, side * (T + .0045), z)), (.024, .0025, .016), GOLD_HI)
    # まん中の丸い刻印（花の形）
    pts = [(math.cos(2 * math.pi * k / 20) * .045 * (1 + .12 * math.cos(10 * math.pi * k / 20)), math.sin(2 * math.pi * k / 20) * .045 * (1 + .12 * math.cos(10 * math.pi * k / 20))) for k in range(20)]
    r0 = ring_xz(money, pts, side * T); r1 = ring_xz(money, pts, side * (T + .005))
    money.bridge(r1, r0, shade(GOLD_D, 1.05), shade(GOLD_D, 1.05)) if side < 0 else money.bridge(r0, r1, shade(GOLD_D, 1.05), shade(GOLD_D, 1.05))
    money.fan(r1, V((0, side * (T + .005), 0)), GOLD_HI, flip=side < 0)

# ---------------- カード ----------------
card = Mesh()
CW, CH, CT, CR = .14, .19, .015, .03          # 半分の幅・高さ・厚み、角の丸み
def rrect(w, h, r, n=5):
    pts = []
    for cx, cz, a0 in ((w - r, h - r, 0), (-w + r, h - r, 90), (-w + r, -h + r, 180), (w - r, -h + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    return pts
out_f, out_b = ring_xz(card, rrect(CW, CH, CR), -CT), ring_xz(card, rrect(CW, CH, CR), CT)
card.bridge(out_b, out_f, "#ffffff", "#ffffff", smooth=False)                    # ふち（白い紙の切り口）
# 表：むらさきのふち → クリームの地 → 金の星
in_f = ring_xz(card, rrect(CW - .022, CH - .022, CR - .012), -CT)
card.bridge(out_f, in_f, MURA, MURA, smooth=False)
in_f2 = ring_xz(card, rrect(CW - .03, CH - .03, CR - .018), -CT)
card.bridge(in_f, in_f2, GOLD, GOLD, smooth=False)
card.fan(in_f2, V((0, -CT, 0)), CREAM, flip=True)
def star(m, y, R, col, cz=0.0, flip=False):
    pts = [(math.cos(math.pi / 2 + math.pi * k / 5) * (R if k % 2 == 0 else R * .45), cz + math.sin(math.pi / 2 + math.pi * k / 5) * (R if k % 2 == 0 else R * .45)) for k in range(10)]
    m.fan(ring_xz(m, pts, y), V((0, y, cz)), col, flip=flip)
star(card, -CT - .002, .085, shade(GOLD_D, 1.1), .01, flip=True)
star(card, -CT - .004, .068, GOLD, .01, flip=True)
card.box(V((0, -CT - .002, -.125)), (.075, .002, .013), MURA_L)                    # 名前の帯
# 裏：むらさきの地に明るいふちと金のひし形
in_b = ring_xz(card, rrect(CW - .02, CH - .02, CR - .01), CT)
card.bridge(in_b, out_b, MURA, MURA, smooth=False)
in_b2 = ring_xz(card, rrect(CW - .03, CH - .03, CR - .016), CT)
card.bridge(in_b2, in_b, MURA_L, MURA_L, smooth=False)
card.fan(in_b2, V((0, CT, 0)), MURA)
dia = [(0, .075), (-.05, 0), (0, -.075), (.05, 0)]
card.fan(ring_xz(card, dia, CT + .002), V((0, CT + .002, 0)), GOLD)

# ---------------- 権利書の巻物 ----------------
prop = Mesh()
L, R = .17, .062                     # 紙の半分の長さと半径
prop.lathe_x([(R * .55, -L), (R, -L), (R, L), (R * .55, L)], lambda x: PAPER if abs(x) < L - 1e-4 else PAPER_D, seg=18)
# 巻き終わりの紙の端（表で少しめくれた一枚）
lap = [prop.v(V((x, -R * math.cos(a) - .002, R * math.sin(a)))) for x in (-L, L) for a in (.0, .5)]
prop.face([lap[0], lap[2], lap[3], lap[1]], shade(PAPER, 1.02), smooth=False)
# 軸：両はしの漆塗りの軸と金の飾り
for sgn in (-1, 1):
    prop.lathe_x([(.016, 0), (.016, .02), (.028, .024), (.03, .036), (.024, .046), (0, .048)][::1] if sgn > 0 else
                 [(0, -.048), (.024, -.046), (.03, -.036), (.028, -.024), (.016, -.02), (.016, 0)],
                 lambda x: GOLD if abs(x) > .03 else LACQ, seg=12, x0=sgn * (L - .006))
# 赤いひも：胴に 2 巻き＋ちょう結び（輪 2 つと垂れ 2 本）
for dx in (-.018, .018):
    prop.lathe_x([(R + .001, dx - .008), (R + .006, dx - .006), (R + .006, dx + .006), (R + .001, dx + .008)], lambda x: RED, seg=18)
def loop_tube(m, pts, r, col, seg=6):
    n = len(pts); rings = []
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        u = t.cross(V((0, 0, 1))) if abs(t.z) < .95 else t.cross(V((1, 0, 0)))
        u.normalize(); w = t.cross(u)
        rings.append([m.v(p + (u * math.cos(2 * math.pi * j / seg) + w * math.sin(2 * math.pi * j / seg)) * r) for j in range(seg)])
    for k in range(n - 1): m.bridge(rings[k], rings[k + 1], col, col)
K = V((0, -R - .008, .012))          # 結び目（表の少し上）
prop.box(K, (.012, .008, .011), RED_D)
for sgn in (-1, 1):
    loop = [K + V((sgn * (.004 + .045 * math.sin(math.pi * t) * (1 - .3 * t) + .02 * t), -.004 * math.sin(math.pi * t), .028 * math.sin(2 * math.pi * t))) for t in [k / 10 for k in range(11)]]
    loop_tube(prop, loop, .0085, RED)
    tail = [K + V((sgn * (.006 + .012 * t), -.003 - .006 * t, -.012 - .06 * t)) for t in [k / 4 for k in range(5)]]
    loop_tube(prop, tail, .0075, RED)

# ---------------- 書き出し ----------------
MATS = {}
def material(name):
    if name in MATS: return MATS[name]
    mt = bpy.data.materials.new("M_" + name); mt.use_nodes = True
    bsdf = mt.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = .7
    ca = mt.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    mt.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = mt; return mt
OBJS, META = [], {"tris": {}, "size": {}}
def orient(bm):
    """面の向きを外向きにそろえる（three で片面の材質にできるように）。
    つながった部品ごとに巻き方向をそろえ、部品の重心から見て外向き（閉じた形なら体積が正）になるよう裏返す。
    星やひし形のような平らな一枚は重心では決まらないので、原点（形のまん中）から遠ざかる向きにする"""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    seen = set()
    for f0 in bm.faces:
        if f0 in seen: continue
        comp, stack = [], [f0]; seen.add(f0)
        while stack:
            f = stack.pop(); comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); stack.append(g)
        area = sum(f.calc_area() for f in comp)
        c = sum((f.calc_center_median() * f.calc_area() for f in comp), V()) / area
        size = max((f.calc_center_median() - c).length for f in comp) or 1
        vol = sum(f.normal.dot(f.calc_center_median() - c) * f.calc_area() for f in comp)
        if abs(vol) < .05 * area * size:                       # 平らな一枚
            vol = sum(f.normal.dot(f.calc_center_median()) * f.calc_area() for f in comp)
        if vol < 0: bmesh.ops.reverse_faces(bm, faces=comp)
def emit(name, m):
    bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=1e-6)
    orient(m.bm)
    me = bpy.data.meshes.new(name); m.bm.to_mesh(me); m.bm.free()
    me.color_attributes.active_color_name = "Color"
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob); me.materials.append(material("Drop"))
    me.calc_loop_triangles(); META["tris"][name] = len(me.loop_triangles)
    xs, ys, zs = ([v.co[i] for v in me.vertices] for i in range(3))
    META["size"][name] = [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)]   # three の x・y・z
    OBJS.append(ob); return ob
emit("SM_Money", money); emit("SM_Card", card); emit("SM_Prop", prop)
META["total_tris"] = sum(META["tris"].values())
bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "drops_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="NAME", export_vertex_color_name="Color", export_all_vertex_colors=False,
                          export_yup=True, export_apply=True, export_extras=False, export_texcoords=False, export_normals=True)
json.dump(META, open(path + ".json", "w"), ensure_ascii=False, indent=1)
if "--blend" in argv: bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
print("##DROPS##", json.dumps(META), os.path.getsize(path + ".glb"))
