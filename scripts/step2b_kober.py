"""Step 2b: Kober-style ending alternation test on the open ICIT extract.

Alice Kober showed Linear B inflected by finding words that share a stem but end
differently. Here: in reading order, split each text into stem (all but the last
sign) and ending (the last sign). For every pair of endings, count how many
distinct stems occur with both. A null model shuffles endings across texts
(keeping every ending's frequency and every stem), so a pair that alternates on
the same stems far more than in shuffles is a real alternation, not chance.

Usage: python3 step2b_kober.py <csv> <out dir> [n_shuffles] [seed] [stem]
stem = "full" (everything before the ending, default) or a number k: only the k
signs just before the ending, since Indus texts are not split into words and a
whole text rarely repeats in this de-duplicated corpus.
"""
import csv, sys, json, random, collections, itertools

src, out = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
texts = [[c.strip() for c in r if c.strip()] for r in csv.reader(open(src))]
texts = [t[::-1] for t in texts if t]               # reading order (see step 2a)
MODE = sys.argv[5] if len(sys.argv) > 5 else "full"
MIN_STEM = 2 if MODE == "full" else int(MODE)        # stem must be 2+ signs
items = [(tuple(t[:-1]) if MODE == "full" else tuple(t[-1 - MIN_STEM:-1]), t[-1])
         for t in texts if len(t) - 1 >= MIN_STEM]

def pair_counts(pairs):
    by_stem = collections.defaultdict(set)
    for s, e in pairs: by_stem[s].add(e)
    c = collections.Counter()
    for ends in by_stem.values():
        for a, b in itertools.combinations(sorted(ends, key=int), 2): c[(a, b)] += 1
    multi = sum(1 for e in by_stem.values() if len(e) >= 2)
    return c, multi, by_stem

obs, obs_multi, by_stem = pair_counts(items)
stems = [s for s, _ in items]; ends = [e for _, e in items]
ge = collections.Counter(); tot = collections.Counter(); multi_null = []
for _ in range(N):
    sh = ends[:]; rng.shuffle(sh)
    c, m, _ = pair_counts(list(zip(stems, sh)))
    multi_null.append(m)
    for k, v in obs.items():
        if c[k] >= v: ge[k] += 1
    for k, v in c.items(): tot[k] += v

rows = []
for (a, b), v in obs.items():
    if v < 3: continue
    rows.append(dict(ending_a=a, ending_b=b, stems_with_both=v,
                     expected_if_random=round(tot[(a, b)] / N, 2),
                     p_value=round((ge[(a, b)] + 1) / (N + 1), 5),
                     example_stems=" | ".join(["-".join(s) for s, e in by_stem.items() if a in e and b in e][:3])))
rows.sort(key=lambda r: (r["p_value"], -r["stems_with_both"]))
with open(f"{out}/ending_alternations.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

multi_null.sort()
summary = dict(stem_mode=MODE, texts_used=len(items), distinct_stems=len(by_stem),
               stems_with_2plus_endings=obs_multi,
               stems_with_2plus_endings_random_median=multi_null[N // 2],
               stems_with_2plus_endings_random_max=multi_null[-1],
               ending_pairs_tested=len(rows), shuffles=N,
               pairs_p_below_0_001=sum(1 for r in rows if r["p_value"] < 0.001))
json.dump(summary, open(f"{out}/summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))
