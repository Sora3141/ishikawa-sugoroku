"""地名データ（places/*.json）から盤面（map.js）を作る。

1. 緯度経度 → 盤のマス目：今までの 50 駅を目印にして、アフィン変換＋距離の重みで補正する
2. 駅が近すぎる所は押し広げ、陸のマスに 1 マス以上あけて置く
3. 陸づたいの距離で「近い駅どうし」を結ぶ（相対近傍グラフ＋最小全域木）
4. 結んだ駅の間を縦横だけの道でつなぎ、通ったマスを普通マスにする
5. 空いた内陸には山を置く
使い方: python3 tools/buildmap.py  （TEST=1 で地名データなしの試し）
"""
import json, math, glob, heapq, os, random
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = json.load(open(f'{ROOT}/tools/terrain.json'))
ANCH = {n: (x, y) for n, x, y in json.load(open(f'{ROOT}/tools/anchors.json'))}
S = float(os.environ.get('S', 2.5))       # 今の地図からの拡大率
MIN_GAP = 2                               # 駅どうしの最小のあき（チェビシェフ距離）
random.seed(1)

def in_poly(x, y, pts):
    ins = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]; xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: ins = not ins
        j = i
    return ins

def poly_dist(x, y, pts):
    best = 1e9
    for i in range(len(pts)):
        ax, ay = pts[i]; bx, by = pts[(i + 1) % len(pts)]
        dx, dy = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best

ISH = T['ishikawa']
# 能登島は駅が 8 つあるので、盤の上では少し大きく描く（本家も都市部を大きくしている）
_cx = sum(x for x, y in T['notojima']) / len(T['notojima']); _cy = sum(y for x, y in T['notojima']) / len(T['notojima'])
NJ = T['notojima'] = [[_cx + (x - _cx) * 1.25, _cy + (y - _cy) * 1.25] for x, y in T['notojima']]
def in_lake(x, y, pad=.25):
    return any(((x - lx) / (rx + pad)) ** 2 + ((y - ly) / (ry + pad)) ** 2 < 1 for lx, ly, rx, ry, *_ in T['lakes'])

# ---------- マス目（新しい座標 = 今の座標 × S） ----------
GW, GH = int(31 * S), int(67 * S)
OX, OY = int(-2 * S), int(-2 * S)       # マス目の左上
cells = {}                              # (x, y) -> 'land' | 'bridge'
for gy in range(OY, OY + GH):
    for gx in range(OX, OX + GW):
        x, y = gx / S, gy / S
        isl = in_poly(x, y, NJ)
        if (in_poly(x, y, ISH) or isl) and not in_lake(x, y):
            if poly_dist(x, y, NJ if isl else ISH) >= .32: cells[(gx, gy)] = 'land'
        elif poly_dist(x, y, NJ) <= 1.6 and poly_dist(x, y, ISH) <= 1.9:
            cells[(gx, gy)] = 'bridge'   # 能登島へ渡る橋の候補
LAND = [c for c, k in cells.items() if k == 'land']
LAND_ARR = np.array(LAND, dtype=float)

def nearest_land(p, island=None):
    cand = LAND_ARR
    if island is not None:
        mask = np.array([in_poly(c[0] / S, c[1] / S, NJ) == island for c in LAND])
        cand = LAND_ARR[mask]
    d = ((cand - p) ** 2).sum(1)
    return cand[d.argmin()]

# ---------- 地名 ----------
if os.environ.get('TEST'):
    places = [{'name': n, 'x': x, 'y': y, 'props': [['店', '商業', 300, 10]] * 3} for n, (x, y) in ANCH.items()]
    while len(places) < 340:
        c = random.choice(LAND)
        places.append({'name': f'駅{len(places)}', 'x': c[0] / S, 'y': c[1] / S, 'props': [['店', '商業', 300, 10]] * 3})
