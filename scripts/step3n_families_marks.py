"""Step 3n: from step3m pairs, choose each sign's nearest base and describe the added mark.

Parent of A = the candidate base with the smallest residual (A = base + the least extra ink);
ties broken by higher coverage. Roots are signs with no base. Families = trees under a root.

Mark description, measured on the residual image (A's skeleton grey, the added part black):
  place: where the added part sits relative to the base part's bounding box
         top / bottom / left / right / inside / around (several places)
  parts: number of separate added pieces (after joining pixels within 1 px)
  size : added length as a share of the whole sign's skeleton (small < 0.15, medium < 0.28, large)
Mark type = place + parts + size, e.g. "inside-1-small" (one small inner stroke).

Usage: python3 -I step3n_families_marks.py <step3m_dir> [<signs_hr_dir>]
Writes parents.csv (sign, base, root, depth, mark fields).
"""
import csv, os, sys
import glob, re
import numpy as np
import cv2
from skimage.morphology import skeletonize

D = sys.argv[1]
SIGNS = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/transcribe/signs_hr'
MINPIX = 5      # added pieces shorter than this are redrawing noise, not marks
# skeleton length of every chart sign (same working scale as step3m), so a base is always simpler
LEN = {}
for f in glob.glob(os.path.join(SIGNS, 'sign_*.png')):
    g = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
    g = cv2.resize(g, (max(1, round(g.shape[1] / 3)), round(g.shape[0] / 3)), interpolation=cv2.INTER_AREA)
    LEN[int(re.search(r'sign_(\d+)', f).group(1))] = int(skeletonize(g < 128).sum())
P = list(csv.DictReader(open(os.path.join(D, 'pairs.csv'))))
cand = {}
for r in P:
    a, b = int(r['sign']), int(r['base'])
    if LEN.get(b, 0) < 0.97 * LEN.get(a, 0):          # base must be clearly simpler: no loops
        cand.setdefault(a, []).append(r)
parent = {}
for a, rs in cand.items():
    rs.sort(key=lambda r: (float(r['residual']), -float(r['coverage'])))
    parent[a] = rs[0]


def root_of(a):
    seen, d = set(), 0
    while a in parent and a not in seen:
        seen.add(a)
        a = int(parent[a]['base'])
        d += 1
    return a, d


def mark(a, b):
    img = cv2.imread(os.path.join(D, 'residuals', f'{a:03d}_from_{b:03d}.png'), cv2.IMREAD_GRAYSCALE)
    extra = (img < 60).astype(np.uint8)
    base = ((img > 100) & (img < 220)).astype(np.uint8)
    ys, xs = np.nonzero(base)
    ey, ex = np.nonzero(extra)
    if len(ys) == 0 or len(ey) == 0:
        return dict(place='none', parts=0, size='none', share=0.0)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    h, w = max(1, y1 - y0), max(1, x1 - x0)
    n, lab = cv2.connectedComponents(cv2.dilate(extra, np.ones((3, 3), np.uint8)))
    places = set()
    kept = 0
    for k in range(1, n):
        py, px = np.nonzero((lab == k) & (extra > 0))
        if len(py) < MINPIX:
            extra[(lab == k)] = 0
            continue
        kept += 1
        cy, cx = (py.mean() - y0) / h, (px.mean() - x0) / w
        if cy < 0.0 or (cy < 0.15 and 0.15 < cx < 0.85):
            places.add('top')
        elif cy > 1.0 or (cy > 0.85 and 0.15 < cx < 0.85):
            places.add('bottom')
        elif cx < 0.1:
            places.add('left')
        elif cx > 0.9:
            places.add('right')
        else:
            places.add('inside')
    ey, ex = np.nonzero(extra)
    if kept == 0:
        return dict(place='none', parts=0, size='none', share=0.0)
    share = len(ey) / (len(ey) + len(ys))
    size = 'small' if share < 0.15 else ('medium' if share < 0.28 else 'large')
    place = places.pop() if len(places) == 1 else 'around'
    return dict(place=place, parts=kept, size=size, share=round(share, 3))


rows = []
allsigns = sorted(set(int(r['sign']) for r in P) | set(int(r['base']) for r in P))
for a in allsigns:
    if a in parent:
        b = int(parent[a]['base'])
        m = mark(a, b)
        rt, d = root_of(a)
        rows.append(dict(sign=a, base=b, root=rt, depth=d, residual=parent[a]['residual'],
                         coverage=parent[a]['coverage'], mark_type=f"{m['place']}-{min(m['parts'], 3)}-{m['size']}", **m))
    else:
        rows.append(dict(sign=a, base='', root=a, depth=0, residual='', coverage='', mark_type='', place='',
                         parts='', size='', share=''))
cols = ['sign', 'base', 'root', 'depth', 'residual', 'coverage', 'mark_type', 'place', 'parts', 'size', 'share']
with open(os.path.join(D, 'parents.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, cols)
    w.writeheader()
    w.writerows(rows)
from collections import Counter
print('signs with a base', sum(1 for r in rows if r['base'] != ''), 'roots with children',
      len({r['root'] for r in rows if r['base'] != ''}))
print(Counter(r['mark_type'] for r in rows if r['base'] != '').most_common(20))
