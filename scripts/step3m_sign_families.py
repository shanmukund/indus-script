"""Step 3m: find sign families = base sign + small added mark, from the Wells chart drawings.

The chart redraws each variant (line width and proportions differ a little), so signs are
compared as 1-px line skeletons with a distance tolerance, not as raw ink.

For an ordered pair (A, B), B is a base of A when, after the best small shift and horizontal
scale:
  coverage = share of B's skeleton within TOL px of A's skeleton            >= COV
  residual = share of A's skeleton farther than TOL px from B's skeleton     in [RMIN, RMAX]
So A = B + a small extra mark. Numeral signs (1-18, 31-37) are excluded: stroke groups are counts.

A cheap prefilter (blurred 24x24 thumbnails, correlation) limits the fine search.

Usage: python3 -I step3m_sign_families.py <signs_hr_dir> <out_dir>
Writes pairs.csv and, per pair, an image of A with the unexplained (added) part in black.
"""
import csv, glob, os, re, sys
import numpy as np
import cv2
from skimage.morphology import skeletonize

SRC, OUT = sys.argv[1], sys.argv[2]
SCALE = 1 / 3
TOL = 4.0
COV, RMIN, RMAX = 0.92, 0.04, 0.38
NUMERALS = set(range(1, 19)) | set(range(31, 38))
SCALES = (0.85, 0.92, 1.0, 1.08, 1.17)
os.makedirs(os.path.join(OUT, 'residuals'), exist_ok=True)

raw = {}
for f in sorted(glob.glob(os.path.join(SRC, 'sign_*.png'))):
    n = int(re.search(r'sign_(\d+)', f).group(1))
    if n in NUMERALS:
        continue
    g = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
    g = cv2.resize(g, (max(1, round(g.shape[1] * SCALE)), round(g.shape[0] * SCALE)), interpolation=cv2.INTER_AREA)
    raw[n] = (g < 128).astype(np.uint8)
Hmax = max(m.shape[0] for m in raw.values())
sk, pts, dt, thumb = {}, {}, {}, {}
for n, m in raw.items():
    t = (Hmax - m.shape[0]) // 2
    m = cv2.copyMakeBorder(m, t, Hmax - m.shape[0] - t, 2, 2, cv2.BORDER_CONSTANT, value=0)
    s = skeletonize(m > 0).astype(np.uint8)
    if s.sum() < 12:
        continue
    sk[n] = s
    ys, xs = np.nonzero(s)
    pts[n] = np.stack([ys, xs], 1).astype(np.float32)
    dt[n] = cv2.distanceTransform((1 - s).astype(np.uint8), cv2.DIST_L2, 3)
    tb = cv2.resize(cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3), (24, 24), interpolation=cv2.INTER_AREA).ravel()
    tb = tb - tb.mean()
    thumb[n] = tb / (np.linalg.norm(tb) + 1e-9)
names = sorted(sk)
L = {n: len(pts[n]) for n in names}
T = np.stack([thumb[n] for n in names])
C = T @ T.T


def fit(a, b):
    """best (coverage, residual, info) of skeleton b placed on skeleton a"""
    P = pts[b]
    cy, cx = P.mean(0)
    ay, ax = pts[a].mean(0)
    D = dt[a]
    h, w = D.shape
    best_cov, best = 0.0, None
    for sc in SCALES:
        qy = P[:, 0] - cy
        qx = (P[:, 1] - cx) * sc
        for dy in range(-6, 7, 2):
            for dx in range(-int(0.35 * w), int(0.35 * w) + 1, 2):
                yy = np.round(qy + ay + dy).astype(int)
                xx = np.round(qx + ax + dx).astype(int)
                ok = (yy >= 0) & (yy < h) & (xx >= 0) & (xx < w)
                if ok.mean() < 0.9:
                    continue
                d = np.full(len(P), 99.0)
                d[ok] = D[yy[ok], xx[ok]]
                cov = float((d <= TOL).mean())
                if cov > best_cov:
                    best_cov, best = cov, (sc, yy, xx, ok)
    if best is None or best_cov < COV:
        return best_cov, 1.0, None
    sc, yy, xx, ok = best
    mb = np.zeros_like(sk[a])
    mb[yy[ok], xx[ok]] = 1
    db = cv2.distanceTransform((1 - mb).astype(np.uint8), cv2.DIST_L2, 3)
    ya, xa = pts[a][:, 0].astype(int), pts[a][:, 1].astype(int)
    far = db[ya, xa] > TOL
    return best_cov, float(far.mean()), (sc, far)


rows = []
for i, a in enumerate(names):
    for j in np.argsort(-C[i])[:60]:
        b = names[j]
        if b == a or C[i, j] < 0.55:
            continue
        if not (0.55 * L[a] <= L[b] <= 1.02 * L[a]):
            continue
        cov, r, info = fit(a, b)
        if info is None or not (RMIN <= r <= RMAX):
            continue
        far = info[1]
        extra = np.zeros_like(sk[a])
        extra[pts[a][far, 0].astype(int), pts[a][far, 1].astype(int)] = 1
        ncomp = cv2.connectedComponents(cv2.dilate(extra, np.ones((3, 3), np.uint8)))[0] - 1
        img = np.full(sk[a].shape, 255, np.uint8)
        img[sk[a] > 0] = 170
        img[extra > 0] = 0
        cv2.imwrite(os.path.join(OUT, 'residuals', f'{a:03d}_from_{b:03d}.png'),
                    cv2.resize(img, (img.shape[1] * 3, img.shape[0] * 3), interpolation=cv2.INTER_NEAREST))
        rows.append(dict(sign=a, base=b, coverage=round(cov, 3), residual=round(r, 3),
                         extra_parts=ncomp, thumb_corr=round(float(C[i, j]), 3), scale=info[0]))

with open(os.path.join(OUT, 'pairs.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, ['sign', 'base', 'coverage', 'residual', 'extra_parts', 'thumb_corr', 'scale'])
    w.writeheader()
    w.writerows(rows)
print('signs', len(names), 'pairs', len(rows), 'signs with a base', len({r['sign'] for r in rows}))
