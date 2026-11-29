r"""List picture files (.vrm) whose images are taller than the 224 visible rows: the extra rows hold scene
captions (e.g. pro\sc02.vrm: 同・観測基地 at rows 224-244, drawn as a 108x20 quad).
  python -X utf8 -I tools/capscan.py [OUT.json]     -> list of (archive, sector, count, name, image x, y, w, h)
  python -X utf8 tools/capscan.py --png DIR         -> PNG of every strip (8-bit, grey ramp) to look at"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refs import DISC, refs
from vrm import chunks


def scan():
    seen, out = set(), []
    data = {}
    for r in refs():
        if not r["name"].lower().endswith(".vrm"):
            continue
        key = (r["arc"], r["sector"])
        if key in seen:
            continue
        seen.add(key)
        if r["arc"] not in data:
            data[r["arc"]] = open(os.path.join(DISC, "DATA%02d.DAT" % r["arc"]), "rb").read()
        v = data[r["arc"]][r["sector"] * 2048:(r["sector"] + r["count"]) * 2048]
        try:
            ch = chunks(v)
        except struct.error:
            continue
        for c in ch:
            if c[0] == "img" and c[4] > 224 and c[2] >= 256 and c[6 - 1] < len(v):
                out.append((r["arc"], r["sector"], r["count"], r["name"].lower(), c[1], c[2], c[3], c[4], c[5]))
    return out


if __name__ == "__main__":
    res = scan()
    if len(sys.argv) > 2 and sys.argv[1] == "--png":
        from PIL import Image
        os.makedirs(sys.argv[2], exist_ok=True)
        for arc, sec, cnt, name, x, y, w, h, off in res:
            v = open(os.path.join(DISC, "DATA%02d.DAT" % arc), "rb").read()[sec * 2048:(sec + cnt) * 2048]
            W = w * 2
            im = Image.new("L", (W, h - 224))
            for r in range(224, h):
                for c in range(W):
                    b = v[off + r * W + c] if off + r * W + c < len(v) else 0
                    im.putpixel((c, r - 224), min(255, b * 8))
            im.save(os.path.join(sys.argv[2], "%02d_%05d_%s.png" % (arc, sec, os.path.basename(name)[:-4])))
    for x in res:
        print(x[:8])
    print(len(res), "images with rows below 224")