else:
    import sys; sys.path.insert(0, f'{ROOT}/tools')
    from geocheck import check
    places = []
    for f in sorted(glob.glob(f'{ROOT}/places/*.json')): places += json.load(open(f))
    nhit = 0
    for p in places:   # 国土地理院で照合できた地名はその座標を使う
        h = check(p)
        if h: p['lat'], p['lon'] = h['lat'], h['lon']; nhit += 1
    print(f'国土地理院の座標を使った駅 {nhit}/{len(places)}')
    # 県内に同じ名前の地名があるものは、市町名をつけて分ける
    RENAME = {('八日市', '白山市'): '白山八日市', ('粟生', '羽咋市'): '羽咋粟生', ('鵜川', '小松市'): '小松鵜川', ('笹波', '志賀町'): '志賀笹波'}
    for p in places:
        if (p['name'], p['city']) in RENAME:
            p.setdefault('addr', p['city'] + p['name']); p['name'] = RENAME[(p['name'], p['city'])]
    seen = {}
    for p in places:
        if p['name'] in seen: print('同名の駅:', p['name'], p.get('city'), '/', seen[p['name']].get('city'))
        seen[p['name']] = p
    # 緯度経度 → 今の座標（アフィン＋目印の残差を距離の重みで足す）
    lat0 = 36.8
    ll = lambda p: (p['lon'] * math.cos(math.radians(lat0)), p['lat'])
    anchors = [p for p in places if p['name'] in ANCH]
    missing = set(ANCH) - {p['name'] for p in anchors}
    if missing: print('目印が足りない:', missing)
    A = np.array([[*ll(p), 1] for p in anchors]); B = np.array([ANCH[p['name']] for p in anchors])
    M, *_ = np.linalg.lstsq(A, B, rcond=None)
    R = B - A @ M
    for p in places:
        q = np.array([*ll(p), 1]); base = q @ M
        d2 = ((A[:, :2] - q[:2]) ** 2).sum(1)
        w = 1 / (d2 + .02 ** 2)
        x, y = base + (w[:, None] * R).sum(0) / w.sum()
        p['x'], p['y'] = float(x), float(y)
        p['island'] = 37.07 <= p['lat'] <= 37.16 and 136.90 <= p['lon'] <= 137.06
    print('アフィンの残差（マス）:', np.abs(R).mean().round(2))

# ---------- 置き場所を決める ----------
N = len(places)
P = np.array([[p['x'] * S, p['y'] * S] for p in places])
ORIG = P.copy()
P += np.random.default_rng(1).normal(0, .05, P.shape)   # 同じ点に重なった駅をわずかにずらす
ISL = np.array([bool(p.get('island')) or in_poly(p['x'], p['y'], NJ) for p in places])
landset = set(LAND)
for it in range(400):          # 近すぎる駅を押し広げる
    D = P[:, None, :] - P[None, :, :]
    dist = np.sqrt((D ** 2).sum(2)) + np.eye(N) * 99 + 1e-6
    push = np.clip(MIN_GAP + .6 - dist, 0, None)
    P += (D / dist[:, :, None] * push[:, :, None]).sum(1) * .35 + (ORIG - P) * .01
    if it % 20 == 19:
        for i in range(N):
            c = (int(round(P[i, 0])), int(round(P[i, 1])))
            if c not in landset or in_poly(c[0] / S, c[1] / S, NJ) != ISL[i]: P[i] = nearest_land(P[i], ISL[i])
order = sorted(range(N), key=lambda i: -len(places[i]['props']))
taken = {}
for i in order:
    best = None
    for r in range(0, 30):
        ring = [(int(round(P[i, 0])) + dx, int(round(P[i, 1])) + dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1) if max(abs(dx), abs(dy)) == r]
        ring = [c for c in ring if c in landset and in_poly(c[0] / S, c[1] / S, NJ) == ISL[i]
                and all((c[0] + dx, c[1] + dy) not in taken for dx in range(-MIN_GAP + 1, MIN_GAP) for dy in range(-MIN_GAP + 1, MIN_GAP))]
        if ring:
            best = min(ring, key=lambda c: (c[0] - P[i, 0]) ** 2 + (c[1] - P[i, 1]) ** 2); break
    if best is None:   # どうしても空きがないときは、隣り合ってもよいので一番近い空きマスに
        best = min((c for c in LAND if c not in taken and in_poly(c[0] / S, c[1] / S, NJ) == ISL[i]), key=lambda c: (c[0] - P[i, 0]) ** 2 + (c[1] - P[i, 1]) ** 2)
        print('  詰めて置いた駅:', places[i]['name'])
    taken[best] = i
    places[i]['cell'] = best
moved = np.array([math.hypot(places[i]['cell'][0] - ORIG[i, 0], places[i]['cell'][1] - ORIG[i, 1]) for i in range(N)])
for i in np.argsort(-moved)[:6]: print(f'  ずれ大 {places[i]["name"]} {moved[i]:.1f}')
print(f'駅 {N}  元の位置からのずれ 平均 {moved.mean():.1f} 最大 {moved.max():.1f} マス')

