"""Step 3r: Indus vs graffiti marks on equal units (corrects step 3o test B and step 3q).

Both systems are reduced to DISTINCT (base, mark) pairs, so a base drawn many times with the same
mark counts once, as in a letter chart. The catch-all mark 'other' is reported both ways.
Tests (identical for both systems):
  systematic: mean pairwise Jaccard of mark sets over bases with >= 2 different marks, against the
              marks shuffled over all distinct pairs (each base keeps its number of distinct marks;
              shuffles that give a base the same mark twice are redrawn). 10,000 shuffles.
              Higher than the null with small p = the same marks recur across bases more than chance.
  dominant:   share of bases (with >= 2 different marks) that carry the most widespread mark.
  depth:      the same share when every base is cut to exactly K = 2 or 3 distinct marks (1,000 draws),
              so bases with many marks do not inflate it. The 'top mark' of a draw is the mark found
              in the most bases.
Usage: python3 -I step3r_distinct_pairs.py <indus_family_labels.csv> <graffiti_variant_labels.csv> <out.json>
"""
import csv, json, random, sys
from collections import defaultdict, Counter
from itertools import combinations
IL, GL, OUT = sys.argv[1:4]
STROKE = {'tick_inside', 'ticks_inside', 'tick_outside', 'ticks_around', 'cap', 'crossing', 'inner_bar', 'loop'}

ind_rows = {}
for r in csv.DictReader(open(IL)):
    if r['valid'] == 'Y' and r['base'] and int(r['sign']) > 60 and int(r['base']) > 60:
        ind_rows[r['sign']] = (r['base'], r['mark'])
ind = {(b, m) for b, m in ind_rows.values()}
gra = {(r['base'], r['mark']) for r in csv.DictReader(open(GL)) if r['valid'] == 'Y' and r['kind'] in ('added_mark', 'both')}


def sets_of(pairs):
    S = defaultdict(set)
    for b, m in pairs:
        S[b].add(m)
    return S


def mj(S):
    keys = [b for b in S if len(S[b]) >= 2]
    v = [len(S[a] & S[c]) / len(S[a] | S[c]) for a, c in combinations(keys, 2)]
    return sum(v) / len(v) if v else 0.0


def shuffle_sets(S, pool, rng):
    """give each base the same number of distinct marks, drawn from the pool of all pair marks"""
    out = {}
    for b, s in S.items():
        k = len(s)
        while True:
            pick = set(rng.sample(pool, k))
            if len(pick) == k:
                break
        out[b] = pick
    return out


def analyse(pairs, label, seed, n_perm=10000):
    rng = random.Random(seed)
    S = sets_of(pairs)
    S2 = {b: s for b, s in S.items() if len(s) >= 2}
    pool = [m for _, m in pairs]
    obs = mj(S2)
    ge, tot = 0, 0.0
    for _ in range(n_perm):
        x = mj(shuffle_sets(S2, pool, rng))
        tot += x
        ge += x >= obs
    cov = Counter(m for s in S2.values() for m in s)
    top, n = cov.most_common(1)[0]
    depth = {}
    for K in (2, 3):
        B = {b: sorted(s) for b, s in S.items() if len(s) >= K}
        vals = []
        for _ in range(1000):
            d = [set(rng.sample(v, K)) for v in B.values()]
            c = Counter(m for s in d for m in s)
            vals.append(c.most_common(1)[0][1] / len(B))
        vals.sort()
        depth['K%d' % K] = dict(bases=len(B), mean=round(sum(vals) / len(vals), 3), lo=round(vals[25], 3), hi=round(vals[974], 3))
    return dict(system=label, distinct_pairs=len(pairs), bases=len(S), bases_2plus=len(S2), marks=len(set(pool)),
                jaccard=round(obs, 3), null_mean=round(tot / n_perm, 3), p_systematic=round((ge + 1) / (n_perm + 1), 4),
                top_mark=top, top_coverage_2plus=round(n / len(S2), 3), depth=depth,
                mark_coverage_2plus={m: round(c / len(S2), 3) for m, c in cov.most_common()})


res = []
for name, P in (('Indus', ind), ('Graffiti', gra)):
    res.append(analyse(P, name + ', all marks', 1))
    res.append(analyse({p for p in P if p[1] != 'other'}, name + ', without other', 2))
    res.append(analyse({p for p in P if p[1] in STROKE}, name + ', small stroke marks', 3))
json.dump(res, open(OUT, 'w'), indent=1)
for r in res:
    print(r['system'], '| pairs', r['distinct_pairs'], 'bases', r['bases'], '2+', r['bases_2plus'],
          '| jaccard', r['jaccard'], 'null', r['null_mean'], 'p', r['p_systematic'],
          '| top', r['top_mark'], r['top_coverage_2plus'], '| depth', r['depth'])
