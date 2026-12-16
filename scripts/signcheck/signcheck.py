#!/usr/bin/env python3
"""Deterministic template-matching checker for transcribed Indus sign sequences.

Usage:
  python3 -I signcheck.py validate        # agreed rows, pages 177-236, prints metrics
  python3 -I signcheck.py all             # every row 101-453, writes results_all.csv + flags.csv

No run-time judgment: every number comes from the code and the frozen CONFIG below.
"""
import csv, glob, json, os, re, sys
import numpy as np
import cv2
from numpy.lib.stride_tricks import sliding_window_view as swv

TR = os.environ.get('SIGNCHECK_TR', '/home/claude/transcribe')
OUT = os.environ.get('SIGNCHECK_OUT', '/home/claude/signcheck')
MANIFEST = os.environ.get('SIGNCHECK_MANIFEST', '/home/claude/transcribe/manifest_101_453.json')
SIGNDIR = '/home/claude/transcribe/signs_hr'
PMIN = int(os.environ.get('SIGNCHECK_PMIN', '101'))
PMAX = int(os.environ.get('SIGNCHECK_PMAX', '453'))

# ---- frozen settings (tuned only on agreed rows of pages 177-236) ----
CONFIG = dict(
    unit_h=295,          # chart cell height (units)
    full_top=11, full_bot=281,   # ink span of full-height signs in a 295 cell
    tmpl_dilate=4,       # dilation radius of templates in unit px (stroke weight match)
    sigma=0.8,           # Gaussian blur (book px) on both image and template
    J=3,                 # vertical search +-J px
    gap_min=-2, gap_max=9,       # gap between neighbouring signs (book px)
    blank_gap_max=90,    # allowed gap where 999 (blank) is transcribed
    end_tol=3, end_pen=0.05,     # first/last sign must meet ink extent (+-tol px), penalty per px beyond
    scales=(0.92, 0.96, 1.0, 1.04, 1.08),  # per-line scale factors around the page scale
    hatch_units=155,     # width of a 000 hatched block in units (~18 book px)
    alt_R=3,             # horizontal search for alternatives (+-px around aligned centre)
    mask_margin=1,       # ink outside aligned box +-margin is masked when scoring a sign
    wrange=(0.6, 1.6),   # alternative templates: width ratio range
    num_stretch=(0.8, 1.0, 1.25, 1.5, 1.8),
    short_top=3,         # unit y of ink top for the top-aligned variant of short signs  # re-spacing variants for stroke numerals
    flag_margin=0.15,    # flag when best != transcribed and best - own > this
)

# ------------------------------------------------------------------ templates
def _unit_template(path):
    a = cv2.imread(path, cv2.IMREAD_GRAYSCALE).astype(np.float32)
    t = (255.0 - a) / 255.0
    H = t.shape[0]
    ink = t > 0.5
    ys = np.where(ink.any(1))[0]; xs = np.where(ink.any(0))[0]
    if len(ys) == 0:
        return None
    y0, y1, x0, x1 = ys[0], ys[-1], xs[0], xs[-1]
    U = CONFIG['unit_h']
    if (y1 - y0 + 1) >= 0.75 * H:                      # full-height sign: map ink span to 11..281
        f = (CONFIG['full_bot'] - CONFIG['full_top']) / float(y1 - y0 + 1)
        ra = y0 - CONFIG['full_top'] / f
    else:                                              # short sign: keep its position in its own cell
        f = U / float(H); ra = 0.0
    rb = ra + U / f
    ra_i, rb_i = int(np.floor(ra)), int(np.ceil(rb))
    pad_top = max(0, -ra_i); pad_bot = max(0, rb_i - H)
    crop = t[max(0, ra_i):min(H, rb_i), x0:x1 + 1]
    crop = np.pad(crop, ((pad_top, pad_bot), (0, 0)))
    wu = max(1, int(round((x1 - x0 + 1) * f)))
    u = cv2.resize(crop, (wu, U), interpolation=cv2.INTER_AREA)
    r = CONFIG['tmpl_dilate']
    if r > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        u = cv2.dilate(u, k)
    return u

