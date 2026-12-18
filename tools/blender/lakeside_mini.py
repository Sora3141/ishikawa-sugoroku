"""湖岸の小物（ミニチュアのジオラマ風・試作）：ヨシの株（SM_Reeds）と岸の石（SM_Rock）。
湖の岸に沿って three.js 側でたくさん並べる（InstancedMesh）ので、どちらも三角形は少なく、色は頂点の色。
ヨシ：細い葉と穂を株にまとめたもの（高さ 0.16〜0.3。マスの箱の高さ 0.12 より少し高い）。根もとは濃い緑、先は明るい黄緑、穂は茶色。
石：つぶした多面体の頂点を少しずらしたもの（直径 0.08 くらい）。
単位は盤の座標。Z 上。原点は株・石の根もとの中心。

  blender -b --factory-startup --python tools/blender/lakeside_mini.py -- --out models/lakeside/lakeside_mini
"""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[argv.index("--out") + 1] if "--out" in argv else "models/lakeside/lakeside_mini")
random.seed(8)
bpy.ops.wm.read_factory_settings(use_empty=True)

def hexlin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]

def make(name, verts, faces, cols, smooth):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(cols): ca.data[i].color = (*c, 1.0)
    for p in me.polygons: p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    m = bpy.data.materials.new("M_" + name); m.use_nodes = True
    vc = m.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
    m.node_tree.links.new(vc.outputs["Color"], b.inputs["Base Color"])
    me.materials.append(m)
    return ob

# ---- ヨシの株：葉 16 枚（2 つに折れた細い三角の帯）＋ 穂 4 本
V, F, C = [], [], []
G0, G1, TIP, HEAD = hexlin("#3f6b2a"), hexlin("#6f9a3c"), hexlin("#b9c46a"), hexlin("#7a5a3a")
def blade(r, ang, h, w, lean, col_top):
    # 根もと（2 点）→ 中ほど（2 点）→ 先（1 点）。外へ向かって少し倒れ、途中で折れる
    d = Vector((math.cos(ang), math.sin(ang), 0)); s = Vector((-d.y, d.x, 0))
    base = d * r
    mid = base + d * (lean * 0.35) + Vector((0, 0, h * 0.55))
    tip = base + d * lean + Vector((0, 0, h))
    i = len(V)
    V.extend([tuple(base - s * w), tuple(base + s * w), tuple(mid - s * w * 0.6), tuple(mid + s * w * 0.6), tuple(tip)])
    C.extend([G0, G0, G1, G1, col_top])
    F.extend([(i, i + 1, i + 3, i + 2), (i + 2, i + 3, i + 4)])
for k in range(16):
    a = random.uniform(0, 2 * math.pi)
    blade(random.uniform(0.0, 0.035), a, random.uniform(0.16, 0.28), random.uniform(0.006, 0.009), random.uniform(0.03, 0.09), TIP)
for k in range(4):   # 穂：細い茎の先に、ふくらんだ茶色の穂（ひし形の 4 面）
    a = random.uniform(0, 2 * math.pi); r = random.uniform(0.0, 0.02); h = random.uniform(0.24, 0.31)
    d = Vector((math.cos(a), math.sin(a), 0)); lean = random.uniform(0.02, 0.05)
    blade(r, a, h - 0.05, 0.003, lean * 0.8, G1)
    c = d * (r + lean) + Vector((0, 0, h - 0.02)); i = len(V)
    V.extend([tuple(c + Vector((0, 0, -0.035))), tuple(c + Vector((0.009, 0, 0))), tuple(c + Vector((0, 0.009, 0))),
              tuple(c + Vector((-0.009, 0, 0))), tuple(c + Vector((0, -0.009, 0))), tuple(c + Vector((0, 0, 0.03)))])
    C.extend([HEAD] * 6)
    for j in range(4):
        a1, a2 = i + 1 + j, i + 1 + (j + 1) % 4
        F.extend([(i, a2, a1), (a1, a2, i + 5)])
reeds = make("SM_Reeds", V, F, C, True)

# ---- 岸の石：正二十面体を細かくして（80 面）、つぶして、頂点を少しずらす
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.045)
for v in bm.verts:
    v.co.x *= random.uniform(0.85, 1.2); v.co.y *= random.uniform(0.85, 1.2); v.co.z *= 0.55
    v.co += Vector((random.uniform(-.006, .006), random.uniform(-.006, .006), random.uniform(-.004, .004)))
lo = min(v.co.z for v in bm.verts)
for v in bm.verts: v.co.z -= lo + 0.008   # 少し地面に埋める
me = bpy.data.meshes.new("tmp"); bm.to_mesh(me); bm.free()
rv = [tuple(v.co) for v in me.vertices]; rf = [tuple(p.vertices) for p in me.polygons]
ST1, ST2 = hexlin("#7d7a73"), hexlin("#a9a59a")
rc = [tuple(a + (b - a) * min(1, max(0, (z + 0.01) / 0.05)) for a, b in zip(ST1, ST2)) for (_, _, z) in rv]   # 下は暗く上は明るい
rock = make("SM_Rock", rv, rf, rc, False)
bpy.data.meshes.remove(me)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.object.select_all(action="DESELECT"); reeds.select_set(True); rock.select_set(True)
kw = dict(filepath=OUT + ".glb", use_selection=True, export_format="GLB")
try:
    bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE")
except TypeError:
    bpy.ops.export_scene.gltf(**kw)
bpy.ops.wm.save_as_mainfile(filepath=OUT + ".blend")
for ob in (reeds, rock):
    ob.data.calc_loop_triangles()
    print("##LAKE##", ob.name, "tris", len(ob.data.loop_triangles), "dims", [round(v, 3) for v in ob.dimensions])
print("##LAKE## size", os.path.getsize(OUT + ".glb"))
