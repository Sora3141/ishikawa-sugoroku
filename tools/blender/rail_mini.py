"""線路 1 区間（マスとマスの間、長さ 1.6）の部品（ミニチュアのジオラマ風・試作）。
今の board3d.js の線路（砂利の台 1.6×0.07×0.44、レール 2 本は中心から ±0.13、枕木）と同じ位置・高さ。
違いは：台形の砂利の土手、I 形の断面のレール（頭は磨かれて明るく、横はさび色）、枕木 5 本、
砂利・木目・さび・隅の暗がりを 512 の絵 1 枚に焼き込み。数が多い（区間ごとに 1 つ）ので三角形は少なく。
単位は盤の座標。長さ = X、幅 = Y、Z 上。原点は区間の中心の地面。

  blender -b --factory-startup --python tools/blender/rail_mini.py -- --out models/rail/rail_mini
"""
import math, os, random, sys
import bpy, bmesh
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.expanduser("~/.claude/skills/blender-lpm-skill/scripts"))
import lpm  # noqa: E402  形の部品だけ使う

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/rail/rail_mini")
TEX = 512
random.seed(5)
lpm.reset()
BALLAST, TIE, RAIL = 0, 1, 2
L = 1.6   # 区間の長さ（CELL）

parts = []
def add(ob, tint=0.0):
    ob["tint"] = tint; parts.append(ob); return ob

# 砂利の土手：断面が台形（下 0.50、上 0.38、高さ 0.07）を長さ方向に押し出す
add(lpm.sweep("ballast", [(-0.25, 0.0), (0.25, 0.0), (0.19, 0.07), (-0.19, 0.07)], L, at=(0, 0, 0), color=BALLAST))
lpm.rotate(parts[-1], 90, "Z")
# 枕木：見えているところ（マスの間）に 5 本。砂利に少し埋める
for k, x in enumerate((-0.32, -0.16, 0.0, 0.16, 0.32)):
    add(lpm.box(f"tie{k}", (0.09, 0.50, 0.04), at=(x, 0, 0.06), color=TIE), random.uniform(-0.15, 0.1))
# レール：I 形の断面（足 0.044・腹 0.014・頭 0.028 幅、高さ 0.03）、枕木の上（z 0.095〜0.125）
prof = [(-0.022, 0.0), (0.022, 0.0), (0.022, 0.006), (0.007, 0.009), (0.007, 0.019), (0.014, 0.021), (0.014, 0.030),
        (-0.014, 0.030), (-0.014, 0.021), (-0.007, 0.019), (-0.007, 0.009), (-0.022, 0.006)]
for side, y in (("L", -0.13), ("R", 0.13)):
    r = lpm.sweep(f"rail{side}", prof, L, at=(0, 0, 0.095), color=RAIL)
    lpm.rotate(r, 90, "Z"); lpm.move(r, 0, y, 0); add(r)

for p in parts:   # 部品ごとの色ずれ（枕木ごとに少し違う木の色）
    a = p.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT")
    t = 0.5 + p["tint"]
    for d in a.data: d.color = (t, t, t, 1.0)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

