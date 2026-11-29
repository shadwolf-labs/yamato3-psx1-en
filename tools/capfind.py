"""Find caption boxes in the parts of 8-bit pictures below the 224 visible rows (box = index 16, letters 15/0,
greys 4/8/12) and render them for reading.   python -X utf8 tools/capfind.py OUTDIR
-> OUTDIR/caps.json [(archive, sector, image x, name, row0, row1, col0, col1)] + OUTDIR/capsNN.png sheets"""
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import paths
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refs import refs
from vrm import chunks
from PIL import Image, ImageDraw

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
seen, found, cache = set(), [], {}
for r in refs():
    if not r["name"].lower().endswith(".vrm") or (r["arc"], r["sector"]) in seen:
        continue
    seen.add((r["arc"], r["sector"]))
    if r["arc"] not in cache:
        cache[r["arc"]] = open(os.path.join(paths.DISCDIR, "DATA%02d.DAT" % r["arc"]), "rb").read()
    cnt = max(x["count"] for x in refs() if x["arc"] == r["arc"] and x["sector"] == r["sector"]) if False else r["count"]
    d = cache[r["arc"]][r["sector"] * 2048:(r["sector"] + cnt) * 2048]
    try:
        cs = chunks(d)
    except Exception:
        continue
    for c in cs:
        if c[0] != "img" or c[4] <= 224:
            continue
        _, x, y, w, h, off = c
        W = w * 2
        if off + W * h > len(d):
            continue
        pts = [(rr, cc) for rr in range(224, h) for cc in range(W) if d[off + rr * W + cc] == 16]
        if len(pts) < 150:
            continue
        r0, r1 = min(p[0] for p in pts), max(p[0] for p in pts)
        c0, c1 = min(p[1] for p in pts), max(p[1] for p in pts)
        ink = sum(1 for rr in range(r0, r1 + 1) for cc in range(c0, c1 + 1) if d[off + rr * W + cc] in (0, 15))
        if ink < 40 or ink > (r1 - r0 + 1) * (c1 - c0 + 1) * 0.6:
            continue
        found.append((r["arc"], r["sector"], x, r["name"], r0, r1, c0, c1,
                      [bytes(d[off + rr * W + c0:off + rr * W + c1 + 1]) for rr in range(r0, r1 + 1)]))
json.dump([f[:8] for f in found], open(os.path.join(out, "caps.json"), "w"), indent=0)
# sheets: each strip at 2x, labelled
sheet, y, n = None, 0, 0
for k, f in enumerate(found):
    rows = f[8]
    im = Image.new("L", (len(rows[0]), len(rows)))
    im.putdata([255 if v in (15, 0) else 0 if v == 16 else 140 for row in rows for v in row])
    im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
    if sheet is None or y + im.height + 14 > 1000:
        if sheet:
            sheet.save(os.path.join(out, "caps%02d.png" % n)); n += 1
        sheet, y = Image.new("L", (1000, 1000), 90), 0
    ImageDraw.Draw(sheet).text((2, y), "%d %d:%d x%d %s" % (k, f[0], f[1], f[2], f[3]), fill=255)
    sheet.paste(im, (0, y + 12))
    y += im.height + 16
if sheet:
    sheet.save(os.path.join(out, "caps%02d.png" % n)); n += 1
print(len(found), "caption boxes,", n, "sheets")
