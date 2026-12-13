"""Step 2c: run the step 2a/2b statistics on known writing systems as controls.

Control corpora: the other 24 word lists in the same PLOS ONE S2 Data archive
(Ashraf & Sinha 2018, CC BY 4.0), each a list of unique words written as sign
sequences in that script. Indus rows are unique whole texts, reversed into
reading order. To compare like with like, each control is sampled to match the
Indus length distribution (2 to 13 signs, same count per length where available).

Metrics, each per corpus (controls averaged over SAMPLES matched samples):
  positional_share  share of common signs (10+ uses) that sit >=70% at the opening,
                    >=70% at the closing, or >=90% in the middle (step 2a classes)
  closing_lock      H(closing sign | sign before it) real / same with closing signs
                    shuffled across sequences. Lower = closing sign more fixed by context.
  alternation_ratio stems (the one sign before the end) carrying 2+ different endings,
                    real / median over shuffles. Below 1 = endings alternate less than chance.
Usage: python3 step2c_controls.py <folder with CSVs> <out dir>
"""
import csv, sys, glob, os, math, random, collections, json, statistics

folder, out = sys.argv[1], sys.argv[2]
SAMPLES, SH_H, SH_ALT, SEED = 10, 30, 100, 11
rng = random.Random(SEED)

def load(path, reverse):
    t = [[c.strip() for c in r if c.strip()] for r in csv.reader(open(path, encoding="utf-8", errors="replace"))]
    t = [x[::-1] if reverse else x for x in t if 2 <= len(x) <= 13]
    return [list(x) for x in dict.fromkeys(map(tuple, t))]      # unique, order kept

def positional_share(seqs):
    f = collections.Counter(); p = collections.defaultdict(lambda: [0, 0, 0])
    for t in seqs:
        for i, s in enumerate(t):
            f[s] += 1; p[s][0 if i == 0 else 2 if i == len(t) - 1 else 1] += 1
    common = [s for s, n in f.items() if n >= 10]
    if not common: return float("nan")
    hit = sum(1 for s in common if p[s][0] / f[s] >= .7 or p[s][2] / f[s] >= .7 or p[s][1] / f[s] >= .9)
    return hit / len(common)

def cond_H(prev, end):
    joint = collections.Counter(zip(prev, end)); pc = collections.Counter(prev); n = len(end)
    return -sum(c / n * math.log2(c / pc[a]) for (a, _), c in joint.items())

def alternating(prev, end):
    d = collections.defaultdict(set)
    for a, b in zip(prev, end): d[a].add(b)
    return sum(1 for v in d.values() if len(v) >= 2)

def metrics(seqs):
    prev = [t[-2] for t in seqs]; end = [t[-1] for t in seqs]
    h = cond_H(prev, end); hs = []; al = []
    for _ in range(SH_H):
        e = end[:]; rng.shuffle(e); hs.append(cond_H(prev, e))
    for _ in range(SH_ALT):
        e = end[:]; rng.shuffle(e); al.append(alternating(prev, e))
    return dict(positional_share=positional_share(seqs),
                closing_lock=h / statistics.mean(hs),
                alternation_ratio=alternating(prev, end) / statistics.median(al))

files = sorted(glob.glob(os.path.join(folder, "*.csv")))
indus_file = [f for f in files if "Indus" in f][0]
indus = load(indus_file, reverse=True)
target = collections.Counter(len(t) for t in indus)
results = {"Indus (texts)": dict(metrics(indus), n=len(indus), samples=1)}
for f in files:
    if f == indus_file: continue
    name = os.path.basename(f)[:-4].lstrip("0123456789_")
    pool = collections.defaultdict(list)
    for t in load(f, reverse=False): pool[len(t)].append(t)
    runs = []
    for _ in range(SAMPLES):
        smp = []
        for L, k in target.items(): smp += rng.sample(pool[L], min(k, len(pool[L])))
        runs.append(metrics(smp))
    results[name] = {m: round(statistics.mean(r[m] for r in runs), 3) for m in runs[0]}
    results[name].update(n=len(smp), samples=SAMPLES,
                         **{m + "_sd": round(statistics.pstdev(r[m] for r in runs), 3) for m in runs[0]})
results["Indus (texts)"] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in results["Indus (texts)"].items()}
json.dump(results, open(f"{out}/controls.json", "w"), indent=2)
keys = ["positional_share", "closing_lock", "alternation_ratio"]
with open(f"{out}/controls.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["system", "n_sequences"] + keys + [k + "_sd" for k in keys])
    for k, v in sorted(results.items(), key=lambda kv: kv[1]["closing_lock"]):
        w.writerow([k, v["n"]] + [v[m] for m in keys] + [v.get(m + "_sd", "") for m in keys])
print(open(f"{out}/controls.csv").read())
