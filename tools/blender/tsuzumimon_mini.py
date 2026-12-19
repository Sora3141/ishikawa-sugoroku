"""金沢駅の鼓門（ミニチュアのジオラマ風）。一から作り直した版。
本物（高さ 13.7 m、2005 年）の写真で確かめた形：
  - 柱は 2 本。それぞれ平たい集成材の板が右まわり・左まわりの 2 方向に斜めに走って交わる格子で、
    下が太く上で少しくびれる鼓の形。てっぺんを横の帯で締める
  - 柱の上に木のブロックを 3 段、外へ広がるように積んだ受け（鼓の頭のように開く）
  - 屋根は左右のはしが反り上がり、裏は四角い升目の格天井。上は灰色の金属板
  - 柱の足もとは低い丸い石の台
単位は盤の座標（three.js の 1）。Z 上、正面 = −Y（glTF では +Z = 駅の向き）。原点は門のまん中の地面。
質感（木目・石・金属）と隅の暗がり（AO）を 1 枚の絵に焼き込み、three.js では MeshStandardMaterial で描く。

  blender -b --factory-startup --python tools/blender/tsuzumimon_mini.py -- --out models/tsuzumimon/tsuzumimon_mini
"""
import math, os, random, sys
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/tsuzumimon/tsuzumimon_mini")
TEX = 1024
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
WOOD, DARK, METAL, STONE = 0, 1, 2, 3

# ---- 寸法（本物の写真の比率を、今の盤の鼓門の大きさ＝高さ約 1 に合わせる）
PX = 0.32                 # 柱の x（間隔は屋根の幅の約半分）
BASE_H = 0.045            # 石の台の高さ
COL_TOP = 0.655           # 格子の柱の上のはし
RB, RT = 0.15, 0.112      # 格子の下と上の半径（下が太い。太さは高さの約 3 分の 1）
NB = 10                   # 1 方向の板の数（2 方向で 18 枚）
TWIST = math.radians(62)  # 板が下から上までに回る角度
HW, HD = 0.68, 0.28       # 屋根の半幅・半奥行き
def z_bot(x): return 0.84 + 0.10 * (abs(x) / HW) ** 2.2    # 屋根の裏（はしほど高く反る）
def z_top(x): return 0.96 + 0.022 * (abs(x) / HW) ** 2.2   # 屋根の上（ほぼ平ら、はしだけ少し上がる）
DECK = 0.028              # 屋根板の厚さ

parts = []
def mesh(name, verts, faces, mat, tint=0.0):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    a = me.attributes.new("mi", "INT", "FACE")   # 材質の番号（まとめた後に入れる）
    for d in a.data: d.value = mat
    ob["tint"] = tint; parts.append(ob); return ob

def hexa(name, v8, mat, tint=0.0):
    """8 頂点（下の 4 つ・上の 4 つ、どちらも同じまわり順）の箱"""
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(name, v8, f, mat, tint)

def box(name, c, size, mat, rotz=0.0, tint=0.0):
    sx, sy, sz = (s / 2 for s in size); ca, sa = math.cos(rotz), math.sin(rotz)
    v = []
    for dz in (-sz, sz):
        for dx, dy in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            v.append((c[0] + dx * ca - dy * sa, c[1] + dx * sa + dy * ca, c[2] + dz))
    return hexa(name, v, mat, tint)

def prism(name, c, r0, r1, z0, z1, n, mat, rot=0.0):
    v = [(c[0] + r * math.cos(rot + 2 * math.pi * i / n), c[1] + r * math.sin(rot + 2 * math.pi * i / n), z)
         for r, z in ((r0, z0), (r1, z1)) for i in range(n)]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, v, f, mat)

