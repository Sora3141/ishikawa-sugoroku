"""地名データ（places/*.json）から盤面（map.js）を作る。

1. 緯度経度 → 盤のマス目：今までの 50 駅を目印にして、アフィン変換＋距離の重みで補正する
2. 駅が近すぎる所は押し広げ、陸のマスに 1 マス以上あけて置く
3. 陸づたいの距離で「近い駅どうし」を結ぶ（相対近傍グラフ＋最小全域木）
4. 結んだ駅の間を縦横だけの道でつなぎ、通ったマスを普通マスにする
5. 空いた内陸には山を置く
使い方: python3 tools/buildmap.py  （TEST=1 で地名データなしの試し）
"""
import json, math, glob, heapq, os, random, sys
if os.environ.get('PYTHONHASHSEED') != '0':   # 集合の順番を毎回同じにする（同じ入力なら同じ盤になるように）
    os.execve(sys.executable, [sys.executable, *sys.argv], {**os.environ, 'PYTHONHASHSEED': '0'})
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = json.load(open(f'{ROOT}/tools/terrain.json'))
ANCH = {n: (x, y) for n, x, y in json.load(open(f'{ROOT}/tools/anchors.json'))}
S = float(os.environ.get('S', 2.6))       # 今の地図からの拡大率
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
GEO = T.get('geo')   # tools/geoterrain.py が本物の県境から作った輪郭なら、その変換で駅も置く
if GEO:
    NJ = T['notojima']   # geoterrain.py で大きくして、まわりの本土を水路にしてある
else:
    # 能登島は駅が 8 つあるので、盤の上では少し大きく描く（本家も都市部を大きくしている）
    _cx = sum(x for x, y in T['notojima']) / len(T['notojima']); _cy = sum(y for x, y in T['notojima']) / len(T['notojima'])
    NJ = T['notojima'] = [[_cx + (x - _cx) * 1.25, _cy + (y - _cy) * 1.25] for x, y in T['notojima']]
def in_lake(x, y, pad=.25):   # 湖は [名前, 輪郭] （geoterrain.py が本物の形で作る）。前の楕円 [x, y, rx, ry, 名前] にも対応
    for lk in T['lakes']:
        if isinstance(lk[0], str):
            if in_poly(x, y, lk[1]) or poly_dist(x, y, lk[1]) < pad: return True
        elif ((x - lk[0]) / (lk[2] + pad)) ** 2 + ((y - lk[1]) / (lk[3] + pad)) ** 2 < 1: return True
    return False

# ---------- マス目（新しい座標 = 今の座標 × S） ----------
if GEO:   # 輪郭の外まわり 1.5 だけ広く
    _xs = [x for x, y in ISH + NJ]; _ys = [y for x, y in ISH + NJ]
    OX, OY = math.floor((min(_xs) - 1.5) * S), math.floor((min(_ys) - 1.5) * S)
    GW, GH = math.ceil((max(_xs) + 1.5) * S) - OX, math.ceil((max(_ys) + 1.5) * S) - OY
else:
    GW, GH = int(31 * S), int(67 * S)
    OX, OY = int(-2 * S), int(-2 * S)       # マス目の左上
cells = {}                              # (x, y) -> 'land' | 'bridge'
for gy in range(OY, OY + GH):
    for gx in range(OX, OX + GW):
        x, y = gx / S, gy / S
        isl = in_poly(x, y, NJ)
        if (in_poly(x, y, ISH) or isl) and not in_lake(x, y) and poly_dist(x, y, NJ if isl else ISH) >= .32:
            cells[(gx, gy)] = 'land'
        elif not in_lake(x, y) and poly_dist(x, y, NJ) <= 1.6 and poly_dist(x, y, ISH) <= 1.9:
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
        if GEO:   # 県境と同じ変換（アフィン → 東西だけ広げる）。目印に寄せる補正はしない
            x, y = np.array([*ll(p), 1]) @ np.array(GEO['M']); x = GEO['CX'] + (x - GEO['CX']) * GEO['XS']
        else:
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

