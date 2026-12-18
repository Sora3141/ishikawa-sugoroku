# 生成AIの格子状のシート（カード3×3、正方形4×2）を切り分けて背景を透明にし img/ 用の webp にする
# 使い方: python3 -I tools/sheet_slice.py <カードのシート> <正方形のシート> <出力先>
#        python3 -I tools/sheet_slice.py new-cards <追加カードのシートA> <シートB> <出力先>
#        python3 -I tools/sheet_slice.py imps <厄介者と神様のシート> <出力先>
#        python3 -I tools/sheet_slice.py jump-cards <目的地へ飛ぶカード3枚のシート> <出力先>
import sys, numpy as np
from PIL import Image
from scipy import ndimage as nd

def runs(v, minlen):
    out, s = [], None
    for i, x in enumerate(list(v) + [False]):
        if x and s is None: s = i
        if not x and s is not None:
            if i - s >= minlen: out.append((s, i))
            s = None
    return out

def cells(a, nrow, ncol):
    ink = a.min(axis=2) < 232
    r = runs(ink.mean(axis=1) > .01, 40); c = runs(ink.mean(axis=0) > .01, 40)
    assert len(r) == nrow and len(c) == ncol, (r, c)
    return [(y0, y1, x0, x1) for (y0, y1) in r for (x0, x1) in c]

def cutout(a, thr, band):
    # 端につながった「ほぼ白」を背景とし、その近くは白を差し引いてなめらかに透明にする
    near = a.min(axis=2) >= thr
    lab, _ = nd.label(near)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge))
    dist = nd.distance_transform_edt(~bg)
    f = a.astype(float) / 255
    al = np.clip((1 - f).max(axis=2) / (1 - thr / 255 + 1e-6) * 0 + (1 - f.min(axis=2)) / (1 - thr / 255), 0, 1)
    alpha = np.where(bg, 0.0, np.where(dist <= band, np.maximum(al, (dist / band) ** 2), 1.0))
    rgb = np.where(alpha[..., None] > 0, (f - (1 - np.maximum(alpha, 1e-3))[..., None]) / np.maximum(alpha, 1e-3)[..., None], 0)
    rgb = np.where(alpha[..., None] >= .999, f, np.clip(rgb, 0, 1))
    return np.dstack([rgb, alpha])

def fit(img, w, h, pad=0):
    img.thumbnail((w - 2 * pad, h - 2 * pad), Image.LANCZOS)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); out.paste(img, ((w - img.width) // 2, (h - img.height) // 2), img); return out

def run(src, nrow, ncol, names, size, thr, band, mode, outdir):
    a = np.asarray(Image.open(src).convert('RGB'))
    for (y0, y1, x0, x1), name in zip(cells(a, nrow, ncol), names):
        if not name: continue
        m = 12; crop = a[max(0, y0 - m):y1 + m, max(0, x0 - m):x1 + m]
        if mode == 'card':
            # カードは角の丸い四角：白でない範囲の外枠で切って、角丸の形で抜く
            ink = crop.min(axis=2) < 246
            lab, n = nd.label(ink); big = np.argmax(np.bincount(lab.ravel())[1:]) + 1
            ys, xs = np.where(lab == big)
            card = Image.fromarray(crop[ys.min() + 4:ys.max() - 3, xs.min() + 4:xs.max() - 3]).resize(size, Image.LANCZOS).convert('RGBA')
            S = 4; mask = Image.new('L', (size[0] * S, size[1] * S), 0)
            from PIL import ImageDraw
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0] * S - 1, size[1] * S - 1], radius=15 * S, fill=255)
            card.putalpha(mask.resize(size, Image.LANCZOS))
            card.save(f'{outdir}/{name}.webp', quality=88, method=6); print(name, card.size); continue
        rgba = cutout(crop, thr, band)
        if mode == 'card':
            lab, n = nd.label(rgba[..., 3] > .02); big = np.argmax(np.bincount(lab.ravel())[1:]) + 1
            rgba[lab != big] = 0
        ys, xs = np.where(rgba[..., 3] > .02)
        rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        im = Image.fromarray((rgba * 255).round().astype('uint8'), 'RGBA')
        if mode == 'card': im = im.resize(size, Image.LANCZOS)
        else: im = fit(im, *((240, 240) if name.startswith('lm-') else size), pad=4)
        im.save(f'{outdir}/{name}.webp', quality=88, method=6)
        print(name, im.size)

NEW_A = ['card-ushi', 'card-roku', 'card-yorimichi', 'card-toji', 'card-monotobi', 'card-fudasho', 'card-tonari', 'card-tairyo']
NEW_B = ['card-negiri', 'card-kuchiki', 'card-shirotori', 'card-meshiage', 'card-tsubute', 'card-yoriai', 'card-utsushi', 'card-ikisaki']

if __name__ == '__main__':
    # 追加カード16枚（横長のシートに4列×2段で8枚ずつ）: python3 -I tools/sheet_slice.py new-cards <シートA> <シートB> <出力先>
    # 厄介者の変身先6体＋神様2人（横長のシートに4列×2段、白い背景）: python3 -I tools/sheet_slice.py imps <シート> <出力先>
    if sys.argv[1] == 'imps':
        run(sys.argv[2], 2, 4, ['imp-mini', 'imp-king', 'imp-tsumuji', 'imp-nadare', 'imp-tabi', 'imp-baramaki', 'god-fuku', 'god-tennyo'], (300, 300), 244, 10, 'sq', sys.argv[3])
        sys.exit()
    # 目的地へ飛ぶカード3枚（横長のシートに1段×3列）: python3 -I tools/sheet_slice.py jump-cards <シート> <出力先>
    if sys.argv[1] == 'jump-cards':
        run(sys.argv[2], 1, 3, ['card-oroshi', 'card-kita', 'card-minami'], (297, 420), 238, 3, 'card', sys.argv[3])
        sys.exit()
    if sys.argv[1] == 'new-cards':
        run(sys.argv[2], 2, 4, NEW_A, (297, 420), 238, 3, 'card', sys.argv[4])
        run(sys.argv[3], 2, 4, NEW_B, (297, 420), 238, 3, 'card', sys.argv[4])
        sys.exit()
    out = sys.argv[3]
    run(sys.argv[1], 3, 3, ['card-hakusan', 'card-kinpaku', 'card-ryusei', 'card-nerai', 'card-yuki', 'card-osukui', 'card-koban', 'card-geta', 'card-shakuyo'], (297, 420), 238, 3, 'card', out)
    run(sys.argv[2], 2, 4, ['lm-default', 'ev-sakura', 'ev-teichi', 'ev-kiriko', 'ev-inekari', 'ev-kani', 'ev-gosetsu', 'ev-kanjikomi'], (256, 256), 244, 10, 'sq', out)
