"""Contact sheets of every distinct picture in the .vrm files of one folder (4-bit grey view, labelled),
to look for Japanese text.   python -X utf8 tools/vrmsurvey.py FOLDER OUTDIR [--8bit] [--only prefix1,prefix2]
Label: index, file name, archive:sector, image index, video-memory x,y, size (16-bit units)."""
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import paths
import hashlib, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refs import refs
import vrm
from PIL import Image, ImageDraw

folder, out = sys.argv[1].lower(), sys.argv[2]
eight = "--8bit" in sys.argv
only = sys.argv[sys.argv.index("--only") + 1].lower().split(",") if "--only" in sys.argv else None
os.makedirs(out, exist_ok=True)
seen = {}
for r in refs():
    base = r["name"].split("\\")[-1].lower()
    if only and not base.startswith(tuple(only)):
        continue
    if r["name"].lower().endswith(".vrm") and r["name"].split("\\")[0].lower() == folder:
        seen[(r["arc"], r["sector"])] = (r["name"], r["count"])
cache, uniq = {}, {}
for (arc, sec), (name, cnt) in sorted(seen.items(), key=lambda t: t[1][0].lower()):
    if arc not in cache:
        cache[arc] = open(os.path.join(paths.DISCDIR, "DATA%02d.DAT" % arc), "rb").read()
    d = cache[arc][sec * 2048:(sec + cnt) * 2048]
    try:
        cs = vrm.chunks(d)
    except Exception:
        continue
    for k, c in enumerate(cs):
        if c[0] != "img":
            continue
        _, x, y, w, h, off = c
        b = d[off:off + w * h * 2]
        hs = hashlib.md5(b).hexdigest()
        if hs in uniq:
            continue
        if eight:
            im = Image.frombytes("L", (w * 2, h), b.ljust(w * h * 2, b"\0"))
        else:
            im = Image.new("L", (w * 4, h))
            px = im.load()
            for yy in range(h):
                row = b[yy * w * 2:(yy + 1) * w * 2]
                for i, v in enumerate(row):
                    px[i * 2, yy] = (v & 15) * 17
                    px[i * 2 + 1, yy] = (v >> 4) * 17
        uniq[hs] = (len(uniq), name.split("\\")[-1], arc, sec, k, x, y, w, h, im)
items = list(uniq.values())
json.dump([it[:9] for it in items], open(os.path.join(out, "index.json"), "w"))
# pack into sheets about 1400 x 1000
sheet, sx, sy, rowh, n = None, 0, 0, 0, 0
def flush():
    global sheet, n
    if sheet:
        sheet.save(os.path.join(out, "sheet%02d.png" % n)); n += 1
for it in items:
    im = it[9]
    if im.width > 1380:
        im = im.resize((im.width // 2, im.height // 2))
    if sheet is None:
        sheet = Image.new("L", (1400, 1000), 40); sx = sy = rowh = 0
    if sx + im.width > 1400:
        sx, sy, rowh = 0, sy + rowh + 14, 0
    if sy + im.height + 14 > 1000:
        flush(); sheet = Image.new("L", (1400, 1000), 40); sx = sy = rowh = 0
    ImageDraw.Draw(sheet).text((sx, sy), "%d %s %d:%d #%d (%d,%d) %dx%d" % it[:9], fill=255)
    sheet.paste(im, (sx, sy + 12))
    sx += im.width + 6
    rowh = max(rowh, im.height)
flush()
print(len(items), "pictures,", n, "sheets")
