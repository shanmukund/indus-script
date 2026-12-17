"""Step 3v: is the plain-fish vs marked-fish split in company beyond chance?

Groups: plain fish P = {220}; marked fish M = {231, 233, 235, 240} (the four that swap most).
For every token of a group sign (segments of 3+ signs, split at 000/999), record whether a
directly adjacent sign (either side) is
  N  a numeral other than sign 2 (signs 1-60 except 2)
  T  sign 2 (two short strokes)
  F  another fish of the 220 family
Statistic per class: share of P tokens with it minus share of M tokens with it.
Null: P/M labels shuffled across the pooled tokens (10,000 shuffles); two-sided p.
Run twice: on all segments, and on distinct segments only (identical texts counted once),
since repeated identical inscriptions would otherwise count many times.
Usage: python3 -I step3v_fish_split.py <corpus.csv> <out.json> <links.csv> [...]
"""
import csv, json, random, sys
COR, OUT, LINKS = sys.argv[1], sys.argv[2], sys.argv[3:]
P, M = {220}, {231, 233, 235, 240}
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


segs = []
for r in csv.DictReader(open(COR)):
    seg = []
    for x in r['signs'].split('-') + ['000']:
        if x.isdigit() and x not in ('000', '999'):
            seg.append(int(x))
        else:
            if len(seg) >= 3:
                segs.append(tuple(seg))
            seg = []
fishfam = {x for t in segs for x in t if x > 60 and (x == 220 or root(x) == 220)}


def tokens(S):
    out = []
    for t in S:
        for i, x in enumerate(t):
            if x in P or x in M:
                nb = [t[j] for j in (i - 1, i + 1) if 0 <= j < len(t)]
                out.append(('P' if x in P else 'M',
                            any(y <= 60 and y != 2 for y in nb), any(y == 2 for y in nb), any(y in fishfam for y in nb)))
    return out


def stat(tok):
    res = {}
    for k, name in ((1, 'N'), (2, 'T'), (3, 'F')):
        p = [t[k] for t in tok if t[0] == 'P']
        m = [t[k] for t in tok if t[0] == 'M']
        res[name] = (sum(p) / len(p), sum(m) / len(m))
    return res


def run(S, label, seed):
    rng = random.Random(seed)
    tok = tokens(S)
    obs = stat(tok)
    labs = [t[0] for t in tok]
    ge = {k: 0 for k in obs}
    for _ in range(10000):
        rng.shuffle(labs)
        sh = [(l,) + t[1:] for l, t in zip(labs, tok)]
        s = stat(sh)
        for k in obs:
            if abs(s[k][0] - s[k][1]) >= abs(obs[k][0] - obs[k][1]) - 1e-12:
                ge[k] += 1
    return dict(set=label, P_tokens=sum(1 for t in tok if t[0] == 'P'), M_tokens=sum(1 for t in tok if t[0] == 'M'),
                **{k: dict(plain=round(v[0], 3), marked=round(v[1], 3), p_two_sided=round((ge[k] + 1) / 10001, 4)) for k, v in obs.items()})


res = [run(segs, 'all segments', 1), run(sorted(set(segs)), 'distinct segments', 2)]
json.dump(res, open(OUT, 'w'), indent=1)
print(json.dumps(res, indent=1))
