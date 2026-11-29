"""Read the game's .vrm picture files (lists of chunks loaded into video memory).

Chunk list after a u32 total size:
  $1B: IMG  u16 x, y, w, h (video-memory position/size in 16-bit units), u32 offset of the pixel data
  $1C: CLUT u16 row, u16 colours, u32 offset (palette rows, 16-bit colours, loaded at x=0? see notes)
  $16: separator      $FFFF001A: end of the list
  python tools/vrm.py ARCHIVE SECTOR COUNT OUTDIR    -> one PNG per image for every 16/256-colour palette
"""
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import paths
import os
import struct
import sys


def chunks(d):
    i = 4
    out = []
    while i < len(d):
        t = struct.unpack_from("<I", d, i)[0]
        if t == 0x1B:
            x, y, w, h, off = struct.unpack_from("<HHHHI", d, i + 4)
            out.append(("img", x, y, w, h, off))
            i += 16
        elif t == 0x1C:
            row, n, off = struct.unpack_from("<HHI", d, i + 4)
            out.append(("clut", row, n, off))
            i += 12
        elif t == 0x16:
            i += 4
        else:
            break
    return out


def rgb(c):
    return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)


def main():
    from PIL import Image
    arc, sec, cnt, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    f = arc if arc.upper().endswith(".DAT") else "DATA%s.DAT" % arc.upper().rjust(2, "0")
    d = open(os.path.join(paths.DISCDIR, "D", f), "rb").read()[sec * 2048:(sec + cnt) * 2048]
    os.makedirs(out, exist_ok=True)
    ch = chunks(d)
    cluts = [c for c in ch if c[0] == "clut"]
    for c in ch:
        print(c)
    for k, c in enumerate(ch):
        if c[0] != "img":
            continue
        _, x, y, w, h, off = c
        px = d[off:off + w * h * 2]
        for j, cl in enumerate(cluts):
            pal = [rgb(struct.unpack_from("<H", d, cl[3] + 2 * q)[0]) for q in range(cl[2])]
            if cl[2] <= 32:   # 4-bit
                im = Image.new("RGB", (w * 4, h))
                for yy in range(h):
                    for xx in range(w * 2):
                        b = px[yy * w * 2 + xx]
                        im.putpixel((xx * 2, yy), pal[b & 15]); im.putpixel((xx * 2 + 1, yy), pal[b >> 4])
            else:              # 8-bit
                im = Image.new("RGB", (w * 2, h))
                for yy in range(h):
                    for xx in range(w * 2):
                        im.putpixel((xx, yy), pal[px[yy * w * 2 + xx] % len(pal)])
            im.save(os.path.join(out, f"img{k}_{x}_{y}_clut{cl[1]}_{cl[2]}.png"))


if __name__ == "__main__":
    main()
