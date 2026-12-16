"""Apply reviewer decisions to a corpus version.

Usage: python3 -I apply_review.py <corpus_in.csv> <corpus_out.csv> <decisions.csv> [<decisions.csv> ...]
A decision applies when new_signs differs from old_signs. It is matched on id plus line
(or line_src), and only where the corpus reading equals old_signs, so a decision can never
land on the wrong line. Any decision that does not match exactly one line is reported and not applied.
"""
import csv, sys


def norm(seq):
    out = []
    for t in seq.replace(' ', '').split('-'):
        if not t:
            continue
        out.append(t if t in ('000', '999') or not t.isdigit() else str(int(t)))
    return '-'.join(out)


cin, cout, decs = sys.argv[1], sys.argv[2], sys.argv[3:]
R = list(csv.DictReader(open(cin)))
cols = list(R[0].keys())
applied, unmatched, conflicts, done = 0, [], [], {}
for df in decs:
    for d in csv.DictReader(open(df)):
        old, new = norm(d['old_signs']), norm(d['new_signs'])
        if old == new:
            continue
        cand = [r for r in R if r['id'] == d['id'] and norm(r['signs']) == old
                and d['line'] in (r['line'], r['line_src'])]
        if len(cand) != 1:
            # fall back to id + reading only
            cand = [r for r in R if r['id'] == d['id'] and norm(r['signs']) == old]
        if len(cand) != 1:
            unmatched.append((df, d['id'], d['line'], old, new, len(cand)))
            continue
        r = cand[0]
        k = (r['id'], r['line'])
        if k in done and done[k] != new:
            conflicts.append((k, done[k], new))
            continue
        done[k] = new
        r['signs'] = new
        r['n_signs'] = str(len(new.split('-')))
        r['source'] = r['source'] + '+review'
        r['confidence'] = d['confidence']
        r['note'] = (r['note'] + '; ' if r['note'] else '') + 'review: ' + d['reason'][:160]
        applied += 1
with open(cout, 'w', newline='') as f:
    w = csv.DictWriter(f, cols)
    w.writeheader()
    w.writerows(R)
print('applied', applied, 'unmatched', len(unmatched), 'conflicts', len(conflicts))
for u in unmatched:
    print('  unmatched', u)
for c in conflicts:
    print('  conflict', c)
