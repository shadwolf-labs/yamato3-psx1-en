"""List scene caption pieces (place/time captions drawn from the bottom strip of a scene's 8-bit background
picture): 32-byte entries {u16 ?, u16 palette id, u16 tpage (8-bit), u16 clut, s16 x0 y0 x1 y1 (x from centre,
y absolute), s16 the same x15, u8 u0 v0 u1 v1 u1-1 v1-1, u16 code}. Heuristic: 8-bit tpage, piece 12-26 rows
high, drawn at screen y >= 150.
  python -X utf8 -I tools/capscan2.py      -> work/captions_scan.json
"""
import glob
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths


def scan(d):
    out = []
    i = d.find(b"\x2e\x00", 30)
    n = len(d) - 32
    for o in range(0, n, 2):
        if d[o + 30] != 0x2E or d[o + 31] != 0:
            continue
        tp = struct.unpack_from("<H", d, o + 4)[0]
        if (tp >> 7) & 3 != 1:
            continue
        x0, y0, x1, y1 = struct.unpack_from("<4h", d, o + 8)
        u0, v0, u1, v1, a, b = d[o + 24:o + 30]
        if a != u1 - 1 or b != v1 - 1 or not (10 <= v1 - v0 <= 30) or y0 < 0 or y1 > 240 or x1 - x0 != u1 - u0 or u1 - u0 < 12:
            continue
        out.append(dict(off=o, tpage=tp, clut=struct.unpack_from("<H", d, o + 6)[0], pal=struct.unpack_from("<H", d, o + 2)[0],
                        box=[x0, y0, x1, y1], uv=[u0, v0, u1, v1]))
    return out


if __name__ == "__main__":
    res = {}
    for n in (1,):     # Game 3: one disc, every data file
        for f in sorted(glob.glob(os.path.join(paths.DISCDIR, "D", "DATA*.DAT"))):
            name = "%d:%s" % (n, os.path.basename(f))
            r = scan(open(f, "rb").read())
            if r:
                res[name] = r
                print(name, len(r))
    json.dump(res, open(os.path.join(paths.ROOT, "work", "captions_scan.json"), "w"))
