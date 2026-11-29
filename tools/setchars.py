"""Set table entries by (font, glyph number) or #N (index in the pending sheets): python -X utf8 -I tools/setchars.py FONT "264=α 265=β ..."
   Also: FONT "auto:264-519" accepts the automatic guess for that range (except entries already set)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fonts, chartable
k = int(sys.argv[1])
tab = chartable.load(chartable.TABLE)
au = chartable.load(chartable.AUTO)
n = 0
pend = chartable.pending() if any(a.startswith("#") for a in " ".join(sys.argv[2:]).split()) else []
for item in " ".join(sys.argv[2:]).split():
    if item.startswith("auto:"):
        a, b = map(int, item[5:].split("-"))
        for g in range(a, b + 1):
            kk = fonts.key(k, g)
            if kk and kk not in tab and kk in au:
                tab[kk] = au[kk][0]; n += 1
        continue
    g, c = item.split("=", 1)
    if g.startswith("#"):  # index in the pending list (chartable psheet), taken before this run's changes
        kk = fonts.key(*pend[int(g[1:])])
    else:
        kk = fonts.key(k, int(g))
    tab[kk] = c; n += 1
json.dump(tab, open(chartable.TABLE, "w", encoding="utf8"), ensure_ascii=False, indent=0, sort_keys=True)
print(n, "entries set;", len(tab), "in table")
