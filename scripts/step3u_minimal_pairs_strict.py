"""Step 3u (strict): minimal pairs - do the marked forms of one base swap for each other in identical texts?

Tamil logic: changing the vowel sign on a consonant changes the word but leaves the sentence frame
intact. If a family's marks behave like that, the family's signs should replace one another inside
otherwise identical inscriptions.

Method
  frame  = a line with one position blanked out (the rest of the line must match exactly)
  a frame is a minimal-pair frame for a set S when two or more DIFFERENT signs of S fill its blank
  in the corpus (each a different inscription line).
  count  = number of such frames for the family's signs (root + members with >= 1 token)
Null: sets of other-family signs matched one-for-one on frequency (15 nearest in log frequency,
no repeats), 10,000 draws; p = share of draws with at least as many frames.
Also listed: every frame with the variants that fill it, and the swap counts between variant pairs.
Strict rules (after independent check): lines are split at eroded/gap tokens (000, 999) so no false
neighbours; only segments of 3+ signs; frames whose context holds a sign of the tested set are not
counted (same rule for null sets); null sets matched on frequency AND position profile (share at
start/middle/end), 15 nearest by a combined distance, ties broken at random.
Usage: python3 -I step3u_minimal_pairs_strict.py <corpus.csv> <out.json> <root> <links.csv> [...]
"""
import csv, json, math, random, sys
from collections import Counter, defaultdict
COR, OUT, ROOT, LINKS = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
N = 10000
rng = random.Random(1)
lines = []
for r in csv.DictReader(open(COR)):
    seg = []
    for x in r['signs'].split('-') + ['000']:
        if x.isdigit() and x not in ('000', '999'):
            seg.append(int(x))
        else:
            if len(seg) >= 3:
                lines.append((r['id'], tuple(seg)))
            seg = []
freq = Counter(x for _, t in lines for x in t)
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


# frame index: frame -> Counter of fillers (count distinct lines)
frames = defaultdict(lambda: defaultdict(set))
for lid, t in lines:
    for i, x in enumerate(t):
        frames[t[:i] + (None,) + t[i + 1:]][x].add((lid, t))


def count_frames(S):
    S = set(S)
    hits = []
    for fr, fill in frames.items():
        if any(x in S for x in fr if x is not None):
            continue
        f = [x for x in fill if x in S]
        if len(f) >= 2:
            hits.append((fr, f))
    return hits


pos = defaultdict(lambda: [0, 0, 0])
for _, t in lines:
    for i, x in enumerate(t):
        pos[x][2 if i == 0 else (0 if i == len(t) - 1 else 1)] += 1


def prof(x):
    p = pos[x]
    n = sum(p) or 1
    return [v / n for v in p]


def dist(a, b):
    pa, pb = prof(a), prof(b)
    return abs(math.log(freq[a] / freq[b])) + 2 * sum(abs(u - v) for u, v in zip(pa, pb))


fam = sorted(x for x in freq if x > 60 and (x == ROOT or root(x) == ROOT))
obs = count_frames(fam)
others = [x for x in freq if x > 60 and root(x) != ROOT and x != ROOT]


def draw():
    used, pick = set(), []
    for m in fam:
        cand = sorted((x for x in others if x not in used), key=lambda x: (dist(x, m), rng.random()))[:15]
        c = rng.choice(cand)
        used.add(c)
        pick.append(c)
    return pick


# speed: precompute, for every sign, the frames it fills
fills = defaultdict(set)
for fr, fill in frames.items():
    for x in fill:
        fills[x].add(fr)


def n_frames(S):
    S = set(S)
    c = Counter()
    for x in S:
        for fr in fills[x]:
            c[fr] += 1
    return sum(1 for fr, v in c.items() if v >= 2 and not any(y in S for y in fr if y is not None))


ge, null = 0, []
for _ in range(N):
    k = n_frames(draw())
    null.append(k)
    ge += k >= len(obs)
null.sort()
swap = Counter()
for fr, f in obs:
    for i in range(len(f)):
        for j in range(i + 1, len(f)):
            swap[tuple(sorted((f[i], f[j])))] += 1
res = dict(root=ROOT, family_signs=len(fam), frames_with_swaps=len(obs), null_mean=round(sum(null) / N, 2),
           null_95=[null[int(.025 * N)], null[int(.975 * N)]], p_at_least=round((ge + 1) / (N + 1), 4),
           swaps=[dict(a=a, b=b, frames=c) for (a, b), c in swap.most_common()],
           frames=[dict(frame='-'.join('_' if x is None else str(x) for x in fr), fillers=sorted(f)) for fr, f in obs])
json.dump(res, open(OUT, 'w'), indent=1)
print(json.dumps({k: v for k, v in res.items() if k not in ('frames', 'swaps')}))
print('top swaps', [(s['a'], s['b'], s['frames']) for s in res['swaps'][:15]])
for f in res['frames'][:25]:
    print(f)
