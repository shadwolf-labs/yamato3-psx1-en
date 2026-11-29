"""View part of a video memory dump (1024x512 16-bit) as 4-bit or 8-bit greyscale.
  python tools/vram4.py DUMP.vram X Y W H OUT.png [bits=4] [scale=2]     X/W in 16-bit units"""
import sys
from PIL import Image
v = open(sys.argv[1], "rb").read()
x0, y0, w, h = map(int, sys.argv[2:6])
bits = int(sys.argv[7]) if len(sys.argv) > 7 else 4
sc = int(sys.argv[8]) if len(sys.argv) > 8 else 2
per = 16 // bits
im = Image.new("L", (w * per, h))
px = im.load()
for y in range(h):
    for x in range(w):
        p = v[((y0 + y) * 1024 + x0 + x) * 2] | v[((y0 + y) * 1024 + x0 + x) * 2 + 1] << 8
        for k in range(per):
            val = (p >> (k * bits)) & ((1 << bits) - 1)
            px[x * per + k, y] = val * 255 // ((1 << bits) - 1)
im.resize((im.width * sc, im.height * sc), Image.NEAREST).save(sys.argv[6])
