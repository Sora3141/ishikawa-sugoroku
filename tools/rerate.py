"""物件の収益率を付け直す（2026-12-17 に一度だけ使った。もう一度動かすと二重にかかるので、動かさない）。

前の収益率は 2〜25% で、安い物件でも元が取れるまで 7 年近くかかり、3 年のゲームでは物件の収益がほとんど効かなかった。
本家のように「安い物件ほど収益率が高い（1〜3 年で元が取れる）、高い物件は収益率は低いが総資産と独占に効く」形にした。

  新しい収益率 = 40% ×（値段 / 500万）^-0.6 × 種類の倍率 × 個性^0.5   （1〜150% に丸める）

- 個性：前の収益率が「値段なりの線」（全物件で log 収益率 = a + b log 値段 を当てはめた線）より高いか低いか。
  同じ種類の中での高い・低いだけを残す（種類ごとの平均で割る）。
- 種類の倍率：臨時収入（data.js の EVENTS）がどの種類にもほぼ同じだけ入るようにしたうえで、
  水産は臨時収入が年 2 回（6 月・11 月）あるので 0.75、農林は借金でも手放さなくてよいので 0.87。ほかは 1。
- 試算（全員 CPU で何百局）はメモフォルダの sim/（gamesim.mjs・analyze.mjs）。

新しい物件を足すときは、この線を目安に手で付ける：
  300万→55% 前後、500万→40%、1000万→26%、3000万→14%、1億→7%、3億→3%（水産は×0.75、農林は×0.87）
"""
import glob, json, math, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, B, K, LO, HI = 40, -0.6, 0.5, 1, 150
CAT = {'水産': 0.75, '農林': 0.87}
FIX_CAT = {'水': '水産'}   # 書き間違い

files = sorted(glob.glob(f'{ROOT}/places/*.json'))
data = {f: json.load(open(f, encoding='utf-8')) for f in files}
# ファイルごとの字下げ（0 か 1）をそのまま使う
indent = {f: 1 if open(f, encoding='utf-8').read().startswith('[\n ') else 0 for f in files}
props = [q for d in data.values() for p in d for q in p['props']]
# map.js の駅と places の地名を、付け直す前の物件の並びで結びつける（同じ名前の地名は buildmap が「白山八日市」のように名前を変えている）
path = f'{ROOT}/map.js'
src = open(path, encoding='utf-8').read()
head, body = src.split('export const MAP = ', 1)
M = json.loads(body.rstrip().rstrip(';'))
places = [p for d in data.values() for p in d]
same = lambda a, b: json.dumps(a, ensure_ascii=False) == json.dumps(b, ensure_ascii=False)
link = []
for st in M['stations']:
    c = [p for p in places if (st[0] == p['name'] or st[0].endswith(p['name'])) and same(p['props'], st[6])]
    if not c:
        raise SystemExit(f'map.js の {st[0]} に合う地名が places にない')
    link.append(c[0])
for q in props:
    q[1] = FIX_CAT.get(q[1], q[1])
if max(q[3] for q in props) > 30:
    raise SystemExit('もう付け直してある（収益率が 30% をこえる物件がある）。二重にかかるので止めた')

lx = [math.log(q[2]) for q in props]
ly = [math.log(q[3]) for q in props]
mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
b0 = sum((x - mx) * (y - my) for x, y in zip(lx, ly)) / sum((x - mx) ** 2 for x in lx)
a0 = my - b0 * mx
quirk = lambda q: q[3] / math.exp(a0 + b0 * math.log(q[2]))
logs = {}
for q in props:
    logs.setdefault(q[1], []).append(math.log(quirk(q)))
qmean = {k: math.exp(sum(v) / len(v)) for k, v in logs.items()}

new = {}
for q in props:
    r = A * (q[2] / 500) ** B * CAT.get(q[1], 1) * (quirk(q) / qmean[q[1]]) ** K
    new[id(q)] = max(LO, min(HI, math.floor(r + 0.5)))
for q in props:
    q[3] = new[id(q)]

for f, d in data.items():
    with open(f, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=indent[f])

# map.js の物件も同じに（盤面は作り直さない）
n = 0
for st, p in zip(M['stations'], link):
    st[6] = [list(q) for q in p['props']]
    n += len(st[6])
with open(path, 'w', encoding='utf-8') as fh:
    fh.write(head + 'export const MAP = ')
    json.dump(M, fh, ensure_ascii=False, separators=(',', ':'))
    fh.write(';\n')
print(f'{len(props)} 件を付け直した（map.js {n} 件）')
