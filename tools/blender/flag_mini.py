"""目的地の旗（目的地の駅の屋根に立つ）。board3d.js の前の旗（棒と赤い三角）の形はなぞらず一から作った。
盤に合わせるのはここだけ:
  足もと（棒の下の端）が原点、上が three の +y。高さ 1.2 単位ほど（前の旗の棒は 1.1）。
  布は +x へのびる（棒は原点の上）。カメラは南（three の +z）から見るので、布の表は +z。
  部品は 2 つ:
    SM_Pole   棒・台・てっぺんの金の玉・ふさ（動かさない）
    SM_Cloth  布と星（three 側で頂点を毎コマずらしてはためかせる）。extras: hoist＝布の棒側の x、width＝布の長さ
  色は頂点色だけ。両面は three 側（DoubleSide）。

  blender -b --factory-startup --python tools/blender/flag_mini.py -- --out models/flag
"""
import json, math, os, sys
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/flag")
os.makedirs(OUT, exist_ok=True)
for _o in list(bpy.data.objects): bpy.data.objects.remove(_o)
V = Vector

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

def shade(h, k):
    h = h.lstrip("#"); c = [min(255, max(0, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(c)

# 色（sRGB）
LACQ, WOOD_D = "#5a2f22", "#4a3020"
GOLD, GOLD_D = "#f0c040", "#b8841c"
RED = "#d9283f"
WHITE = "#fbf7ee"
CORD = "#e23a3a"

class Mesh:
    def __init__(s):
        s.bm = bmesh.new(); s.cl = s.bm.loops.layers.float_color.new("Color")
    def face(s, vs, cols, smooth=True):
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.smooth = smooth
        for l, c in zip(f.loops, cols): l[s.cl] = lin(c)
        return f
    def lathe(s, prof, col, seg=10, cx=0.0, cz=0.0, caps=True):
        """prof＝[(r, z), …] 下から上。col(z)→色。z 軸まわり"""
        rings = [[s.bm.verts.new(V((cx + math.cos(2 * math.pi * m / seg) * r, math.sin(2 * math.pi * m / seg) * r, cz + z))) for m in range(seg)] for r, z in prof]
        for k in range(len(prof) - 1):
            for m in range(seg):
                m2 = (m + 1) % seg
                c0, c1 = col(prof[k][1]), col(prof[k + 1][1])
                s.face([rings[k][m], rings[k][m2], rings[k + 1][m2], rings[k + 1][m]], [c0, c0, c1, c1])
        if caps:
            if prof[0][0] > 1e-4: s.face(list(reversed(rings[0])), [col(prof[0][1])] * seg)
            if prof[-1][0] > 1e-4: s.face(rings[-1], [col(prof[-1][1])] * seg)
    def tube(s, pts, rad, col, seg=6):
        n = len(pts); rings = []
        for k, p in enumerate(pts):
            t = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
            u = t.cross(V((0, 0, 1))) if abs(t.z) < .95 else t.cross(V((1, 0, 0)))
            u.normalize(); w = t.cross(u)
            r = rad(k / (n - 1)) if callable(rad) else rad
            rings.append([s.bm.verts.new(p + (u * math.cos(2 * math.pi * m / seg) + w * math.sin(2 * math.pi * m / seg)) * r) for m in range(seg)])
        for k in range(n - 1):
            for m in range(seg):
                m2 = (m + 1) % seg
                s.face([rings[k][m], rings[k][m2], rings[k + 1][m2], rings[k + 1][m]], [col] * 4)

# ---------------- 棒 ----------------
POLE_H, R0, R1 = 1.10, .030, .024
pole = Mesh()
# 台：木の丸い台座（屋根に置く。低い円すい台に金の縁）
pole.lathe([(0, 0), (.085, 0), (.085, .018), (.074, .03), (.052, .05), (.040, .062), (0, .062)],
           lambda z: GOLD_D if z < .02 else WOOD_D, seg=14, caps=False)
# 棒：漆塗り。下の金具・まん中の金の帯・上の金具（色の変わり目は輪を 2 重にして色をくっきり分ける）
def pole_r(z): return R0 + (R1 - R0) * z / POLE_H
BANDS = [(.04, .10, GOLD, .005), (.10, .52, LACQ, 0), (.52, .55, GOLD, .004), (.55, POLE_H - .03, LACQ, 0), (POLE_H - .03, POLE_H, GOLD, .004)]
for z0, z1, c, dr in BANDS:
    pole.lathe([(pole_r(z0) + dr, z0), (pole_r(z1) + dr, z1)], lambda z, c=c, z0=z0: shade(c, .9 + .25 * z / POLE_H) if c == LACQ else c, seg=8, caps=dr > 0)
# てっぺん：受け皿と金の玉（宝珠形：玉の上が少しとがる）
TOPZ = POLE_H
pole.lathe([(.024, TOPZ), (.042, TOPZ + .016), (.030, TOPZ + .028)], lambda z: GOLD_D, seg=12, caps=False)
ball = []
for j in range(11):
    e = -math.pi / 2 + math.pi * j / 10
    r = .052 * math.cos(e) * (1 - .25 * max(0, math.sin(e)) ** 3)
    z = TOPZ + .075 + .050 * math.sin(e) + .03 * max(0, math.sin(e)) ** 6
    ball.append((max(r, 0) if j < 10 else 0, z))
pole.lathe(ball, lambda z: GOLD if z > TOPZ + .085 else shade(GOLD, .9), seg=12, caps=False)
# ふさ：受け皿の下から左（布の反対側）へ垂れる赤いひもと金のふさ
cord = [V((-.032 - .025 * math.sin(math.pi * t) * .6 - .012 * t, -.01, TOPZ + .02 - .16 * t)) for t in [k / 6 for k in range(7)]]
pole.tube(cord, .006, CORD, seg=5)
end = cord[-1]
pole.lathe([(0, -.075), (.013, -.072), (.021, -.05), (.017, -.012), (.010, 0)],
           lambda z: GOLD, seg=8, cx=end.x, cz=end.z, caps=False)

# ---------------- 布 ----------------
HOIST, W, H, TOP = .034, .62, .38, POLE_H - .035
NOTCH = .13                      # 燕尾の切れこみ
ZC = TOP - H / 2
NU, NV = 18, 8
cloth = Mesh()
def clothP(u, v):
    x = HOIST + u * (W - NOTCH * (1 - abs(2 * v - 1)))
    h = H / 2 * (1 - .14 * u)
    z = ZC + (2 * v - 1) * h - .015 * u * u    # 先は少し垂れる
    return V((x, 0, z))
def clothC(i, v):
    """i＝面の列（色は列ごとにくっきり）、v＝高さ（明るさだけ）"""
    if i == 0: return shade(WHITE, .92 + .08 * v)        # 棒に通す白い乳（袋）
    if i == NU - 1: return shade(GOLD, .94 + .08 * v)     # 先の金のふち（燕尾に沿う）
    return shade(RED, .86 + .16 * v)
vs = [[cloth.bm.verts.new(clothP(i / NU, j / NV)) for j in range(NV + 1)] for i in range(NU + 1)]
for i in range(NU):
    for j in range(NV):
        q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        cloth.face([vs[a][b] for a, b in q], [clothC(i, b / NV) for a, b in q])
# 星：表と裏に、金のふちの上に白い星
SX = HOIST + .30
def star(y, R, col, flip):
    pts = []
    for k in range(10):
        a = math.pi / 2 + math.pi * k / 5
        r = R if k % 2 == 0 else R * .42
        pts.append(V((SX + math.cos(a) * r, y, ZC + .005 + math.sin(a) * r)))
    c = cloth.bm.verts.new(V((SX, y, ZC + .005)))
    ring = [cloth.bm.verts.new(p) for p in pts]
    for k in range(10):
        f = [c, ring[k], ring[(k + 1) % 10]]
        cloth.face(f[::-1] if flip else f, [col] * 3, smooth=False)
for sgn in (-1, 1):
    star(sgn * .003, .098, GOLD, sgn > 0)
    star(sgn * .006, .078, WHITE, sgn > 0)

# ---------------- 書き出し ----------------
MATS = {}
def material(name):
    if name in MATS: return MATS[name]
    mt = bpy.data.materials.new("M_" + name); mt.use_nodes = True
    bsdf = mt.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = .8
    ca = mt.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    mt.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = mt; return mt
OBJS, META = [], {"tris": {}}
def emit(name, m, mat, extras=None):
    bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(name); m.bm.to_mesh(me); m.bm.free()
    me.color_attributes.active_color_name = "Color"
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob); me.materials.append(material(mat))
    for k, v in (extras or {}).items(): ob[k] = v
    me.calc_loop_triangles(); META["tris"][name] = len(me.loop_triangles)
    OBJS.append(ob); return ob

emit("SM_Pole", pole, "Pole")
emit("SM_Cloth", cloth, "Cloth", {"hoist": HOIST, "width": W})
zs_all = [v.co.z for o in OBJS for v in o.data.vertices]
META["height"] = round(max(zs_all), 3); META["total_tris"] = sum(META["tris"].values())
bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "flag_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="NAME", export_vertex_color_name="Color", export_all_vertex_colors=False,
                          export_yup=True, export_apply=True, export_extras=True, export_texcoords=False, export_normals=True)
json.dump(META, open(path + ".json", "w"), ensure_ascii=False, indent=1)
if "--blend" in argv: bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
print("##FLAG##", json.dumps(META), os.path.getsize(path + ".glb"))
