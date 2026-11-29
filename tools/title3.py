"""English title screen pictures (Game 3). The title sheet is the .vrm at DATA00 sector 5853 (NOTES.md "Title screen"):
  image 2 at video memory (192,256), 126x252 halfwords, 8-bit: the 英雄の軌跡 logo in its top rows (pixels x 64-251,
  y 0-37), drawn additively (index 0 = black adds nothing; the logo's own indices are all dark and add up on screen).
The logo is redrawn as "The Tracks of Heroes" (user's English title) using the indices the logo already uses, darkest
to brightest by luminance.

  python -X utf8 tools/title3.py [preview.png]      (needs Pillow) -> preview; patch(data00) is used by insert.py
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths

VRM = 5853 * 2048
IMG2 = (192, 256, 126, 252, 61320)          # x, y, w, h (halfwords), data offset in the vrm
LOGO = (64, 0, 252, 39)                     # logo area in image 2 (8-bit pixels): x0, y0, x1, y1
TEXT = "The Tracks of Heroes"
SERIF = os.path.join(HERE, "fonts", "DejaVuSerif-Bold.ttf")


def palette(d, row):
    i = VRM + 4
    while True:
        t = struct.unpack_from("<I", d, i)[0]
        if t == 0x1B:
            i += 16
        elif t == 0x1C:
            r, n, o = struct.unpack_from("<HHI", d, i + 4)
            if r == row:
                return [struct.unpack_from("<H", d, VRM + o + 2 * k)[0] for k in range(n)]
            i += 12
        elif t == 0x16:
            i += 4
        else:
            raise ValueError(row)


def lum(c):
    return (c & 31) * 3 + (c >> 5 & 31) * 6 + (c >> 10 & 31)


def pixel_offset(x, y):
    return VRM + IMG2[4] + y * IMG2[2] * 2 + x


def render(w, h):
    """Greyscale (0-255) of the English title fitted into w x h."""
    from PIL import Image, ImageDraw, ImageFont
    size = h
    while True:
        f = ImageFont.truetype(SERIF, size)
        box = f.getbbox(TEXT)
        if box[2] - box[0] <= w - 2 and box[3] - box[1] <= h - 2:
            break
        size -= 1
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    tw, th = box[2] - box[0], box[3] - box[1]
    dr.text(((w - tw) // 2 - box[0], (h - th) // 2 - box[1]), TEXT, font=f, fill=255)
    return im, size


def patch(data00):
    d = bytearray(data00)
    x0, y0, x1, y1 = LOGO
    pal = palette(d, 1216)
    used = sorted({d[pixel_offset(x, y)] for y in range(y0, y1) for x in range(x0, x1)} - {0},
                  key=lambda i: lum(pal[i]))
    im, size = render(x1 - x0, y1 - y0)
    for y in range(y0, y1):
        for x in range(x0, x1):
            g = im.getpixel((x - x0, y - y0))
            d[pixel_offset(x, y)] = 0 if g < 24 else used[min(len(used) - 1, g * len(used) // 256)]
    return bytes(d)


if __name__ == "__main__":
    from PIL import Image
    d = open(os.path.join(paths.DISCDIR, "D", "DATA00.DAT"), "rb").read()
    out = patch(d)
    x0, y0, x1, y1 = LOGO
    pal = palette(out, 1216)
    im = Image.new("RGB", (x1 - x0, y1 - y0))
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = pal[out[pixel_offset(x, y)]]
            l = min(255, lum(c) * 3)
            im.putpixel((x - x0, y - y0), (l, l, l))
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(sys.argv[1] if len(sys.argv) > 1 else "captures/title3.png")
    print("font size", render(x1 - x0, y1 - y0)[1])