def mat(name, c1, c2, rough, scale, kind="NOISE"):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N_ = nt.nodes; Lk = nt.links
    bsdf = N_["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    tc = N_.new("ShaderNodeTexCoord"); mp = N_.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale
    if kind == "VORONOI":   # 砂利のつぶつぶ
        tx = N_.new("ShaderNodeTexVoronoi"); tx.inputs["Scale"].default_value = 1.0; out = tx.outputs["Distance"]
    else:
        tx = N_.new("ShaderNodeTexNoise"); tx.inputs["Scale"].default_value = 1.0; tx.inputs["Detail"].default_value = 6; out = tx.outputs["Fac"]
    ramp = N_.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2; ramp.color_ramp.elements[0].color = (*c1, 1)
    ramp.color_ramp.elements[1].position = 0.8; ramp.color_ramp.elements[1].color = (*c2, 1)
    at = N_.new("ShaderNodeAttribute"); at.attribute_name = "tint"
    mix = N_.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "OVERLAY"; mix.inputs["Factor"].default_value = 0.6
    Lk.new(tc.outputs["Object"], mp.inputs["Vector"]); Lk.new(mp.outputs["Vector"], tx.inputs["Vector"])
    Lk.new(out, ramp.inputs["Fac"]); Lk.new(ramp.outputs["Color"], mix.inputs[6]); Lk.new(at.outputs["Color"], mix.inputs[7])
    Lk.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return m, ramp, nt

MATS = []
m, _, _ = mat("ballast", lin("#6f6a62"), lin("#a59d90"), 0.95, (60, 60, 60), "VORONOI"); MATS.append(m)
m, _, _ = mat("tie", lin("#5e4330"), lin("#86634a"), 0.85, (80, 6, 6)); MATS.append(m)       # 長さ方向の木目
# レール：横はさび色、頭（上を向いた面）は磨かれた鉄の色
m, ramp, nt = mat("rail", lin("#5a4234"), lin("#7a5a44"), 0.6, (40, 40, 40)); MATS.append(m)
geo = nt.nodes.new("ShaderNodeNewGeometry"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
mt = nt.nodes.new("ShaderNodeMath"); mt.operation = "GREATER_THAN"; mt.inputs[1].default_value = 0.7
top = nt.nodes.new("ShaderNodeMix"); top.data_type = "RGBA"; top.inputs[7].default_value = (*lin("#b9bcc0"), 1)
bsdf = nt.nodes["Principled BSDF"]; mixn = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMix" and n.blend_type == "OVERLAY"][0]
nt.links.new(geo.outputs["Normal"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mt.inputs[0])
nt.links.new(mt.outputs[0], top.inputs["Factor"]); nt.links.new(mixn.outputs[2], top.inputs[6]); nt.links.new(top.outputs[2], bsdf.inputs["Base Color"])

bpy.ops.object.select_all(action="DESELECT")
for p in parts: p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
ob = bpy.context.active_object; ob.name = ob.data.name = "SM_Rail_Mini"
for m in MATS: ob.data.materials.append(m)
ci = ob.data.attributes["lpm_color"]
for poly in ob.data.polygons: poly.material_index = ci.data[poly.index].value
for poly in ob.data.polygons: poly.use_smooth = False   # 面取りなし（数が多いので三角形を節約）。暗がりは焼き込みで

bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01)
bpy.ops.object.mode_set(mode="OBJECT")

sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 64
sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = 0.06
def bake(kind, **kw):
    img = bpy.data.images.new(kind, TEX, TEX, alpha=False, float_buffer=True)
    for m in MATS:
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; m.node_tree.nodes.active = n
    sc.render.bake.margin = 4
    bpy.ops.object.bake(type=kind, **kw)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)
    for m in MATS: m.node_tree.nodes.remove(m.node_tree.nodes.active)
    return a
col = bake("DIFFUSE", pass_filter={"COLOR"}); ao = bake("AO")
out = col.copy(); out[..., :3] = col[..., :3] * (0.4 + 0.6 * ao[..., :3])
def to_srgb(x): return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)
out[..., :3] = to_srgb(np.clip(out[..., :3], 0, 1)); out[..., 3] = 1
img = bpy.data.images.new("SM_Rail_Mini_BaseColor", TEX, TEX, alpha=False); img.pixels = out.ravel().tolist()
os.makedirs(os.path.join(os.path.dirname(OUT), "tex"), exist_ok=True)
img.filepath_raw = os.path.join(os.path.dirname(OUT), "tex", "SM_Rail_Mini_BaseColor.png"); img.file_format = "PNG"; img.save()

fm = bpy.data.materials.new("M_Rail_Mini"); fm.use_nodes = True
b = fm.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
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
print("##RAIL## tris", len(ob.data.loop_triangles), "size", os.path.getsize(OUT + ".glb"), "dims", [round(v, 3) for v in ob.dimensions])