# ---------- 行き止まりと長い一本道に抜け道を足す ----------
# 本家の盤は輪になった線が多く、行き止まりの先が目的地になると戻るだけで何か月もかかる。
# 地図では近いのに道のりが遠い駅（今の道で 2 倍＋4 マス以上）へ、もう 1 本つなぐ。
def link_graph():
    g = {}
    for u, v in links: g.setdefault(u, set()).add(v); g.setdefault(v, set()).add(u)
    return g
def add_loop(i, skip=(), reach=9):
    for j in sorted((j for j in range(N) if j != i and j not in skip and G[i, j] <= reach * S), key=lambda j: G[i, j])[:12]:
        if net_dist(i, j) >= 1.5 * G[i, j] + 6 and lay(i, j, False): return True
    return False
def spur(i, g):   # 行き止まりの駅から、分かれ道までのマス数
    prev, cur, n = ('s', i), next(iter(g[('s', i)])), 1
    while len(g[cur]) == 2: prev, cur = cur, next(w for w in g[cur] if w != prev); n += 1
    return n
g = link_graph()
dead = [i for i in range(N) if len(g.get(('s', i), ())) == 1 and spur(i, g) >= 5]
loops = sum(add_loop(i, reach=12) for i in sorted(dead, key=lambda i: -spur(i, g)))
# 長い一本道：分かれ道のない線が CHAIN マス以上続くところは、まん中あたりの駅から抜け道を探す
CHAIN = int(os.environ.get('CHAIN', 14))
g = link_graph(); seen_e = set(); chains = 0
for u0 in list(g):
    if len(g[u0]) == 2: continue
    for v0 in g[u0]:
        if (u0, v0) in seen_e: continue
        path = [u0, v0]
        while len(g[path[-1]]) == 2:
            nxt = next(w for w in g[path[-1]] if w != path[-2]); path.append(nxt)
        seen_e.add((path[-1], path[-2])); seen_e.add((u0, v0))
        if len(path) - 1 < CHAIN: continue
        sts = [n[1] for n in path[1:-1] if n[0] == 's']
        sts.sort(key=lambda k: abs(path.index(('s', k)) - len(path) / 2))
        on = {n[1] for n in path if n[0] == 's'}
        if any(add_loop(k, on) for k in sts[:3]): chains += 1
# 一本の線にぶら下がった地域：その線を切ると駅が HANG 以上切り離されるなら、切り離される側から反対側へもう 1 本
import networkx as nx
HANG = int(os.environ.get('HANG', 3)); hangs = 0; tried = set()
for _ in range(40):
    gx_ = nx.Graph(); gx_.add_edges_from(links)
    best = None
    for u, v in nx.bridges(gx_):
        h = gx_.copy(); h.remove_edge(u, v)
        side = min(nx.node_connected_component(h, u), nx.node_connected_component(h, v), key=len)
        small = [n[1] for n in side if n[0] == 's']
        if len(small) >= HANG and (u, v) not in tried and (best is None or len(small) > len(best[1])): best = ((u, v), small)
    if best is None: break
    tried.add(best[0]); small = set(best[1])
    big = [j for j in range(N) if j not in small]
    # いちばん近道になる組（今の道のり − 地図での近さ が大きい順）から試す
    pairs = []
    for k in small:
        nd = nx.single_source_shortest_path_length(gx_, ('s', k))
        pairs += [(nd.get(('s', j), 1e9) - 1.5 * G[k, j], k, j) for j in big if G[k, j] <= 12 * S]
    for sav, k, j in sorted(pairs, reverse=True)[:20]:
        if sav >= 6 and lay(k, j, False): hangs += 1; break
