"""海の小物：漁船・港の桟橋（床板と杭）・海の上の線路の橋脚。board3d.js の前の形（五角形の板の船、ただの箱と円柱）はなぞらず一から作った。
盤に合わせるのはここだけ（座標は three の向きで書き、書き出すときに Blender の向きへ直す）:
  SM_Boat_Blue / SM_Boat_Red  漁船（帯の色ちがい）。原点＝船のまん中の水面、舳先が +z。長さ .66・幅 .26（前と同じ）
  SM_PierDeck  桟橋の床。長さ 1（x）・幅 .5（z）・厚み .06、まん中が原点（three 側で x を区間の長さにのばし、坂に傾ける）
  SM_PierPost  桟橋の杭。高さ 1（y −.5〜.5）、太さ .09（three 側で y を杭の高さにのばす）
  SM_Bridge    線路の橋脚。高さ 1（y −.5〜.5）、x .5・z .16（three 側で y を LAND にのばす。下が海面）
  色は頂点色だけ。

  blender -b --factory-startup --python tools/blender/harbor_mini.py -- --out models/harbor
"""
import json, math, os, sys, random
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/harbor")
os.makedirs(OUT, exist_ok=True)
for _o in list(bpy.data.objects): bpy.data.objects.remove(_o)
rng = random.Random(7)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

def shade(h, k):
    h = h.lstrip("#"); c = [min(255, max(0, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(c)

def P(x, y, z): return Vector((x, -z, y))      # three（x, 上, 手前）→ Blender

class Mesh:
    """面はいつも外向き（three の座標で反時計回りに見える向き）になるよう、作る側でそろえる"""
    def __init__(s):
        s.bm = bmesh.new(); s.cl = s.bm.loops.layers.float_color.new("Color")
    def v(s, x, y, z): return s.bm.verts.new(P(x, y, z))
    def face(s, vs, col, smooth=False):
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.smooth = smooth
        cols = [col] * len(vs) if isinstance(col, str) else col
        for l, c in zip(f.loops, cols): l[s.cl] = lin(c)
        return f
    def box(s, c, h, col, top=None):
        """軸にそろった箱。c＝まん中（three）、h＝半分の大きさ。top＝上の面だけ別の色"""
        x0, x1, y0, y1, z0, z1 = c[0] - h[0], c[0] + h[0], c[1] - h[1], c[1] + h[1], c[2] - h[2], c[2] + h[2]
        V = {(i, j, k): s.v((x0, x1)[i], (y0, y1)[j], (z0, z1)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
        quads = [((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)),   # 上
                 ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),   # 下
                 ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),   # 手前 +z
                 ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)),   # 奥 −z
                 ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)),   # +x
                 ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))]   # −x
        for n, q in enumerate(quads):
            s.face([V[k] for k in q], (top if (top and n == 0) else col))
    def ring_stack(s, rings, cols, close_top=None, close_bot=None, smooth=False):
        """rings＝[[(x, y, z), …], …] 下から上。どの輪も上から見て同じ回り（x→z の回り）。cols[k]＝k 段目の側面の色"""
        R = [[s.v(*p) for p in r] for r in rings]
        n = len(rings[0])
        for k in range(len(R) - 1):
            for i in range(n):
                i2 = (i + 1) % n
                s.face([R[k][i], R[k + 1][i], R[k + 1][i2], R[k][i2]], cols[k], smooth)
        if close_top: s.face(R[-1], close_top)
        if close_bot: s.face(list(reversed(R[0])), close_bot)
        return R

def octo(r, n=8, y=0.0, sx=1.0, sz=1.0):
    return [(math.cos(2 * math.pi * k / n) * r * sx, y, math.sin(2 * math.pi * k / n) * r * sz) for k in range(n)]

