"""本物の県境から盤の地形（tools/terrain.json の輪郭）を作る。

前の輪郭は手で打った 69 点で、加賀と能登の西の海岸が太り、七尾湾・富山湾側の海岸や白山の張り出しが出ていなかった。
ここでは県境のデータ（dataofjapan/land の japan.geojson）を、駅と同じ変換で盤の座標にする。

変換：緯度経度 → アフィン（目印の 50 駅に最小二乗で合わせる。縦横の縮尺はほぼ同じ）→ 東西だけ XS 倍に広げる
  本物の形のままだと陸が今の 6 割しかなく 340 駅が入らないので、形を崩さずに東西だけ広げて場所を作る。
  buildmap.py も terrain.json の geo を見て、駅を同じ変換で置く（前の「目印に寄せる補正」はしない）。
川・山・湖・文字などの飾りは、前の盤の座標 → 緯度経度（前の変換の逆）→ 新しい変換、で移す。

使い方: python3 tools/geoterrain.py [japan.geojson のパス]   （省略すると取ってくる）
"""
import json, glob, math, os, sys, urllib.request
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XS = float(os.environ.get('XS', 1.4))          # 東西だけ広げる倍率
URL = 'https://raw.githubusercontent.com/dataofjapan/land/master/japan.geojson'
TPATH = f'{ROOT}/tools/terrain.json'
T = json.load(open(TPATH))
ANCH = {n: (x, y) for n, x, y in json.load(open(f'{ROOT}/tools/anchors.json'))}
places = []
for f in sorted(glob.glob(f'{ROOT}/places/*.json')): places += json.load(open(f))
geo_cache = f'{ROOT}/tools/geocode.json'
if os.path.exists(geo_cache):   # buildmap と同じく、国土地理院で照合できた座標を使う
    sys.path.insert(0, f'{ROOT}/tools')
    from geocheck import check
    for p in places:
        h = check(p)
        if h: p['lat'], p['lon'] = h['lat'], h['lon']

LAT0 = 36.8
ll = lambda lon, lat: (lon * math.cos(math.radians(LAT0)), lat)
anchors = [p for p in places if p['name'] in ANCH]
A = np.array([[*ll(p['lon'], p['lat']), 1] for p in anchors]); B = np.array([ANCH[p['name']] for p in anchors])
M, *_ = np.linalg.lstsq(A, B, rcond=None)
R = B - A @ M

def old_xy(lon, lat):
    """前の盤での位置（アフィン＋目印の残差を距離の重みで足す。buildmap の前のやり方）"""
    q = np.array([*ll(lon, lat), 1]); base = q @ M
    d2 = ((A[:, :2] - q[:2]) ** 2).sum(1); w = 1 / (d2 + .02 ** 2)
    return base + (w[:, None] * R).sum(0) / w.sum()

def aff(lon, lat): return np.array([*ll(lon, lat), 1]) @ M

src = sys.argv[1] if len(sys.argv) > 1 else None
gj = json.load(open(src)) if src else json.load(urllib.request.urlopen(URL, timeout=30))
pref = {f['properties']['nam_ja']: f for f in gj['features']}
def rings(name):   # 外周だけ（Polygon と MultiPolygon の両方）
    gm = pref[name]['geometry']
    return [gm['coordinates'][0]] if gm['type'] == 'Polygon' else [p[0] for p in gm['coordinates']]
ish = rings('石川県')
main = max(ish, key=len)
noto = sorted(ish, key=len)[-2]                    # 能登島
CX = float(np.mean([aff(*c)[0] for c in main]))    # 東西に広げる中心
def g(lon, lat):
    x, y = aff(lon, lat); return [CX + (x - CX) * XS, float(y)]

def to_poly(ring, tol):
    p = Polygon([g(*c) for c in ring]).buffer(0)
    return p.simplify(tol, preserve_topology=True)
def coords(p): return [[round(x, 3), round(y, 3)] for x, y in list(p.exterior.coords)[:-1]]