print('ぶら下がった地域に', hangs)
# 小さな輪：行き先が 2 本あっても、ぴったりの目が要るのは同じ。駅のそばに小さな輪があれば、余った目を回って合わせられる。
# 短い輪（RING_MAX マス以内）から RING_FAR 以上はなれた駅のうち、いちばん遠い駅のそばに、外周 6〜RING_MAX の輪を 1 つ足す。くり返す
RING_MAX, RING_FAR, RING_N = int(os.environ.get('RING_MAX', 8)), int(os.environ.get('RING_FAR', 6)), int(os.environ.get('RING_N', 20))
def short_cycle_nodes(gx_):   # 外周 RING_MAX 以内の輪にのっているマス（線ごとに、その線を使わない近道を探す）
    on = set()
    for u, v in list(gx_.edges()):
        if u in on and v in on: continue
        gx_.remove_edge(u, v)
        try:
            pth = nx.bidirectional_shortest_path(gx_, u, v)
            if len(pth) <= RING_MAX: on |= set(pth)
        except nx.NetworkXNoPath: pass
        gx_.add_edge(u, v)
    return on
def ring_at(i, gx_):
    A = places[i]['cell']; nd = nx.single_source_shortest_path_length(gx_, ('s', i), cutoff=5)
    targets = {}
    for n, d in nd.items():
        if 2 <= d <= 5:
            c = n[1] if n[0] == 'c' else places[n[1]]['cell']; targets[c] = d
    busy = set(route) | set(station_cell)
    # A から、道もない駅もない陸マスだけを通って targets のどれかへ（はじめと終わりの 1 マス以外は道のとなりを通らない）
    prev = {A: None}; q = [A]; depth = {A: 0}
    for c in q:
        if depth[c] >= RING_MAX - 2: break
        for dx, dy in NB:
            n = (c[0] + dx, c[1] + dy)
            if n in prev or cells.get(n) != 'land': continue
            if n in targets and depth[c] >= 1 and 6 <= depth[c] + 1 + targets[n] <= RING_MAX:
                path = [n, c]
                while prev[path[-1]] is not None: path.append(prev[path[-1]])
                return path[::-1]
            if n in busy: continue
            if depth[c] >= 1 and any((n[0] + ex, n[1] + ey) in busy and (n[0] + ex, n[1] + ey) != c for ex, ey in NB) and n not in targets:
                # 道のとなりは、ゴールの手前でだけ通ってよい
                if not any((n[0] + ex, n[1] + ey) in targets for ex, ey in NB): continue
            prev[n] = c; depth[n] = depth[c] + 1; q.append(n)
    return None
rings = 0; skip = set(); cand = []
for _ in range(RING_N):
    gx_ = nx.Graph(); gx_.add_edges_from(links)
    on = short_cycle_nodes(gx_)
    if not on: break
    far = nx.multi_source_dijkstra_path_length(gx_, on)
    cand = sorted((far.get(('s', i), 99), i) for i in range(N) if i not in skip)
    cand = [(d, i) for d, i in cand if d >= RING_FAR][::-1]
    if not cand: break
    for d, i in cand:
        path = ring_at(i, gx_)
        if path is None: skip.add(i); continue
        for c in path[1:-1]: route.setdefault(c, True)
        for u, v in zip(path, path[1:]): links.add(tuple(sorted([node_of(u), node_of(v)], key=str)))
        rings += 1; break
    else: break
print('小さな輪', rings, ' 輪から遠いまま', len(cand))
print('抜け道', loops, '（行き止まり', len(dead), 'から）  長い一本道に', chains, '普通マス', len(route))

