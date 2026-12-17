"""Build a self-contained HTML page showing every Indus sign family used in step 3o/3q:
each base sign with the marked forms grouped under it, the mark label, whether the mark touches
the base, and how often each sign occurs in the corpus.
Usage: python3 -I build_family_page.py <family_labels.csv> <corpus.csv> <signs_hr_dir> <out.html>
"""
import base64, csv, io, json, os, sys
from collections import Counter, defaultdict
from PIL import Image

LAB, COR, SIG, OUT = sys.argv[1:5]
MERGES = sys.argv[5] if len(sys.argv) > 5 else None
NEW = sys.argv[6] if len(sys.argv) > 6 else None
BEH = sys.argv[7] if len(sys.argv) > 7 else None
beh = {}
if BEH:
    for r in csv.DictReader(open(BEH)):
        beh[int(r['sign'])] = r['best_pct'] if r['status'] == 'tested' else ''
newset = set()
WORDS = {'tick_inside': 'one tick inside', 'ticks_inside': 'ticks inside', 'tick_outside': 'tick beside',
         'ticks_around': 'ticks around', 'cap': 'cap or roof', 'crossing': 'crossing lines',
         'inner_bar': 'bar inside', 'loop': 'loop or dot', 'branch': 'extra prong or arm',
         'held_object': 'object held', 'enclosure': 'set inside a frame', 'doubled': 'doubled',
         'other': 'other', 'form_variant': 'same sign redrawn', 'fill': 'striped or hatched body',
         'ticks_outside': 'ticks beside', 'fusion': 'fusion of two signs'}
STROKE = {'tick_inside', 'ticks_inside', 'tick_outside', 'ticks_outside', 'ticks_around', 'cap', 'crossing', 'inner_bar', 'loop'}

freq = Counter()
for r in csv.DictReader(open(COR)):
    for x in r['signs'].split('-'):
        if x.isdigit() and x not in ('000', '999'):
            freq[int(x)] += 1
pairs = {}
for r in csv.DictReader(open(LAB)):
    if r['valid'] == 'Y' and r['base'] and int(r['sign']) > 60 and int(r['base']) > 60:
        pairs[int(r['sign'])] = (int(r['base']), r['mark'], r['attached'], r['note'])
if MERGES:
    for r in csv.DictReader(open(MERGES)):
        a, b = int(r['sign']), int(r['base'])
        if a > 60 and b > 60 and a not in pairs:
            pairs[a] = (b, r['mark'], r['attached'], r['note'])
if NEW:
    for r in csv.DictReader(open(NEW)):
        a, b = int(r['sign']), int(r['base'])
        if a > 60 and b > 60 and a not in pairs:
            pairs[a] = (b, r['mark'], r['attached'], r['note'])
            newset.add(a)
def root_of(n):
    seen = set()
    while n in pairs and n not in seen:
        seen.add(n)
        n = pairs[n][0]
    return n
fam = defaultdict(list)
for s, (b, m, a, n) in pairs.items():
    fam[root_of(s)].append(dict(s=s, via=b, m=m, w=WORDS.get(m, m), k='redrawn' if m == 'form_variant' else ('stroke' if m in STROKE else 'compound'), u='unsure' in (n or '').lower(), nw=s in newset, bp=(float(beh[s]) if beh.get(s) else ''), a=a, n=freq.get(s, 0), note=n))
imgs = {}
for n in sorted(set(pairs) | set(fam)):
    p = os.path.join(SIG, 'sign_%03d.png' % n)
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert('L')
    h = 84
    im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'PNG', optimize=False)
    imgs[n] = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
data = []
for b, forms in sorted(fam.items(), key=lambda x: (-len(x[1]), x[0])):
    forms.sort(key=lambda f: (f['via'] != b, f['via'], f['s']))
    data.append(dict(b=b, n=freq.get(b, 0), parent=None, forms=forms))
stats = dict(families=len(data), forms=len(pairs),
             stroke=sum(1 for p in pairs.values() if p[1] in STROKE),
             compound=sum(1 for p in pairs.values() if p[1] not in STROKE and p[1] != 'form_variant'),
             redrawn=sum(1 for p in pairs.values() if p[1] == 'form_variant'),
             unsure=sum(1 for p in pairs.values() if 'unsure' in (p[3] or '').lower()), new=len(newset))
tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'family_page_template.html')).read()
html = tpl.replace('__DATA__', json.dumps(data)).replace('__IMGS__', json.dumps(imgs)).replace('__STATS__', json.dumps(stats))
for k, v in stats.items():
    html = html.replace('{{%s}}' % k, str(v))
open(OUT, 'w').write(html)
print(stats, 'images', len(imgs), 'bytes', len(html))
