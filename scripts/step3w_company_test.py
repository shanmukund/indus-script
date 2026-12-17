"""Step 3w: does each marked form keep different company from its plain base? (fish, jar, man)

For each family root R in {220 fish, 740 jar, 90 man}: every member sign (linked to R through the
family links) with at least MIN tokens in distinct segments is compared with the plain sign R.
Corpus: lines split at 000/999 and non-numeric tokens, segments of 3+ signs, identical segments kept once.
Neighbour of a token = the sign directly beside it, recorded with its side as printed (L or R).
Neighbour classes: N = numeral 1-60 except 2; sign 2; every other sign by number. Neighbours that belong
to the same family as R are left out entirely (lesson of step 3v: family members clustering is mechanical).
Each side keeps its TOP most frequent classes (pooled over the pair); the rest go to 'other'.
Statistic: total variation distance (TVD, 0 = same company, 1 = no overlap) between the base's and the
marked form's neighbour distributions.
Null: cluster permutation. Each segment contributes one cluster per sign of the pair it holds; the
base/marked labels are shuffled across clusters (10,000 times), so texts are never split.
Control: the same TVD from the base to the 10 signs outside the family nearest in corpus frequency to\nthe marked form (no permutation); reported as the control values and how many are at or below the\nmarked form's TVD. A marked form well below its controls keeps the base's company more than unrelated signs do.\nAlso reported: the classes with the largest share differences, to show what drives any gap.
Usage: python3 -I step3w_company_test.py <corpus.csv> <out.json> <links.csv> [...]
"""
import csv, json, random, sys
import numpy as np
from collections import Counter, defaultdict
COR, OUT, LINKS = sys.argv[1], sys.argv[2], sys.argv[3:]
MIN, TOP, NPERM = 30, 12, 10000
pairs = {}
for f in LINKS:
    for r in csv.DictReader(open(f)):
        if ('valid' in r and r['valid'] != 'Y') or not r.get('base'):
            continue
        a, b = int(r['sign']), int(r['base'])
        if a > 60 and b > 60 and a not in pairs:
            pairs[a] = b


def root(n):
    seen = set()
    while n in pairs and n not in seen:
        seen.add(n)
        n = pairs[n]
    return n


segs = set()
for r in csv.DictReader(open(COR)):
    seg = []
    for x in r['signs'].split('-') + ['000']:
        if x.isdigit() and x not in ('000', '999'):
            seg.append(int(x))
        else:
            if len(seg) >= 3:
                segs.add(tuple(seg))
            seg = []
segs = sorted(segs)
tok = Counter(x for t in segs for x in t)


def cls(y):
    if y == 2:
        return '2'
    if y <= 60:
        return 'N'
    return str(y)


def clusters(sign, fam):
    """one Counter of (side, class) per segment holding the sign"""
    out = []
    for t in segs:
        c = Counter()
        for i, x in enumerate(t):
            if x != sign:
                continue
            for j, side in ((i - 1, 'L'), (i + 1, 'R')):
                if 0 <= j < len(t) and t[j] not in fam:
                    c[(side, cls(t[j]))] += 1
        if c:
            out.append(c)
    return out


def dist(cl, keep):
    tot = Counter()
    for c in cl:
        for k, v in c.items():
            tot[k if k in keep else (k[0], 'other')] += v
    n = sum(tot.values())
    return {k: v / n for k, v in tot.items()}, n


def tvd(a, b):
    return 0.5 * sum(abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b))


def compare(cb, m, fam, perms):
    cm = clusters(m, fam)
    pooled = Counter()
    for c in cb + cm:
        pooled.update(c)
    keep = set()
    for side in 'LR':
        keep |= {k for k, _ in Counter({k: v for k, v in pooled.items() if k[0] == side}).most_common(TOP)}
    db, nb = dist(cb, keep)
    dm, nm = dist(cm, keep)
    obs = tvd(db, dm)
    ge = 0
    if perms:
        cats = sorted({k if k in keep else (k[0], 'other') for c in cb + cm for k in c})
        ix = {k: i for i, k in enumerate(cats)}
        C = np.zeros((len(cb) + len(cm), len(cats)))
        for r_, c in enumerate(cb + cm):
            for k, v in c.items():
                C[r_, ix[k if k in keep else (k[0], 'other')]] += v
        tot = C.sum(0)
        nrng = np.random.default_rng(7 + m)
        for _ in range(perms):
            sel = nrng.permutation(len(C))[:len(cb)]
            a = C[sel].sum(0)
            b = tot - a
            if 0.5 * np.abs(a / a.sum() - b / b.sum()).sum() >= obs - 1e-12:
                ge += 1
    diffs = sorted(((dm.get(k, 0) - db.get(k, 0), k) for k in set(db) | set(dm)), key=lambda z: -abs(z[0]))[:4]
    return cm, nb, nm, obs, (ge + 1) / (perms + 1), [dict(side=k[0], cls=k[1], base=round(db.get(k, 0), 3), marked=round(dm.get(k, 0), 3)) for _, k in diffs]


res = []
for R in (220, 740, 90):
    FR = root(R)
    fam = {x for x in tok if x > 60 and (x == R or root(x) == FR)}
    members = sorted(x for x in fam if x != R and tok[x] >= MIN)
    cb = clusters(R, fam)
    for m in members:
        cm, nb, nm, obs, p, top = compare(cb, m, fam, NPERM)
        # control: the 10 signs outside this family (>60) nearest in segment count to m
        cand = sorted((x for x in tok if x > 60 and x not in fam), key=lambda x: (abs(tok[x] - tok[m]), x))[:10]
        ctrl = sorted(round(compare(cb, x, fam, 0)[3], 3) for x in cand)
        below = sum(1 for v in ctrl if v <= obs)
        res.append(dict(family=FR, base=R, marked=m, base_segments=len(cb), marked_segments=len(cm),
                        base_neighbours=nb, marked_neighbours=nm, tvd=round(obs, 3), p_vs_base=round(p, 4),
                        control_signs=cand, control_tvd=ctrl, control_median=round((ctrl[4] + ctrl[5]) / 2, 3),
                        controls_at_or_below=below, top_differences=top))
        print(R, m, len(cb), len(cm), round(obs, 3), round(p, 4), 'ctrl median', round((ctrl[4] + ctrl[5]) / 2, 3), 'ctrl<=obs', below, flush=True)
json.dump(res, open(OUT, 'w'), indent=1)
