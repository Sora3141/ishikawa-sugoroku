"""ふぶき小僧の姿ごとの小物。fubuki_mini.py の模型に、姿（game.js の IMP_KINDS）ごとに 1 つか 2 つ持たせる。
  king 大ふぶき      … 氷の冠（頭）
  tabi 旅がらす小僧  … 三度笠（頭、前を上げて顔が見えるように）と杖（左手）
  tsumuji つむじ小僧 … 風車（左手。羽根は three 側で回す）
  nadare なだれ入道  … 雪をかぶった金棒（左手）
  baramaki ばらまき雪んこ … 小判を盛った枡（左手）
  mini こゆき坊      … でんでん太鼓（左手）
盤に合わせるのはここだけ:
  座標は three の向き（x、上 y、手前 z）で書き、P() で Blender に直す。
  どれも、くっつける入れ物（Head＝首、ArmL＝左肩、Body＝足もと）の軸からの位置で書く。軸の位置は fubuki_mini.glb と同じ（首 (0,.5,0)、左肩 (.15,.45,.035)）。
  左手は左肩から (0,-.235,.012)（腕はまっすぐ下へ。広げるのは three 側）。右手は雪玉を持つので小物は左手。
  名前は P_<姿>_<入れ物>_<材質>。材質は Cloth（頂点色そのまま）と Ice（つやのある氷）。羽根のように回す物は末尾に _Spin を付け、原点を回す軸に置く（three の z 軸で回す）。

  blender -b --factory-startup --python tools/blender/fubuki_props.py -- --out models/fubuki
"""
import json, math, os, sys
import bpy, bmesh
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/fubuki")
os.makedirs(OUT, exist_ok=True)
for _o in list(bpy.data.objects): bpy.data.objects.remove(_o)
V = Vector

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

# three（x, y 上, z 手前）→ Blender（x, -z, y）
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
def P(x, y, z): return V((x, -z, y))
def T(pos=(0, 0, 0), rx=0.0, ry=0.0, rz=0.0, s=(1, 1, 1)):
    """three の向きで書いた置き方（回す順は three の Euler XYZ と同じ）を Blender の行列に"""
    m3 = Matrix.Translation(V(pos)) @ (Matrix.Rotation(rx, 4, "X") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rz, 4, "Z")) @ Matrix.Diagonal(V((*s, 1)))
    return C @ m3 @ C.inverted()
# Blender の基本形は自分の z 軸にそってできる。T の行列は Blender の z を three の y（上）に写すので、そのまま「three の上向きの円柱」になる

class Mesh:
    def __init__(s):
        s.bm = bmesh.new(); s.cl = s.bm.loops.layers.float_color.new("Color")
    def paint(s, faces, col):
        c = lin(col)
        for f in faces:
            for l in f.loops: l[s.cl] = c
    def new_faces(s, verts):
        vs = set(verts); return [f for f in s.bm.faces if all(v in vs for v in f.verts)]
    def cyl(s, m, r1, r2, h, seg, col, caps=True, flip=False):
        """three の y 軸にそった円柱（r1＝下、r2＝上、まん中が原点）を m で置く"""
        out = bmesh.ops.create_cone(s.bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h, matrix=m)
        fs = s.new_faces(out["verts"]); s.paint(fs, col)
        if flip: bmesh.ops.reverse_faces(s.bm, faces=fs)
        return fs
    def ball(s, m, r, col, sub=1):
        out = bmesh.ops.create_icosphere(s.bm, subdivisions=sub, radius=r, matrix=m)
        fs = s.new_faces(out["verts"]); s.paint(fs, col); return fs
    def cube(s, m, size, col):
        out = bmesh.ops.create_cube(s.bm, size=1.0, matrix=m @ T(s=size))
        fs = s.new_faces(out["verts"]); s.paint(fs, col); return fs
    def tri(s, a, b, c, col):
        f = s.bm.faces.new([s.bm.verts.new(P(*a)), s.bm.verts.new(P(*b)), s.bm.verts.new(P(*c))]); s.paint([f], col); return f

HAND = (0, -.235, .012)      # 左肩から左手
def at_hand(dx=0, dy=0, dz=0): return (HAND[0] + dx, HAND[1] + dy, HAND[2] + dz)

PARTS = []                   # (名前, Mesh, 原点（入れ物の軸から、three）)
def part(name, origin=(0, 0, 0)):
    m = Mesh(); PARTS.append((name, m, origin)); return m

