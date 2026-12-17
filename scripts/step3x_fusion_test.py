"""Step 3x: fusion test. Do fused signs come from pairs that also stand side by side as separate signs?

Fused signs and their parts come from the visual passes (family_extra_applied.csv / family_new_links.csv):
151 = 90 + 790, 194 = 792 + 923, 462 = 385 + 460, 628 = 625 + 450, 944 = 220 + 575.
Corpus: lines split at 000/999/non-numeric tokens, segments of 3+ signs, identical segments kept once.
For each pair (A, B):
  observed = times A and B stand directly side by side as separate signs (either order; order split shown)
  null     = the same count after shuffling sign order inside every segment (1,000 shuffles). This keeps
             which signs share a text and how often each is used, and only breaks adjacency.
  ratio    = observed / null mean; p = share of shuffles with count >= observed (one-sided, +1 smoothing)
Second null: all signs shuffled across the whole corpus (segment lengths kept): expected side-by-side and\nsame-text counts from sign frequency alone, and how often the same-text count is as low as observed.\nAlso reported: tokens of the fused sign, of A and of B, and segments holding both A and B anywhere.
If a pair is side by side 10+ times, the company test from step 3w is applied: TVD between the fused
sign's outer neighbours and the pair's outer neighbours (sign left of the pair, sign right of it),
against 10 unrelated signs nearest the fused sign in frequency.
Usage: python3 -I step3x_fusion_test.py <corpus.csv> <out.json>
"""
import csv, json, random, sys
from collections import Counter
COR, OUT = sys.argv[1], sys.argv[2]
FUS = {151: (90, 790), 194: (792, 923), 462: (385, 460), 628: (625, 450), 944: (220, 575)}
NSH = 1000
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


def adj(S, a, b):
    ab = ba = 0
    for t in S:
        for i in range(len(t) - 1):
            if t[i] == a and t[i + 1] == b:
                ab += 1
            elif t[i] == b and t[i + 1] == a:
                ba += 1
    return ab, ba


def outer(S, sign=None, pair=None):
    """neighbour Counter: for a sign, its L/R neighbours; for a pair, the signs just outside it"""
    c = Counter()
    for t in S:
        for i, x in enumerate(t):
            if pair:
                if i < len(t) - 1 and {x, t[i + 1]} == set(pair) and x != t[i + 1]:
                    if i > 0: c[('L', t[i - 1])] += 1
                    if i + 2 < len(t): c[('R', t[i + 2])] += 1
            elif x == sign:
                if i > 0: c[('L', t[i - 1])] += 1
                if i < len(t) - 1: c[('R', t[i + 1])] += 1
    return c


def cls(k):
    s, y = k
    return (s, '2' if y == 2 else 'N' if y <= 60 else str(y))


def tvd(c1, c2):
    a, b = Counter(), Counter()
    for k, v in c1.items(): a[cls(k)] += v
    for k, v in c2.items(): b[cls(k)] += v
    na, nb = sum(a.values()), sum(b.values())
    if not na or not nb:
        return None
    return round(0.5 * sum(abs(a[k] / na - b[k] / nb) for k in set(a) | set(b)), 3)


rng = random.Random(3)
shuffled = []
for _ in range(NSH):
    S = []
    for t in segs:
        u = list(t); rng.shuffle(u); S.append(u)
    shuffled.append(S)
# second null: every sign shuffled across the whole corpus (segment lengths kept), so only sign
# frequencies remain; this gives the side-by-side and same-text counts expected from frequency alone
flat = [x for t in segs for x in t]
lens = [len(t) for t in segs]
corpus_sh = []
for _ in range(NSH):
    u = flat[:]; rng.shuffle(u)
    S, i = [], 0
    for L in lens:
        S.append(tuple(u[i:i + L])); i += L
    corpus_sh.append(S)
res = []
for f, (a, b) in FUS.items():
    ab, ba = adj(segs, a, b)
    obs = ab + ba
    null = [sum(adj(S, a, b)) for S in shuffled]
    mean = sum(null) / NSH
    p = (sum(1 for v in null if v >= obs) + 1) / (NSH + 1)
    both = sum(1 for t in segs if a in t and b in t)
    cn_adj = [sum(adj(S, a, b)) for S in corpus_sh]
    cn_both = [sum(1 for t in S if a in t and b in t) for S in corpus_sh]
    cn_adj_mean = sum(cn_adj) / NSH
    cn_both_mean = sum(cn_both) / NSH
    p_both_low = (sum(1 for v in cn_both if v <= both) + 1) / (NSH + 1)
    row = dict(fused=f, parts=[a, b], fused_tokens=tok[f], a_tokens=tok[a], b_tokens=tok[b],
               segments_with_both=both, side_by_side=obs, order_ab=ab, order_ba=ba,
               null_mean=round(mean, 2), ratio=round(obs / mean, 2) if mean else None, p=round(p, 4),
               freq_null_side_by_side=round(cn_adj_mean, 2), freq_null_segments_with_both=round(cn_both_mean, 2),
               p_segments_with_both_this_low=round(p_both_low, 4))
    if obs >= 10 and tok[f] >= 10:
        fc, pc = outer(segs, sign=f), outer(segs, pair=(a, b))
        row['company_tvd_fused_vs_pair'] = tvd(fc, pc)
        cand = sorted((x for x in tok if x > 60 and x not in (f, a, b)), key=lambda x: (abs(tok[x] - tok[f]), x))[:10]
        row['company_controls'] = sorted(tvd(outer(segs, sign=x), pc) for x in cand)
        row['controls_at_or_below'] = sum(1 for v in row['company_controls'] if v <= row['company_tvd_fused_vs_pair'])
    res.append(row)
    print(json.dumps(row), flush=True)
json.dump(res, open(OUT, 'w'), indent=1)
