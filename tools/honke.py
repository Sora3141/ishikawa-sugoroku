"""物件の値段と収益率を本家（桃太郎電鉄）の形に付け直す（2026-12-19 に一度だけ使った。もう一度動かすと二重にかかるので、動かさない）。

本家の物件（令和版の 10 駅・65 件を gamepedia.jp/momotetsu-reiwa の駅ページで見た）：
  - 値段は 1000万・3000万・5000万・8000万・1億・3億・5億・10億…のような切りのいい段。いちばん安いのが 1000万で、全体の 3 割ほど
  - 1000万の物件は収益率 50〜100%（まれに 200%）。3000万〜8000万は 10% 前後（5〜50%）。1億をこえると 1〜10%
  - 同じ値段なら、農林・水産は 7〜10% と高め、観光・商業は 1〜3% と低め
  - 始めの持ち金は本家もこのゲームも 1億円 なので、金額はそのままの大きさで合わせる

付け直し方：
  - 値段：前の値段の順位（安い順で何割目か）を、本家らしい値段の線（下の ANCHOR）に写し、切りのいい段（LADDER）に丸める。
    駅の中の物件の高い・安いの順はそのまま
  - 収益率：値段の帯と種類ごとに本家の段（RATES）を用意し、前の収益率の「値段なりの線より高いか低いか」（個性）の順位で段を選ぶ
"""
import bisect, glob, json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# （前の値段の順位, 新しい値段）。間は対数で結ぶ
ANCHOR = [(0, 1000), (0.33, 1000), (0.36, 2000), (0.55, 3000), (0.75, 10000), (0.90, 30000), (0.97, 100000), (1, 500000)]
LADDER = [1000, 2000, 3000, 4000, 5000, 6000, 8000, 10000, 15000, 20000, 30000, 50000, 80000, 100000, 150000, 200000, 300000, 500000]
# 値段の帯ごとの収益率の段と、その割合（個性の低い順）。種類で分けるのは 1億 から
RATES = {
    'cheap': [(50, .30), (80, .40), (100, .27), (200, .03)],                 # 1000万
    'mid':   [(5, .20), (10, .35), (20, .25), (30, .15), (50, .05)],          # 2000万〜8000万
    'mid_f': [(7, .20), (10, .35), (20, .25), (30, .15), (50, .05)],          #   同じ帯の農林・水産
    'big_f': [(5, .15), (7, .25), (8, .25), (10, .35)],                       # 1億〜 の農林・水産
    'big_m': [(2, .2), (3, .3), (5, .3), (7, .2)],                            # 1億〜 の食品・工業
    'big_t': [(1, .25), (2, .35), (3, .3), (4, .1)],                          # 1億〜 の観光・商業
}
FOOD = {'農林', '水産'}

files = sorted(glob.glob(f'{ROOT}/places/*.json'))
data = {f: json.load(open(f, encoding='utf-8')) for f in files}
indent = {f: 1 if open(f, encoding='utf-8').read().startswith('[\n ') else 0 for f in files}
places = [p for d in data.values() for p in d]
props = [q for p in places for q in p['props']]
if min(q[2] for q in props) >= 1000:
    raise SystemExit('もう付け直してある（1000万より安い物件がない）。二重にかかるので止めた')

# map.js の駅と places の地名を、付け直す前の物件の並びで結びつける（tools/rerate.py と同じ）
path = f'{ROOT}/map.js'
src = open(path, encoding='utf-8').read()
head, body = src.split('export const MAP = ', 1)
M = json.loads(body.rstrip().rstrip(';'))
same = lambda a, b: json.dumps(a, ensure_ascii=False) == json.dumps(b, ensure_ascii=False)
link = []
for st in M['stations']:
    c = [p for p in places if (st[0] == p['name'] or st[0].endswith(p['name'])) and same(p['props'], st[6])]
    if not c:
        raise SystemExit(f'map.js の {st[0]} に合う地名が places にない')
    link.append(c[0])

# 値段：同じ値段は同じ順位（平均）にする
order = sorted(props, key=lambda q: q[2])
n = len(order)
rank = {}
i = 0
while i < n:
    j = i
    while j < n and order[j][2] == order[i][2]:
        j += 1
    for q in order[i:j]:
        rank[id(q)] = ((i + j - 1) / 2) / (n - 1)
    i = j

def price_of(r):
    for (r0, p0), (r1, p1) in zip(ANCHOR, ANCHOR[1:]):
        if r <= r1:
            t = 0 if r1 == r0 else (r - r0) / (r1 - r0)
            v = math.exp(math.log(p0) + t * (math.log(p1) - math.log(p0)))
            return min(LADDER, key=lambda x: abs(math.log(x / v)))
    return LADDER[-1]

# 個性：前の収益率が、全物件の「log 収益率 = a + b log 値段」の線より高いか低いか
lx = [math.log(q[2]) for q in props]
ly = [math.log(q[3]) for q in props]
mx, my = sum(lx) / n, sum(ly) / n
b0 = sum((x - mx) * (y - my) for x, y in zip(lx, ly)) / sum((x - mx) ** 2 for x in lx)
a0 = my - b0 * mx
quirk = {id(q): math.log(q[3]) - (a0 + b0 * math.log(q[2])) for q in props}

newp = {id(q): price_of(rank[id(q)]) for q in props}
def band(q):
    p = newp[id(q)]
    if p <= 1000: return 'cheap'
    if p < 10000: return 'mid_f' if q[1] in FOOD else 'mid'
    return 'big_f' if q[1] in FOOD else 'big_m' if q[1] in ('食品', '工業') else 'big_t'
groups = {}
for q in props:
    groups.setdefault(band(q), []).append(q)
newr = {}
for b, qs in groups.items():
    qs.sort(key=lambda q: quirk[id(q)])
    steps, acc, k = RATES[b], 0, 0
    for idx, q in enumerate(qs):
        while k < len(steps) - 1 and idx >= (acc + steps[k][1]) * len(qs):
            acc += steps[k][1]; k += 1
        newr[id(q)] = steps[k][0]

for q in props:
    q[2], q[3] = newp[id(q)], newr[id(q)]

for f, d in data.items():
    with open(f, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=indent[f])
cnt = 0
for st, p in zip(M['stations'], link):
    st[6] = [list(q) for q in p['props']]
    cnt += len(st[6])
with open(path, 'w', encoding='utf-8') as fh:
    fh.write(head + 'export const MAP = ')
    json.dump(M, fh, ensure_ascii=False, separators=(',', ':'))
    fh.write(';\n')
print(f'{n} 件を付け直した（map.js {cnt} 件）')