ISH = to_poly(main, .09); NJ = to_poly(noto, .06)
# 能登島は本物の大きさだと縦 3 マスほどの細いひもで、駅 8 つが入らない。島だけ NJS 倍に描き、
# 島から GAP 以内の本土を削って七尾湾の水路を残す（島と本土がくっつかないように）
NJS, GAP = float(os.environ.get('NJS', 1.4)), .75
from shapely import affinity
NJ = affinity.scale(NJ, NJS, NJS, origin='centroid')
ISH = ISH.difference(NJ.buffer(GAP))
if ISH.geom_type != 'Polygon': ISH = max(ISH.geoms, key=lambda q: q.area)
# 隣の県：盤のまわりだけ切り出す
minx, miny, maxx, maxy = ISH.bounds
win = box(minx - 14, miny - 10, maxx + 30, maxy + 40)
def neighbor(name):
    u = unary_union([Polygon([g(*c) for c in r]).buffer(0) for r in rings(name)]).intersection(win)
    if u.geom_type != 'Polygon': u = max(u.geoms, key=lambda q: q.area)
    return coords(u.simplify(.15, preserve_topology=True))

# 前の盤の座標 → 緯度経度（逆変換をくり返しで解く）→ 新しい座標
Linv = np.linalg.inv(M[:2])
def remap(x, y):
    q = np.linalg.solve(M[:2].T, np.array([x, y]) - M[2])       # アフィンだけの逆で初期値
    for _ in range(30):
        lon, lat = q[0] / math.cos(math.radians(LAT0)), q[1]
        q = q + (np.array([x, y]) - old_xy(lon, lat)) @ Linv
    lon, lat = q[0] / math.cos(math.radians(LAT0)), q[1]
    return g(lon, lat)
r2 = lambda p: [round(v, 2) for v in p]

if 'geo' not in T:   # 何度動かしても、飾りは最初の盤（手で打った輪郭）の座標から移す
    T['old'] = {k: T[k] for k in ('ishikawa', 'notojima', 'toyama', 'gifu', 'fukui', 'lakes', 'mountains', 'forests', 'fields', 'river', 'labels')}
O = T['old']
out = dict(T)
out['ishikawa'] = coords(ISH); out['notojima'] = coords(NJ)
out['toyama'] = neighbor('富山県'); out['gifu'] = neighbor('岐阜県'); out['fukui'] = neighbor('福井県')
# 湖：OpenStreetMap の本物の形（tools/lakes.json）を同じ変換で置く。本物の大きさだと河北潟でも 7 マスほどで見えないので、
# 形はそのまま重心のまわりに LAKE_S 倍に広げる（盤の上の大きさは前の楕円とほぼ同じ）
LAKE_S, LAKE_COAST, LAKES = float(os.environ.get('LAKE_S', 2.5)), 1.1, ('河北潟', '柴山潟', '木場潟')
out['lakes'] = []
for lk in json.load(open(f'{ROOT}/tools/lakes.json'))['lakes']:
    if lk['name'] not in LAKES: continue
    q = affinity.scale(Polygon([g(*c) for c in lk['ring']]).buffer(0), LAKE_S, LAKE_S, origin='centroid')
    q = q.intersection(ISH.buffer(-LAKE_COAST)).simplify(.05, preserve_topology=True)   # 広げても海とのあいだの砂丘（内灘など）は残す
    if q.geom_type != 'Polygon': q = max(q.geoms, key=lambda r: r.area)
    out['lakes'].append([lk['name'], coords(q)])
out['mountains'] = [[*r2(remap(x, y)), s, *rest] for x, y, s, *rest in O['mountains']]
out['forests'] = [r2(remap(*p)) for p in O['forests']]
out['fields'] = [r2(remap(*p)) for p in O['fields']]
out['river'] = [r2(remap(*p)) for p in O['river']]
out['labels'] = [[n, *r2(remap(x, y)), k] for n, x, y, k in O['labels']]
out['geo'] = {'M': M.tolist(), 'XS': XS, 'CX': CX, 'lat0': LAT0, 'src': URL}
json.dump(out, open(TPATH, 'w'), ensure_ascii=False, indent=1)
print(f'石川県 {len(out["ishikawa"])} 点・能登島 {len(out["notojima"])} 点  範囲 x {minx:.1f}〜{maxx:.1f} y {miny:.1f}〜{maxy:.1f}  面積 {ISH.area:.0f}（前 {Polygon(O["ishikawa"]).area:.0f}）')
