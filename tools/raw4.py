"""Render raw bytes of a file as an image: python tools/raw4.py FILE OFFSET WIDTH_PX HEIGHT OUT.png [bits=4] [scale=1]"""
import sys
from PIL import Image
d = open(sys.argv[1], "rb").read()
off = int(sys.argv[2], 0); w = int(sys.argv[3]); h = int(sys.argv[4])
bits = int(sys.argv[6]) if len(sys.argv) > 6 else 4
sc = int(sys.argv[7]) if len(sys.argv) > 7 else 1
im = Image.new("L", (w, h)); px = im.load()
per = 8 // bits
for y in range(h):
    for x in range(w):
        i = off + (y * w + x) // per
        b = d[i] if i < len(d) else 0
        v = (b >> (((y * w + x) % per) * bits)) & ((1 << bits) - 1)
        px[x, y] = v * 255 // ((1 << bits) - 1)
im.resize((w * sc, h * sc), Image.NEAREST).save(sys.argv[5])
