# agreement_stats.py: structural and sign-level agreement between two readers' merged CSV
import csv, sys
JAR = {'740','741','742','745'}
def norm(s): return [t.lstrip('0') or '0' for t in s.split('-') if t.strip()] if s else []
for f in sys.argv[1:]:
    rows = list(csv.DictReader(open(f)))
    both = [r for r in rows if r['status'] != 'single']
    n = len(both)
    typ = sum(r['type_A'] == r['type_B'] for r in both) if 'type_A' in rows[0] else None
    sa = [norm(r['signs']) for r in both]; sb = [norm(r['signs_B']) for r in both]
    cnt = sum(len(a) == len(b) for a, b in zip(sa, sb))
    jar = sum(((a[-1] in JAR) if a else False) == ((b[-1] in JAR) if b else False) for a, b in zip(sa, sb))
    same_len = [(a, b) for a, b in zip(sa, sb) if len(a) == len(b)]
    tok = sum(len(a) for a, b in same_len); agree = sum(x == y for a, b in same_len for x, y in zip(a, b))
    print(f, 'rows', len(rows), 'paired', n, 'type_agree', typ, 'count_agree', cnt, 'jar_end_agree', jar,
          'sign_agree_in_equal_len_rows', agree, '/', tok, round(agree / tok, 3) if tok else None,
          'disputed', sum(r['status'] == 'disputed' for r in rows))
