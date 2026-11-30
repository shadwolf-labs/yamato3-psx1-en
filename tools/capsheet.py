"""Render every scene caption piece found by tools/capscan2.py (contact sheets) and record where its pixels are:
the picture list before the entry whose 8-bit image covers the piece, and the palette (clut) colours.
  python -X utf8 tools/capsheet.py      -> work/captions.json + captures/capsheet_N.png
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths


def lists_before(d, o, span=0x100000):
    """picture lists (sector-aligned) near offset o, nearest first (after and before)"""
    s0 = o // 2048
    for k in range(0, span // 2048):
        for s in (s0 + k, s0 - k) if k else (s0,):
            a = s * 2048
            if a < 0 or a + 8 > len(d):
                continue
            tot, t = struct.unpack_from("<II", d, a)
            if t in (0x1B, 0x1C) and 16 < tot < 0x100000:
                yield a


def parse(d, a):
    tot = struct.unpack_from("<I", d, a)[0]
    i, imgs, pals = a + 4, [], []
    while i < a + tot:
        t = struct.unpack_from("<I", d, i)[0]
        if t == 0x1B:
            x, y, w, h, off = struct.unpack_from("<HHHHI", d, i + 4)
            imgs.append((x, y, w, h, a + off))
            i += 16
        elif t == 0x1C:
            cid, n, off = struct.unpack_from("<HHI", d, i + 4)
            pals.append((cid, n, a + off))
            i += 12
        elif t == 0x16:
            i += 4
        else:
            break
    return imgs, pals


def locate(d, e):
    tp, clut = e["tpage"], e["clut"]
    px, py = (tp & 15) * 64, ((tp >> 4) & 1) * 256
    u0, v0, u1, v1 = e["uv"]
    cx, cy = (clut & 63) * 16, clut >> 6
    for a in lists_before(d, e["off"]):
        imgs, pals = parse(d, a)
        for x, y, w, h, off in imgs:
            if x <= px + u0 // 2 and px + (u1 + 1) // 2 <= x + w and y <= py + v0 and py + v1 <= y + h:
                pal = None
                for cid, n, poff in pals:
                    # palette chunk id = clut row offset? try: chunk covers 16 x n entries; match by trying
                    pass
                return dict(list=a, img=off, x=x, y=y, w=w, h=h, px=px, py=py, pals=pals)
    return None


if __name__ == "__main__":
    from PIL import Image, ImageDraw
    scan = json.load(open(os.path.join(paths.ROOT, "work", "captions_scan.json")))
    out, tiles = [], []
    cache = {}
    for name, ents in scan.items():
        disc, f = name.split(":")
        p = os.path.join(paths.DISCDIR, "D", f)
        d = cache.setdefault(p, open(p, "rb").read())
        for e in ents:
            loc = locate(d, e)
            if not loc:
                print("no picture for", name, hex(e["off"]))
                continue
            u0, v0, u1, v1 = e["uv"]
            w2 = loc["w"] * 2
            im = Image.new("L", (u1 - u0, v1 - v0))
            bx = (loc["px"] - loc["x"]) * 2 + u0
            by = loc["py"] - loc["y"] + v0
            im.putdata([d[loc["img"] + (by + y) * w2 + bx + x] for y in range(v1 - v0) for x in range(u1 - u0)])
            rec = dict(name=name, **e, **{k: loc[k] for k in ("list", "img", "x", "y", "w", "h")})
            out.append(rec)
            tiles.append((len(out) - 1, name, im))
    json.dump(out, open(os.path.join(paths.ROOT, "work", "captions.json"), "w"))
    per = 40
    for s in range(0, len(tiles), per):
        sh = Image.new("L", (2 * 260, 20 * 30), 30)
        dr = ImageDraw.Draw(sh)
        for i, (k, name, im) in enumerate(tiles[s:s + per]):
            x, y = (i % 2) * 260, (i // 2) * 30
            # normalise contrast
            lo, hi = im.getextrema()
            im2 = im.point(lambda v: 0 if hi == lo else (v - lo) * 255 // (hi - lo))
            sh.paste(im2.crop((0, 0, 200, im.height)), (x + 58, y + 2))
            dr.text((x + 1, y + 2), "%d %s" % (k, name[2:8]), fill=255)
        sh.resize((sh.width * 2, sh.height * 2)).save(os.path.join(paths.ROOT, "captures", "capsheet_%d.png" % (s // per)))
    print(len(out), "pieces located")