# ---------- 船の航路（本家の港駅と航路にあたる） ----------
# 港の駅どうしを、海の上のマスでつなぐ。陸を回るより近い。航路のマスもふつうのマス（青・赤・黄）。
# 端の駅は候補から、海の道がいちばん短くなる組をえらぶ。港の駅のそば（SEA_PORT マス以内）だけ陸を通ってよい
SEA_ROUTES = [
    ('七尾北湾の渡し', ['曲町', '能登島', '能登向田', '能登野崎', '祖母ヶ浦', '能登小浦'], ['穴水']),
    ('能登内浦の航路', ['七尾', '鵜浦', '能登小浦', '能登野崎'], ['宇出津']),
    ('北前船の航路', ['金石', '金沢港', '大野'], ['福浦']),
    ('加賀の北前船の航路', ['橋立'], ['安宅']),
]
SEA_PORT = 3
OTHER = [T['toyama'], T['fukui'], T['gifu']]
name_idx = {p['name']: i for i, p in enumerate(places)}
def sea_path(a, b):
    A, Bc = places[a]['cell'], places[b]['cell']
    near_end = lambda c: max(abs(c[0] - A[0]), abs(c[1] - A[1])) <= SEA_PORT or max(abs(c[0] - Bc[0]), abs(c[1] - Bc[1])) <= SEA_PORT
    def ok(n):
        if not (OX <= n[0] < OX + GW and OY <= n[1] < OY + GH): return None
        if n == Bc: return 1
        if n in route or n in station_cell: return None
        x, y = n[0] / S, n[1] / S
        if cells.get(n) == 'land':
            return 1 if near_end(n) else None
        if in_lake(x, y) or any(in_poly(x, y, o) for o in OTHER): return None
        return 1 + (.6 if min(poly_dist(x, y, ISH), poly_dist(x, y, NJ)) < .45 else 0)
    dist = {(A, -1): 0}; prev = {}; pq = [(0, A, -1)]; goal = None
    while pq:
        d, c, dr = heapq.heappop(pq)
        if d > dist.get((c, dr), 1e9): continue
        if c == Bc: goal = (c, dr); break
        for k, (dx, dy) in enumerate(NB):
            n = (c[0] + dx, c[1] + dy); w = ok(n)
            if w is None: continue
            if dr >= 0 and dr != k: w += .3
            if d + w < dist.get((n, k), 1e9): dist[(n, k)] = d + w; prev[(n, k)] = (c, dr); heapq.heappush(pq, (d + w, n, k))
    if goal is None: return None
    path = []; st = goal
    while st in prev: path.append(st[0]); st = prev[st]
    path.append(A); return path[::-1]
sea_routes = []
for title, As, Bs in SEA_ROUTES:
    best = None
    for an in As:
        for bn in Bs:
            if an not in name_idx or bn not in name_idx: continue
            pth = sea_path(name_idx[an], name_idx[bn])
            if pth and (best is None or len(pth) < len(best[2])): best = (an, bn, pth)
    if best is None: print('航路が引けない', title); continue
    an, bn, pth = best
    before = net_dist(name_idx[an], name_idx[bn])
    for c in pth[1:-1]: route.setdefault(c, True)
    for u, v in zip(pth, pth[1:]): links.add(tuple(sorted([node_of(u), node_of(v)], key=str)))
    sea_routes.append((title, an, bn, pth[1:-1]))
    print(f'航路 {title}：{an}→{bn} {len(pth) - 1}マス（陸では {before}）')

# ---------- 山（道から離れた内陸に） ----------
occ = set(route) | set(station_cell)
def near_occ(c, r):
    return min((math.hypot(c[0] - o[0], c[1] - o[1]) for o in occ if abs(c[0] - o[0]) <= r and abs(c[1] - o[1]) <= r), default=r + 1)
mountains = []
for x, y, s0, *nm in T['mountains']:
    c = (x * S, y * S); r = s0 * 1.4 * 1.6
    room = near_occ(c, 8) - .9
    if not in_poly(x, y, ISH) or poly_dist(x, y, ISH) < .6: continue   # 移した先が海・岸なら置かない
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
    'lakes': [[lk[0], sc(lk[1])] if isinstance(lk[0], str) else [lk[0] * S, lk[1] * S, lk[2] * S, lk[3] * S, *lk[4:]] for lk in T['lakes']],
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
    'sea': [[title, an, bn, [cidx[c] for c in cs if cells.get(c) != 'land']] for title, an, bn, cs in sea_routes],   # 海の上のマスだけ（港のそばの陸のマスはふつうのマス）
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
sea_cells = {c for *_, cs in sea_routes for c in cs}
for c in cell_list:
    x, y = px(c); d.rectangle([x + 2, y + 2, x + k - 3, y + k - 3], fill='#ffffff' if c in sea_cells else '#2a6fd6')
for p in places:
    x, y = px(p['cell']); d.rectangle([x, y, x + k - 1, y + k - 1], fill='#fff', outline='#c23b2e')
img.save(f'{ROOT}/tools/map_preview.png')
