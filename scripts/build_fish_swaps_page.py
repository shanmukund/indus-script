"""Page: every strict minimal-pair frame for the fish family, drawn in sign images, plus each fish
variant's most frequent neighbours (printed order; texts read right to left).
Usage: python3 -I build_fish_swaps_page.py <strict_220.json> <corpus.csv> <signs_hr_dir> <out.html> <neigh.json>
"""
import base64, csv, io, json, os, sys
from collections import Counter, defaultdict
from PIL import Image
J, COR, SIG, OUT, NEI = sys.argv[1:6]
d = json.load(open(J))
segs = []
for r in csv.DictReader(open(COR)):
    seg = []
    for x in r['signs'].split('-') + ['000']:
        if x.isdigit() and x not in ('000', '999'):
            seg.append(int(x))
        else:
            if len(seg) >= 3:
                segs.append((r['id'], r['site'], tuple(seg)))
            seg = []
fish = sorted({f for fr in d['frames'] for f in fr['fillers']})
frames = []
for fr in d['frames']:
    pat = [None if p == '_' else int(p) for p in fr['frame'].split('-')]
    hits = defaultdict(list)
    for lid, site, t in segs:
        if len(t) != len(pat):
            continue
        k = pat.index(None)
        if all(a == b for i, (a, b) in enumerate(zip(pat, t)) if i != k) and t[k] in fr['fillers']:
            hits[t[k]].append(f'{lid} ({site})')
    frames.append(dict(pat=pat, fill=[dict(s=f, ids=hits[f]) for f in fr['fillers']]))
left, right, tok = defaultdict(Counter), defaultdict(Counter), Counter()
for _, _, t in segs:
    for i, x in enumerate(t):
        if x in fish:
            tok[x] += 1
            if i > 0: left[x][t[i - 1]] += 1
            if i < len(t) - 1: right[x][t[i + 1]] += 1
nei = {f: dict(tokens=tok[f], left=left[f].most_common(5), right=right[f].most_common(5)) for f in fish}
json.dump(nei, open(NEI, 'w'), indent=1)
need = {x for fr in frames for x in fr['pat'] if x} | set(fish) | {x for v in nei.values() for k in ('left', 'right') for x, _ in v[k]}
imgs = {}
for n in need:
    p = os.path.join(SIG, 'sign_%03d.png' % n)
    if os.path.exists(p):
        im = Image.open(p).convert('L'); h = 60
        im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, 'PNG'); imgs[n] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fish_swaps_template.html')).read()
html = tpl.replace('__FRAMES__', json.dumps(frames)).replace('__NEI__', json.dumps(nei)).replace('__IMGS__', json.dumps(imgs))
html = html.replace('{{frames}}', str(len(frames))).replace('{{null}}', str(d['null_mean']))
open(OUT, 'w').write(html)
print(len(frames), 'frames;', len(fish), 'fish variants;', len(imgs), 'images')
