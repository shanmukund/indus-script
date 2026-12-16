"""Step 3o: does the Indus script mark signs the way Tamil marks syllables?

Shan's model: plain base signs ~ mei (consonants); small added marks ~ vowel signs, so
base + mark ~ uyirmei (consonant + vowel); some unmarked stand-alone signs ~ uyir (vowels).

Inputs: family_labels.csv (checked base+mark pairs), corpus v3 (settled readings).
Reading order: the book prints every text for right-to-left reading and we transcribe left to
right as printed, so a text STARTS with its last token and ENDS with its first token. (The jar
740, known to close texts, sits at the printed left: it is the first printed token in 24.5% of lines and the last in 3.3%.)

Mark classes
  stroke marks (diacritic-like): tick_inside ticks_inside tick_outside ticks_around cap crossing
                                 inner_bar loop
  compound (whole-element) marks: branch held_object enclosure doubled other
Numeral signs (1-60, stroke counts) are left out of the families.

A. Grid: base x stroke mark, filled with corpus counts. Tamil's uyirmei chart is 18 x 12, fully filled.
B. Systematic marks: do bases share the same set of marks more than chance?
   Statistic = mean Jaccard overlap of mark sets over bases with >= 2 stroke-marked forms.
   Null = mark labels shuffled across all stroke-marked pairs (each base keeps its number of
   marked forms), 10,000 times.
C. Usage: share of corpus tokens that are stroke-marked forms. (In Tamil prose, consonant+vowel
   letters are most of the letters.)
D. Same slot: for each base/marked pair with >= 10 tokens each, compare where they sit (start,
   middle, end of a line) and which signs stand next to them, against base paired with a random
   unrelated sign of similar frequency (1,000 draws each).
E. Uyir-like signs: signs with >= 10 tokens that are never part of any family. Is their share of
   text-start positions higher than for family signs? Null = class labels shuffled over signs.

Usage: python3 -I step3o_mark_grid_tests.py <family_labels.csv> <corpus.csv> <out_dir>
"""
import csv, json, os, random, sys
from collections import Counter, defaultdict
from itertools import combinations
import math

LAB, COR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
rng = random.Random(1)
N_PERM = 10000
STROKE = {'tick_inside', 'ticks_inside', 'tick_outside', 'ticks_around', 'cap', 'crossing', 'inner_bar', 'loop'}
COMPOUND = {'branch', 'held_object', 'enclosure', 'doubled', 'other'}


def isnum(s):
    return s <= 60


# ---- families
pairs = {}
for r in csv.DictReader(open(LAB)):
    if r['valid'] != 'Y' or not r['base']:
        continue
    s, b = int(r['sign']), int(r['base'])
    if isnum(s) or isnum(b):
        continue
    pairs[s] = (b, r['mark'])          # one base per sign; later rows (corrected) override
fam_signs = set(pairs) | {b for b, _ in pairs.values()}

# ---- corpus
lines = []
for r in csv.DictReader(open(COR)):
    t = [int(x) for x in r['signs'].split('-') if x not in ('', '000', '999') and x.isdigit()]
    if t:
        lines.append(t)
freq = Counter(x for t in lines for x in t)
total = sum(freq.values())
res = {'lines': len(lines), 'tokens': total, 'family_pairs': len(pairs)}

# ---- A grid
stroke_pairs = {s: (b, m) for s, (b, m) in pairs.items() if m in STROKE}
grid = defaultdict(dict)
for s, (b, m) in stroke_pairs.items():
    grid[b][m] = grid[b].get(m, 0) + freq.get(s, 0)