# ---------- 陸づたいの距離 ----------
def step_cost(c):
    k = cells.get(c)
    return None if k is None else (1 if k == 'land' else 3)
NB = [(1, 0), (-1, 0), (0, 1), (0, -1)]
def dijkstra(src):
    dist = {src: 0}; pq = [(0, src)]
    while pq:
        d, c = heapq.heappop(pq)
        if d > dist[c]: continue
        for dx, dy in NB:
            n = (c[0] + dx, c[1] + dy); w = step_cost(n)
            if w is None: continue
            nd = d + w
            if nd < dist.get(n, 1e9): dist[n] = nd; heapq.heappush(pq, (nd, n))
    return dist
G = np.full((N, N), np.inf)
for i in range(N):
    d = dijkstra(places[i]['cell'])
    for j in range(N): G[i, j] = d.get(places[j]['cell'], np.inf)
GMAX = 6 * S + 4
edges = set()
for a in range(N):
    for b in range(a + 1, N):
        if G[a, b] > GMAX: continue
        if not (np.maximum(G[a], G[b]) < G[a, b]).any(): edges.add((a, b))
# 最小全域木（つながりの保証）
inT = {0}; mst = set()
best = {j: (G[0, j], 0) for j in range(1, N)}
while best:
    j = min(best, key=lambda k: best[k][0]); d, i = best.pop(j)
    mst.add((min(i, j), max(i, j))); inT.add(j)
    for k in best:
        if G[j, k] < best[k][0]: best[k] = (G[j, k], j)
edges |= mst
print('結ぶ候補', len(edges), '（最小全域木', len(mst), '）')

# ---------- 道を引く ----------
station_cell = {p['cell']: i for i, p in enumerate(places)}
route = {}                       # マス -> ノード番号（駅以外）
links = set()
def node_of(c):
    if c in station_cell: return ('s', station_cell[c])
    return ('c', c)
def lay(a, b, must):
    A, Bc = places[a]['cell'], places[b]['cell']
    start = (A, -1); dist = {start: 0}; prev = {}; pq = [(0, A, -1)]
    goal = None
    while pq:
        d, c, dr = heapq.heappop(pq)
        if d > dist.get((c, dr), 1e9): continue
        if c == Bc: goal = (c, dr); break
        for k, (dx, dy) in enumerate(NB):
            n = (c[0] + dx, c[1] + dy)
            w = step_cost(n)
            if w is None: continue
            if n in station_cell and n != Bc: continue
            if n in route: w += 1.5
            else:
                w += .7 * sum((n[0] + ex, n[1] + ey) in route or ((n[0] + ex, n[1] + ey) in station_cell and (n[0] + ex, n[1] + ey) not in (A, Bc)) for ex, ey in NB)
            if dr >= 0 and dr != k: w += .3
            nd = d + w
            if nd < dist.get((n, k), 1e9): dist[(n, k)] = nd; prev[(n, k)] = (c, dr); heapq.heappush(pq, (nd, n, k))
    if goal is None: return False
    path = []; s = goal
    while s in prev: path.append(s[0]); s = prev[s]
    path.append(A); path.reverse()
    if not must and len(path) - 1 > 1.6 * G[a, b] + 3: return False
    for c in path[1:-1]:
        route.setdefault(c, True)
    for u, v in zip(path, path[1:]):
        links.add(tuple(sorted([node_of(u), node_of(v)], key=str)))
    return True
def net_dist(a, b):
    # いま引いてある道でのマス数（遠回りの度合いを見る）
    g = {}
    for u, v in links: g.setdefault(u, []).append(v); g.setdefault(v, []).append(u)
    src, dst = ('s', a), ('s', b); d = {src: 0}; q = [src]
    for u in q:
        if u == dst: return d[u]
        for v in g.get(u, []):
            if v not in d: d[v] = d[u] + 1; q.append(v)
    return 1e9
DETOUR = float(os.environ.get('DETOUR', 1.7))
done = 0
for a, b in sorted(edges, key=lambda e: (e not in mst, G[e])):
    if (a, b) not in mst and net_dist(a, b) <= DETOUR * G[a, b] + 2: continue   # もう近い道がある
    done += lay(a, b, (a, b) in mst)
print('引いた道', done, '普通マス', len(route))

# ---------- 山（道から離れた内陸に） ----------
occ = set(route) | set(station_cell)
def near_occ(c, r):
    return min((math.hypot(c[0] - o[0], c[1] - o[1]) for o in occ if abs(c[0] - o[0]) <= r and abs(c[1] - o[1]) <= r), default=r + 1)
