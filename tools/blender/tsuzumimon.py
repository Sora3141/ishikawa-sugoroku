"""金沢駅の鼓門（ローポリ）。blender-lpm-skill のレシピ。
単位は盤の座標（three.js の 1 = ここの 1 m）。今の board3d.js の鼓門と同じ寸法：
柱は x = ±0.36、高さ約 0.9、梁 1.06 幅、屋根 1.22 × 0.54。Z 上、正面 = −Y（glTF では +Z = 駅の向き）。

  python ~/.claude/skills/blender-lpm-skill/scripts/bl.py --script tools/blender/tsuzumimon.py -- --out models/tsuzumimon/tsuzumimon
"""
import math, os, sys
sys.path.insert(0, os.path.expanduser("~/.claude/skills/blender-lpm-skill/scripts"))
import lpm  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[argv.index("--out") + 1] if "--out" in argv else "models/tsuzumimon/tsuzumimon"

# 技能の Palette は色を線形に直してから sRGB の絵として書くので、色が二重に暗くなる。ここでは変換を止めて、色板に sRGB の色をそのまま書く
lpm._srgb_to_linear = lambda c: c

lpm.reset()
P = lpm.Palette([
    ("wood", "#b07a48", 0.0, 0.8),       # 柱の板・屋根の格子
    ("wood_dark", "#8a5a33", 0.0, 0.85),  # 梁・足もとの台・鼓のふち
    ("roof", "#6e4528", 0.0, 0.9),        # 屋根の板
    ("stone", "#cfc6b4", 0.0, 0.95),      # 台座の石
])

PX = 0.36        # 柱の x
H = 0.90         # 柱の高さ
N = 16           # 1本の柱の板の数
R0 = 0.075       # くびれの半径
TILT = 18        # 板のねじれ（度）

parts = []
for side, px in (("L", -PX), ("R", PX)):
    for k in range(N):   # 板を傾けて輪に並べる → まん中がくびれた鼓の形（一葉双曲面）
        s = lpm.box(f"slat{side}{k}", (0.034, 0.016, H + 0.04), at=(R0, 0, 0.04), color=P["wood"])
        lpm.rotate(s, TILT, "X", about=(R0, 0, 0.04 + (H + 0.04) / 2))
        lpm.rotate(s, 360 * k / N + (11.25 if side == "R" else 0), "Z")
        lpm.move(s, px, 0, 0)
        parts.append(s)
    # 足もとの石の台（板の広がりより少し大きく）
    parts.append(lpm.prism(f"base{side}", 10, 0.25, 0.05, at=(px, 0, 0.0), color=P["stone"], radius_top=0.235))

parts.append(lpm.box("beam", (1.06, 0.30, 0.09), at=(0, 0, H - 0.025), color=P["wood_dark"]))
for k in range(-4, 5):   # 屋根の格子（前後方向の垂木）
    parts.append(lpm.box(f"rafter{k}", (0.035, 0.50, 0.05), at=(k * 0.13, 0, H + 0.06), color=P["wood"]))
for j in (-1, 1):        # 前後の横木
    parts.append(lpm.box(f"purlin{j}", (1.14, 0.035, 0.04), at=(0, j * 0.23, H + 0.065), color=P["wood"]))
parts.append(lpm.box("roof", (1.22, 0.54, 0.03), at=(0, 0, H + 0.105), color=P["roof"], taper=(0.98, 0.96)))

ob = lpm.finish("SM_Tsuzumimon", parts, P, budget=1500)
lpm.export_unity(ob, OUT, glb=True)
