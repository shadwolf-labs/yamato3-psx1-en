"""Apply a reviewed block of the pending list: python -X utf8 tools/applyctx.py CTXFILE FIRST LAST "#3=穴 #60=百 ..."
CTXFILE = output of `chartable.py pctx` (its '#N font:glyph' labels fix the order). Entries in FIRST..LAST not
named get the automatic guess."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fonts, chartable
lab = {}
for line in open(sys.argv[1], encoding="utf8"):
    m = re.match(r"#(\d+) (\d+):(\d+)", line)
    if m:
        lab[int(m.group(1))] = (int(m.group(2)), int(m.group(3)))
a, b = int(sys.argv[2]), int(sys.argv[3])
fix = dict((int(x.split("=")[0][1:]), x.split("=", 1)[1]) for x in " ".join(sys.argv[4:]).split())
tab, au = chartable.load(chartable.TABLE), chartable.load(chartable.AUTO)
n = 0
for i in range(a, b + 1):
    if i not in lab:
        continue
    kk = fonts.key(*lab[i])
    if i in fix:
        tab[kk] = fix[i]; n += 1
    elif kk not in tab:
        tab[kk] = au[kk][0]; n += 1
json.dump(tab, open(chartable.TABLE, "w", encoding="utf8"), ensure_ascii=False, indent=0, sort_keys=True)
print(n, "set;", len(tab), "in table")
