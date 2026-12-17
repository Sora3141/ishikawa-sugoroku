"""地名が実在するか・位置が合っているかを国土地理院の住所検索で確かめる。
結果は tools/geocode.json にためる（同じ地名は二度聞かない）。
使い方: python3 tools/geocheck.py [A B ...]
"""
import json, math, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = f'{ROOT}/tools/geocode.json'
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}

def search(q):
    if q in cache: return cache[q]
    url = 'https://msearch.gsi.go.jp/address-search/AddressSearch?q=' + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers={'User-Agent': 'board-game-map-check'})
    for _ in range(3):
        try:
            res = json.load(urllib.request.urlopen(req, timeout=15)); break
        except Exception:
            time.sleep(2)
    else:
        res = []
    cache[q] = [[r['properties']['title'], *r['geometry']['coordinates']] for r in res[:30]]
    time.sleep(.25)
    return cache[q]

def save():
    # 何人かが同時に動かしても壊れないように、ほかの人の結果も混ぜてから置きかえる
    old = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    old.update(cache); tmp = f'{CACHE}.{os.getpid()}'
    json.dump(old, open(tmp, 'w'), ensure_ascii=False); os.replace(tmp, CACHE)

def core(name):
    # 「〜温泉」「〜港」などを外した地名の本体
    return re.sub(r'(温泉|港|空港|駅|町|村)$', '', name)

def check(p):
    city = p['city']; pref = '石川県' + city
    if p.get('addr'):   # 「輪島市町野町曽々木」のような住所の書き方が分かっているとき
        addr = p['addr'] if p['addr'].startswith('石川県') else '石川県' + p['addr']
        hits = [h for h in search(addr) if h[0] == addr or h[0].startswith(addr)]
        if hits:
            hits.sort(key=lambda h: len(h[0])); t, lon, lat = hits[0]
            return {'title': t, 'lat': lat, 'lon': lon, 'km': round(math.hypot((lon - p['lon']) * 89.6, (lat - p['lat']) * 111), 1)}
    for q in (pref + p['name'], pref + core(p['name']), p['name']):
        # 市町名のあとの部分に地名が入っているものだけ（「金沢市」の金沢に引っかからないように）
        hits = [h for h in search(q) if h[0].startswith(pref) and len(h[0]) > len(pref)
                and (p['name'] in h[0][len(pref):] or (len(core(p['name'])) >= 2 and core(p['name']) in h[0][len(pref):]))]
        if hits:
            # 町名そのもの（「〜町」で終わる/丁目なし）を優先
            hits.sort(key=lambda h: (len(h[0]), h[0]))
            t, lon, lat = hits[0]
            d = math.hypot((lon - p['lon']) * 89.6, (lat - p['lat']) * 111)
            return {'title': t, 'lat': lat, 'lon': lon, 'km': round(d, 1)}
    return None

if __name__ == '__main__':
    regions = sys.argv[1:] or [f[0] for f in sorted(os.listdir(f'{ROOT}/places')) if f.endswith('.json')]
    report = {}
    for r in regions:
        data = json.load(open(f'{ROOT}/places/{r}.json'))
        rows = []
        for p in data:
            h = check(p)
            rows.append({'name': p['name'], 'city': p['city'], 'hit': h})
        save()
        miss = [x['name'] for x in rows if not x['hit']]
        far = [(x['name'], x['hit']['km'], x['hit']['title']) for x in rows if x['hit'] and x['hit']['km'] > 3]
        report[r] = rows
        print(f'== {r}: {len(rows)} 駅, 見つからない {len(miss)}, 3km以上ずれ {len(far)}')
        print('  見つからない:', '、'.join(miss))
        for n, km, t in sorted(far, key=lambda z: -z[1]): print(f'  ずれ {km:5.1f}km {n} → {t}')
    if len(regions) > 1: json.dump(report, open(f'{ROOT}/tools/geocheck_report.json', 'w'), ensure_ascii=False, indent=1)
