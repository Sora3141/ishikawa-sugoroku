"""盤の木の台のふち（額縁）と銘板。board3d.js の前の形（4 本の箱と平らな板）はなぞらず一から作った。
台の大きさは盤ごとに決まるので、ふちは「まっすぐな 1 区間」と「角」に分けて作り、three 側で並べる。
盤に合わせるのはここだけ（座標は three の向き：x, 上, 手前で書き、書き出すときに Blender の向きへ直す）:
  高さは盤の高さそのまま（上の面 y .5、下 −2.4。海面は .02）。
  ふちの断面は a（ふちの内側の線から外へ）と y で決める。内側の線は前のふちの内側（台の端から .5 内）、外のすそは a 1.58（前の台の箱の外 1.5 のすぐ外）。
  SM_RimStraight  まっすぐな区間。x 0〜1（three 側で長さにのばす）、外が +z。UV：u＝x、v＝断面にそった長さ ÷ 1.5（木目の絵用）
  SM_RimCorner    角。内側の角が原点で、+x と +z の間の 4 分の 1 を回して丸めた角。UV：u＝弧の長さ ÷ 6、v は同じ
  SM_RimBrass     角の真ちゅうの金具（角の上に L 字、びょう付き）。原点と向きは SM_RimCorner と同じ
  SM_Plate        銘板の台（真ちゅう、ねじ 4 本）。まん中が原点、幅 6.1（x）・奥行き 1（z）、下が y .5
  SM_PlateFace    銘板の文字を貼る面（UV 0〜1、three 側で前と同じ文字の絵を貼る）
  色は頂点色（木の部分は three 側で木目の絵を掛ける）。

  blender -b --factory-startup --python tools/blender/frame_mini.py -- --out models/frame
"""
import json, math, os, sys
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/frame")
os.makedirs(OUT, exist_ok=True)
for _o in list(bpy.data.objects): bpy.data.objects.remove(_o)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

