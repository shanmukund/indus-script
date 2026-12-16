"""Sweep 615-615 vs 617: locate table rows by ID, find grid glyphs, count cell rows/cols, correlate."""
import json, csv, sys, re
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
import pytesseract

T = '/home/claude/transcribe'
OUT = '/home/claude/work_sweep617'
man = json.load(open(T + '/manifest_101_453.json'))


def load(f):
    return np.array(Image.open(f).convert('L')).astype(float)


def table_geometry(a):
    """Return horizontal rule ys and vertical rule xs of the table."""
    ink = a < 150
    H, W = a.shape
    rowfrac = ink[:, 140:710].mean(1)
    hs = [y for y in range(H) if rowfrac[y] > 0.7]
    global RULE_ROWS
    RULE_ROWS = set(hs)
    colfrac = ink.mean(0)
    vs = [x for x in range(W) if colfrac[x] > 0.6]
    return group(hs), group(vs)


def group(idx):
    out = []
    for i in idx:
        if out and i - out[-1][-1] <= 1:
            out[-1].append(i)
        else:
            out.append([i])
    return [(g[0] + g[-1]) / 2 for g in out]


def ocr_id(a, y0, y1, x0, x1):
    c = Image.fromarray(a[int(y0) + 2:int(y1) - 1, int(x0) + 2:int(x1) - 1].astype(np.uint8))
    c = c.resize((c.width * 4, c.height * 4), Image.LANCZOS)
    t = pytesseract.image_to_string(c, config='--psm 6 -c tessedit_char_whitelist=0123456789')
    m = re.findall(r'\d{1,5}', t)
    return m[0] if m else None


def lines_in(b, axis, thr):
    """Count ink lines (runs of rows/cols whose ink fraction > thr)."""
    prof = b.mean(axis=1 - axis) if axis == 0 else b.mean(axis=0)
    idx = [i for i, v in enumerate(prof) if v > thr]
    return group(idx), prof


def profile_lines(d, axis):
    """d: darkness 0..1 array of a grid crop (1-px margin around it).
    axis 0 -> horizontal lines, axis 1 -> vertical lines.
    The profile is taken only over cell-interior positions on the other axis (positions whose mean
    darkness < 0.45, i.e. not on a crossing line), so cell interiors read near 0 and every ruled
    line reads high even when anti-aliasing splits it over two pixel rows.
    A line = a run of consecutive positions with darkness > 0.3 whose summed darkness >= 0.45."""
    other = d.mean(axis=axis)            # per position on the other axis
    inter = other < 0.45
    if axis == 0:
        p = d[:, inter].mean(axis=1)
    else:
        p = d[inter, :].mean(axis=0)
    n = len(p)
    lines = []
    i = 0
    while i < n:
        if p[i] > 0.3:
            j = i
            while j + 1 < n and p[j + 1] > 0.3:
                j += 1
            if p[i:j + 1].sum() >= 0.45:
                lines.append((i + j) / 2)
            i = j + 1
        else:
            i += 1
    return lines, p


def grid_bbox_fix(d, comp_box):
    """Trim a component that has extra ink attached (e.g. hatched damage) to the first 3-column grid."""
    vl, _ = profile_lines(d, 1)
    if len(vl) > 4:
        x1 = int(round(vl[3])) + 1
        return d[:, :x1 + 1], vl[:4], True
    return d, vl, False


def grids_in_cell(a, y0, y1, x0, x1):
    Y0, X0 = int(y0) - 1, int(x0) + 2
    sub = a[Y0:int(y1) + 2, X0:int(x1) - 1].copy()
    for k in range(sub.shape[0]):          # blank the table's own horizontal rules
        if Y0 + k in RULE_ROWS:
            sub[k, :] = 255
    b = sub < 170
    lab, n = ndimage.label(b, structure=np.ones((3, 3)))
    found = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        h = sl[0].stop - sl[0].start
        w = sl[1].stop - sl[1].start
        if not (20 <= h <= 45 and 12 <= w <= 70):
            continue
        ys0 = max(sl[0].start - 1, 0); xs0 = max(sl[1].start - 1, 0)
        d = (255 - sub[ys0:sl[0].stop + 1, xs0:sl[1].stop + 1]) / 255.0
        d2, vl, trimmed = grid_bbox_fix(d, None)
        hl, _ = profile_lines(d2, 0)
        vl, _ = profile_lines(d2, 1)
        fill = float((d2 > 0.33).mean())
        if len(hl) >= 4 and len(vl) >= 3 and fill < 0.55:
            wt = min(w, d2.shape[1] - (sl[1].start - xs0))
            found.append(dict(y=sl[0].start + Y0, x=sl[1].start + X0, h=h, w=wt,
                              rows=len(hl) - 1, cols=len(vl) - 1, fill=round(fill, 2), trimmed=trimmed,
                              hpos=[round(v, 1) for v in hl], vpos=[round(v, 1) for v in vl]))
    return found


