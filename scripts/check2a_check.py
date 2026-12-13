import csv, sys, math, itertools
from collections import Counter, defaultdict
import numpy as np

F = sys.argv[1]
texts = []
with open(F, newline='') as fh:
    for row in csv.reader(fh):
        t = [c.strip() for c in row if c.strip() != '']
        if t:
            texts.append(t)

tok = Counter(s for t in texts for s in t)
N = sum(tok.values())
print("1. texts", len(texts), "tokens", N, "distinct", len(tok))
print("   hapax", sum(1 for v in tok.values() if v == 1))
freq = sorted([s for s, v in tok.items() if v >= 10], key=lambda s: -tok[s])
print("   >=10:", len(freq), "share %.4f%%" % (100 * sum(tok[s] for s in freq) / N))
print("   min len", min(len(t) for t in texts))

# 2. as stored
f = l = m = 0
for t in texts:
    for i, s in enumerate(t):
        if s != '740': continue
        if i == 0: f += 1
        elif i == len(t) - 1: l += 1
        else: m += 1
print("2. 740 total", tok['740'], "first", f, "last", l, "medial", m)

# 3. reading order
R = [list(reversed(t)) for t in texts]
pos = defaultdict(Counter)
for t in R:
    for i, s in enumerate(t):
        p = 'O' if i == 0 else ('C' if i == len(t) - 1 else 'M')
        pos[s][p] += 1
op = {s for s in freq if pos[s]['O'] / tok[s] >= 0.70}
cl = {s for s in freq if pos[s]['C'] / tok[s] >= 0.70}
me = {s for s in freq if pos[s]['M'] / tok[s] >= 0.90}
cO = {'820','817','491','692'}
cC = {'740','520','400','90','151','154','156','241','527','565','621','679'}
cM = {'923','760','2','100','335','60','65','297','435','752','460','845','585','636'}
for name, got, cl_ in [('opening', op, cO), ('closing', cl, cC), ('medial', me, cM)]:
    print("3.", name, "match" if got == cl_ else "MISMATCH", "extra", got - cl_, "missing", cl_ - got)
    near = []
print("   near-threshold (within 3pp):")
for s in freq:
    for p, th in [('O', .7), ('C', .7), ('M', .9)]:
        r = pos[s][p] / tok[s]
        if abs(r - th) < 0.03:
            print("     ", s, p, round(r, 4), tok[s])

# 4. context vectors
vec = defaultdict(Counter)
for t in R:
    for i, s in enumerate(t):
        vec[s]['L:' + (t[i-1] if i > 0 else 'START')] += 1
        vec[s]['R:' + (t[i+1] if i < len(t) - 1 else 'END')] += 1
def cos(a, b, drop=()):
    A = {k: v for k, v in vec[a].items() if k not in drop}
    B = {k: v for k, v in vec[b].items() if k not in drop}
    d = sum(v * B.get(k, 0) for k, v in A.items())
    na = math.sqrt(sum(v*v for v in A.values())); nb = math.sqrt(sum(v*v for v in B.values()))
    return d / (na * nb) if na and nb else float('nan')
adj = Counter()
for t in texts:
    for x, y in zip(t, t[1:]):
        adj[frozenset((x, y))] += 1
EDGE = ('L:START', 'R:END')
for a, b, c in [('817','861',.9889),('705','706',.9647),('390','405',.9630),('752','760',.9540),('90','679',.9836)]:
    v = cos(a, b)
    print("4. %s-%s %.4f claim %.4f %s | no-edge %.4f | adjacent %d | counts %d %d" % (
        a, b, v, c, 'PASS' if round(v, 4) == c else 'FAIL', cos(a, b, EDGE), adj[frozenset((a, b))], tok[a], tok[b]))

# 5. distribution
sims = sorted(cos(a, b) for a, b in itertools.combinations(freq, 2))
n = len(sims)
print("5. pairs", n)
for p in (.5, .95, .99):
    print("   p%.2f idx %.4f numpy %.4f" % (p, sims[int(p*(n-1))], np.percentile(sims, p*100)))
print("   median(np) %.4f" % np.median(sims))
se = sorted(cos(a, b, EDGE) for a, b in itertools.combinations(freq, 2))
print("   no-edge: median %.4f p95 %.4f p99 %.4f" % (se[int(.5*(n-1))], se[int(.95*(n-1))], se[int(.99*(n-1))]))
# share of edge features in vectors
tot = sum(sum(vec[s].values()) for s in freq); ed = sum(vec[s]['L:START'] + vec[s]['R:END'] for s in freq)
print("   edge feature share of all context counts among 117: %.3f" % (ed / tot))
# top pairs raw
top = sorted(((cos(a, b), a, b) for a, b in itertools.combinations(freq, 2)), reverse=True)[:12]
for v, a, b in top:
    print("   top %s-%s %.4f noedge %.4f adj %d" % (a, b, v, cos(a, b, EDGE), adj[frozenset((a, b))]))
