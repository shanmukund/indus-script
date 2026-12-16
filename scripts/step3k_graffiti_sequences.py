# step3k_graffiti_sequences.py
# Counts multi-sign sequences in the Tamil Nadu graffiti database (tngraffiti.in,
# API api.tamilknowledgecampus.in/graffiti/), from the concordance of all 42 base signs.
# Input: data/tn_graffiti_raw/conc_<n>.json and sign_<n>.json, n = 1..42.
# A "Composite" record = one distinct sequence form (s1..s6 = image ids in order),
# occurrence_count = number of potsherds carrying it. The same sequence is listed under
# every base sign it contains, so sequences are de-duplicated on the ordered image-id tuple.
import json, glob, os, sys, collections

D = sys.argv[1] if len(sys.argv) > 1 else 'data/tn_graffiti_raw'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'results/step3k'
os.makedirs(OUT, exist_ok=True)

img2code = {}            # image id -> sign code (e.g. 1, 1.12) from single-sign records
seqs = {}                # tuple of image ids -> dict(count, sn list, query signs)
conflicts = []
for n in range(1, 43):
    recs = json.load(open(f'{D}/conc_{n}.json'))['unique_response']
    for r in recs:
        ids = tuple(r[f's{i}'] for i in range(1, 7) if f's{i}' in r and r[f's{i}'] is not None)
        if r['type'] in ('Base', 'Variant') and len(ids) == 1:
            img2code.setdefault(ids[0], r['sn'])
        if len(ids) >= 2:
            e = seqs.setdefault(ids, {'count': r['occurrence_count'], 'sn': [], 'q': set()})
            if e['count'] != r['occurrence_count']:
                conflicts.append((ids, e['count'], r['occurrence_count'], r['sn']))
                e['count'] = max(e['count'], r['occurrence_count'])
            e['sn'].append(r['sn']); e['q'].add(n)

# site counts for composite sn codes, from sign_<n>.json
sn_sites = {}
for n in range(1, 43):
    d = json.load(open(f'{D}/sign_{n}.json'))['data']
    for c in d.get('composites', []):
        sn_sites[c['sign']] = {x['key']: x['value'] for x in c['records'].get('site', [])}

def sites_for(e):
    for sn in e['sn']:
        if sn in sn_sites:
            return sn_sites[sn]
    return None

length_forms = collections.Counter(len(k) for k in seqs)
length_sherds = collections.Counter()
keel_forms = collections.Counter(); keel_sherds = collections.Counter()
missing_site = 0
rows = []
for ids, e in seqs.items():
    L = len(ids); length_sherds[L] += e['count']
    s = sites_for(e)
    if s is None:
        missing_site += 1; k = None
    else:
        k = s.get('Keeladi', 0)
        if k: keel_forms[L] += 1; keel_sherds[L] += k
    rows.append({'signs': [img2code.get(i, f'img{i}') for i in ids], 'image_ids': list(ids),
                 'sherds': e['count'], 'keeladi_sherds': k, 'sites': s, 'listed_as': e['sn']})

def bucket(c):
    b = collections.Counter()
    for L, v in c.items(): b['2' if L == 2 else '3' if L == 3 else '4+'] += v
    return dict(b)

summary = {
    'distinct_sequence_forms': len(seqs),
    'forms_by_length': dict(sorted(length_forms.items())),
    'sherds_by_length': dict(sorted(length_sherds.items())),
    'sherds_bucketed': bucket(length_sherds),
    'keeladi_forms_by_length': dict(sorted(keel_forms.items())),
    'keeladi_sherds_by_length': dict(sorted(keel_sherds.items())),
    'keeladi_sherds_bucketed': bucket(keel_sherds),
    'unmapped_image_ids': sorted({i for k in seqs for i in k if i not in img2code}),
    'count_conflicts': len(conflicts),
    'forms_without_site_data': missing_site,
}
json.dump(summary, open(f'{OUT}/summary.json', 'w'), indent=1)
json.dump(sorted(rows, key=lambda r: (-len(r['image_ids']), -r['sherds'])), open(f'{OUT}/sequences.json', 'w'), indent=1)
print(json.dumps(summary, indent=1))