def shade(h, k):
    h = h.lstrip("#"); c = [min(255, max(0, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(c)

def P(x, y, z): return Vector((x, -z, y))      # three → Blender

class Mesh:
    def __init__(s, uv=False):
        s.bm = bmesh.new(); s.cl = s.bm.loops.layers.float_color.new("Color")
        s.uv = s.bm.loops.layers.uv.new("UVMap") if uv else None
    def v(s, x, y, z): return s.bm.verts.new(P(x, y, z))
    def face(s, vs, col, uvs=None, smooth=False):
        try: f = s.bm.faces.new(vs)
        except ValueError: return None
        f.smooth = smooth
        cols = [col] * len(vs) if isinstance(col, str) else col
        for k, (l, c) in enumerate(zip(f.loops, cols)):
            l[s.cl] = lin(c)
            if s.uv is not None and uvs: l[s.uv].uv = uvs[k]
        return f
    def box(s, c, h, col):
        x0, x1, y0, y1, z0, z1 = c[0] - h[0], c[0] + h[0], c[1] - h[1], c[1] + h[1], c[2] - h[2], c[2] + h[2]
        V = {(i, j, k): s.v((x0, x1)[i], (y0, y1)[j], (z0, z1)[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
        for q in [((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
                  ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)),
                  ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))]:
            s.face([V[k] for k in q], col)

# ---------------- 断面（a＝内側の線から外へ、y＝高さ）。内側の下 → 上 → 外 → すその下 ----------------
WOOD_TOP, WOOD_MID, WOOD_DK, WOOD_IN, WOOD_BEAD, WOOD_BASE = "#b07a48", "#946238", "#7a4c2a", "#6b4226", "#c99258", "#5c381d"
PROF = [  # (a, y, この点から次の点までの色)
    (0.00, -.35, WOOD_IN), (0.00, .40, shade(WOOD_TOP, .9)), (.03, .47, WOOD_TOP), (.08, .50, WOOD_TOP),
    (.30, .50, WOOD_BEAD), (.32, .53, WOOD_BEAD), (.36, .55, WOOD_BEAD), (.40, .55, WOOD_BEAD), (.44, .53, WOOD_BEAD),
    (.46, .50, WOOD_TOP), (.88, .50, shade(WOOD_TOP, .96)), (.97, .47, shade(WOOD_TOP, .9)), (1.03, .41, WOOD_MID),
    (1.06, .32, WOOD_MID), (1.06, .02, shade(WOOD_MID, .85)), (1.09, -.04, WOOD_DK), (1.13, -.05, WOOD_DK),
    (1.17, -.11, WOOD_DK), (1.24, -.17, WOOD_DK), (1.32, -.20, shade(WOOD_DK, .9)), (1.32, -.29, WOOD_MID),
    (1.47, -.33, WOOD_MID), (1.52, -.40, shade(WOOD_DK, .92)), (1.52, -2.13, WOOD_BASE), (1.58, -2.2, WOOD_BASE),
    (1.58, -2.4, WOOD_BASE), (1.30, -2.4, WOOD_BASE)]
ARC = [0.0]
for k in range(1, len(PROF)):
    ARC.append(ARC[-1] + math.hypot(PROF[k][0] - PROF[k - 1][0], PROF[k][1] - PROF[k - 1][1]))

# 外向きの面になる回りを試して決める（断面を内側の下から上へたどり、x を進めた面）
def straight():
    m = Mesh(uv=True)
    A = [m.v(0, y, a) for a, y, _ in PROF]; B = [m.v(1, y, a) for a, y, _ in PROF]
    for k in range(len(PROF) - 1):
        v0, v1 = ARC[k] / 1.5, ARC[k + 1] / 1.5
        m.face([A[k], A[k + 1], B[k + 1], B[k]], PROF[k][2], [(0, v0), (0, v1), (1, v1), (1, v0)])
    return m

def corner(NS=14):
    m = Mesh(uv=True)
    rings = []
    for j in range(NS + 1):
        ph = math.pi / 2 * j / NS            # 0＝外が +z、90°＝外が +x
        rings.append([m.v(a * math.sin(ph), y, a * math.cos(ph)) for a, y, _ in PROF])
    for j in range(NS):
        for k in range(len(PROF) - 1):
            a0, a1 = PROF[k][0], PROF[k + 1][0]
            u0 = lambda a, jj: -a * (math.pi / 2) * jj / NS / 6
            v0, v1 = ARC[k] / 1.5, ARC[k + 1] / 1.5
            m.face([rings[j][k], rings[j][k + 1], rings[j + 1][k + 1], rings[j + 1][k]], PROF[k][2],
                   [(u0(a0, j), v0), (u0(a1, j), v1), (u0(a1, j + 1), v1), (u0(a0, j + 1), v0)])
    return m

# ---------------- 角の真ちゅう ----------------
BRASS, BRASS_HI, BRASS_D = "#d8b25a", "#f3d98b", "#9c7a2c"
def brass():
    m = Mesh()
    Y0, Y1, A0, A1, NS, ARM = .502, .53, .52, .9, 10, 1.3
    def strip(pts_in, pts_out):
        """内と外の点の列（上から見て）から、厚みのある帯"""
        n = len(pts_in)
        T = [[m.v(x, Y1, z) for x, z in pts] for pts in (pts_in, pts_out)]
        Bm = [[m.v(x, Y0, z) for x, z in pts] for pts in (pts_in, pts_out)]
        for k in range(n - 1):
            m.face([T[0][k], T[1][k], T[1][k + 1], T[0][k + 1]], BRASS)            # 上
            m.face([T[1][k], Bm[1][k], Bm[1][k + 1], T[1][k + 1]], BRASS_D)       # 外の横
            m.face([T[0][k + 1], Bm[0][k + 1], Bm[0][k], T[0][k]], BRASS_D)       # 内の横
        for e, kk in ((0, 0), (1, n - 1)):
            q = [T[0][kk], Bm[0][kk], Bm[1][kk], T[1][kk]]
            m.face(q if e == 0 else q[::-1], BRASS_D)
    # 角の弧と、両方の辺へのびる腕（x<0 は手前の辺、z<0 は右の辺）
    arc_in = [(-ARM, A0)] + [(A0 * math.sin(math.pi / 2 * j / NS), A0 * math.cos(math.pi / 2 * j / NS)) for j in range(NS + 1)] + [(A0, -ARM)]
    arc_out = [(-ARM, A1)] + [(A1 * math.sin(math.pi / 2 * j / NS), A1 * math.cos(math.pi / 2 * j / NS)) for j in range(NS + 1)] + [(A1, -ARM)]
    strip(arc_in, arc_out)
    # びょう（小さな頭）
    for x, z in [(-ARM + .15, .71), (-.55, .71), (.71, -ARM + .15), (.71, -.55), (.71 * .7071, .71 * .7071)]:
        m.box((x, Y1 + .008, z), (.035, .008, .035), BRASS_HI)
    return m

# ---------------- 銘板 ----------------
def plate():
    m = Mesh()
    HW, HD, Y0, Y1, R, B = 3.06, .5, .5, .56, .1, .05      # 文字の面が前の絵と同じ横長（8.2:1）になる大きさ
    def rr(hw, hd, r, n=4):
        pts = []
        for cx, cz, a0 in ((hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180), (hw - r, -hd + r, 270)):
            for k in range(n + 1):
                a = math.radians(a0 + 90 * k / n); pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
        return pts   # 上から見て x→z の回り
    lv = [(rr(HW, HD, R), Y0, BRASS_D), (rr(HW, HD, R), Y1 - .02, BRASS), (rr(HW - B, HD - B, R - .03), Y1, BRASS_HI)]
    R_ = [[m.v(x, y, z) for x, z in pts] for pts, y, _ in lv]
    n = len(R_[0])
    for k in range(len(R_) - 1):
        for i in range(n):
            i2 = (i + 1) % n
            m.face([R_[k][i], R_[k + 1][i], R_[k + 1][i2], R_[k][i2]], lv[k][2])
    # 上の面（まん中は文字の面がのるので、ふちの帯だけ。内側の四角へつなぐ）
    inner = [m.v(x, Y1, z) for x, z in rr(HW - B - .14, HD - B - .1, .04)]
    for i in range(n):
        i2 = (i + 1) % n
        m.face([R_[-1][i], R_[-1][i2], inner[i2], inner[i]], BRASS_HI)
    m.face(list(reversed(inner)), "#c99a3c")      # 文字の面の下（見えないふた）
    for x in (-HW + .2, HW - .2):
        for z in (-HD + .18, HD - .18):
            m.box((x, Y1 + .008, z), (.04, .008, .04), BRASS_D)
    face = Mesh(uv=True)
    fw, fd = HW - B - .14, HD - B - .1
    q = [face.v(-fw, Y1 + .003, fd), face.v(fw, Y1 + .003, fd), face.v(fw, Y1 + .003, -fd), face.v(-fw, Y1 + .003, -fd)]
    face.face(q, "#ffffff", [(0, 1), (1, 1), (1, 0), (0, 0)])   # glTF は v を上下返すので、手前が v＝1（盤で正しく読める向き）
    return m, face, (fw * 2, fd * 2)

# ---------------- 書き出し ----------------
MATS = {}
def material(name):
    if name in MATS: return MATS[name]
    mt = bpy.data.materials.new("M_" + name); mt.use_nodes = True
    bsdf = mt.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = .7
    ca = mt.node_tree.nodes.new("ShaderNodeAttribute"); ca.attribute_name = "Color"
    mt.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    MATS[name] = mt; return mt
OBJS, META = [], {"tris": {}}
def emit(name, m, mat):
    bmesh.ops.remove_doubles(m.bm, verts=m.bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(name); m.bm.to_mesh(me); m.bm.free()
    me.color_attributes.active_color_name = "Color"
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob); me.materials.append(material(mat))
    me.calc_loop_triangles(); META["tris"][name] = len(me.loop_triangles)
    OBJS.append(ob); return ob
emit("SM_RimStraight", straight(), "Wood"); emit("SM_RimCorner", corner(), "Wood"); emit("SM_RimBrass", brass(), "Brass")
pm, pf, fsize = plate()
emit("SM_Plate", pm, "Brass"); emit("SM_PlateFace", pf, "Face")
META["face_size"] = [round(v, 3) for v in fsize]
META["profile_arc"] = round(ARC[-1], 3)
bpy.ops.object.select_all(action="DESELECT")
for o in OBJS: o.select_set(True)
path = os.path.join(OUT, "frame_mini")
bpy.ops.export_scene.gltf(filepath=path + ".glb", use_selection=True, export_format="GLB", export_vertex_color="NAME", export_vertex_color_name="Color", export_all_vertex_colors=False,
                          export_yup=True, export_apply=True, export_extras=False, export_texcoords=True, export_normals=True)
json.dump(META, open(path + ".json", "w"), ensure_ascii=False, indent=1)
if "--blend" in argv: bpy.ops.wm.save_as_mainfile(filepath=path + ".blend")
print("##FRAME##", json.dumps(META), os.path.getsize(path + ".glb"))
