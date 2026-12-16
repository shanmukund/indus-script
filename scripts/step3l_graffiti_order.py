# step3l_graffiti_order.py
# Does sign ORDER matter in the Tamil Nadu graffiti sequences? Direction-agnostic test.
# Input: results/step3k/sequences.json (from step3k). Each distinct sequence form has
# image_ids (stored order), sherds (count), sites (per-site counts).
# Tokens are image ids (each drawn sign form). Weighting: each form counts once per sherd.
# Tests, each against a null that shuffles sign order WITHIN every sherd (keeps which signs
# co-occur, destroys order):
#  1. Edge asymmetry: for signs with >= MIN occurrences in multi-sign sherds, the mean of
#     |P(first) - P(last)|.
#  2. Pair order consistency: for unordered sign pairs seen adjacent >= MINP times,
#     mean of max(AB, BA) / (AB + BA).
#  3. Cross-site agreement: for pairs seen >= 2 times at Keeladi AND >= 2 times elsewhere,
#     share where the majority order is the same in both.
import json, random, collections, sys, os

SEQ = sys.argv[1] if len(sys.argv) > 1 else 'results/step3k/sequences.json'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'results/step3l'
MIN, MINP, NSHUF, SEED = 10, 5, 2000, 1
os.makedirs(OUT, exist_ok=True)
forms = json.load(open(SEQ))

def expand(fs, which):
    out = []
    for f in fs:
        ids = tuple(f['image_ids'])
        if which == 'all':
            n = f['sherds']
        else:
            s = f['sites'] or {}
            k = s.get('Keeladi', 0)
            n = k if which == 'keeladi' else (sum(s.values()) - k if s else 0)
        out += [ids] * n
    return out

def edge_asym(seqs):
    occ, first, last = collections.Counter(), collections.Counter(), collections.Counter()
    for s in seqs:
        for t in s: occ[t] += 1
        first[s[0]] += 1; last[s[-1]] += 1
    signs = [t for t in occ if occ[t] >= MIN]
    return sum(abs(first[t] - last[t]) / occ[t] for t in signs) / len(signs), len(signs)

def pair_counts(seqs):
    c = collections.Counter()
    for s in seqs:
        for a, b in zip(s, s[1:]): c[(a, b)] += 1
    return c

def pair_consistency(seqs):
    c = pair_counts(seqs); seen = set(); vals = []
    for (a, b) in c:
        if a == b or (b, a) in seen: continue
        seen.add((a, b)); tot = c[(a, b)] + c[(b, a)]
        if tot >= MINP: vals.append(max(c[(a, b)], c[(b, a)]) / tot)
    return sum(vals) / len(vals), len(vals)

def shuffled(seqs, rng):
    out = []
    for s in seqs:
        l = list(s); rng.shuffle(l); out.append(tuple(l))
    return out

allseq = expand(forms, 'all')
rng = random.Random(SEED)
real_e, n_e = edge_asym(allseq); real_p, n_p = pair_consistency(allseq)
null_e, null_p = [], []
for _ in range(NSHUF):
    sh = shuffled(allseq, rng)
    null_e.append(edge_asym(sh)[0]); null_p.append(pair_consistency(sh)[0])
pe = (1 + sum(x >= real_e for x in null_e)) / (NSHUF + 1)
pp = (1 + sum(x >= real_p for x in null_p)) / (NSHUF + 1)

# cross-site agreement
kc, oc = pair_counts(expand(forms, 'keeladi')), pair_counts(expand(forms, 'other'))
agree = total = 0; listed = []
seen = set()
for (a, b) in set(kc) | set(oc):
    if a == b or frozenset((a, b)) in seen: continue
    seen.add(frozenset((a, b)))
    k_ab, k_ba, o_ab, o_ba = kc[(a, b)], kc[(b, a)], oc[(a, b)], oc[(b, a)]
    if k_ab + k_ba >= 2 and o_ab + o_ba >= 2 and k_ab != k_ba and o_ab != o_ba:
        total += 1; same = (k_ab > k_ba) == (o_ab > o_ba); agree += same
        listed.append({'pair': [a, b], 'keeladi_ab_ba': [k_ab, k_ba], 'other_ab_ba': [o_ab, o_ba], 'same': same})

res = {
    'sherds_used': len(allseq),
    'edge_asymmetry': {'real': round(real_e, 4), 'null_mean': round(sum(null_e) / NSHUF, 4),
                       'null_max': round(max(null_e), 4), 'p': pe, 'signs_tested': n_e},
    'pair_order_consistency': {'real': round(real_p, 4), 'null_mean': round(sum(null_p) / NSHUF, 4),
                               'null_max': round(max(null_p), 4), 'p': pp, 'pairs_tested': n_p},
    'keeladi_vs_other_sites': {'pairs_compared': total, 'same_majority_order': agree},
    'settings': {'MIN': MIN, 'MINP': MINP, 'shuffles': NSHUF, 'seed': SEED},
}
json.dump(res, open(f'{OUT}/summary.json', 'w'), indent=1)
json.dump(listed, open(f'{OUT}/cross_site_pairs.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
