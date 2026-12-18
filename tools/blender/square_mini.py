"""マス（ミニチュアのジオラマ風・試作）：色つきの箱（SM_Square_Body）と下の台（SM_Square_Base）の形。
今の board3d.js のマス（箱 0.72×0.12×0.72、台 0.86×0.05×0.86）と同じ大きさ・同じ中心。
違いは：角を丸め、上の縁を面取り（光が縁に乗る）、台には箱の根もとの暗がりを焼き込み。
色は付けない（白〜灰の暗がりの絵だけ）。種類ごとの色と上面の記号の絵は three.js 側で今のものを使う。
箱の上面だけは材質 "top"、UV は今の箱の上面と同じ向きなので記号の絵がそのまま貼れる。
単位は盤の座標。Z 上。どちらも原点は形の中心（今の箱と同じ）。

  blender -b --factory-startup --python tools/blender/square_mini.py -- --out models/square/square_mini
"""
import math, os, sys
import bpy
import numpy as np
sys.path.insert(0, os.path.expanduser("~/.claude/skills/blender-lpm-skill/scripts"))
import lpm  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/square/square_mini")
TEX = 512
lpm.reset()

def rrect(w, r, seg=4):   # 角の丸い正方形の輪郭（x, y）
    pts = []
    for cx, cy, a0 in ((w / 2 - r, w / 2 - r, 0), (-w / 2 + r, w / 2 - r, 90), (-w / 2 + r, -w / 2 + r, 180), (w / 2 - r, -w / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def bevel(ob, width, segs):
    bpy.context.view_layer.objects.active = ob
    for p in ob.data.polygons: p.use_smooth = True
    m = ob.modifiers.new("bevel", "BEVEL"); m.width = width; m.segments = segs; m.limit_method = "ANGLE"
    m.angle_limit = math.radians(40); m.harden_normals = True
    bpy.ops.object.modifier_apply(modifier="bevel")

BW, BH = 0.72, 0.12   # 箱
PW, PH = 0.86, 0.05   # 台
body = lpm.sweep("SM_Square_Body", rrect(BW, 0.07), BH, at=(0, 0, -BH / 2), axis="z")
base = lpm.sweep("SM_Square_Base", rrect(PW, 0.09), PH, at=(0, 0, -0.075 - PH / 2), axis="z")   # 今の台の中心は箱の中心の 0.075 下
bevel(body, 0.02, 3); bevel(base, 0.012, 2)

def plain(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1); return m
M_BODY, M_TOP, M_BASE = plain("body"), plain("top"), plain("base")
body.data.materials.append(M_BODY); body.data.materials.append(M_TOP); base.data.materials.append(M_BASE)
for p in body.data.polygons:   # 上の平らな面だけ "top"
    p.material_index = 1 if (p.normal.z > 0.999 and p.center.z > BH / 2 - 1e-4) else 0

for ob in (body, base):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")

# 暗がり（AO）を焼き込む。台の上には箱を置いたままにして、箱の根もとの影が台に入るようにする
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 96
sc.world = bpy.data.worlds.new("w"); sc.world.light_settings.distance = 0.08
imgs = {}
for ob, mats in ((body, (M_BODY, M_TOP)), (base, (M_BASE,))):
    img = bpy.data.images.new(ob.name + "_AO", TEX, TEX, alpha=False, float_buffer=True); imgs[ob.name] = img
    for m in mats:
        n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = img; m.node_tree.nodes.active = n
for ob in (body, base):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    sc.render.bake.margin = 4
    bpy.ops.object.bake(type="AO")

rng = np.random.default_rng(1)
def finish_img(ob, lo):
    a = np.array(imgs[ob.name].pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)
    v = lo + (1 - lo) * a[..., 0]
    v = v * (0.97 + 0.03 * rng.random((TEX, TEX)))          # ごく細かいざらつき（陶器・塗装のむら）
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * np.power(np.clip(v, 0, None), 1 / 2.4) - 0.055)
    out = np.ones((TEX, TEX, 4), np.float32); out[..., 0] = out[..., 1] = out[..., 2] = np.clip(v, 0, 1)
    img = bpy.data.images.new(ob.name + "_Shade", TEX, TEX, alpha=False); img.pixels = out.ravel().tolist()
    os.makedirs(os.path.join(os.path.dirname(OUT), "tex"), exist_ok=True)
    img.filepath_raw = os.path.join(os.path.dirname(OUT), "tex", ob.name + "_Shade.png"); img.file_format = "PNG"; img.save()
    return img

# 書き出し用の材質：body / base は暗がりの絵、top は真っ白（記号の絵は three.js 側で貼る）
for ob, mname, lo in ((body, "body", 0.45), (base, "base", 0.35)):
    img = finish_img(ob, lo)
    m = bpy.data.materials.new("M_Square_" + mname); m.use_nodes = True
    tn = m.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = img
    m.node_tree.links.new(tn.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    ob.data.materials[0] = m
top = bpy.data.materials.new("M_Square_top"); top.use_nodes = True
top.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1)
body.data.materials[1] = top

# 上面の UV を今の箱と同じに：u = x / 幅 + 0.5、v = 0.5 − y / 幅（Blender の +y = three の奥 = 絵の上）
uv = body.data.uv_layers.active
for p in body.data.polygons:
    if p.material_index == 1:
        for li in p.loop_indices:
            co = body.data.vertices[body.data.loops[li].vertex_index].co
            uv.data[li].uv = (co.x / BW + 0.5, 0.5 - co.y / BW)

base.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 0.075)))   # 台の原点を台の中心に
bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); base.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT + ".glb", use_selection=True, export_format="GLB",
                          export_image_format="JPEG", export_image_quality=90)
bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
for ob in (body, base):
    ob.data.calc_loop_triangles()
    print("##SQ##", ob.name, "tris", len(ob.data.loop_triangles), "dims", [round(v, 3) for v in ob.dimensions])
print("##SQ## size", os.path.getsize(OUT + ".glb"))
