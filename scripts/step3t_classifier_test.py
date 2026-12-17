"""Step 3t: does a family's base work like a Tamil-style class marker (e.g. the man = '-an', "the one who")?

Tamil-derived logic: occupation nouns = root + person ending (uzhu 'plough' -> uzhavan 'ploughman').
If the man figure is the person marker and the held object carries the root, then the members of the
man family should:
  P (same slot)   sit where person-words sit: share the man's position in the text (end of text)
  N (own words)   differ from each other in which signs stand next to them (each object = new word)
Tested against random sets of signs from OTHER families with similar token counts (10,000 draws).

Reading order: printed first token = text END (the jar 740 closes texts and is printed first).
Members: every sign whose family root is ROOT (default 90), with >= MIN tokens in lines of 2+ signs.
Usage: python3 -I step3t_classifier_test.py <corpus.csv> <out.json> <root> <links.csv> [<links.csv> ...]
"""
import csv, json, math, random, sys
from collections import Counter, defaultdict
from itertools import combinations
COR, OUT, ROOT, LINKS = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
MIN, N = 10, 10000
rng = random.Random(1)
lines = []
for r in csv.DictReader(open(COR)):
    t = [int(x) for x in r['signs'].split('-') if x.isdigit() and x not in ('000', '999')]
    if len(t) >= 2:
        lines.append(t)
freq, endc, nb = Counter(), Counter(), defaultdict(Counter)
for t in lines:
    for i, x in enumerate(t):
        freq[x] += 1
        if i == 0:
            endc[x] += 1
        if i > 0:
            nb[x]['L%d' % t[i - 1]] += 1
        if i < len(t) - 1:
            nb[x]['R%d' % t[i + 1]] += 1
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


def cos(a, b):
    k = set(a) | set(b)
    num = sum(a[x] * b[x] for x in k)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


end = lambda x: endc[x] / freq[x]
members = sorted(x for x in freq if x > 60 and freq[x] >= MIN and x != ROOT and root(x) == ROOT)
others = [x for x in freq if x > 60 and freq[x] >= MIN and root(x) != ROOT and x != ROOT]
obs_end = sum(end(x) for x in members) / len(members)
obs_nb = sum(cos(nb[a], nb[b]) for a, b in combinations(members, 2)) / max(1, len(members) * (len(members) - 1) // 2)
obs_root_nb = sum(cos(nb[x], nb[ROOT]) for x in members) / len(members)


def matched_draw():
    pick = []
    used = set()
    for m in members:
        cand = sorted((x for x in others if x not in used), key=lambda x: abs(math.log(freq[x] / freq[m])))[:15]
        c = rng.choice(cand)
        used.add(c)
        pick.append(c)
    return pick


ge_end = le_nb = 0
null_end, null_nb = [], []
for _ in range(N):
    s = matched_draw()
    e = sum(end(x) for x in s) / len(s)
    n = sum(cos(nb[a], nb[b]) for a, b in combinations(s, 2)) / max(1, len(s) * (len(s) - 1) // 2)
    null_end.append(e)
    null_nb.append(n)
    ge_end += e >= obs_end
    le_nb += n <= obs_nb
null_end.sort()
null_nb.sort()
res = dict(root=ROOT, root_tokens=freq[ROOT], root_end_share=round(end(ROOT), 3), members_tested=len(members),
           members=[dict(sign=x, tokens=freq[x], end_share=round(end(x), 3), sim_to_root=round(cos(nb[x], nb[ROOT]), 3)) for x in members],
           P_mean_end_share=round(obs_end, 3), P_null_mean=round(sum(null_end) / N, 3),
           P_null_95=[round(null_end[int(.025 * N)], 3), round(null_end[int(.975 * N)], 3)], P_p_higher=round((ge_end + 1) / (N + 1), 4),
           N_mean_pairwise_neighbour_similarity=round(obs_nb, 3), N_null_mean=round(sum(null_nb) / N, 3),
           N_null_95=[round(null_nb[int(.025 * N)], 3), round(null_nb[int(.975 * N)], 3)], N_p_lower=round((le_nb + 1) / (N + 1), 4),
           mean_member_similarity_to_root=round(obs_root_nb, 3))
json.dump(res, open(OUT, 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != 'members'}, indent=1))
for m in res['members']:
    print(m)