_UNIT = None
def unit_templates():
    global _UNIT
    if _UNIT is None:
        _UNIT = {}
        for p in sorted(glob.glob(SIGNDIR + '/sign_*.png')):
            n = int(re.search(r'sign_(\d+)', p).group(1))
            u = _unit_template(p)
            if u is not None:
                _UNIT[n] = u
        # stroke numerals (all components thin vertical bars): the book spaces strokes differently
        # from the chart, so these get re-spaced variants.
        global NUMERALS
        NUMERALS = set()
        for n, u in _UNIT.items():
            b = (u > 0.5).astype(np.uint8)
            k, lab, st, _ = cv2.connectedComponentsWithStats(b)
            comps = [st[i] for i in range(1, k) if st[i][4] > 50]
            if len(comps) >= 2 and all(c[2] < 0.3 * c[3] for c in comps):
                NUMERALS.add(n)
        global SHORT
        SHORT = set()
        for n, u in _UNIT.items():
            ys = np.where((u > 0.5).any(1))[0]
            if len(ys) and ys[-1] - ys[0] < 200 and ys[0] > CONFIG['short_top'] + 10:
                SHORT.add(n)
        # 000: hatched eroded block, synthetic solid grey full-height block
        U = CONFIG['unit_h']; hb = np.zeros((U, CONFIG['hatch_units']), np.float32)
        hb[CONFIG['full_top']:CONFIG['full_bot']] = 0.5
        _UNIT[0] = hb
    return _UNIT

NUMERALS = set()

def respace(u, f):
    """Re-space the stroke components of a numeral template horizontally by factor f (stroke width kept)."""
    if f == 1.0: return u
    b = (u > 0.2).astype(np.uint8)
    k, lab, st, _ = cv2.connectedComponentsWithStats(b)
    comps = sorted([st[i] for i in range(1, k) if st[i][4] > 20], key=lambda c: c[0])
    W = max(1, int(round(max(c[0] + c[2] for c in comps) + (f - 1) * comps[-1][0])))
    out = np.zeros((u.shape[0], W + 1), np.float32)
    for c in comps:
        x, y, w, h = c[0], c[1], c[2], c[3]
        nx = int(round(x * f))
        seg = u[:, x:x + w]
        out[:, nx:nx + w] = np.maximum(out[:, nx:nx + w], seg[:, :out.shape[1] - nx])
    return out

_RESP = {}
SHORT = set()
def _respaced(n, var):
    """Unit template for variant var = (stretch f, vertical mode v). v=1 moves a short sign's ink to the top
    of the cell (the book prints short marks at the top even where the chart draws them mid-cell)."""
    if (n, var) not in _RESP:
        f, v = var
        u = respace(unit_templates()[n], f)
        if v == 1:
            ys = np.where((u > 0.5).any(1))[0]
            d = ys[0] - CONFIG['short_top']
            u = np.vstack([u[d:], np.zeros((d, u.shape[1]), np.float32)]) if d > 0 else u
        _RESP[(n, var)] = u
    return _RESP[(n, var)]

def variants(n):
    fs = CONFIG['num_stretch'] if n in NUMERALS else (1.0,)
    vs = (0, 1) if n in SHORT else (0,)
    return [(f, v) for f in fs for v in vs]

def blur(a):
    s = CONFIG['sigma']
    return cv2.GaussianBlur(a, (0, 0), s) if s > 0 else a

_RCACHE = {}
def rendered(s):
    """All templates rendered at book scale s (book px per unit). Cached by rounded scale."""
    ckey = round(s, 4)
    if ckey in _RCACHE:
        return _RCACHE[ckey]
    U = CONFIG['unit_h']; Ht = int(round(U * s))
    out = {}
    for n, u0 in unit_templates().items():
        for var in variants(n):
            u = _respaced(n, var)
            w = max(2, int(round(u.shape[1] * s)))
            out[(n, var)] = blur(cv2.resize(u, (w, Ht), interpolation=cv2.INTER_AREA))
    # groups by width for vectorised alternative scoring (real signs only)
    groups = {}
    for key, t in out.items():
        if key[0] == 0:
            continue
        groups.setdefault(t.shape[1], []).append(key)
    G = {}
    for w, keys in groups.items():
        ns = [k[0] for k in keys]
        M = np.stack([out[k].ravel() for k in keys]).astype(np.float32)
        G[w] = (np.array(ns), M, M.sum(1), (M * M).sum(1))
    if len(_RCACHE) > 40:
        _RCACHE.clear()
    _RCACHE[ckey] = (out, G, Ht)
    return _RCACHE[ckey]

