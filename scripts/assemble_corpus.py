"""Assemble the settled Fuls corpus (pages 28-453) from the transcription files.

Rule per block:
  - final_<block>.csv exists (pages 28-176, full sharp-chart verify pass): use signs_final.
  - otherwise (pages 177-453): agreed rows use the readers' shared reading;
    disputed rows use the adjudicator's final_signs (adj_<block>.csv, keyed on
    id + n-th occurrence of that id in the merged file).
Then the 617 sweep (sweep617_result.csv) replaces 615-615 with 617 on the rows it confirmed.
Sign tokens are normalised: leading zeros dropped, except 000 (eroded) and 999 (gap).

Usage: python3 -I assemble_corpus.py <transcribe_dir> <out_csv> [<signcheck_input_dir>]
The optional third argument writes the result as one cmp_final_merged.csv (status agreed,
signs = final reading) so signcheck.py can score the settled readings.
"""
import csv, glob, os, re, sys

TR, OUT = sys.argv[1], sys.argv[2]
SC = sys.argv[3] if len(sys.argv) > 3 else None
META = ['site', 'region', 'cisi', 'type', 'dir', 'cpl', 'symbol', 'cult']


def norm(seq):
    out = []
    for t in seq.replace(' ', '').split('-'):
        if t == '':
            continue
        if t in ('000', '999'):
            out.append(t)
        elif t.isdigit():
            out.append(str(int(t)))
        else:
            out.append(t)
    return '-'.join(out)


def blocks():
    for f in glob.glob(os.path.join(TR, 'cmp_*_merged.csv')):
        b = os.path.basename(f)[4:-len('_merged.csv')]
        yield int(b.split('_')[0]), b


rows, problems = [], []
for _, b in sorted(blocks()):
    merged = list(csv.DictReader(open(os.path.join(TR, f'cmp_{b}_merged.csv'))))
    fin = os.path.join(TR, f'final_{b}.csv')
    adjf = os.path.join(TR, f'adj_{b}.csv')
    # compare_readers sorts by ID; restore the printed order from reader A's file
    af = os.path.join(TR, f'A_{b}.csv')
    if os.path.exists(af):
        pos, occ = {}, {}
        for i, a in enumerate(csv.DictReader(open(af))):
            occ[a['id']] = occ.get(a['id'], 0) + 1
            pos[(a['id'], occ[a['id']])] = i
        # rows only reader B has: place them right after the row B lists before them
        bpos = {}
        bf = os.path.join(TR, f'B_{b}.csv')
        if os.path.exists(bf):
            bo, prev = {}, None
            for x in csv.DictReader(open(bf)):
                bo[x['id']] = bo.get(x['id'], 0) + 1
                k = (x['id'], bo[x['id']])
                if k not in pos:
                    bpos[k] = (pos[prev] + 0.5) if prev in pos else -0.5
                prev = k
        occ, keyed = {}, []
        for m in merged:
            occ[m['id']] = occ.get(m['id'], 0) + 1
            k = (m['id'], occ[m['id']])
            keyed.append((pos.get(k, bpos.get(k, 10**6 + len(keyed))), m))
        if any(k >= 10**6 for k, _ in keyed):
            problems.append(f'{b}: some merged rows not found in reader A or B file')
        perm = [i for i, _ in sorted(enumerate(keyed), key=lambda x: x[1][0])]
        merged = [merged[i] for i in perm]
    else:
        perm = list(range(len(merged)))
    if os.path.exists(fin):
        F = list(csv.DictReader(open(fin)))
        if len(F) == len(perm):
            F = [F[i] for i in perm]
        if len(F) != len(merged):
            problems.append(f'{b}: final has {len(F)} rows, merged {len(merged)}')
        for m, f in zip(merged, F):
            if (m['id'], m['line']) != (f['id'], f['line']):
                problems.append(f'{b}: row order mismatch at id {m["id"]}')
            rows.append(dict(block=b, book_page=f['book_page'], id=f['id'], line=f['line'],
                             **{k: f[k] for k in META}, signs=f['signs_final'],
                             source='verify', confidence=f['confidence'], note=f['note']))
        continue
    adj = {}
    if os.path.exists(adjf):
        for a in csv.DictReader(open(adjf)):
            adj[(a['id'], a['line_index'])] = a
    seen = {}
    for m in merged:
        seen[m['id']] = seen.get(m['id'], 0) + 1
        k = (m['id'], str(seen[m['id']]))
        if m['status'] == 'agreed':
            s, src, conf, note = m['signs'], 'agreed', 'high', ''
        else:
            a = adj.get(k)
            if a is None:
                problems.append(f'{b}: disputed id {m["id"]} occurrence {k[1]} has no adjudication')
                s, src, conf, note = m['signs'], 'UNSETTLED', 'low', 'no adjudication'
            else:
                s, src, conf, note = a['final_signs'], 'adjudicated', a['confidence'], a['note']
        rows.append(dict(block=b, book_page=m['book_page'], id=m['id'], line=m['line'],
                         **{kk: m[kk] for kk in META}, signs=s, source=src,
                         confidence=conf, note=note))

