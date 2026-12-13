"""Step 2a: positional structure and variant candidates in the open ICIT extract.

Input: 25_Undeciphered(Indus).csv from Ashraf & Sinha (2018) PLOS ONE S2 Data
(1,837 complete single-line Indus texts, Wells sign numbers, CC BY 4.0).
Each row is one text, signs in the order stored in the file.

Outputs (to the folder given as the 2nd argument):
  position_profile.csv   per sign: total, initial, medial, final counts and shares
  variant_candidates.csv sign pairs ranked by similarity of their contexts
  summary.json           headline numbers
"""
import csv, json, math, sys, random, collections, itertools

src, out = sys.argv[1], sys.argv[2]
texts = [[c.strip() for c in row if c.strip()] for row in csv.reader(open(src))]
texts = [t for t in texts if t]
# The file stores each text left to right as drawn on the sealing. The script is
# read right to left: sign 740 (the "jar" sign, known to close texts) stands first
# in 72% of rows and last in 0.3%. Reverse every row so position 1 = first sign read.
REVERSE = "--as-stored" not in sys.argv
if REVERSE:
    texts = [t[::-1] for t in texts]

freq = collections.Counter(s for t in texts for s in t)
pos = collections.defaultdict(lambda: [0, 0, 0])          # initial, medial, final
for t in texts:
    for i, s in enumerate(t):
        k = 0 if i == 0 else (2 if i == len(t) - 1 else 1)
        pos[s][k] += 1

# --- position profile ---
rows = []
for s, n in freq.most_common():
    a, m, z = pos[s]
    rows.append(dict(sign=s, total=n, initial=a, medial=m, final=z,
                     share_initial=round(a / n, 3), share_medial=round(m / n, 3),
                     share_final=round(z / n, 3)))
with open(f"{out}/position_profile.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# --- context vectors: left neighbour (or START) and right neighbour (or END) ---
MIN = 10                                    # only signs seen at least 10 times
ctx = {s: collections.Counter() for s, n in freq.items() if n >= MIN}
for t in texts:
    for i, s in enumerate(t):
        if s not in ctx: continue
        ctx[s]["L:" + (t[i - 1] if i > 0 else "START")] += 1
        ctx[s]["R:" + (t[i + 1] if i < len(t) - 1 else "END")] += 1

def cos(a, b):
    num = sum(v * b.get(k, 0) for k, v in a.items())
    return num / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())))

# how often two signs stand side by side (true variants of one sign rarely would)
adj = collections.Counter()
for t in texts:
    for x, y in zip(t, t[1:]):
        adj[frozenset((x, y))] += 1

# Same vectors without START/END: shared position at a text edge alone can make two
# signs look alike (740 vs 151: 0.957 with edges, 0.380 without).
inner = {s: collections.Counter({k: v for k, v in c.items() if not k.endswith(("START", "END"))})
         for s, c in ctx.items()}
def cos0(a, b):
    na = math.sqrt(sum(v * v for v in a.values())); nb = math.sqrt(sum(v * v for v in b.values()))
    return 0.0 if not na or not nb else sum(v * b.get(k, 0) for k, v in a.items()) / (na * nb)

pairs = []
for a, b in itertools.combinations(sorted(ctx, key=int), 2):
    pairs.append(dict(sign_a=a, sign_b=b, freq_a=freq[a], freq_b=freq[b],
                      context_similarity=round(cos(ctx[a], ctx[b]), 4),
                      similarity_without_edges=round(cos0(inner[a], inner[b]), 4),
                      times_adjacent=adj[frozenset((a, b))]))
pairs.sort(key=lambda r: -r["context_similarity"])
with open(f"{out}/variant_candidates.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(pairs[0])); w.writeheader(); w.writerows(pairs)

sims = sorted(p["context_similarity"] for p in pairs)
summary = dict(
    texts=len(texts), tokens=sum(freq.values()), sign_types=len(freq),
    signs_seen_once=sum(1 for v in freq.values() if v == 1),
    signs_with_10_or_more=len(ctx),
    pairs_compared=len(pairs),
    reading_order_reversed=REVERSE,
    tokens_from_signs_with_10_or_more=round(sum(freq[s] for s in ctx) / sum(freq.values()), 4),
    strongly_opening_signs=[s for s in ctx if pos[s][0] / freq[s] >= 0.7],
    strongly_closing_signs=[s for s in ctx if pos[s][2] / freq[s] >= 0.7],
    strongly_medial_signs=[s for s in ctx if pos[s][1] / freq[s] >= 0.9],
    pair_similarity_median=sims[int(0.5 * (len(sims) - 1))],
    pair_similarity_95th_percentile=sims[int(0.95 * (len(sims) - 1))],
    pair_similarity_99th_percentile=sims[int(0.99 * (len(sims) - 1))],
)
json.dump(summary, open(f"{out}/summary.json", "w"), indent=2)
print(json.dumps(summary, indent=2))
