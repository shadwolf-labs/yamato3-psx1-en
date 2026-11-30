"""Render every candidate caption piece (work/captions_scan.json) from the picture inside its own scene block,
with its own palette (palette chunk id = clut - $3980), so they can be read and sorted by eye.
  python -X utf8 tools/capsheet2.py   -> work/captions.json, captures/capr_N.png
"""
import bisect
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths
import insert
from capsheet import parse


def find(d, blk_lo, blk_hi, e):
    tp, clut = e["tpage"], e["clut"]
    px, py = (tp & 15) * 64, ((tp >> 4) & 1) * 256
    u0, v0, u1, v1 = e["uv"]
    cid = clut - 0x3980
    best = None
    for s in range(blk_lo // 2048, blk_hi // 2048):
        a = s * 2048
        tot, t = struct.unpack_from("<II", d, a)
        if not (t in (0x1B, 0x1C) and 16 < tot < 0x100000):
            continue
        imgs, pals = parse(d, a)
        img = [(x, y, w, h, off) for x, y, w, h, off in imgs
               if x <= px + u0 // 2 and px + (u1 + 1) // 2 <= x + w and y <= py + v0 and py + v1 <= y + h]
        pal = [(c, n, off) for c, n, off in pals if c <= cid < c + n // 16]
        if img:
            cand = (len(pal) > 0, -abs(a - e["off"]), a, img[0], pal[0] if pal else None)
            if best is None or cand > best:
                best = cand
    return best


if __name__ == "__main__":
    from PIL import Image, ImageDraw
    scan = json.load(open(os.path.join(paths.ROOT, "work", "captions_scan.json")))
    out, tiles = [], []
    for name, ents in scan.items():
        disc, f = name.split(":")
        d = open(os.path.join(paths.DISCDIR, "D", f), "rb").read()
        bl = sorted(o for o, _ in insert.blocks(d))
        for e in ents:
            i = bisect.bisect_right(bl, e["off"]) - 1
            lo = bl[i] if i >= 0 else 0
            hi = bl[i + 1] if i + 1 < len(bl) else len(d)
            r = find(d, lo, hi, e)
            if not r:
                continue
            _, _, a, (x, y, w, h, off), pal = r
            px, py = (e["tpage"] & 15) * 64, ((e["tpage"] >> 4) & 1) * 256
            u0, v0, u1, v1 = e["uv"]
            cols = None
            if pal:
                c0, n, poff = pal
                base = poff + ((e["clut"] - 0x3980) - c0) * 32
                cols = [struct.unpack_from("<H", d, base + 2 * k)[0] for k in range(256)]
            im = Image.new("RGB", (u1 - u0, v1 - v0))
            bx, by = (px - x) * 2 + u0, py - y + v0
            for yy in range(v1 - v0):
                for xx in range(u1 - u0):
                    v = d[off + (by + yy) * w * 2 + bx + xx]
                    if cols:
                        c = cols[v]
                        im.putpixel((xx, yy), ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8))
                    else:
                        im.putpixel((xx, yy), (v, v, v))
            rec = dict(name=name, **e, list=a, img=off, ix=x, iy=y, iw=w, ih=h, palchunk=pal)
            out.append(rec)
            tiles.append((len(out) - 1, name, im))
    json.dump(out, open(os.path.join(paths.ROOT, "work", "captions.json"), "w"))
    per = 40
    for s in range(0, len(tiles), per):
        sh = Image.new("RGB", (2 * 300, 20 * 30), (60, 0, 60))
        dr = ImageDraw.Draw(sh)
        for i, (k, name, im) in enumerate(tiles[s:s + per]):
            x, y = (i % 2) * 300, (i // 2) * 30
            sh.paste(im.crop((0, 0, 236, im.height)), (x + 62, y + 2))
            dr.text((x + 1, y + 4), "%d %s" % (k, name[2:8]), fill=(255, 255, 0))
        sh.resize((sh.width * 2, sh.height * 2)).save(os.path.join(paths.ROOT, "captures", "capr_%d.png" % (s // per)))
    print(len(out), "located")