# page 111 was read twice (old crop in block 101_116 if present, new images in 111_111): keep 111_111
rows = [r for r in rows if not (r['book_page'] == '111' and r['block'] != '111_111')]

# 617 sweep
sweep = {}
sp = os.path.join(TR, 'sweep617_result.csv')
if os.path.exists(sp):
    for s in csv.DictReader(open(sp)):
        if s['new_signs'] != s['old_signs']:
            sweep[(s['id'], s['line'])] = s
applied = 0
for r in rows:
    if (r['id'], r['line']) in sweep and '615-615' in norm(r['signs']):
        r['signs'] = norm(r['signs']).replace('615-615', '617')
        r['note'] = (r['note'] + '; ' if r['note'] else '') + '617 sweep'
        applied += 1
for r in rows:
    r['site'] = re.sub(r'^\d+\.\d+\s+', '', r['site'].strip())
    r['region'] = r['region'].strip()
    r['signs'] = norm(r['signs'])
    r['n_signs'] = len(r['signs'].split('-')) if r['signs'] else 0

rows.sort(key=lambda r: (int(r['book_page']), r['block']))
# number lines in book order within each ID (readers sometimes gave every table row of a
# multi-row entry line 1); keep the readers' number in line_src
occ = {}
for r in rows:
    occ[r['id']] = occ.get(r['id'], 0) + 1
    r['line_src'], r['line'] = r['line'], str(occ[r['id']])
cols = ['book_page', 'site', 'region', 'id', 'line', 'line_src'] + META[2:] + ['signs', 'n_signs', 'source',
                                                                   'confidence', 'note', 'block']
with open(OUT, 'w', newline='') as f:
    w = csv.DictWriter(f, cols, extrasaction='ignore')
    w.writeheader()
    w.writerows(rows)

if SC:
    os.makedirs(SC, exist_ok=True)
    mc = ['book_page', 'site', 'region', 'id', 'line'] + META[2:] + ['signs', 'status', 'differs',
                                                                    'signs_B', 'uncertain_A', 'uncertain_B']
    with open(os.path.join(SC, 'cmp_final_merged.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, mc, extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, status='agreed', differs='', signs_B='', uncertain_A='', uncertain_B=''))

ids = {}
for r in rows:
    ids.setdefault(r['id'], set()).add(r['book_page'])
print('rows', len(rows), 'distinct ids', len(ids), 'pages',
      len({r['book_page'] for r in rows}), '617 sweep applied', applied)
print('by source', {s: sum(r['source'] == s for r in rows) for s in
                    ('verify', 'agreed', 'adjudicated', 'UNSETTLED')})
print('problems', len(problems))
for p in problems[:40]:
    print('  ', p)
