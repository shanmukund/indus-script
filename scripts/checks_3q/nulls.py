import sys, collections, itertools, random, json
import numpy as np
sys.argv = ['x', 'filter_then_last']
exec(open('/home/claude/work_check3q/check.py').read().split("if __name__")[0])

NP = 5000

def jac(sets, bases):
    v = [len(sets[a] & sets[b]) / len(sets[a] | sets[b]) for a, b in itertools.combinations(bases, 2)]
    return float(np.mean(v))

def run(pairs, seed=1):
    pairs = list(dict.fromkeys(pairs))
    bm = collections.defaultdict(set)
    for b, m in pairs:
        bm[b].add(m)
    two = [b for b in bm if len(bm[b]) >= 2]
    obs = jac(bm, two)
    pool = [m for _, m in pairs]               # one entry per distinct pair, all bases
    rng = random.Random(seed)
    out = {'distinct_pairs': len(pairs), 'bases': len(bm), 'bases_2plus': len(two),
           'marks': len(set(pool)), 'jaccard': round(obs, 3)}
    cov = collections.Counter(m for b in two for m in bm[b])
    top, n = cov.most_common(1)[0]
    out['top_mark'] = top; out['top_coverage_2plus'] = round(n / len(two), 3)

    # A: coordinator null, sequential redraw of duplicates per base
    def nullA():
        s = {}
        for b in two:
            got = set()
            while len(got) < len(bm[b]):
                got.add(rng.choice(pool))
            s[b] = got
        return s
    # B: whole-base rejection (uniform over duplicate-free draws)
    def nullB():
        s = {}
        for b in two:
            k = len(bm[b])
            while True:
                d = [rng.choice(pool) for _ in range(k)]
                if len(set(d)) == k:
                    s[b] = set(d); break
        return s
    # C: my earlier null: shuffle marks over all distinct pairs, duplicates collapse
    bases_all = [b for b, _ in pairs]
    def nullC():
        mk = pool[:]; rng.shuffle(mk)
        s = collections.defaultdict(set)
        for b, m in zip(bases_all, mk):
            s[b].add(m)
        return s
    # D: curveball swap null on the 0/1 base x mark matrix of the 2plus bases:
    # keeps every base's mark count AND every mark's base count exactly
    def make_D():
        state = {b: set(bm[b]) for b in two}
        def step(nsw=5000):
            for _ in range(nsw):
                a, c = rng.sample(two, 2)
                A, C = state[a], state[c]
                ua, uc = list(A - C), list(C - A)
                if not ua or not uc: continue
                pool2 = ua + uc; rng.shuffle(pool2)
                na = len(ua)
                common = A & C
                state[a] = common | set(pool2[:na]); state[c] = common | set(pool2[na:])
            return state
        step(50000)
        return lambda: step(200)
    nullD = make_D()
    for name, f in (('A_coord', nullA), ('B_reject', nullB), ('C_myshuffle', nullC), ('D_curveball', nullD)):
        vals = []; collapse = 0
        for _ in range(NP):
            s = f()
            if name == 'C_myshuffle':
                collapse += sum(len(bm[b]) - len(s[b]) for b in two)
                b2 = [b for b in two]  # same base set as observed
                v = jac(s, b2) if all(len(s[b]) > 0 for b in b2) else None
            else:
                v = jac(s, two)
            vals.append(v)
        vals = np.array(vals)
        out[name] = {'null_mean': round(float(vals.mean()), 3),
                     'p': round((int((vals >= obs - 1e-12).sum()) + 1) / (NP + 1), 4)}
        if name == 'C_myshuffle':
            out[name]['mean_marks_lost_per_draw'] = round(collapse / NP, 1)
    # depth on distinct marks, base-coverage rule
    rngd = random.Random(7)
    for K in (2, 3):
        bs = [b for b in bm if len(bm[b]) >= K]
        res = []
        for _ in range(1000):
            smp = {b: rngd.sample(sorted(bm[b]), K) for b in bs}
            c = collections.Counter(m for b in bs for m in smp[b])
            res.append(max(c.values()) / len(bs))
        res = np.array(res)
        out['K%d' % K] = (len(bs), round(res.mean(), 3), round(np.percentile(res, 2.5), 3), round(np.percentile(res, 97.5), 3))
    return out

ip = [(b, m) for s, b, m in indus_pairs]
gpp = [(b, m) for _, b, m, c, p in gp]
systems = {
    'Indus, all marks': ip,
    'Indus, without other': [x for x in ip if x[1] != 'other'],
    'Indus, small stroke marks': [x for x in ip if x[1] in STROKE],
    'Graffiti, all marks': gpp,
    'Graffiti, without other': [x for x in gpp if x[1] != 'other'],
    'Graffiti, small stroke marks': [x for x in gpp if x[1] in STROKE],
}
res = {}
for k, p in systems.items():
    res[k] = run(p)
    print(k, json.dumps(res[k]), flush=True)
json.dump(res, open('/home/claude/work_check3q/nulls_out.json', 'w'), indent=1)
