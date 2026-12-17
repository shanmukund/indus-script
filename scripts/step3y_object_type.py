"""Step 3y: is formal writing (seals) more conservative than informal writing (tablets, pot marks)?

Diglossia predicts that formal texts keep standard forms, while informal ones show more variety and innovation.
Object groups, from the printed object code (its first part): SEAL, TAB (tablets), POT (pot inscriptions),
TAG; everything else is left out. Sub-codes are not interpreted.
Units: every inscription line; signs 000/999 dropped; numerals (1-60) left out of the mark measures.
Per-sign mark class from the family links (first link per sign wins):
  stroke   = tick_inside, ticks_inside, tick_outside, ticks_around, cap, crossing, inner_bar, loop
  compound = held_object, fusion, enclosure, branch, doubled
  redrawn  = form_variant, fill, other
  base     = a sign with no link of its own
Measures per group (non-numeral tokens):
  stroke_share, compound_share, redrawn_share  = share of tokens with that mark class
  richness_1000 = distinct signs in a random 1,000-token draw (mean of 200 draws), all signs incl. numerals
  rare_share    = share of tokens whose sign occurs 5 times or fewer in the whole corpus
Null: object-group labels shuffled across artefacts (IDs), 2,000 times; two-sided p for each pairwise gap.
Identical texts (same group, same signs) are repetitive, e.g. moulded tablets, so every set is also run\nwith each identical text kept once. Run on all sites, then within Harappa only and Mohenjo-daro only (site mix differs by object type).
Usage: python3 -I step3y_object_type.py <corpus.csv> <out.json> <links.csv> [...]
"""
import csv, json, random, sys
from collections import Counter, defaultdict
COR, OUT, LINKS = sys.argv[1], sys.argv[2], sys.argv[3:]
STROKE = {'tick_inside', 'ticks_inside', 'tick_outside', 'ticks_around', 'cap', 'crossing', 'inner_bar', 'loop'}
COMP = {'held_object', 'fusion', 'enclosure', 'branch', 'doubled'}
RED = {'form_variant', 'fill', 'other'}
mark = {}
for f in LINKS:
    for r in csv.DictReader(open(f)):
        if ('valid' in r and r['valid'] != 'Y') or not r.get('base'):
            continue
        a = int(r['sign'])
        if a > 60 and a not in mark and r.get('mark'):
            m = r['mark']
            mark[a] = 'stroke' if m in STROKE else 'compound' if m in COMP else 'redrawn' if m in RED else 'base'
rows = list(csv.DictReader(open(COR)))
alltok = Counter(int(x) for r in rows for x in r['signs'].split('-') if x.isdigit() and x not in ('000', '999'))
GROUPS = ('SEAL', 'TAB', 'POT', 'TAG')
art = defaultdict(lambda: dict(site=None, grp=None, toks=[]))
for r in rows:
    g = r['type'].split(':')[0]
    if g not in GROUPS:
        continue
    k = (r['site'], r['id'])
    a = art[k]
    a['site'], a['grp'] = r['site'], g
    a['toks'] += [int(x) for x in r['signs'].split('-') if x.isdigit() and x not in ('000', '999')]


def measures(toks, rng):
    nn = [x for x in toks if x > 60]
    out = {}
    for c in ('stroke', 'compound', 'redrawn'):
        out[c + '_share'] = sum(1 for x in nn if mark.get(x) == c) / len(nn) if nn else None
    out['rare_share'] = sum(1 for x in toks if alltok[x] <= 5) / len(toks) if toks else None
    if len(toks) >= 1000:
        out['richness_1000'] = sum(len(set(rng.sample(toks, 1000))) for _ in range(200)) / 200
    else:
        out['richness_1000'] = None
    return out


def run(arts, label, nperm=2000, seed=5):
    rng = random.Random(seed)
    by = defaultdict(list)
    for a in arts:
        by[a['grp']].extend(a['toks'])
    grps = [g for g in GROUPS if len(by[g]) >= 300]
    obs = {g: measures(by[g], rng) for g in grps}
    keys = ['stroke_share', 'compound_share', 'redrawn_share', 'rare_share']
    pairs = [(a, b) for i, a in enumerate(grps) for b in grps[i + 1:]]
    ge = {(a, b, k): 0 for a, b in pairs for k in keys}
    labels = [a['grp'] for a in arts if a['grp'] in grps]
    pool = [a for a in arts if a['grp'] in grps]
    for _ in range(nperm):
        rng.shuffle(labels)
        sb = defaultdict(list)
        for a, l in zip(pool, labels):
            sb[l].extend(a['toks'])
        m = {}
        for g in grps:
            nn = [x for x in sb[g] if x > 60]
            m[g] = {c + '_share': sum(1 for x in nn if mark.get(x) == c) / len(nn) for c in ('stroke', 'compound', 'redrawn')}
            m[g]['rare_share'] = sum(1 for x in sb[g] if alltok[x] <= 5) / len(sb[g])
        for a, b in pairs:
            for k in keys:
                if abs(m[a][k] - m[b][k]) >= abs(obs[a][k] - obs[b][k]) - 1e-12:
                    ge[(a, b, k)] += 1
    return dict(set=label,
                groups={g: dict(artefacts=sum(1 for a in arts if a['grp'] == g), tokens=len(by[g]),
                                **{k: (round(v, 4) if v is not None else None) for k, v in obs[g].items()}) for g in grps},
                pairwise_p={f'{a}-{b}': {k: round((ge[(a, b, k)] + 1) / (nperm + 1), 4) for k in keys} for a, b in pairs})


arts = list(art.values())


def distinct(A):
    seen, out = set(), []
    for a in A:
        k = (a['grp'], tuple(a['toks']))
        if k not in seen and a['toks']:
            seen.add(k); out.append(a)
    return out


res = [run(arts, 'all sites'),
       run([a for a in arts if a['site'] == 'Harappa'], 'Harappa only'),
       run([a for a in arts if a['site'] == 'Mohenjo-daro'], 'Mohenjo-daro only'),
       run(distinct(arts), 'all sites, distinct texts'),
       run(distinct([a for a in arts if a['site'] == 'Harappa']), 'Harappa only, distinct texts'),
       run(distinct([a for a in arts if a['site'] == 'Mohenjo-daro']), 'Mohenjo-daro only, distinct texts')]
json.dump(res, open(OUT, 'w'), indent=1)
print(json.dumps(res, indent=1))
