"""One sheet of the Indus base signs with all marks stripped: the root of every family, plus every
chart sign that is in no family (it stands as its own base). Numerals (1-60) are listed apart.
Families = approved family_labels.csv (valid=Y, last row wins) plus the fish merges.
Usage: python3 -I build_base_sheet.py <family_labels.csv> <merges.csv> <corpus.csv> <signs_hr_dir> <out.html>
"""
import base64, csv, glob, io, json, os, re, sys
from collections import Counter
from PIL import Image
LAB, MER, COR, SIG, OUT = sys.argv[1:6]
NEW = sys.argv[6] if len(sys.argv) > 6 else None
freq = Counter()
for r in csv.DictReader(open(COR)):
    for x in r['signs'].split('-'):
        if x.isdigit() and x not in ('000', '999'):
            freq[int(x)] += 1
pairs = {}
for r in csv.DictReader(open(LAB)):
    if r['valid'] == 'Y' and r['base'] and int(r['sign']) > 60 and int(r['base']) > 60:
        pairs[int(r['sign'])] = int(r['base'])
for r in csv.DictReader(open(MER)):
    a, b = int(r['sign']), int(r['base'])
    if a > 60 and b > 60 and a not in pairs:
        pairs[a] = b
if NEW:
    for r in csv.DictReader(open(NEW)):
        a, b = int(r['sign']), int(r['base'])
        if a > 60 and b > 60 and a not in pairs:
            pairs[a] = b
def root(n):
    seen = set()
    while n in pairs and n not in seen:
        seen.add(n); n = pairs[n]
    return n
size = Counter(root(s) for s in pairs)
chart = sorted(int(re.search(r'sign_(\d+)', f).group(1)) for f in glob.glob(os.path.join(SIG, 'sign_*.png')))
used = set(freq)
allsigns = sorted(set(chart) | {x for x in used if x > 60})
roots = sorted(n for n in allsigns if n > 60 and n not in pairs)          # every non-numeral sign that is no one's marked form
numerals = sorted(n for n in set(chart) | used if n <= 60)
def img(n):
    p = os.path.join(SIG, 'sign_%03d.png' % n)
    if not os.path.exists(p):
        return ''
    im = Image.open(p).convert('L'); h = 72
    im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
rows = [dict(s=n, n=freq.get(n, 0), fam=size.get(n, 0), i=img(n)) for n in roots]
nums = [dict(s=n, n=freq.get(n, 0), fam=0, i=img(n)) for n in numerals]
stats = dict(bases=len(rows), withfam=sum(1 for r in rows if r['fam']), alone=sum(1 for r in rows if not r['fam']),
             tokens=sum(r['n'] for r in rows), numerals=len(nums))
tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'base_sheet_template.html')).read()
html = tpl.replace('__ROWS__', json.dumps(rows)).replace('__NUMS__', json.dumps(nums))
for k, v in stats.items():
    html = html.replace('{{%s}}' % k, str(v))
open(OUT, 'w').write(html)
print(stats, len(html))