# 輪の回り：three で上から見ると x→z（反時計回りに見えるのは下から）。面 [k][i]→[k+1][i]→[k+1][i2]→[k][i2] が外を向くか試して決める
def _check():
    m = Mesh(); R = m.ring_stack([octo(1, y=0), octo(1, y=1)], ["#ffffff"])
    m.bm.normal_update(); m.bm.faces.ensure_lookup_table(); f = m.bm.faces[0]
    out = f.calc_center_median(); out = Vector((out.x, out.y, 0))
    ok = f.normal.dot(out) > 0; m.bm.free(); return ok
RING_OK = _check()
def ring_fix(r): return r if RING_OK else list(reversed(r))

# ---------------- 漁船 ----------------
WHITE, HULL_LO, DECK, WOOD = "#f6f4ee", "#a8493a", "#8fa39a", "#9a7552"
def boat(band):
    m = Mesh()
    NZ = 14
    def sec(u):
        z = -.30 + .66 * u
        bow = max(0, (u - .52) / .48)
        w = .128 * (1 - bow ** 1.7) * (1 - .1 * max(0, .12 - u) / .12)
        w = max(w, .004)
        ys = .095 + .055 * bow ** 1.6 + .006 * (1 - u)      # 舷のふち（へさきほど高い）
        yk = -.035 + .02 * bow                                 # 竜骨
        return z, w, ys, yk
    # 断面の点（右舷の下から上、甲板のまん中、左舷の上から下）。色は区間ごと
    def ring(u):
        z, w, ys, yk = sec(u)
        pts = [(0, yk), (.72 * w, yk + .012), (w, 0.0), (w, ys - .028), (w * .97, ys), (w * .82, ys - .004), (0, ys - .03),
               (-w * .82, ys - .004), (-w * .97, ys), (-w, ys - .028), (-w, 0.0), (-.72 * w, yk + .012)]
        return [(x, y, z) for x, y in pts]
    segc = [HULL_LO, HULL_LO, WHITE, band, shade(WHITE, .92), DECK, DECK, shade(WHITE, .92), band, WHITE, HULL_LO, HULL_LO]
    rings = [ring(j / NZ) for j in range(NZ + 1)]
    R = [[m.v(*p) for p in r] for r in rings]
    n = len(rings[0])
    for k in range(NZ):
        for i in range(n):
            i2 = (i + 1) % n
            f = m.face([R[k][i], R[k][i2], R[k + 1][i2], R[k + 1][i]], segc[i], smooth=False)
    # 船尾の板（とも）
    m.face(list(R[0]), [HULL_LO, HULL_LO, WHITE, band, WHITE, DECK, DECK, DECK, WHITE, band, WHITE, HULL_LO])
    # 操舵室（後ろ寄り）
    _, _, ysm, _ = sec(.27)
    dy = ysm - .03
    m.box((0, dy + .055, -.13), (.075, .055, .065), WHITE)
    m.box((0, dy + .075, -.0645), (.06, .022, .002), "#2a3c4f")          # 前の窓
    for sx in (-1, 1): m.box((sx * .0755, dy + .075, -.13), (.002, .02, .045), "#2a3c4f")  # 横の窓
    m.box((0, dy + .117, -.13), (.088, .008, .08), "#4f7fae" if band != "#2f6fb0" else "#d8e4ec")  # 屋根
    # マストと集魚灯の線
    mz, top = .03, dy + .30
    m.box((0, dy + .15, mz), (.007, .15, .007), "#5a5a5a")
    m.box((0, dy + .22, mz), (.06, .004, .004), "#5a5a5a")               # 横木
    m.box((.012, top - .015, mz), (.012, .012, .002), "#e2463a")         # 旗
    lamps = []
    zb, yb = .33, sec(.95)[2] + .02
    zs, ysn = -.27, sec(.02)[2] + .06
    for t in [k / 5 for k in range(1, 5)]:
        lamps.append((0, top - .02 + (yb - top) * t - .03 * math.sin(math.pi * t), mz + (zb - mz) * t))
        lamps.append((0, top - .02 + (ysn - top) * t - .03 * math.sin(math.pi * t), mz + (zs - mz) * t))
    for x, y, z in lamps:
        m.box((x, y, z), (.011, .011, .011), "#fff3c4")
    # 甲板の木箱（とも）
    m.box((0, dy + .02, -.24), (.05, .02, .025), "#e08a2e")
    return m