def sweep_x(name, x0, x1, n, y0, y1, zlo, zhi, mat, tint=0.0):
    """x の向きに曲がった帯（各 x で y0..y1、zlo(x)..zhi(x)）"""
    v, f = [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        v += [(x, y0, zlo(x)), (x, y1, zlo(x)), (x, y1, zhi(x)), (x, y0, zhi(x))]
    for i in range(n):
        a, b = 4 * i, 4 * (i + 1)
        for k in range(4):
            f.append((a + k, b + k, b + (k + 1) % 4, a + (k + 1) % 4))
    f.append((3, 2, 1, 0)); f.append((b, b + 1, b + 2, b + 3))
    return mesh(name, v, f, mat, tint)

def board(name, p0, p1, w, t, mat, tint):
    """p0 から p1 へまっすぐの平たい板。幅 w は柱のまわりの向き、厚さ t は外向き"""
    p0, p1 = Vector(p0), Vector(p1); ax = (p1 - p0).normalized()
    mid = (p0 + p1) / 2; out = Vector((mid.x - cx, mid.y, 0)).normalized()
    tan = ax.cross(out).normalized(); out = tan.cross(ax).normalized()
    v = []
    for p in (p0, p1):
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(p + tan * (a * w / 2) + out * (b * t / 2))
    return hexa(name, v, mat, tint)

# ---- 柱
for side, cx in (("L", -PX), ("R", PX)):
    prism(f"base{side}", (cx, 0), 0.188, 0.18, 0.0, BASE_H, 28, STONE)                 # 丸い石の台
    prism(f"plinth{side}", (cx, 0), 0.158, 0.154, BASE_H, BASE_H + 0.012, 18, DARK)      # 柱の根もとの木の輪
    z0, z1 = BASE_H + 0.006, COL_TOP
    for hand, dr in ((1, 0.0), (-1, 0.0125)):        # 右まわりの板と、その外を左まわりの板
        off = 0.0 if hand == 1 else math.pi / NB
        for k in range(NB):
            a0 = off + 2 * math.pi * k / NB; a1 = a0 + hand * TWIST
            p0 = (cx + (RB + dr) * math.cos(a0), (RB + dr) * math.sin(a0), z0)
            p1 = (cx + (RT + dr) * math.cos(a1), (RT + dr) * math.sin(a1), z1)
            board(f"slat{side}{hand}{k}", p0, p1, 0.042, 0.012, WOOD, random.uniform(-0.1, 0.1))
    prism(f"band{side}", (cx, 0), 0.13, 0.13, COL_TOP - 0.022, COL_TOP + 0.018, 16, DARK)   # てっぺんを締める帯
    # 受け：外へ広がるブロック 3 段（段ごとに向きを半分ずらす）
    zc = COL_TOP + 0.018
    prism(f"core{side}", (cx, 0), 0.1, 0.1, zc, z_bot(cx) - 0.03, 12, DARK)
    for tier, (r, sz, h, n, rot) in enumerate(((0.11, (0.08, 0.045), 0.042, 8, 0.0),
                                                (0.15, (0.09, 0.055), 0.048, 8, math.pi / 8),
                                                (0.185, (0.11, 0.075), z_bot(cx) - zc - 0.09, 8, 0.0))):
        for k in range(n):
            a = rot + 2 * math.pi * k / n
            box(f"blk{side}{tier}{k}", (cx + r * math.cos(a), r * math.sin(a), zc + h / 2), (sz[0], sz[1], h),
                DARK, rotz=a, tint=random.uniform(-0.08, 0.08))
        zc += h

# ---- 屋根：反った屋根板・まわりの框・裏の格天井・上の金属板
SEG = 22
sweep_x("deck", -HW, HW, SEG, -HD, HD, lambda x: z_top(x) - DECK, z_top, WOOD)
sweep_x("cap", -HW + 0.012, HW - 0.012, SEG, -HD + 0.012, HD - 0.012, z_top, lambda x: z_top(x) + 0.006, METAL)
for j, y in enumerate((-HD, HD)):                                                   # 前と後ろの框（厚い帯）
    sweep_x(f"fascia{j}", -HW, HW, SEG, y - 0.011, y + 0.011, z_bot, lambda x: z_top(x) + 0.004, DARK)
for j, y in enumerate((-0.14, 0.0, 0.14)):                                          # 格天井の縦の桁（x の向き）
    sweep_x(f"girder{j}", -HW, HW, SEG, y - 0.007, y + 0.007, lambda x: z_bot(x) + 0.006, lambda x: z_top(x) - DECK, WOOD)
NX = 20
for i in range(NX + 1):                                                             # 格天井の横の梁（y の向き）
    x = -HW + 2 * HW * i / NX; t = 0.022 if i in (0, NX) else 0.013
    lo = z_bot(x) + (0.0 if i in (0, NX) else 0.006)
    box(f"rib{i}", (x, 0, (lo + z_top(x) - DECK) / 2), (t, 2 * HD, z_top(x) - DECK - lo), DARK if i in (0, NX) else WOOD,
        tint=random.uniform(-0.06, 0.06))

# ---- 部品ごとの色ずれを頂点の色として持たせてから 1 つにまとめる
for p in parts:
    a = p.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT"); t = 0.5 + p["tint"]
    for d in a.data: d.color = (t, t, t, 1.0)

# ---- 材質（焼き込み用の手続き的な質感）
def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

def mat(name, c1, c2, rough, grain, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N_ = nt.nodes; L = nt.links
    bsdf = N_["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough; bsdf.inputs["Metallic"].default_value = metal
    tc = N_.new("ShaderNodeTexCoord"); mp = N_.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = grain
    nz = N_.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 6
    ramp = N_.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (*lin(c1), 1)
    ramp.color_ramp.elements[1].position = 0.65; ramp.color_ramp.elements[1].color = (*lin(c2), 1)
    at = N_.new("ShaderNodeAttribute"); at.attribute_name = "tint"
    mix = N_.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "OVERLAY"; mix.inputs["Factor"].default_value = 0.6
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], mix.inputs[6]); L.new(at.outputs["Color"], mix.inputs[7])
    L.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return m

MATS = [   # 本物は赤みの強い茶に塗った集成材
    mat("MAT_Wood_Tsuzumi", "#7c3820", "#9a4a2b", 0.7, (70, 70, 70)),
    mat("MAT_Wood_TsuzumiDark", "#62291a", "#7a3622", 0.7, (60, 60, 60)),
    mat("MAT_Metal_Roof", "#b4b8ba", "#c4c7c9", 0.5, (30, 30, 30)),
    mat("MAT_Stone_Base", "#b4afa5", "#d0ccc2", 0.9, (40, 40, 40)),
]

bpy.ops.object.select_all(action="DESELECT")
for p in parts: p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
ob = bpy.context.active_object; ob.name = ob.data.name = "SM_Tsuzumimon_Mini"
for m in MATS: ob.data.materials.append(m)
mi = ob.data.attributes["mi"]
for poly in ob.data.polygons: poly.material_index = mi.data[poly.index].value
ob.data.attributes.remove(ob.data.attributes["mi"])

# ---- 角の面取り（ミニチュアらしさの要）となめらかな影
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT")
for poly in ob.data.polygons: poly.use_smooth = True
bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = 0.0025; bv.segments = 1; bv.limit_method = "ANGLE"
bv.angle_limit = math.radians(40); bv.harden_normals = True
bpy.ops.object.modifier_apply(modifier="bevel")

# ---- 絵を貼るための展開
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003)
bpy.ops.object.mode_set(mode="OBJECT")

