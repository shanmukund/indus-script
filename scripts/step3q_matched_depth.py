"""Step 3q check: dominant-mark coverage at equal depth.
Graffiti bases carry about 10 marked forms each, Indus bases 2-3, and more forms per base raise
coverage by themselves. So take only bases with >= K marked forms, draw exactly K forms per base,
and record the share of bases whose draw contains the system's most widespread mark. 1,000 draws.
Usage: python3 -I step3q_matched_depth.py <indus_family_labels.csv> <graffiti_variant_labels.csv> [K]
"""
import csv, random, sys
from collections import defaultdict, Counter
IL, GL = sys.argv[1], sys.argv[2]
K = int(sys.argv[3]) if len(sys.argv) > 3 else 3
I = defaultdict(list); G = defaultdict(list)
for r in csv.DictReader(open(IL)):
    if r['valid'] == 'Y' and r['base'] and int(r['sign']) > 60 and int(r['base']) > 60:
        I[r['base']].append(r['mark'])
for r in csv.DictReader(open(GL)):
    if r['valid'] == 'Y' and r['kind'] in ('added_mark', 'both'):
        G[r['base']].append(r['mark'])
rng = random.Random(1)
for name, D in (('Indus', I), ('Graffiti', G)):
    B = {b: v for b, v in D.items() if len(v) >= K}
    for merge in ({}, {'doubled': 'branch'}):
        res = []
        tops = Counter()
        for _ in range(1000):
            draws = {b: {merge.get(m, m) for m in rng.sample(v, K)} for b, v in B.items()}
            c = Counter(m for s in draws.values() for m in s)
            top, n = c.most_common(1)[0]
            tops[top] += 1
            res.append(n / len(B))
        res.sort()
        print(name, 'K=%d' % K, 'bases', len(B), 'merge' if merge else 'as labelled',
              'top mark', tops.most_common(1)[0][0], 'coverage mean %.3f (95%% range %.3f-%.3f)' % (sum(res) / len(res), res[25], res[974]))