# ---------------- 桟橋 ----------------
deck = Mesh()
NP = 9
for k in range(NP):
    x0 = -.5 + k / NP; x1 = x0 + 1 / NP - .012
    c = shade(WOOD, [1.0, .9, 1.08, .95, 1.03][k % 5])
    deck.box(((x0 + x1) / 2, .015, 0), ((x1 - x0) / 2, .015, .25), shade(c, .8), top=c)
for zz in (-.2, .2):
    deck.box((0, -.015, zz), (.5, .015, .025), shade(WOOD, .62))
for zz in (-.235, .235):                                     # ふちのかまち（少し高い）
    deck.box((0, .036, zz), (.5, .006, .012), shade(WOOD, .75))

post = Mesh()
def post_col(k):
    return ["#3c4a3a", "#4f5a44", shade(WOOD, .72), shade(WOOD, .8), shade(WOOD, .86)][min(k, 4)]
ys = [-.5, -.36, -.22, .1, .42, .5]
post.ring_stack([ring_fix(octo(.045, 8, y)) for y in ys], [post_col(k) for k in range(len(ys) - 1)], close_top=shade(WOOD, .95))

# ---------------- 橋脚 ----------------
bridge = Mesh()
def foot(y, grow=0.0):
    k = 1 + .08 * (.5 - y) / 1.0 + grow             # 下ほど少し太い
    hx, hz, tip = .205 * k, .08 * k, .25 * k
    pts = [(tip, 0), (hx, hz), (-hx, hz), (-tip, 0), (-hx, -hz), (hx, -hz)]   # 両はしが水切りの形
    return [(x, y, z) for x, z in pts]
STONE = "#c9c3b6"
levels = [-.5, -.38, -.22, -.06, .1, .26, .40]
cols = ["#6f6f64", shade(STONE, .78)] + [shade(STONE, [.95, 1.02, .92, 1.0][k % 4]) for k in range(len(levels) - 3)]
bridge.ring_stack([ring_fix(foot(y)) for y in levels], cols, close_bot="#5a5a52")
# 上の台（少し張り出す）
capr = [ring_fix(foot(y, .14)) for y in (.40, .5)]
R = bridge.ring_stack(capr, [shade(STONE, 1.1)], close_top=shade(STONE, 1.15), close_bot=shade(STONE, .8))

# ---------------- 書き出し ----------------
MATS = {}
def material(name):
    if name in MATS: return MATS[name]
    mt = bpy.data.materials.new("M_" + name); mt.use_nodes = True
    bsdf = mt.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = .8
    ca = mt.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    mt.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = mt; return mt
OBJS, META = [], {"tris": {}, "size": {}, "flipped": {}}
def emit(name, m):
    bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(name); m.bm.to_mesh(me); m.bm.free()
    me.color_attributes.active_color_name = "Color"
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob); me.materials.append(material("Harbor"))
    me.calc_loop_triangles(); META["tris"][name] = len(me.loop_triangles)
    xs, ys_, zs = ([v.co[i] for v in me.vertices] for i in range(3))
    META["size"][name] = [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys_) - min(ys_), 3)]
    OBJS.append(ob); return ob
emit("SM_Boat_Blue", boat("#2f6fb0")); emit("SM_Boat_Red", boat("#c23b2e"))
emit("SM_PierDeck", deck); emit("SM_PierPost", post); emit("SM_Bridge", bridge)
META["ring_ok"] = RING_OK
bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "harbor_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="NAME", export_vertex_color_name="Color", export_all_vertex_colors=False,
                          export_yup=True, export_apply=True, export_extras=False, export_texcoords=False, export_normals=True)
json.dump(META, open(path + ".json", "w"), ensure_ascii=False, indent=1)
if "--blend" in argv: bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
print("##HARBOR##", json.dumps(META), os.path.getsize(path + ".glb"))
