import csv, collections, itertools, random, sys
import numpy as np

ROOT = '/home/claude/indus-script/'
STROKE = {'tick_inside', 'ticks_inside', 'tick_outside', 'ticks_around', 'cap', 'crossing', 'inner_bar', 'loop'}
MODE = sys.argv[1] if len(sys.argv) > 1 else 'filter_then_last'

# ---------- Indus ----------
rows = list(csv.DictReader(open(ROOT + 'results/step3m/family_labels.csv')))
def ok(r):
    return r['valid'] == 'Y' and r['base'].strip() != '' and int(r['sign']) > 60 and int(r['base']) > 60
last = {}
if MODE == 'filter_then_last':
    for r in rows:
        if ok(r):
            last[r['sign']] = r
else:  # last row of any kind wins, then filter
    for r in rows:
        last[r['sign']] = r
    last = {k: v for k, v in last.items() if ok(v)}
indus_pairs = [(int(r['sign']), int(r['base']), r['mark']) for r in last.values() if r['mark']]

tok = collections.Counter()
for r in csv.DictReader(open(ROOT + 'data/corpus/fuls_corpus_v3.csv')):
    for t in (r['signs'] or '').split('-'):
        t = t.strip()
        if t.isdigit() and t not in ('000', '999') and int(t) > 60:
            tok[int(t)] += 1
indus_total = sum(tok.values())

# ---------- Graffiti ----------
g = [r for r in csv.DictReader(open(ROOT + 'results/step3p/graffiti_variant_labels.csv'))
     if r['valid'] == 'Y' and r['kind'] in ('added_mark', 'both')]
g_total = sum(int(r['count']) for r in csv.DictReader(open(ROOT + 'data/tn_graffiti_raw/base_variant_index.csv')))
# graffiti pair records: (id, base, mark, count, place)
gp = [(r['sn'], r['base'], r['mark'], int(r['count']), r['place']) for r in g]


def stats(pairs, occ, total, rng_seed=12345, nperm=10000):
    """pairs: list of (base, mark); occ: list of occurrence counts aligned to pairs."""
    out = {}
    bm = collections.defaultdict(list)
    for b, m in pairs:
        bm[b].append(m)
    sets = {b: set(v) for b, v in bm.items()}
    out['marked_pairs'] = len(pairs)
    out['bases_marked'] = len(bm)
    two = [b for b in sets if len(sets[b]) >= 2]
    out['bases_2plus'] = len(two)
    marks = set(m for _, m in pairs)
    out['marks_in_use'] = len(marks)
    out['fill'] = sum(len(sets[b]) for b in two) / (len(two) * len(marks))
    cov = collections.Counter(m for b in sets for m in sets[b])
    top, n = cov.most_common(1)[0]
    ties = [m for m, c in cov.items() if c == n]
    out['top_mark'] = top + ('' if len(ties) == 1 else ' (tie:' + ','.join(ties) + ')')
    out['top_mark_coverage'] = n / len(bm)
    jb = [b for b in bm if len(bm[b]) >= 2]
    def jac(setsd):
        vals = []
        for a, c in itertools.combinations(jb, 2):
            A, B = setsd[a], setsd[c]
            vals.append(len(A & B) / len(A | B))
        return float(np.mean(vals))
    obs = jac(sets)
    out['jaccard'] = obs
    rng = random.Random(rng_seed)
    bases = [b for b, _ in pairs]
    mk = [m for _, m in pairs]
    ge = 0; acc = 0.0
    for _ in range(nperm):
        rng.shuffle(mk)
        s = collections.defaultdict(set)
        for b, m in zip(bases, mk):
            s[b].add(m)
        v = jac(s)
        acc += v
        if v >= obs - 1e-12:
            ge += 1
    out['jaccard_null_mean'] = acc / nperm
    out['p_systematic'] = (ge + 1) / (nperm + 1)
    out['usage_share_marked'] = sum(occ) / total
    out['n_jaccard_bases'] = len(jb)
    return out


def depth(pairs, K, merge, draws=1000, seed=7):
    bm = collections.defaultdict(list)
    for b, m in pairs:
        if merge and m == 'doubled':
            m = 'branch'
        bm[b].append(m)
    bs = [b for b in bm if len(bm[b]) >= K]
    rng = random.Random(seed)
    res = []
    for _ in range(draws):
        samp = {b: rng.sample(bm[b], K) for b in bs}
        c = collections.Counter(m for b in bs for m in samp[b])
        top = c.most_common(1)[0][0]
        res.append(sum(top in samp[b] for b in bs) / len(bs))
    res = np.array(res)
    return len(bs), res.mean(), np.percentile(res, 2.5), np.percentile(res, 97.5)


if __name__ == '__main__':
    print('MODE', MODE, 'indus pairs', len(indus_pairs), 'indus total', indus_total, 'graffiti total', g_total)
    configs = {}
    ip = [(b, m) for s, b, m in indus_pairs]; io = [tok[s] for s, b, m in indus_pairs]
    configs['Indus, all marks'] = (ip, io, indus_total)
    sel = [(s, b, m) for s, b, m in indus_pairs if m in STROKE]
    configs['Indus, small stroke marks'] = ([(b, m) for s, b, m in sel], [tok[s] for s, b, m in sel], indus_total)
    configs['Graffiti, all marks'] = ([(b, m) for _, b, m, c, p in gp], [c for *_, c, p in gp], g_total)
    sel = [x for x in gp if x[1] not in ('29', '39')]
    configs['Graffiti, without bases 29 and 39 (stroke counts)'] = ([(b, m) for _, b, m, c, p in sel], [x[3] for x in sel], g_total)
    sel = [x for x in gp if x[2] in STROKE]
    configs['Graffiti, small stroke marks'] = ([(b, m) for _, b, m, c, p in sel], [x[3] for x in sel], g_total)
    configs['Graffiti, mark + attachment place'] = ([(b, m + '@' + p) for _, b, m, c, p in gp], [x[3] for x in gp], g_total)
    allres = {}
    for name, (p, o, t) in configs.items():
        allres[name] = stats(p, o, t, nperm=int(sys.argv[2]) if len(sys.argv) > 2 else 10000)
        print(name, allres[name], flush=True)
    import json
    json.dump(allres, open('/home/claude/work_check3q/results_%s.json' % MODE, 'w'), indent=1)
    for K in (3, 2):
        for name, p in (('Indus', configs['Indus, all marks'][0]), ('Graffiti', configs['Graffiti, all marks'][0])):
            for merge in (False, True):
                n, mu, lo, hi = depth(p, K, merge)
                print('K=%d %s merged=%s n=%d mean=%.3f (%.3f-%.3f)' % (K, name, merge, n, mu, lo, hi))
