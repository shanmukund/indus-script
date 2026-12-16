import json, csv, re
R = json.load(open('/home/claude/work_sweep617/raw.json'))
out = open('/home/claude/transcribe/sweep617_result.csv', 'w', newline='')
w = csv.writer(out)
w.writerow(['book_page', 'id', 'line', 'old_signs', 'new_signs', 'rows_counted', 'cols_counted', 'corr_615', 'corr_617', 'confidence', 'note'])
counts = {'changed': 0, 'kept': 0, 'not_checked': 0}
for e in R:
    old = e['signs']
    if e.get('status') == 'not_in_manifest':
        w.writerow([e['book_page'], e['id'], e['line'], old, old, '', '', '', '', '',
                    'not checked: page %s is not in manifest_101_453 (no crop image)' % e['book_page']])
        counts['not_checked'] += 1; continue
    # top-most pair in the matching table row, in every page version that shows it
    per = []
    for fd in e['found']:
        if fd['pairs']:
            pr = sorted(fd['pairs'], key=lambda p: p['box'][1])[0]
            per.append((fd['file'].split('/')[-1], pr))
    rows = sorted({(p['g1']['rows'], p['g2']['rows']) for _, p in per})
    cols = sorted({(p['g1']['cols'], p['g2']['cols']) for _, p in per})
    f0, p0 = per[0]
    c615 = (p0['g1']['c615'] + p0['g2']['c615']) / 2
    c617 = (p0['g1']['c617'] + p0['g2']['c617']) / 2
    if e['id'] == '4057':   # right grid's crop is contaminated by the touching hatch block
        c615, c617 = p0['g1']['c615'], p0['g1']['c617']
    assert rows == [(5, 5)] and cols == [(3, 3)], (e['id'], rows, cols)
    new = '|'.join(re.sub(r'(?<![0-9])615-615(?![0-9])', '617', alt) for alt in old.split('|'))
    note = ('both grids 3 cols x 5 rows by eye (7x zoom) and by line count in all %d page views (%s); '
            'per-grid correlation favours 617 half over 615' % (len(per), ','.join(f for f, _ in per)))
    alts = new.split('|')
    if len(alts) > 1 and len(set(alts)) == 1:
        note += '; both alternatives of the unsettled cell are now identical'
    elif len(alts) > 1:
        note += '; cell dispute remains elsewhere in the reading (not part of this check)'
    if e['id'] == '4057':
        note += '; right grid abuts a hatched damage block, grid itself complete; corr values are the left grid only (right grid crop picks up the hatching)'
    if e['id'] == '1063':
        note += '; row 1064 just below has a true single 615 (3x4), used as control'
    conf = 'high'
    w.writerow([e['book_page'], e['id'], e['line'], old, new, '5+5', '3+3', '%.3f' % c615, '%.3f' % c617, conf, note])
    counts['changed' if new != old else 'kept'] += 1
out.close(); print(counts)
