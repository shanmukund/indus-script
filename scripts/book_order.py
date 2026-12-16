"""Read the printed ID of every text line on pages 101-453 (tesseract on the ID cell) and compare
with the corpus order. Writes book_order.csv: page, slot, ocr_id, and for each page whether the
corpus order matches the printed order, is a reordering of it, or differs in content.

Usage: python3 -I book_order.py <corpus.csv> <out_dir> [first_page last_page]
Needs scripts/signcheck/signcheck.py (page_slots) and tesseract.
"""
import csv, json, os, re, subprocess, sys
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'signcheck'))
import signcheck as sc
import cv2
from PIL import Image

corpus, out = sys.argv[1], sys.argv[2]
p0, p1 = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (101, 453)
os.makedirs(out, exist_ok=True)
man = json.load(open(sc.MANIFEST))
R = [r for r in csv.DictReader(open(corpus)) if p0 <= int(r['book_page']) <= p1]
bypage = {}
for r in R:
    bypage.setdefault(int(r['book_page']), []).append(r['id'])

tmp = os.path.join(out, 'ocr.png')
slots_out, pages_out = [], []
for p in range(p0, p1 + 1):
    if p not in bypage:
        continue
    try:
        slots, _ = sc.page_slots(p, man)
    except Exception as e:
        pages_out.append(dict(page=p, status='slots_failed', n_corpus=len(bypage[p]), n_slots=0, note=str(e)[:80]))
        continue
    ids = []
    for k, s in enumerate(slots):
        im = s['im']; y0 = s['rowy0']
        reg = im[max(0, y0 - 2):min(im.shape[0], y0 + 60), :s['tl']]
        Image.fromarray(cv2.resize(reg, (reg.shape[1] * 3, reg.shape[0] * 3))).save(tmp)
        t = subprocess.run(['tesseract', tmp, 'stdout', '--psm', '6'], capture_output=True, text=True).stdout
        m = re.search(r'\b(\d{1,5})\b', t)
        ids.append(m.group(1) if m else '')
        slots_out.append(dict(page=p, slot=k + 1, ocr_id=ids[-1]))
    cor = bypage[p]
    if ids == cor:
        st = 'same_order'
    elif Counter(ids) == Counter(cor):
        st = 'reordered'
    else:
        st = 'differs'
    miss = sorted((Counter(cor) - Counter(ids)).elements())
    extra = sorted((Counter(ids) - Counter(cor)).elements())
    pages_out.append(dict(page=p, status=st, n_corpus=len(cor), n_slots=len(ids),
                          note='corpus_not_ocr=%s ocr_not_corpus=%s' % ('|'.join(miss), '|'.join(extra))))
    print(p, st, len(cor), len(ids), flush=True)

with open(os.path.join(out, 'book_order_slots.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, ['page', 'slot', 'ocr_id']); w.writeheader(); w.writerows(slots_out)
with open(os.path.join(out, 'book_order_pages.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, ['page', 'status', 'n_corpus', 'n_slots', 'note']); w.writeheader(); w.writerows(pages_out)
print(Counter(x['status'] for x in pages_out))
