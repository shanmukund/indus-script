"""Step 3s: behaviour check on every family link (shape decided by eye; behaviour as the check).

A real family member should keep company with its family in the texts. For each linked sign:
  sim_base  = cosine similarity of its neighbour counts (left and right neighbours as separate keys)
              with its base's; sim_root = the same with the family root
  baseline  = the same similarity between the sign and every sign from OTHER families (or no family) of similar frequency
              (0.5x to 2x its tokens; at least the 30 nearest in log frequency); pct = share of those it beats (1.0 = closer than all of them)
Result per link, recorded as numbers (no pass/fail threshold is imposed):
  testable when the sign and its base or root both have >= 10 tokens in lines of 2+ signs.
Usage: python3 -I step3s_behaviour_check.py <corpus.csv> <out.csv> <links.csv> [<links.csv> ...]
  links files: sign,base(,...) columns; family_labels.csv rows need valid=Y.
"""
import csv, math, sys
from collections import Counter, defaultdict
COR, OUT, LINKS = sys.argv[1], sys.argv[2], sys.argv[3:]
lines = []
for r in csv.DictReader(open(COR)):
    t = [int(x) for x in r['signs'].split('-') if x.isdigit() and x not in ('000', '999')]
    if len(t) >= 2:
        lines.append(t)
nb = defaultdict(Counter)
freq = Counter()
for t in lines:
    for i, x in enumerate(t):
        freq[x] += 1
        if i > 0:
            nb[x]['L%d' % t[i - 1]] += 1
        if i < len(t) - 1:
            nb[x]['R%d' % t[i + 1]] += 1
pairs, src = {}, {}
for f in LINKS:
    for r in csv.DictReader(open(f)):
        if 'valid' in r and r['valid'] != 'Y':
            continue
        if not r.get('base'):
            continue
        a, b = int(r['sign']), int(r['base'])
        if a > 60 and b > 60 and a not in pairs:
            pairs[a] = b
            src[a] = f.split('/')[-1]


def root(n):
    seen = set()
    while n in pairs and n not in seen:
        seen.add(n)
        n = pairs[n]
    return n


fam = {s: root(s) for s in pairs}
members = set(pairs) | set(fam.values())


def cos(a, b):
    k = set(a) | set(b)
    num = sum(a[x] * b[x] for x in k)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


rows = []
for s, b in sorted(pairs.items()):
    r = fam[s]
    row = dict(sign=s, base=b, root=r, n_sign=freq[s], n_base=freq[b], n_root=freq[r], source=src[s])
    if freq[s] < 10:
        row.update(status='too rare to test')
        rows.append(row)
        continue
    cand = [x for x in freq if x > 60 and freq[x] >= 5 and fam.get(x, x) != r and x != s]
    pool = [x for x in cand if 0.5 <= freq[x] / freq[s] <= 2.0]
    if len(pool) < 30:   # frequent signs have few peers: take the 30 nearest in log frequency
        pool = sorted(cand, key=lambda x: abs(math.log(freq[x] / freq[s])))[:30]
    for tag, other in (('base', b), ('root', r)):
        if freq[other] >= 10 and other != s:
            v = cos(nb[s], nb[other])
            base_vals = [cos(nb[s], nb[x]) for x in pool]
            pct = sum(1 for x in base_vals if v > x) / len(base_vals) if base_vals else None
            row['sim_' + tag] = round(v, 3)
            row['pct_' + tag] = round(pct, 3) if pct is not None else ''
    best = max([row.get('pct_base', -1) or -1, row.get('pct_root', -1) or -1])
    row['status'] = 'tested' if best >= 0 else 'too rare to test'
    row['best_pct'] = round(best, 3) if best >= 0 else ''
    rows.append(row)
cols = ['sign', 'base', 'root', 'n_sign', 'n_base', 'n_root', 'sim_base', 'pct_base', 'sim_root', 'pct_root', 'best_pct', 'status', 'source']
with open(OUT, 'w', newline='') as f:
    w = csv.DictWriter(f, cols)
    w.writeheader()
    w.writerows(rows)
T = [r for r in rows if r['status'] == 'tested']
print('links', len(rows), 'tested', len(T), 'too rare', len(rows) - len(T))
if T:
    bp = sorted(r['best_pct'] for r in T)
    print('best percentile vs similar-frequency non-family signs: median', bp[len(bp) // 2],
          '| share >= 0.9:', round(sum(x >= 0.9 for x in bp) / len(bp), 3), '| share < 0.5:', round(sum(x < 0.5 for x in bp) / len(bp), 3))
    print('weakest links:', [(r['sign'], r['base'], r['root'], r['best_pct']) for r in sorted(T, key=lambda r: r['best_pct'])[:12]])
