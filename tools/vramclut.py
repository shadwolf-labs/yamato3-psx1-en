"""Show a textured piece from a video-memory dump in its real colours (as the GPU draws it).
  python tools/vramclut.py DUMP.vram TPAGE CLUT U V W H OUT.png [scale]     (TPAGE/CLUT as in the GPU packet, hex)
TPAGE: bits 0-3 page x/64, bit 4 page y/256, bits 7-8 colour depth (0 = 4-bit, 1 = 8-bit). Index 0 with colour 0
is transparent (shown magenta)."""
import struct, sys
from PIL import Image


def piece(v, tpage, clut, u, vv, w, h):
    px, py, depth = (tpage & 15) * 64, ((tpage >> 4) & 1) * 256, (tpage >> 7) & 3
    cx, cy = (clut & 63) * 16, clut >> 6
    pal = [struct.unpack_from("<H", v, ((cy * 1024) + cx + i) * 2)[0] for i in range(256 if depth else 16)]
    out = Image.new("RGB", (w, h))
    idx = []
    for y in range(h):
        row = []
        for x in range(w):
            uu = u + x
            if depth == 0:
                b = v[((py + vv + y) * 1024 + px + uu // 4) * 2 + (uu % 4) // 2]
                n = (b >> ((uu & 1) * 4)) & 15
            else:
                n = v[((py + vv + y) * 1024 + px + uu // 2) * 2 + (uu & 1)]
            c = pal[n]
            out.putpixel((x, y), (255, 0, 255) if c == 0 else ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8))
            row.append(n)
        idx.append(row)
    return out, idx, pal


if __name__ == "__main__":
    v = open(sys.argv[1], "rb").read()
    t, c = int(sys.argv[2], 16), int(sys.argv[3], 16)
    u, vv, w, h = map(int, sys.argv[4:8])
    sc = int(sys.argv[9]) if len(sys.argv) > 9 else 3
    im, _, _ = piece(v, t, c, u, vv, w, h)
    im.resize((w * sc, h * sc), Image.NEAREST).save(sys.argv[8])