# ------------------------------------------------------------------ page geometry
def _groups(idx, tol=2):
    g = []
    for x in idx:
        if g and x - g[-1][-1] <= tol: g[-1].append(x)
        else: g.append([x])
    return g

def _segments(mask, axis):
    """Connected line segments of a 1-px-ish line mask. axis=0 horizontal -> (y, x0, x1); axis=1 vertical -> (x, y0, y1)."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if axis == 0: out.append((y + h // 2, x, x + w - 1))
        else: out.append((x + w // 2, y, y + h - 1))
    return out

def view_cells(im):
    """Rows of every table in one view. Returns list of (tl, tr, y0, y1) text-cell rectangles and the
    horizontal-line mask used to blank grid lines. Row lines are taken from the ID column, where they
    are never interrupted by glyphs; the text column is between the last two vertical lines spanning the row."""
    dark = (im < 225).astype(np.uint8)
    hm = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((1, 30), np.uint8))
    vm = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((45, 1), np.uint8))
    H = _segments(hm, 0)
    V = _segments(vm, 1)
    cells = []
    for v in V:                                    # candidate table left borders
        hs = sorted(h for h in H if abs(h[1] - v[0]) <= 3 and v[1] - 2 <= h[0] <= v[2] + 2)
        ys = []
        for h in hs:
            if ys and h[0] - ys[-1] <= 3: continue
            ys.append(h[0])
        for ya, yb in zip(ys[:-1], ys[1:]):
            y0, y1 = ya + 2, yb - 1
            if y1 - y0 < 30: continue
            ym0, ym1 = y0 + 3, y1 - 3
            span = sorted(w[0] for w in V if w[0] > v[0] + 5 and w[1] <= ym0 and w[2] >= ym1)
            span = [x for i, x in enumerate(span) if i == 0 or x - span[i - 1] > 3]
            if len(span) < 4: continue             # footer or stray box
            cells.append((span[-2] + 2, span[-1] - 1, y0, y1))
    cells = sorted(set(cells), key=lambda c: c[2])
    return cells, (hm > 0)

def view_offset(A, B):
    """Vertical offset d such that B[y] ~ A[y+d] (B scrolled down by d). Coarse at half size, refined at full."""
    def err(a, b, d):
        ya0, yb0 = max(0, d), max(0, -d)
        n = min(a.shape[0] - ya0, b.shape[0] - yb0)
        if n < 60: return 1e9
        return float(np.abs(a[ya0:ya0 + n] - b[yb0:yb0 + n]).mean())
    a2 = cv2.resize(A, (A.shape[1] // 2, A.shape[0] // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
    b2 = cv2.resize(B, (B.shape[1] // 2, B.shape[0] // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
    best = min((err(a2, b2, d), d) for d in range(-(b2.shape[0] - 30), a2.shape[0] - 30))
    a, b = A.astype(np.float32), B.astype(np.float32)
    fine = min((err(a, b, d), d) for d in range(best[1] * 2 - 3, best[1] * 2 + 4))
    return fine[1], fine[0]

def page_slots(page, man):
    """Ordered list of text-line slots on a page (rows deduplicated across overlapping views)."""
    views = man[str(page)]
    ims0 = [cv2.imread(v, cv2.IMREAD_GRAYSCALE) for v in views]
    keep = [i for i, im in enumerate(ims0) if im.shape[1] == ims0[0].shape[1]]   # same-zoom views only
    views = [views[i] for i in keep]; ims = [ims0[i] for i in keep]
    offs = [0]
    for i in range(1, len(ims)):
        d, e = view_offset(ims[i - 1], ims[i])
        offs.append(offs[-1] + d)
    rows = {}
    per_view = [view_cells(im) for im in ims]
    for vi, (cells, hm) in enumerate(per_view):
        for c in cells:
            g = c[2] + offs[vi]
            key = None
            for k in rows:
                if abs(k - g) <= 4: key = k; break
            margin = min(c[2], ims[vi].shape[0] - c[3])
            inst = dict(vi=vi, cell=c, margin=margin, hm=hm)
            if key is None: rows[g] = inst
            elif margin > rows[key]['margin']: rows[key] = inst
    if not rows:
        return [], dict(views=len(views), bottom_cut=False)
    gaps = [r['cell'][3] - r['cell'][2] for r in rows.values()]
    h1 = float(np.min([x for x in gaps if x >= 45] or gaps))        # single-line row height (header ~37)
    h1 = float(np.median([x for x in gaps if h1 <= x <= 1.25 * h1]))
    slots = []
    prev_header_end = None
    for g in sorted(rows):
        r = rows[g]; tl, tr, y0, y1 = r['cell']
        if y1 - y0 < 0.8 * h1:                          # header row: remember where it ends
            prev_header_end = g + (y1 - y0); continue
        after_header = prev_header_end is not None and 0 <= g - prev_header_end <= 6
        prev_header_end = None
        nl = max(1, int(round((y1 - y0 + 2) / (h1 + 2))))
        pitch = (y1 - y0 + 3) / float(nl)
        for k in range(nl):
            slots.append(dict(view=views[r['vi']], im=ims[r['vi']], linerows=r['hm'],
                              tl=tl, tr=tr, wa=(y0 - 1 if (k == 0 and after_header) else int(y0 + k * pitch - 0.22 * pitch)),
                              wb=int(min(y1, y0 + (k + 0.82) * pitch)),
                              rowy0=y0, nlines=nl, k=k, gy=g))
    last = ims[-1]; lastcells = per_view[-1][0]
    bottom_cut = bool(lastcells) and (last.shape[0] - max(c[3] for c in lastcells)) < 1.3 * (h1 + 3)
    return slots, dict(views=len(views), bottom_cut=bottom_cut)

def darkness(im, linerows, tl, tr):
    D = (255.0 - im[:, tl + 1:tr - 1].astype(np.float32)) / 255.0
    D[linerows[:, tl + 1:tr - 1]] = 0.0
    D[D < 0.12] = 0.0
    return D

def slot_ink(slot):
    im = slot['im']
    D = darkness(im, slot['linerows'], slot['tl'], slot['tr'])
    a, b = max(0, slot['wa']), min(im.shape[0], slot['wb'])
    ink = D[a:b] > 0.45
    ys = np.where(ink.sum(1) >= 1)[0]; xs = np.where(ink.sum(0) >= 1)[0]
    if len(ys) == 0:
        return None
    return dict(D=D, top=a + ys[0], bot=a + ys[-1], xa=xs[0], xb=xs[-1])

# ------------------------------------------------------------------ matching
def ncc_map(S, T):
    """NCC of template T over every placement in strip S -> (rows, cols)."""
    h, w = T.shape
    if S.shape[0] < h or S.shape[1] < w:
        return None
    W = swv(S, (h, w))                                  # (R, C, h, w)
    t = T - T.mean(); tn = np.linalg.norm(t)
    if tn == 0: return np.zeros(W.shape[:2], np.float32)
    Wm = W.mean(axis=(2, 3), keepdims=True)
    num = np.einsum('rcij,ij->rc', W, t)
    den = np.sqrt(np.maximum(np.einsum('rcij,rcij->rc', W, W) - (h * w) * Wm[..., 0, 0] ** 2, 0)) * tn
    out = np.where(den > 1e-6, num / np.maximum(den, 1e-6), 0.0)
    return out.astype(np.float32)

def parse_seq(s):
    toks = [t.strip() for t in s.split('-') if t.strip() != '']
    out = []
    for t in toks:
        try: out.append(int(t))
        except ValueError: out.append(None)
    return out

def align_line(strip, xa, xb, seq, s):
    """DP over sign start positions. Returns (total, positions, widths, scorearrays) or None."""
    rend, G, Ht = rendered(s)
    W = strip.shape[1]
    items = []          # (sign, width) for real items; 999 recorded as gap flags
    gapflag = []        # gapflag[i] True if a 999 precedes item i
    lead_blank = trail_blank = False
    pending = False
    for n in seq:
        if n == 999:
            pending = True
            if not items: lead_blank = True
            continue
        gapflag.append(pending); pending = False
        items.append(n)
    if pending: trail_blank = True
    if not items:
        return None
    med_w = int(np.median([t.shape[1] for k, t in rend.items() if k[0] != 0]))
    # per item: list of variants (score array, width, key)
    V_items = []
    for n in items:
        vs = []
        if n is not None and any((n, f) in rend for f in variants(n)):
            for f in variants(n):
                T = rend[(n, f)]
                if T.shape[1] >= W: continue
                m = ncc_map(strip, T)
                if m is None: continue
                vs.append((m.max(0), T.shape[1], f))
        else:                                           # unknown / no template: unscored block
            vs.append((np.zeros(max(1, W - med_w + 1), np.float32), med_w, None))
        if not vs: return None
        V_items.append(vs)
    NEG = -1e9
    gmin, gmax, gbl = CONFIG['gap_min'], CONFIG['gap_max'], CONFIG['blank_gap_max']
    tol, pen = CONFIG['end_tol'], CONFIG['end_pen']
    # first item
    Vs = []
    for sc, w, f in V_items[0]:
        x = np.arange(len(sc)); dev = np.abs(x - xa)
        p0 = np.where(dev <= tol, 0.0, -pen * (dev - tol))
        if lead_blank: p0 = np.where(x >= xa - tol, 0.0, -pen * np.maximum(0, xa - tol - x))
        Vs.append(sc + p0)
    backs = []
    for i in range(1, len(items)):
        hi = gbl if gapflag[i] else gmax
        newV, bk = [], []
        for sc, w, f in V_items[i]:
            Ln = len(sc)
            best = np.full(Ln, NEG); arg = np.zeros(Ln, int); argv = np.zeros(Ln, int)
            for pv, (psc, pw, pf) in enumerate(V_items[i - 1]):
                Lp = len(psc); Vp = Vs[pv]
                for g in range(gmin, hi + 1):
                    src_ = np.arange(Ln) - pw - g
                    ok = (src_ >= 0) & (src_ < Lp)
                    cand = np.full(Ln, NEG); cand[ok] = Vp[src_[ok]]
                    upd = cand > best
                    best[upd] = cand[upd]; arg[upd] = src_[upd]; argv[upd] = pv
            newV.append(best + sc); bk.append((arg, argv))
        Vs = newV; backs.append(bk)
    tot, xl, vl = NEG, 0, 0
    for v, (sc, w, f) in enumerate(V_items[-1]):
        x = np.arange(len(Vs[v])); endx = x + w - 1
        dev = np.abs(endx - xb)
        pe = np.where(dev <= tol, 0.0, -pen * (dev - tol))
        if trail_blank: pe = np.where(endx <= xb + tol, 0.0, -pen * np.maximum(0, endx - xb - tol))
        T_ = Vs[v] + pe; j = int(np.argmax(T_))
        if T_[j] > tot: tot, xl, vl = float(T_[j]), j, v
    if tot < NEG / 2: return None
    pos, var = [xl], [vl]
    for bk in reversed(backs):
        arg, argv = bk[var[-1]]
        p = pos[-1]
        pos.append(int(arg[p])); var.append(int(argv[p]))
    pos, var = pos[::-1], var[::-1]
    widths = [V_items[i][var[i]][1] for i in range(len(items))]
    stretch = [V_items[i][var[i]][2] for i in range(len(items))]
    own = [float(V_items[i][var[i]][0][pos[i]]) for i in range(len(items))]
    return dict(total=tot, pos=pos, widths=widths, items=items, dp_scores=own, stretch=stretch)

def score_sign(strip, x, w, own, s):
    """Score the aligned segment [x, x+w) against its own template and every template whose width is
    0.6-1.6x. Ink outside the segment (+-mask_margin) is masked. Each template is zero-padded into one
    fixed comparison region covering the segment and all candidate placements, so ink that a candidate
    leaves unexplained lowers its score (a sub-part of a sign cannot win)."""
    rend, G, Ht = rendered(s)
    m = CONFIG['mask_margin']; R = CONFIG['alt_R']
    lo_w, hi_w = CONFIG['wrange']
    S = strip.copy()
    S[:, :max(0, x - m)] = 0; S[:, x + w + m:] = 0
    cx = x + w / 2.0
    wmax = max(int(np.ceil(hi_w * w)), max(rend[k].shape[1] for k in rend if k[0] == own) if own is not None else 0)
    ra = int(np.floor(min(x - m, cx - wmax / 2.0 - R))); rb = int(np.ceil(max(x + w + m, cx + wmax / 2.0 + R)))
    pl, pr = max(0, -ra), max(0, rb - S.shape[1])
    Rg = np.pad(S[:, max(0, ra):min(S.shape[1], rb)], ((0, 0), (pl, pr)))
    Hs, Wr = Rg.shape; N = float(Hs * Wr)
    mR = Rg.mean(); sR = Rg.std()
    if sR < 1e-6:
        return np.nan, None, np.nan
    best_n, best_s, own_s = None, -2.0, np.nan
    for wj, (ns, M, sT, sT2) in G.items():
        in_range = lo_w * w <= wj <= hi_w * w
        if not in_range and own not in ns: continue
        if wj > Wr: continue
        # placements: template centre within +-R of segment centre, any dy
        c0 = int(round(cx - wj / 2.0)) - ra
        xs0, xs1 = max(0, c0 - R), min(Wr - wj, c0 + R)
        if xs1 < xs0: continue
        sub = Rg[:, xs0:xs1 + wj]
        Wn = swv(sub, (Ht, wj)).reshape(-1, Ht * wj)            # all placements
        dots = M @ Wn.T                                          # (templates, placements)
        mT = sT / N; sdT = np.sqrt(np.maximum(sT2 / N - mT ** 2, 1e-12))
        ncc = (dots / N - mT[:, None] * mR) / (sdT[:, None] * sR)
        sc = ncc.max(1)
        for n, v in zip(ns.tolist(), sc.tolist()):
            if n == own: own_s = v if np.isnan(own_s) else max(own_s, v)
            if in_range and v > best_s: best_s, best_n = v, n
    if best_n is None or (not np.isnan(own_s) and own_s >= best_s):
        best_n, best_s = own, own_s
    return own_s, best_n, best_s

# ------------------------------------------------------------------ driver
def load_rows():
    rows = []
    for f in sorted(glob.glob(TR + '/cmp_*_merged.csv')):
        for r in csv.DictReader(open(f)):
            p = int(r['book_page'])
            if not (PMIN <= p <= PMAX): continue
            if p == 111 and not f.endswith('cmp_111_111_merged.csv'): continue
            rows.append(r)
    byp = {}
    for r in rows: byp.setdefault(int(r['book_page']), []).append(r)
    return byp

def page_scale(inks):
    hs = sorted(i['bot'] - i['top'] + 1 for i in inks if i is not None)
    if not hs: return None
    q = hs[int(0.75 * (len(hs) - 1))]
    return q / float(CONFIG['full_bot'] - CONFIG['full_top'] + 1)

def check_line(slot, ink, s_page, seq):
    U = CONFIG['unit_h']; J = CONFIG['J']
    D = ink['D']
    best = None
    for f in CONFIG['scales']:
        s = s_page * f
        Ht = int(round(U * s))
        ct = ink['top'] - int(round(CONFIG['full_top'] * s))
        a = ct - J; b = a + Ht + 2 * J
        strip = np.zeros((b - a, D.shape[1]), np.float32)
        ya, yb = max(0, a), min(D.shape[0], b)
        if yb > ya: strip[ya - a:yb - a] = D[ya:yb]
        # keep only this line's window
        wa, wb = slot['wa'], slot['wb']
        for yy in range(a, b):
            if yy < wa or yy > wb: strip[yy - a] = 0
        strip = blur(strip)
        r = align_line(strip, ink['xa'], ink['xb'], seq, s)
        if r is None: continue
        r['s'] = s; r['strip'] = strip
        if best is None or r['total'] > best['total']: best = r
    return best

def process_page(page, entries, man, readings):
    """entries: CSV rows for the page (in order). readings: list of column names to check."""
    out_signs, out_rows = [], []
    try:
        slots, info = page_slots(page, man)
    except Exception as ex:
        slots, info = [], dict(bottom_cut=False)
    inks = [slot_ink(s) for s in slots]
    s_page = page_scale(inks)
    n_s, n_e = len(slots), len(entries)
    # mapping rule: equal counts -> in order; fewer slots (<=2 missing) and last view cut at bottom -> map from top
    if s_page is None or n_s > n_e or (n_s < n_e and not (info['bottom_cut'] and n_e - n_s <= 2)):
        for e in entries:
            out_rows.append(dict(page=page, id=e['id'], line=e['line'], status=e['status'], reading='',
                                 ok=0, reason='line-slot count %d != csv lines %d' % (n_s, n_e)))
        return out_signs, out_rows
    for e in entries[n_s:]:
        out_rows.append(dict(page=page, id=e['id'], line=e['line'], status=e['status'], reading='',
                             ok=0, reason='row not visible in page images (cut at bottom of last view)'))
    for slot, ink, e in zip(slots, inks, entries):
        for col in readings(e):
            seq = parse_seq(e[col])
            base = dict(page=page, id=e['id'], line=e['line'], status=e['status'], reading=col)
            if ink is None:
                out_rows.append(dict(base, ok=0, reason='no ink in line slot')); continue
            if not seq:
                out_rows.append(dict(base, ok=0, reason='empty reading')); continue
            r = check_line(slot, ink, s_page, seq)
            if r is None:
                out_rows.append(dict(base, ok=0, reason='alignment infeasible (count/width mismatch)')); continue
            own_list = []
            for i, n in enumerate(r['items']):
                rec = dict(base, position=i + 1, transcribed='%03d' % n if n is not None else '?',
                           x=r['pos'][i], width=r['widths'][i], scale=round(r['s'], 4),
                           dp_score=round(r['dp_scores'][i], 4))
                if n is None or n == 0 or n not in unit_templates():
                    rec.update(score='', best='', best_score='', margin='',
                               note='hatched block' if n == 0 else 'no template')
                else:
                    o, bn, bs = score_sign(r['strip'], r['pos'][i], r['widths'][i], n, r['s'])
                    if bn is None or np.isnan(o):
                        rec.update(score='', best='', best_score='', margin='', note='no ink in aligned segment')
                        out_signs.append(rec); continue
                    rec.update(score=round(o, 4), best='%03d' % bn, best_score=round(bs, 4),
                               margin=round(bs - o, 4), note='')
                    own_list.append(o)
                out_signs.append(rec)
            out_rows.append(dict(base, ok=1, reason='', line_total=round(r['total'], 4),
                                 mean_score=round(float(np.mean(own_list)), 4) if own_list else '',
                                 scale=round(r['s'], 4), n_signs=len(r['items'])))
    return out_signs, out_rows

def run(pages, readings, only_agreed=False, verbose=True):
    man = json.load(open(MANIFEST))
    byp = load_rows()
    S, R = [], []
    for p in pages:
        if p not in byp or str(p) not in man: continue
        ents = byp[p]
        rd = readings
        try:
            sg, rw = process_page(p, ents, man, rd)
        except Exception as ex:
            sg = []
            rw = [dict(page=p, id=e['id'], line=e['line'], status=e['status'], reading='', ok=0,
                       reason='page error: %s' % ex) for e in ents]
        if only_agreed:
            sg = [x for x in sg if x['status'] == 'agreed']; rw = [x for x in rw if x['status'] == 'agreed']
        S += sg; R += rw
        if verbose: print('page', p, 'signs', len(sg), 'rows_ok', sum(x['ok'] for x in rw), '/', len(rw), flush=True)
    return S, R

def summarize(S, R):
    ok = [r for r in R if r['ok']]
    sc = np.array([x['score'] for x in S if x['score'] != ''])
    top1 = np.mean([x['best'] == x['transcribed'] for x in S if x['score'] != ''])
    print('rows processed %d/%d = %.3f' % (len(ok), len(R), len(ok) / max(1, len(R))))
    print('signs scored %d; own score pctl 5/25/50/75/95: %s' % (len(sc), np.round(np.percentile(sc, [5, 25, 50, 75, 95]), 3)))
    print('best==transcribed: %.3f' % top1)
    mg = np.array([x['margin'] for x in S if x['score'] != ''])
    for th in (0.0, 0.05, 0.1, 0.15, 0.2):
        print('  margin>%.2f with best!=own: %.4f' % (th, np.mean(mg > th)))
    return top1

def write_csv(path, recs, cols):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for r in recs: w.writerow(r)

SIGN_COLS = ['page', 'id', 'line', 'status', 'reading', 'position', 'transcribed', 'score', 'best',
             'best_score', 'margin', 'dp_score', 'x', 'width', 'scale', 'note']

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'validate'
    if mode == 'validate':
        pages = range(177, 237)
        S, R = run(pages, lambda e: ['signs'], only_agreed=True)
        summarize(S, R)
        write_csv(OUT + '/validation_signs.csv', S, SIGN_COLS)
        write_csv(OUT + '/validation_rows.csv', R, ['page', 'id', 'line', 'status', 'reading', 'ok', 'reason',
                                                   'line_total', 'mean_score', 'scale', 'n_signs'])
    elif mode == 'all':
        def rd(e):
            if e['status'] == 'disputed' and e.get('signs_B', '').strip():
                return ['signs', 'signs_B']
            return ['signs']
        pages = range(PMIN, PMAX + 1)
        S, R = run(pages, rd)
        write_csv(OUT + '/results_rows_all.csv', R, ['page', 'id', 'line', 'status', 'reading', 'ok', 'reason',
                                                     'line_total', 'mean_score', 'scale', 'n_signs'])
        write_csv(OUT + '/results_all.csv', S, SIGN_COLS)
        th = CONFIG['flag_margin']
        flags = []
        for x in S:
            if x['score'] != '' and x['best'] != x['transcribed'] and x['margin'] > th:
                flags.append(dict(x, flag='sign: best match differs (margin > %.2f)' % th))
        for r in R:
            if not r['ok']:
                flags.append(dict(page=r['page'], id=r['id'], line=r['line'], status=r['status'],
                                  reading=r['reading'], flag='row not processed: ' + r['reason']))
        write_csv(OUT + '/flags.csv', flags, ['flag'] + SIGN_COLS)
        # disputed rows: which reading fits the ink better (mean own score; aligner total as tie info)
        by = {}
        for r in R:
            if r['status'] == 'disputed' and r['ok']:
                by.setdefault((r['page'], r['id'], r['line']), {})[r['reading']] = r
        disp = []
        for k, d in sorted(by.items()):
            a, b = d.get('signs'), d.get('signs_B')
            rec = dict(page=k[0], id=k[1], line=k[2],
                       A_mean=a['mean_score'] if a else '', B_mean=b['mean_score'] if b else '',
                       A_total=a['line_total'] if a else '', B_total=b['line_total'] if b else '')
            if a and b and a['mean_score'] != '' and b['mean_score'] != '':
                dm = a['mean_score'] - b['mean_score']
                rec['better'] = 'A' if dm > 0.02 else ('B' if dm < -0.02 else 'tie')
            else:
                rec['better'] = 'A only processed' if a else ('B only processed' if b else '')
            disp.append(rec)
        write_csv(OUT + '/disputed_AvsB.csv', disp, ['page', 'id', 'line', 'A_mean', 'B_mean', 'A_total', 'B_total', 'better'])
