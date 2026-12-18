"""金沢駅の鼓門（ミニチュアのジオラマ風・試作）。
形は tsuzumimon.py（ローポリ版）と同じ寸法。違いは：角の面取り（光が角に乗る）、なめらかな影、
木目・石の質感と隅の暗がり（AO）を 1 枚の絵に焼き込んだこと。three.js では MeshStandardMaterial で描く。
単位は盤の座標。Z 上、正面 = −Y（glTF では +Z = 駅の向き）。

  blender -b --factory-startup --python tools/blender/tsuzumimon_mini.py -- --out models/tsuzumimon/tsuzumimon_mini
"""
import math, os, random, sys
import bpy
import numpy as np
sys.path.insert(0, os.path.expanduser("~/.claude/skills/blender-lpm-skill/scripts"))
import lpm  # noqa: E402  形の部品（box / prism / rotate / move）だけ使う

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/tsuzumimon/tsuzumimon_mini")
TEX = 1024
random.seed(3)

lpm.reset()
WOOD, DARK, ROOF, STONE = 0, 1, 2, 3
PX, H, N, R0, TILT = 0.36, 0.90, 18, 0.075, 18

parts = []
def add(ob, tint=0.0):
    ob["tint"] = tint; parts.append(ob); return ob

for side, px in (("L", -PX), ("R", PX)):
    for k in range(N):   # 板を傾けて輪に並べる → まん中がくびれた鼓の形
        s = lpm.box(f"slat{side}{k}", (0.034, 0.016, H + 0.04), at=(R0, 0, 0.04), color=WOOD)
        lpm.rotate(s, TILT, "X", about=(R0, 0, 0.04 + (H + 0.04) / 2))
        lpm.rotate(s, 360 * k / N + (10 if side == "R" else 0), "Z")
        lpm.move(s, px, 0, 0)
        add(s, random.uniform(-0.12, 0.12))   # 板ごとに少しだけ色をずらす
    add(lpm.prism(f"base{side}", 20, 0.25, 0.05, at=(px, 0, 0.0), color=STONE, radius_top=0.235))
add(lpm.box("beam", (1.06, 0.30, 0.09), at=(0, 0, H - 0.025), color=DARK))
for k in range(-4, 5):
    add(lpm.box(f"rafter{k}", (0.035, 0.50, 0.05), at=(k * 0.13, 0, H + 0.06), color=WOOD), random.uniform(-0.08, 0.08))
for j in (-1, 1):
    add(lpm.box(f"purlin{j}", (1.14, 0.035, 0.04), at=(0, j * 0.23, H + 0.065), color=WOOD))
add(lpm.box("roof", (1.22, 0.54, 0.03), at=(0, 0, H + 0.105), color=ROOF, taper=(0.98, 0.96)))

# 部品ごとの色ずれを頂点の色として持たせてから 1 つにまとめる
for p in parts:
    me = p.data
    a = me.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    t = 0.5 + p["tint"]
    for d in a.data: d.color = (t, t, t, 1.0)

# ---- 材質（焼き込み用の手続き的な質感）
def mat(name, c1, c2, rough, grain):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N_ = nt.nodes; L = nt.links
    bsdf = N_["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    tc = N_.new("ShaderNodeTexCoord"); mp = N_.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = grain
    nz = N_.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 6
    ramp = N_.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.65; ramp.color_ramp.elements[1].color = (*c2, 1)
    at = N_.new("ShaderNodeAttribute"); at.attribute_name = "tint"
    mul = N_.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "OVERLAY"; mul.inputs["Factor"].default_value = 0.6
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], mul.inputs[6]); L.new(at.outputs["Color"], mul.inputs[7])
    L.new(mul.outputs[2], bsdf.inputs["Base Color"])
    return m

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

MATS = [
    mat("wood", lin("#a06a3c"), lin("#c08a55"), 0.7, (90, 90, 4)),    # 縦に流れる木目
    mat("wood_dark", lin("#7a4c2a"), lin("#94603a"), 0.7, (60, 6, 60)),
    mat("roof", lin("#5e3a21"), lin("#7a4e2e"), 0.8, (4, 70, 70)),     # 屋根板の筋
    mat("stone", lin("#bdb4a1"), lin("#d9d1c0"), 0.9, (40, 40, 40)),   # 石のまだら
]

bpy.ops.object.select_all(action="DESELECT")
for p in parts: p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
ob = bpy.context.active_object; ob.name = ob.data.name = "SM_Tsuzumimon_Mini"
for m in MATS: ob.data.materials.append(m)
ci = ob.data.attributes["lpm_color"]   # 部品の色の番号 → 材質の番号（まとめた後に入れる）
for poly in ob.data.polygons: poly.material_index = ci.data[poly.index].value

# ---- 角の面取り（ミニチュアらしさの要）となめらかな影
for poly in ob.data.polygons: poly.use_smooth = True
bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = 0.004; bv.segments = 2; bv.limit_method = "ANGLE"
bv.angle_limit = math.radians(40); bv.harden_normals = True
bpy.ops.object.modifier_apply(modifier="bevel")

# ---- 絵を貼るための展開
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004)
bpy.ops.object.mode_set(mode="OBJECT")

# ---- 焼き込み：色（質感）と隅の暗がり（AO）
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 64
sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = 0.12   # 盤の縮尺に合わせた AO の届く距離
def bake(kind, **kw):
    img = bpy.data.images.new(kind, TEX, TEX, alpha=False, float_buffer=True)
    for m in MATS:
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; m.node_tree.nodes.active = n
    sc.render.bake.margin = 6
    bpy.ops.object.bake(type=kind, **kw)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)
    for m in MATS:
        m.node_tree.nodes.remove(m.node_tree.nodes.active)
    return a
col = bake("DIFFUSE", pass_filter={"COLOR"})
ao = bake("AO")
out = col.copy(); out[..., :3] = col[..., :3] * (0.45 + 0.55 * ao[..., :3])   # 暗がりはやわらかめに

# 線形 → sRGB に直して 1 枚の絵に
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
