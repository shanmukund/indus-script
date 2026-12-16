"""Step 3q: compare how the Indus script and the Tamil Nadu (Keeladi) graffiti add marks to base signs.

Both label sets use the same mark vocabulary (13 labels). For each system:
  bases_marked        bases with at least one marked form
  bases_2plus         bases with 2 or more different marks
  fill                among bases_2plus: (sum of different marks per base) / (bases_2plus x marks in use)
  top_mark_coverage   share of marked bases that carry the single most widespread mark
  jaccard, p          mean overlap of mark sets between bases (bases with >= 2 marked forms),
                      against marks shuffled across all marked pairs (10,000 shuffles); a high
                      overlap with small p means the same marks recur systematically, as vowel signs do
  usage               share of occurrences that are marked forms (Indus: corpus tokens of non-numeral
                      signs; graffiti: database occurrence counts of bases and variants)
The graffiti also records where a mark attaches (top, bottom, left, right, inside, several); the
Indus labels do not, so mark+place is reported for the graffiti only.

Usage: python3 -I step3q_compare_marks.py <indus_family_labels.csv> <indus_corpus.csv>
                                          <graffiti_variant_labels.csv> <graffiti_index.csv> <out_dir>
"""
import csv, json, os, random, sys
from collections import Counter, defaultdict
from itertools import combinations

IL, IC, GL, GI, OUT = sys.argv[1:6]
os.makedirs(OUT, exist_ok=True)
N_PERM = 10000
STROKE = {'tick_inside', 'ticks_inside', 'tick_outside', 'ticks_around', 'cap', 'crossing', 'inner_bar', 'loop'}


def stats(pairs, occ, base_occ_total, label, seed):
    """pairs: list of (base, mark, occurrences of the marked form)"""
    rng = random.Random(seed)
    sets = defaultdict(set)
    nform = Counter()
    for b, m, _ in pairs:
        sets[b].add(m)
        nform[b] += 1
    marks = sorted({m for _, m, _ in pairs})
    two = [b for b in sets if len(sets[b]) >= 2]
    fill = sum(len(sets[b]) for b in two) / (len(two) * len(marks)) if two else None
    cover = Counter(m for b in sets for m in sets[b])
    top_m, top_n = cover.most_common(1)[0]

    def mj(assign):
        S = defaultdict(set)
        n = Counter()
        for b, m in assign:
            S[b].add(m)
            n[b] += 1
        keys = [b for b in S if n[b] >= 2]
        v = [len(S[a] & S[c]) / len(S[a] | S[c]) for a, c in combinations(keys, 2)]
        return sum(v) / len(v) if v else 0.0
    assign = [(b, m) for b, m, _ in pairs]
    obs = mj(assign)
    ms = [m for _, m in assign]
    ge, tot = 0, 0.0
    for _ in range(N_PERM):
        rng.shuffle(ms)
        x = mj([(b, m) for (b, _), m in zip(assign, ms)])
        tot += x
        ge += x >= obs
    marked_occ = sum(o for _, _, o in pairs)
    return dict(system=label, marked_pairs=len(pairs), bases_marked=len(sets), bases_2plus=len(two),
                marks_in_use=len(marks), fill=round(fill, 3) if fill else None,
                top_mark=top_m, top_mark_coverage=round(top_n / len(sets), 3),
                mark_coverage={m: round(c / len(sets), 3) for m, c in cover.most_common()},
                jaccard=round(obs, 3), jaccard_null_mean=round(tot / N_PERM, 3),
                p_systematic=round((ge + 1) / (N_PERM + 1), 4),
                usage_share_marked=round(marked_occ / occ, 3), total_occurrences=occ)


# ---- Indus
freq = Counter()
for r in csv.DictReader(open(IC)):
    for x in r['signs'].split('-'):
        if x.isdigit() and x not in ('000', '999') and int(x) > 60:
            freq[int(x)] += 1
ipairs = {}
for r in csv.DictReader(open(IL)):
    if r['valid'] == 'Y' and r['base'] and int(r['sign']) > 60 and int(r['base']) > 60:
        ipairs[int(r['sign'])] = (int(r['base']), r['mark'])
ind_all = [(b, m, freq.get(s, 0)) for s, (b, m) in ipairs.items()]
ind_stroke = [p for p in ind_all if p[1] in STROKE]
nonnum = sum(freq.values())

# ---- graffiti
gocc = 0
for r in csv.DictReader(open(GI)):
    gocc += int(r['count'])
gl = [r for r in csv.DictReader(open(GL)) if r['valid'] == 'Y' and r['kind'] in ('added_mark', 'both')]
COUNTING = {'29', '39'}
gra_all = [(int(r['base']), r['mark'], int(r['count'])) for r in gl]
gra_nocount = [(int(r['base']), r['mark'], int(r['count'])) for r in gl if r['base'] not in COUNTING]
gra_stroke = [p for p in gra_all if p[1] in STROKE]
gra_place = [(int(r['base']), r['mark'] + '@' + r['place'], int(r['count'])) for r in gl]
gform = [r for r in csv.DictReader(open(GL)) if r['valid'] == 'Y' and r['kind'] == 'form_variant']

res = dict(
    indus_all_marks=stats(ind_all, nonnum, None, 'Indus, all marks', 1),
    indus_stroke_marks=stats(ind_stroke, nonnum, None, 'Indus, small stroke marks', 2),
    graffiti_all_marks=stats(gra_all, gocc, None, 'Graffiti, all marks', 3),
    graffiti_without_counting_bases=stats(gra_nocount, gocc, None, 'Graffiti, without bases 29 and 39 (stroke counts)', 4),
    graffiti_stroke_marks=stats(gra_stroke, gocc, None, 'Graffiti, small stroke marks', 5),
    graffiti_mark_and_place=stats(gra_place, gocc, None, 'Graffiti, mark + attachment place', 6),
    graffiti_form_variants=dict(variants=len(gform), occurrences=sum(int(r['count']) for r in gform)),
    graffiti_place_counts=dict(Counter(r['place'] for r in gl)),
    graffiti_attached=dict(Counter(r['attached'] for r in gl)),
)
json.dump(res, open(os.path.join(OUT, 'compare.json'), 'w'), indent=1)
keys = ['marked_pairs', 'bases_marked', 'bases_2plus', 'marks_in_use', 'fill', 'top_mark', 'top_mark_coverage',
        'jaccard', 'jaccard_null_mean', 'p_systematic', 'usage_share_marked']
with open(os.path.join(OUT, 'compare_table.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['measure'] + [res[k]['system'] for k in res if 'system' in res[k]])
    for k in keys:
        w.writerow([k] + [res[s][k] for s in res if 'system' in res[s]])
print(open(os.path.join(OUT, 'compare_table.csv')).read())
print(json.dumps({k: res[k] for k in ('graffiti_form_variants', 'graffiti_place_counts', 'graffiti_attached')}))