# ---------------- 大ふぶき：氷の冠（頭。わら帽子の肩、首から上 .30 で半径 .2） ----------------
ice = part("P_king_Head_Ice")
ICE, ICE_HI, ICE_D, GEM = "#bfe6ff", "#f2fbff", "#8cc8f0", "#5fb8f2"
Y0, R0 = .295, .205
ice.cyl(T((0, Y0, 0)), R0, R0 - .006, .03, 24, ICE_D)
ice.cyl(T((0, Y0 + .022, 0)), R0 - .004, R0 - .01, .014, 24, ICE_HI)
N = 9
for k in range(N):
    a = 2 * math.pi * k / N                     # 0＝正面
    front = math.cos(a)
    L = .09 + .065 * max(0, front) ** 2 + .015 * (k % 2)
    x, z = math.sin(a) * (R0 - .004), math.cos(a) * (R0 - .004)
    lean = .28
    m = T((x, Y0 + .02, z), rx=lean * math.cos(a), rz=-lean * math.sin(a))
    ice.cyl(m @ T((0, L * .35, 0)), .026, .018, L * .7, 6, ICE)          # 六角の柱
    ice.cyl(m @ T((0, L * .7 + L * .15, 0)), .018, 0.0, L * .3, 6, ICE_HI, caps=False)   # とがった先
ice.ball(T((0, Y0 + .02, R0 + .012), s=(1, 1.25, .7)), .028, GEM)        # 正面の氷の玉

# ---------------- 旅がらす：三度笠（頭）と杖（左手） ----------------
kasa = part("P_tabi_Head_Cloth")
KASA, KASA_D, KASA_IN, CORD = "#d9b26a", "#b48a45", "#8a6634", "#5a3a22"
km = T((0, .325, -.05), rx=-.42)                 # 前を上げて顔が見えるように、後ろへ倒す
R, H = .3, .16
kasa.cyl(km @ T((0, H / 2, 0)), R, 0.0, H, 28, KASA, caps=False)
kasa.cyl(km @ T((0, H * .38, 0)), R - .006, 0.0, H * .76, 28, KASA_IN, caps=False, flip=True)   # 内側
for t in (.35, .62, .86):                        # 編み目の段
    r = R * (1 - t)
    kasa.cyl(km @ T((0, H * t + .002, 0)), r + .004, r - .012, .006, 28, KASA_D, caps=False)
kasa.cyl(km @ T((0, .004, 0)), R + .006, R + .002, .012, 28, KASA_D)      # ふち
kasa.cyl(km @ T((0, H + .004, 0)), .022, .012, .02, 10, KASA_D)            # てっぺん
staff = part("P_tabi_ArmL_Cloth")
WOOD, WOOD_D = "#7a5432", "#5b3c22"
staff.cyl(T(at_hand(.03, .12, .02)), .02, .017, .9, 8, WOOD)
staff.cyl(T(at_hand(.03, .58, .02)), .027, .022, .05, 8, WOOD_D)              # 上の握り
staff.cyl(T(at_hand(.03, -.33, .02)), .015, .02, .02, 8, WOOD_D)            # 石突き
staff.ball(T(at_hand(.075, .44, .03)), .04, "#e9e2cf")                       # ひょうたん（白）
staff.ball(T(at_hand(.075, .38, .03)), .052, "#e9e2cf")
staff.cyl(T(at_hand(.058, .415, .025), rz=-.6), .008, .008, .05, 6, CORD)

# ---------------- つむじ小僧：風車（左手。羽根は回す） ----------------
pin = part("P_tsumuji_ArmL_Cloth")
pin.cyl(T(at_hand(.045, .2, .03), rz=-.22), .011, .009, .43, 6, "#c9a15a")   # 外へ少し傾けて、羽根を頭から離す          # 棒
AX = at_hand(.095, .41, .06)
blades = part("P_tsumuji_ArmL_Cloth_Spin", AX)
COLS = ["#e84a5f", "#ffd23f", "#3fa7d6", "#6cc551"]
S = .17
for k in range(4):
    a = math.pi / 2 * k
    ca, sa = math.cos(a), math.sin(a)
    rot = lambda x, y, z: (x * ca - y * sa, x * sa + y * ca, z)
    # 羽根：軸から外へのびる三角を、先をめくって立たせる（表と裏）
    p0, p1, p2 = rot(0, 0, 0), rot(S, 0, 0), rot(S * .9, S * .85, .035)
    blades.tri(p0, p1, p2, COLS[k]); blades.tri(p0, p2, p1, COLS[(k + 1) % 4])
    q1 = rot(S * .12, S * .1, 0)
    blades.tri(p0, q1, rot(S * .9, S * .85, .035), COLS[k])
    blades.tri(p0, rot(S * .9, S * .85, .035), q1, COLS[(k + 1) % 4])
blades.ball(T((0, 0, .015)), .02, "#f6f4ef")

# ---------------- なだれ入道：雪をかぶった金棒（左手） ----------------
club = part("P_nadare_ArmL_Cloth")
IRON, IRON_D, SNOW = "#4a4f5c", "#2f333c", "#f4f8fc"
cm = T(at_hand(.02, .02, .02), rx=.12, rz=-.15, s=(1.5, 1.5, 1.5))
club.cyl(cm @ T((0, -.04, 0)), .016, .018, .12, 8, IRON_D)                   # 握り
club.cyl(cm @ T((0, .17, 0)), .026, .046, .3, 8, IRON)                       # 太くなる胴
for k in range(4):                                                            # いぼ
    for j in range(8):
        a = 2 * math.pi * (j + .5 * (k % 2)) / 8; y = .07 + k * .07; r = .03 + .016 * (y - .02) / .3
        club.ball(cm @ T((math.sin(a) * r, y, math.cos(a) * r)), .009, IRON_D, sub=1)
