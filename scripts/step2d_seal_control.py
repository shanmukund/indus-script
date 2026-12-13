"""Step 2d: text-level control. Mesopotamian seal legends (2600-1900 BCE) run
through the same statistics as the Indus texts (steps 2a-2c).

Source: CDLI (Cuneiform Digital Library Initiative) bulk data, github.com/cdli-gh/data
(August 2022 dump): cdliatf_unblocked.atf (SHA-256 2896ec25...d836) and cdli_cat.csv
(SHA-256 2e3232f7...d09c). Selection: object_type containing "seal" (not "sealing"),
period ED IIIa through Early Old Babylonian. Each seal's full legend (all lines, in
reading order) is one sequence of sign readings. Texts with any damage or unread
sign are dropped, duplicates removed, length 2-13 kept, then sampled to match the
Indus length distribution, as in step 2c.

Caveat: tokens are sign READINGS (e.g. lugal, dumu), not sign forms; one cuneiform
sign with several readings counts as several types.
Usage: python3 step2d_seal_control.py <atf> <catalogue csv> <indus csv> <out dir>
"""
import csv, re, sys, json, random, statistics, collections, math
atf, cat, indus_csv, out = sys.argv[1:5]
csv.field_size_limit(10**9)
KEEP = ('ED IIIa', 'ED IIIb', 'Old Akkadian', 'Lagash II', 'Ur III', 'Early Old Babylonian')
ids = {}
for r in csv.DictReader(open(cat, encoding='utf-8', errors='replace')):
    ot = r['object_type'].lower()
    if 'seal' in ot and ot != 'sealing' and r['period'].startswith(KEEP):
        ids['P' + r['id_text'].zfill(6)] = r['period'].split(' (')[0]

texts, cur, cur_id, bad = {}, [], None, False
def flush():
    if cur_id in ids and cur and not bad: texts[cur_id] = cur[:]
for line in open(atf, encoding='utf-8', errors='replace'):
    line = line.rstrip('\n')
    if line.startswith('&P'):
        flush(); cur_id = line[1:8]; cur = []; bad = False; continue
    if cur_id not in ids: continue
    m = re.match(r"^\d+'?\.\s+(.*)$", line)
    if not m: continue
    s = m.group(1)
    if re.search(r'\[|\]|\.\.\.|\bx\b|\$|<', s): bad = True; continue
    s = re.sub(r'[#!?*⸢⸣_]', ' ', s).lower()
    s = re.sub(r'\{([^}]*)\}', r' \1 ', s)              # determinatives as their own sign
    toks = [t for t in re.split(r'[\s\-.:+]+', s) if t and t != '_']
    cur += toks
flush()

seals = [list(t) for t in dict.fromkeys(tuple(t) for t in texts.values() if 2 <= len(t) <= 13)]
indus = [[c.strip() for c in r if c.strip()][::-1] for r in csv.reader(open(indus_csv))]
indus = [t for t in indus if 2 <= len(t) <= 13]

rng = random.Random(13)
def positional_share(seqs):
    f = collections.Counter(); p = collections.defaultdict(lambda: [0, 0, 0])
    for t in seqs:
        for i, s in enumerate(t):
            f[s] += 1; p[s][0 if i == 0 else 2 if i == len(t) - 1 else 1] += 1
    common = [s for s, n in f.items() if n >= 10]
    return sum(1 for s in common if p[s][0]/f[s] >= .7 or p[s][2]/f[s] >= .7 or p[s][1]/f[s] >= .9) / len(common)
def cond_H(prev, end):
    j = collections.Counter(zip(prev, end)); pc = collections.Counter(prev); n = len(end)
    return -sum(c/n * math.log2(c/pc[a]) for (a, _), c in j.items())
def alternating(prev, end):
    d = collections.defaultdict(set)
    for a, b in zip(prev, end): d[a].add(b)
    return sum(1 for v in d.values() if len(v) >= 2)
def metrics(seqs):
    prev = [t[-2] for t in seqs]; end = [t[-1] for t in seqs]
    hs = []; al = []
    for _ in range(30): e = end[:]; rng.shuffle(e); hs.append(cond_H(prev, e))
    for _ in range(100): e = end[:]; rng.shuffle(e); al.append(alternating(prev, e))
    top = collections.Counter(end).most_common(1)[0]
    return dict(positional_share=positional_share(seqs), closing_lock=cond_H(prev, end)/statistics.mean(hs),
                alternation_ratio=alternating(prev, end)/statistics.median(al),
                commonest_closing_share=top[1]/len(seqs))

target = collections.Counter(len(t) for t in indus)
pool = collections.defaultdict(list)
for t in seals: pool[len(t)].append(t)
runs = []
for _ in range(10):
    smp = []
    for L, k in target.items(): smp += rng.sample(pool[L], min(k, len(pool[L])))
    runs.append(metrics(smp))
res = {"Indus texts": {k: round(v, 3) for k, v in metrics(indus).items()} | {"n": len(indus)},
       "Mesopotamian seal legends": {k: round(statistics.mean(r[k] for r in runs), 3) for k in runs[0]}
       | {k + "_sd": round(statistics.pstdev(r[k] for r in runs), 3) for k in runs[0]} | {"n": len(smp)},
       "seal_pool": dict(seals_selected=len(ids), complete_texts=len(texts), unique_len_2_13=len(seals),
                         length_counts=dict(sorted(collections.Counter(len(t) for t in seals).items())),
                         by_period=dict(collections.Counter(ids[k] for k in texts)))}
json.dump(res, open(f"{out}/seal_control.json", "w"), indent=2)
with open(f"{out}/seal_examples.txt", "w") as f:
    for t in seals[:40]: f.write(" ".join(t) + "\n")
print(json.dumps(res, indent=2))