# ---- 焼き込み：色（質感）と隅の暗がり（AO）
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 64
sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = 0.1   # 盤の縮尺に合わせた AO の届く距離（升目 1 つぶんほど）
def bake(kind, **kw):
    img = bpy.data.images.new(kind, TEX, TEX, alpha=False, float_buffer=True)
    for m in MATS:
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; m.node_tree.nodes.active = n
    sc.render.bake.margin = 4
    bpy.ops.object.bake(type=kind, **kw)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)
    for m in MATS: m.node_tree.nodes.remove(m.node_tree.nodes.active)
    return a
col = bake("DIFFUSE", pass_filter={"COLOR"})
ao = bake("AO")
out = col.copy(); out[..., :3] = col[..., :3] * (0.45 + 0.55 * ao[..., :3])   # 暗がりはやわらかめに

def to_srgb(x): return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)
out[..., :3] = to_srgb(np.clip(out[..., :3], 0, 1)); out[..., 3] = 1
img = bpy.data.images.new("SM_Tsuzumimon_Mini_BaseColor", TEX, TEX, alpha=False)
img.pixels = out.ravel().tolist()
os.makedirs(os.path.join(os.path.dirname(OUT), "tex"), exist_ok=True)
img.filepath_raw = os.path.join(os.path.dirname(OUT), "tex", "SM_Tsuzumimon_Mini_BaseColor.png"); img.file_format = "PNG"; img.save()

# ---- 書き出し用の 1 つの材質に差しかえ
fm = bpy.data.materials.new("M_Tsuzumimon_Mini"); fm.use_nodes = True
b = fm.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.72
tn = fm.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = img
fm.node_tree.links.new(tn.outputs["Color"], b.inputs["Base Color"])
ob.data.materials.clear(); ob.data.materials.append(fm)
for poly in ob.data.polygons: poly.material_index = 0
ob.data.color_attributes.remove(ob.data.color_attributes["tint"])

bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT + ".glb", use_selection=True, export_format="GLB",
                          export_image_format="JPEG", export_image_quality=88)
bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
ob.data.calc_loop_triangles()
print("##MINI## tris", len(ob.data.loop_triangles), "size", os.path.getsize(OUT + ".glb"))