club.ball(cm @ T((0, .33, 0), s=(1, .55, 1)), .052, SNOW, sub=2)              # てっぺんの雪
club.ball(cm @ T((.02, .3, .03), s=(1, .6, 1)), .028, SNOW, sub=1)

# ---------------- ばらまき雪んこ：小判を盛った枡（左手のひらの上） ----------------
masu = part("P_baramaki_ArmL_Cloth")
MASU, MASU_D, MASU_IN, GOLD, GOLD_D = "#dcbc80", "#b8945a", "#9a7444", "#f2c14e", "#c89422"
B, Hm, Tw = .08, .09, .011
mc = at_hand(.05, -.01, .04)
masu.cube(T((mc[0], mc[1] + .004, mc[2])), (2 * B, .008, 2 * B), MASU_IN)     # 底
for sx, sz, w, d in ((1, 0, Tw, 2 * B), (-1, 0, Tw, 2 * B), (0, 1, 2 * B, Tw), (0, -1, 2 * B, Tw)):
    masu.cube(T((mc[0] + sx * (B - Tw / 2), mc[1] + Hm / 2, mc[2] + sz * (B - Tw / 2))), (w, Hm, d), MASU)
masu.cube(T((mc[0], mc[1] + Hm + .002, mc[2] + B - Tw / 2)), (2 * B + .002, .004, Tw + .002), MASU_D)   # ふちの線（手前）
for k, (dx, dy, dz, rx, rz) in enumerate(((-.018, .05, .01, .3, .2), (.02, .055, -.01, -.2, -.3), (0, .068, .005, .5, 0), (-.012, .074, -.012, -.1, .4), (.016, .08, .014, .2, -.1))):
    masu.cyl(T((mc[0] + dx * 1.45, mc[1] + dy * 1.3, mc[2] + dz * 1.45), rx=rx, rz=rz, s=(1, 1, 1.45)), .029, .029, .01, 14, GOLD if k % 2 == 0 else GOLD_D)

# ---------------- こゆき坊：でんでん太鼓（左手） ----------------
den = part("P_mini_ArmL_Cloth")
RED, CREAM, GOLD2 = "#d7263d", "#f4e6c0", "#e0b040"
den.cyl(T(at_hand(.015, .11, .012)), .01, .01, .26, 6, "#c9a15a")             # 柄
dc = at_hand(.015, .3, .012)
dm = T(dc, rx=math.pi / 2)                                                    # 面を手前（+z）に
den.cyl(dm, .08, .08, .045, 18, RED)
den.cyl(dm @ T((0, .0235, 0)), .071, .071, .003, 18, CREAM)
den.cyl(dm @ T((0, -.0235, 0)), .071, .071, .003, 18, CREAM)
den.cyl(dm, .083, .083, .009, 18, GOLD2, caps=False)
for sx in (-1, 1):                                                            # ひもの先の玉
    den.cyl(T((dc[0] + sx * .1, dc[1] - .012, dc[2]), rz=sx * 1.2), .004, .004, .06, 4, "#7a4f25")
    den.ball(T((dc[0] + sx * .13, dc[1] - .03, dc[2])), .018, "#2b2f3a")

# ---------------- 書き出し ----------------
MATS = {}
def material(name):
    if name in MATS: return MATS[name]
    mt = bpy.data.materials.new("M_" + name); mt.use_nodes = True
    bsdf = mt.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = .2 if name == "Ice" else .75
    ca = mt.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    mt.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = mt; return mt
OBJS, META = [], {"tris": {}}
for name, m, origin in PARTS:
    bm = m.bm
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    if name.endswith("_Spin"): bmesh.ops.translate(bm, verts=bm.verts, vec=-V((0, 0, 0)))   # 羽根は原点のまわりで作った
    else: bmesh.ops.translate(bm, verts=bm.verts, vec=-P(*origin))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.color_attributes.active_color_name = "Color"
    ob = bpy.data.objects.new(name, me); ob.location = P(*origin)
    bpy.context.scene.collection.objects.link(ob); me.materials.append(material("Ice" if "_Ice" in name else "Cloth"))
    me.calc_loop_triangles(); META["tris"][name] = len(me.loop_triangles)
    OBJS.append(ob)
META["total_tris"] = sum(META["tris"].values())
bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "fubuki_props")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="NAME", export_vertex_color_name="Color", export_all_vertex_colors=False,
                          export_yup=True, export_apply=True, export_texcoords=False, export_normals=True)
json.dump(META, open(path + ".json", "w"), ensure_ascii=False, indent=1)
if "--blend" in argv: bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
print("##PROPS##", json.dumps(META), os.path.getsize(path + ".glb"))
