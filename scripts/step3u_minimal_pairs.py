"""Step 3u: minimal pairs - do the marked forms of one base swap for each other in identical texts?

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
Usage: python3 -I step3u_minimal_pairs.py <corpus.csv> <out.json> <root> <links.csv> [...]
"""
import csv, json, math, random, sys
from collections import Counter, defaultdict
COR, OUT, ROOT, LINKS = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
N = 10000
rng = random.Random(1)
lines = []
for r in csv.DictReader(open(COR)):
    t = tuple(int(x) for x in r['signs'].split('-') if x.isdigit() and x not in ('000', '999'))
    if len(t) >= 2:
        lines.append((r['id'], t))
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
        f = [x for x in fill if x in S]
        if len(f) >= 2:
            hits.append((fr, f))
    return hits


fam = sorted(x for x in freq if x > 60 and (x == ROOT or root(x) == ROOT))
obs = count_frames(fam)
others = [x for x in freq if x > 60 and root(x) != ROOT and x != ROOT]


def draw():
    used, pick = set(), []
    for m in fam:
        cand = sorted((x for x in others if x not in used), key=lambda x: abs(math.log(freq[x] / freq[m])))[:15]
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
    c = Counter()
    for x in S:
        for fr in fills[x]:
            c[fr] += 1
    return sum(1 for v in c.values() if v >= 2)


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