marks_order = sorted(STROKE)
bases = sorted(grid, key=lambda b: -sum(grid[b].values()))
with open(os.path.join(OUT, 'grid.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['base', 'base_count'] + marks_order + ['marked_forms'])
    for b in bases:
        w.writerow([b, freq.get(b, 0)] + [grid[b].get(m, '') for m in marks_order] + [len(grid[b])])
multi = [b for b in bases if len(grid[b]) >= 2]
cells = len(multi) * len(marks_order)
filled = sum(len(grid[b]) for b in multi)
res['A_grid'] = dict(bases_with_stroke_marks=len(bases), bases_with_2plus=len(multi),
                     fill_among_2plus=round(filled / cells, 3) if cells else None,
                     bases_per_mark={m: sum(1 for b in grid if m in grid[b]) for m in marks_order},
                     tamil_reference='18 consonants x 12 vowel marks, fill 1.0')

# ---- B systematic marks
def mean_jacc(assign):
    sets = defaultdict(set)
    for b, m in assign:
        sets[b].add(m)
    S = [v for v in sets.values() if len(v) >= 1]
    keys = [b for b in sets if sum(1 for bb, _ in assign if bb == b) >= 2]
    vals = [len(sets[a] & sets[c]) / len(sets[a] | sets[c]) for a, c in combinations(keys, 2)]
    return sum(vals) / len(vals) if vals else 0.0


assign = [(b, m) for s, (b, m) in stroke_pairs.items()]
obs = mean_jacc(assign)
ms = [m for _, m in assign]
ge = 0
for _ in range(N_PERM):
    rng.shuffle(ms)
    if mean_jacc([(b, m) for (b, _), m in zip(assign, ms)]) >= obs:
        ge += 1
res['B_systematic'] = dict(observed_mean_jaccard=round(obs, 3), p_value=round((ge + 1) / (N_PERM + 1), 4),
                           n_marked_pairs=len(assign))

# ---- C usage
marked_tok = sum(freq.get(s, 0) for s in stroke_pairs)
comp_tok = sum(freq.get(s, 0) for s, (b, m) in pairs.items() if m in COMPOUND)
base_tok = sum(freq.get(b, 0) for b in {b for b, _ in stroke_pairs.values()})
nonnum = sum(c for x, c in freq.items() if not isnum(x))
res['C_usage'] = dict(share_stroke_marked=round(marked_tok / nonnum, 3), share_compound_marked=round(comp_tok / nonnum, 3),
                      share_bases_of_stroke_marks=round(base_tok / nonnum, 3), non_numeral_tokens=nonnum)

# ---- position and neighbour profiles
pos = defaultdict(lambda: [0, 0, 0])      # start, middle, end  (start = last printed token)
nb = defaultdict(Counter)
for t in lines:
    n = len(t)
    for i, x in enumerate(t):
        if n == 1:
            continue
        k = 0 if i == n - 1 else (2 if i == 0 else 1)
        pos[x][k] += 1
        if i > 0:
            nb[x]['L%d' % t[i - 1]] += 1
        if i < n - 1:
            nb[x]['R%d' % t[i + 1]] += 1


def jsd(p, q):
    sp, sq = sum(p), sum(q)
    p = [a / sp for a in p]
    q = [a / sq for a in q]
    m = [(a + b) / 2 for a, b in zip(p, q)]
    kl = lambda u, v: sum(a * math.log2(a / b) for a, b in zip(u, v) if a > 0)
    return (kl(p, m) + kl(q, m)) / 2


def cos(a, b):
    k = set(a) | set(b)
    num = sum(a[x] * b[x] for x in k)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


elig = [x for x in freq if sum(pos[x]) >= 10 and not isnum(x)]
rows_d = []
for s, (b, m) in pairs.items():
    if sum(pos[s]) < 10 or sum(pos[b]) < 10:
        continue
    o_j, o_c = jsd(pos[s], pos[b]), cos(nb[s], nb[b])
    pool = [x for x in elig if x not in fam_signs and 0.5 <= freq[x] / freq[s] <= 2.0]
    if len(pool) < 5:
        continue
    nj = nc = 0
    for _ in range(1000):
        x = rng.choice(pool)
        nj += jsd(pos[x], pos[b]) <= o_j
        nc += cos(nb[x], nb[b]) >= o_c
    rows_d.append(dict(sign=s, base=b, mark=m, kind='stroke' if m in STROKE else 'compound', n_sign=freq[s], n_base=freq[b],
                       pos_jsd=round(o_j, 3), pos_closer_than_random=round(1 - nj / 1000, 3),
                       nb_cos=round(o_c, 3), nb_closer_than_random=round(1 - nc / 1000, 3)))
with open(os.path.join(OUT, 'same_slot.csv'), 'w', newline='') as f:
    if rows_d:
        w = csv.DictWriter(f, list(rows_d[0]))
        w.writeheader()
        w.writerows(rows_d)
for kind in ('stroke', 'compound'):
    R = [r for r in rows_d if r['kind'] == kind]
    if R:
        res['D_same_slot_' + kind] = dict(
            pairs=len(R),
            mean_share_of_random_signs_further_in_position=round(sum(r['pos_closer_than_random'] for r in R) / len(R), 3),
            mean_share_of_random_signs_further_in_neighbours=round(sum(r['nb_closer_than_random'] for r in R) / len(R), 3),
            note='0.5 = no different from a random sign of similar frequency; near 1 = marked form behaves like its base')

# ---- E uyir-like
cls = {x: ('family' if x in fam_signs else 'never') for x in elig}
start_share = {x: pos[x][0] / sum(pos[x]) for x in elig}
def diff(c):
    a = [start_share[x] for x in c if c[x] == 'never']
    b = [start_share[x] for x in c if c[x] == 'family']
    return sum(a) / len(a) - sum(b) / len(b), len(a), len(b)
d_obs, na, nf = diff(cls)
keys = list(cls)
labs = [cls[k] for k in keys]
ge = 0
for _ in range(N_PERM):
    rng.shuffle(labs)
    if diff(dict(zip(keys, labs)))[0] >= d_obs:
        ge += 1
top = sorted([x for x in elig if cls[x] == 'never'], key=lambda x: -start_share[x])[:15]
res['E_uyir_like'] = dict(never_marked_signs=na, family_signs=nf, mean_start_share_never_minus_family=round(d_obs, 3),
                          p_value=round((ge + 1) / (N_PERM + 1), 4),
                          top_never_marked_by_start_share=[(x, freq[x], round(start_share[x], 2)) for x in top])
# check of the reading-direction assumption
res['direction_check'] = dict(jar740_share_first_printed=round(sum(1 for t in lines if t[0] == 740) / len(lines), 3),
                              jar740_share_last_printed=round(sum(1 for t in lines if t[-1] == 740) / len(lines), 3))
json.dump(res, open(os.path.join(OUT, 'summary.json'), 'w'), indent=1)
print(json.dumps(res, indent=1))
