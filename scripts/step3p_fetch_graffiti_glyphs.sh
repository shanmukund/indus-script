#!/bin/bash
# Step 3p: index the 42 graffiti base signs and their variants from the concordance files and
# download each glyph image (the database keys images by the concordance image id, s1).
# Usage: bash step3p_fetch_graffiti_glyphs.sh <repo_root>
set -e
cd "$1"
python3 -I - <<'PY'
import json, glob, csv
rows = []
for f in sorted(glob.glob('data/tn_graffiti_raw/conc_*.json')):
    for r in json.load(open(f))['unique_response']:
        if r['type'] in ('Base', 'Variant'):
            rows.append(dict(sn=r['sn'], base=r['base'], type=r['type'], img=r['s1'], count=r['occurrence_count']))
w = csv.DictWriter(open('data/tn_graffiti_raw/base_variant_index.csv', 'w', newline=''), list(rows[0]))
w.writeheader(); w.writerows(rows)
print(len(rows))
PY
mkdir -p data/tn_graffiti_img
python3 -I -c "import csv;print('\n'.join(sorted({r['img'] for r in csv.DictReader(open('data/tn_graffiti_raw/base_variant_index.csv'))})))" | while read i; do
  [ -s "data/tn_graffiti_img/$i.png" ] || curl -s -f -o "data/tn_graffiti_img/$i.png" --max-time 20 "https://graffiti-signs.s3.us-east-1.amazonaws.com/bv-signs/$i.png"
done
ls data/tn_graffiti_img | wc -l
