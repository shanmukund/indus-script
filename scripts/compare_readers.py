"""Merge two independent transcriptions of Fuls's Corpus of Indus Inscriptions pages.
Rows match on (id, n-th occurrence of that id in file order). Where both readers agree on every field the row is 'agreed';
otherwise it is 'disputed' and the differing fields are listed. Rows only one reader
produced are 'single'. Usage: python3 compare_readers.py A.csv B.csv out_prefix"""
import csv, sys, collections
a_path, b_path, out = sys.argv[1:4]
F = ["book_page","site","region","id","line","cisi","type","dir","cpl","symbol","cult","signs"]
def load(p):
    rows, seen = {}, collections.Counter()
    for r in csv.DictReader(open(p, encoding="utf-8")):
        r = {k: (v or "").strip() for k, v in r.items()}
        r["line"] = r.get("line") or "1"
        r["signs"] = "-".join(s.lstrip("0") or "0" if s not in ("000","999") else s for s in r["signs"].replace("+","").split("-") if s)
        # an ID can fill several table rows (several texts); key on its n-th occurrence
        seen[r["id"]] += 1
        rows[(r["id"], str(seen[r["id"]]))] = r
    return rows
A, B = load(a_path), load(b_path)
merged, stats = [], collections.Counter()
for k in sorted(set(A) | set(B), key=lambda k: (int(k[0]) if k[0].isdigit() else 10**9, k[1])):
    a, b = A.get(k), B.get(k)
    if a and b:
        diff = [f for f in F if f not in ("site","region","book_page","line") and a.get(f,"").lower() != b.get(f,"").lower()]
        status = "agreed" if not diff else "disputed"
        r = dict(a); r.update(status=status, differs=";".join(diff),
                              signs_B=b["signs"], uncertain_A=a.get("uncertain",""), uncertain_B=b.get("uncertain",""))
    else:
        r = dict(a or b); r.update(status="single", differs="only " + ("A" if a else "B"), signs_B="",
                                   uncertain_A=(a or {}).get("uncertain",""), uncertain_B=(b or {}).get("uncertain",""))
    r.pop("uncertain", None); merged.append(r); stats[r["status"]] += 1
cols = F + ["status","differs","signs_B","uncertain_A","uncertain_B"]
with open(out + "_merged.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(merged)
sign_tokens = sum(len(r["signs"].split("-")) for r in merged if r["signs"])
sign_agree = sum(len(r["signs"].split("-")) for r in merged if r["status"] != "single" and "signs" not in r["differs"])
print(dict(stats), "rows", len(merged), "sign tokens (A)", sign_tokens, "tokens in rows whose signs agree", sign_agree)