def ncc(p, q):
    p = p - p.mean(); q = q - q.mean()
    return float((p * q).sum() / (np.sqrt((p * p).sum() * (q * q).sum()) + 1e-9))


def prep(img, size):
    im = Image.fromarray(img.astype(np.uint8)).resize(size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(1.2))
    return 255 - np.array(im).astype(float)


# IDs whose last digit tesseract drops on the page (checked by eye on the page image)
OCR_FUZZY_OK = {'2573'}

R615 = np.array(Image.open(T + '/signs_hr/sign_615.png').convert('L')).astype(float)
R617 = np.array(Image.open(T + '/signs_hr/sign_617.png').convert('L')).astype(float)


def tight(a):
    ys, xs = np.where(a < 128)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


R615 = tight(R615); R617 = tight(R617)
# synthetic 615-615: two 615 drawings side by side with the same gap ratio as 617
gap = int(R617.shape[1] * 0.05)
h = R615.shape[0]
R615x2 = np.full((h, R615.shape[1] * 2 + gap), 255.0)
R615x2[:, :R615.shape[1]] = R615
R615x2[:, R615.shape[1] + gap:] = R615


R617L = R617[:, :R617.shape[1] // 2]
R617L = tight(R617L)


def corr_single(a, g):
    crop = a[g['y']:g['y'] + g['h'], g['x']:g['x'] + g['w']]
    size = (36, 60)
    c = prep(crop, size)
    return ncc(c, prep(R615, size)), ncc(c, prep(R617L, size))


def corr_pair(a, g1, g2):
    y0 = min(g1['y'], g2['y']); y1 = max(g1['y'] + g1['h'], g2['y'] + g2['h'])
    x0 = min(g1['x'], g2['x']); x1 = max(g1['x'] + g1['w'], g2['x'] + g2['w'])
    crop = a[y0:y1, x0:x1]
    size = (96, 72)
    c = prep(crop, size)
    return ncc(c, prep(R615x2, size)), ncc(c, prep(R617, size)), (x0, y0, x1, y1)


def main():
    rows = list(csv.DictReader(open(T + '/sweep617.csv')))
    results = []
    for r in rows:
        p = r['book_page']
        entry = dict(r, found=[])
        if p not in man:
            entry['status'] = 'not_in_manifest'
            results.append(entry); continue
        for f in man[p]:
            a = load(f)
            hs, vs = table_geometry(a)
            if len(vs) < 3:
                continue
            idx0, idx1 = vs[0], vs[1]
            textx0 = max(v for v in vs if v < 450)
            r_ = [v for v in vs if v > 600]
            textx1 = max(r_) if r_ else 712
            for y0, y1 in zip(hs, hs[1:]):
                if y1 - y0 < 15:
                    continue
                rid = ocr_id(a, y0, y1, idx0, idx1)
                ok = rid == r['id']
                fuzzy = (not ok and rid is not None and len(rid) == len(r['id']) - 1
                         and r['id'].startswith(rid) and r['id'] in OCR_FUZZY_OK)
                if not (ok or fuzzy):
                    continue
                gs = grids_in_cell(a, y0, y1, textx0, textx1)
                gs.sort(key=lambda g: g['x'])
                for g in gs:
                    s615, s617 = corr_single(a, g)
                    g['c615'] = round(s615, 3); g['c617'] = round(s617, 3)
                pairs = []
                for g1 in gs:
                    for g2 in gs:
                        if g2['x'] > g1['x'] and abs(g1['y'] - g2['y']) <= 4 and 0 < g2['x'] - (g1['x'] + g1['w']) <= 10:
                            c615, c617, box = corr_pair(a, g1, g2)
                            pairs.append(dict(g1=g1, g2=g2, c615=round(c615, 3), c617=round(c617, 3), box=box))
                entry['found'].append(dict(file=f, cell=(textx0, y0, textx1, y1), grids=gs, pairs=pairs))
        results.append(entry)
    json.dump(results, open(OUT + '/raw.json', 'w'), indent=1, default=str)
    for e in results:
        print(e['book_page'], e['id'], e['line'], e['signs'], e.get('status', ''))
        for fd in e['found']:
            print('   ', fd['file'].split('/')[-1], 'cell', [int(v) for v in fd['cell']],
                  'grids', [(g['x'], g['y'], g['w'], g['h'], g['rows'], g['cols'], g['c615'], g['c617'], 'T' if g['trimmed'] else '') for g in fd['grids']])
            for pr in fd['pairs']:
                print('       pair rows', pr['g1']['rows'], pr['g2']['rows'], 'cols',
                      pr['g1']['cols'], pr['g2']['cols'], 'c615', pr['c615'], 'c617', pr['c617'], pr['box'])


if __name__ == '__main__':
    main()