mountains = []
for x, y, s0, *nm in T['mountains']:
    c = (x * S, y * S); r = s0 * 1.4 * 1.6
    room = near_occ(c, 8) - .9
    if room >= .9: mountains.append([round(c[0], 2), round(c[1], 2), round(min(r, room) / 1.4, 2), *nm])
cand = sorted(LAND, key=lambda c: -poly_dist(c[0] / S, c[1] / S, ISH))
used = []
for c in cand:
    room = near_occ(c, 6) - .9
    if room < 1.2: continue
    if any(math.hypot(c[0] - m[0], c[1] - m[1]) < m[2] * 1.4 + room * .8 for m in mountains): continue
    inland = poly_dist(c[0] / S, c[1] / S, ISH)
    r = min(room, 1 + inland * .5)
    mountains.append([float(c[0]), float(c[1]), round(r / 1.4, 2)])
print('山', len(mountains))

# ---------- 書き出し ----------
def sc(pts): return [[round(x * S, 2), round(y * S, 2)] for x, y in pts]
TER = {
    'ishikawa': sc(ISH), 'notojima': sc(NJ),
    'toyama': sc(T['toyama']), 'gifu': sc(T['gifu']), 'fukui': sc(T['fukui']),
    'lakes': [[x * S, y * S, rx * S, ry * S, *r] for x, y, rx, ry, *r in T['lakes']],
    'mountains': mountains,
    'forests': sc([f[:2] for f in T['forests']]),
    'fields': [[x * S, y * S] for x, y in T['fields']],
    'river': sc(T['river']),
    'labels': [[n, x * S, y * S, k] for n, x, y, k in T['labels']],
}
cell_list = sorted(route, key=lambda c: (c[1], c[0]))
cidx = {c: len(places) + i for i, c in enumerate(cell_list)}
def nid(n): return n[1] if n[0] == 's' else cidx[n[1]]
out = {
    'S': S,
    'bounds': [OX, OY, OX + GW, OY + GH],
    'stations': [[p['name'], p['cell'][0], p['cell'][1], p.get('kana', ''), p.get('city', ''), p.get('basis', ''), p['props']] for p in places],
    'cells': [list(c) for c in cell_list],
    'links': sorted([nid(a), nid(b)] for a, b in links),
    'terrain': TER,
}
with open(f'{ROOT}/map.js', 'w') as f:
    f.write('// tools/buildmap.py が作った盤面（手で直さない）\nexport const MAP = ')
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    f.write(';\n')

# つながりの確認
adj = {}
for a, b in out['links']: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
seen = {0}; q = [0]
for u in q:
    for v in adj.get(u, []):
        if v not in seen: seen.add(v); q.append(v)
total = len(places) + len(cell_list)
deg = [len(adj.get(i, [])) for i in range(total)]
print(f'マス合計 {total}（駅 {len(places)}・普通 {len(cell_list)}）つながり {len(seen)}/{total}  行き止まり駅 {sum(1 for i in range(len(places)) if deg[i] == 1)}  分岐 {sum(1 for d in deg if d >= 3)}')

# 確認用の絵
from PIL import Image, ImageDraw
k = 8
img = Image.new('RGB', (GW * k, GH * k), '#2f86c8'); d = ImageDraw.Draw(img)
px = lambda c: ((c[0] - OX) * k, (c[1] - OY) * k)
for c, kind in cells.items():
    x, y = px(c); d.rectangle([x, y, x + k - 1, y + k - 1], fill='#8fcb67' if kind == 'land' else '#5aa0d8')
for m in mountains:
    x, y = px((m[0], m[1])); r = m[2] * 1.4 * k; d.ellipse([x - r + k / 2, y - r + k / 2, x + r + k / 2, y + r + k / 2], fill='#6d8f4c')
pos = {i: places[i]['cell'] for i in range(len(places))} | {cidx[c]: c for c in cell_list}
for a, b in out['links']:
    (x0, y0), (x1, y1) = px(pos[a]), px(pos[b]); d.line([x0 + k / 2, y0 + k / 2, x1 + k / 2, y1 + k / 2], fill='#555', width=2)
for c in cell_list:
    x, y = px(c); d.rectangle([x + 2, y + 2, x + k - 3, y + k - 3], fill='#2a6fd6')
for p in places:
    x, y = px(p['cell']); d.rectangle([x, y, x + k - 1, y + k - 1], fill='#fff', outline='#c23b2e')
img.save(f'{ROOT}/tools/map_preview.png')
