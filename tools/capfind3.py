"""Find picture captions (place / date / name cards) in every picture list on the disc.

Iscandar's captions (and the gallery's copies of Iscandar scenes, DATA05) sit in 8-bit images below the 224
visible rows: a box of index 16 with letters 15 or 0 (Iscandar tools/capfind.py). Picture lists start on a sector:
{u32 total size, chunks $1B image / $1C palette / $16} (tools/vrm.py). Every sector of every DATA file is tried.
Duplicates (same caption pixels) are listed once with all their places.

  python -X utf8 tools/capfind3.py [FILES...]   -> work/caps3.json, captures/caps3_NN.png (needs Pillow)
"""
import glob
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths
from vrm import chunks


def lists(d):
    for s in range(len(d) // 2048):
        a = s * 2048
        tot, t = struct.unpack_from("<II", d, a)
        if t in (0x1B, 0x1C) and 16 < tot < 0x100000 and a + tot <= len(d):
            try:
                cs = chunks(d[a:a + tot])
            except Exception:
                continue
            if cs:
                yield a, tot, cs


def boxes(d, a, cs):
    for c in cs:
        if c[0] != "img" or c[4] <= 224:
            continue
        _, x, y, w, h, off = c
        W = w * 2
        base = a + off
        if base + W * h > len(d):
            continue
        rows = [d[base + r * W:base + (r + 1) * W] for r in range(224, h)]
        pts = [(r, cc) for r, row in enumerate(rows) for cc, v in enumerate(row) if v == 16]
        if len(pts) < 150:
            continue
        # split into separate boxes along columns (gaps of >= 3 columns without index 16)
        cols = sorted({cc for _, cc in pts})
        runs, s0, p = [], cols[0], cols[0]
        for cc in cols[1:]:
            if cc > p + 3:
                runs.append((s0, p))
                s0 = cc
            p = cc
        runs.append((s0, p))
        for c0, c1 in runs:
            rr = [r for r, cc in pts if c0 <= cc <= c1]
            r0, r1 = min(rr), max(rr)
            ink = sum(1 for r in range(r0, r1 + 1) for cc in range(c0, c1 + 1) if rows[r][cc] in (0, 15))
            area = (r1 - r0 + 1) * (c1 - c0 + 1)
            if ink < 30 or ink > area * 0.6 or c1 - c0 < 12:
                continue
            yield dict(x=x, y=y, w=w, h=h, img=base, row0=224 + r0, row1=224 + r1, col0=c0, col1=c1)


def main():
    from PIL import Image, ImageDraw
    files = sys.argv[1:] or [os.path.basename(f) for f in sorted(glob.glob(os.path.join(paths.DISCDIR, "D", "DATA*.DAT")))]
    found = {}
    for fn in files:
        d = open(os.path.join(paths.DISCDIR, "D", fn), "rb").read()
        for a, tot, cs in lists(d):
            for b in boxes(d, a, cs):
                W = b["w"] * 2
                px = b"".join(d[b["img"] + r * W + b["col0"]:b["img"] + r * W + b["col1"] + 1]
                              for r in range(b["row0"], b["row1"] + 1))
                k = hashlib.sha1(px).hexdigest()[:12]
                e = found.setdefault(k, dict(key=k, places=[], px=px, wid=b["col1"] - b["col0"] + 1))
                e["places"].append(dict(file=fn, list=a, **b))
        print(fn, sum(1 for e in found.values() if any(p["file"] == fn for p in e["places"])))
    out = [dict((k, v) for k, v in e.items() if k != "px") for e in found.values()]
    json.dump(out, open(os.path.join(paths.ROOT, "work", "caps3.json"), "w"), indent=0)
    sheet, y, n = None, 0, 0
    for k, e in enumerate(found.values()):
        w = e["wid"]
        h = len(e["px"]) // w
        im = Image.new("L", (w, h))
        im.putdata([255 if v in (15, 0) else 0 if v == 16 else 140 for v in e["px"]])
        im = im.resize((w * 2, h * 2), Image.NEAREST)
        if sheet is None or y + im.height + 14 > 1000:
            if sheet:
                sheet.save(os.path.join(paths.ROOT, "captures", "caps3_%02d.png" % n))
                n += 1
            sheet, y = Image.new("L", (1000, 1000), 90), 0
        p = e["places"][0]
        ImageDraw.Draw(sheet).text((2, y), "%d %s %x (x%d) +%d" % (k, p["file"][4:6], p["list"], p["x"],
                                                                   len(e["places"]) - 1), fill=255)
        sheet.paste(im, (0, y + 12))
        y += im.height + 16
    if sheet:
        sheet.save(os.path.join(paths.ROOT, "captures", "caps3_%02d.png" % n))
    print(len(found), "distinct captions")


if __name__ == "__main__":
    main()
