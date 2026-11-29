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


TOP = "SPACE BATTLESHIP YAMATO"               # small line above (user: the English series name was missing)
TOP_ROWS = 11                                # rows of the logo area for it; the rest for TEXT


def _fit(text, path, w, h):
    from PIL import ImageFont
    size = h
    while True:
        f = ImageFont.truetype(path, size)
        box = f.getbbox(text)
        if box[2] - box[0] <= w - 2 and box[3] - box[1] <= h - 2:
            return f, box, size
        size -= 1


def render(w, h):
    """Greyscale (0-255) of the English title fitted into w x h: TOP in small capitals, TEXT below."""
    from PIL import Image, ImageDraw
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    f, box, _ = _fit(TOP, SANS, w, TOP_ROWS)
    tw, th = box[2] - box[0], box[3] - box[1]
    dr.text(((w - tw) // 2 - box[0], (TOP_ROWS - th) // 2 - box[1]), TOP, font=f, fill=255)
    h2 = h - TOP_ROWS - 1
    f, box, size = _fit(TEXT, SERIF, w, h2)
    tw, th = box[2] - box[0], box[3] - box[1]
    dr.text(((w - tw) // 2 - box[0], TOP_ROWS + 1 + (h2 - th) // 2 - box[1]), TEXT, font=f, fill=255)
    return im, size


IMG4 = (0, 256, 64, 252, 185304)            # 4-bit: copyright, menu words, button bars, subtitle slices
IMG3 = (64, 256, 126, 240, 124824)          # 8-bit: left 252 pixels of the background picture (palette 1216)
SANS = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
# Subtitle lines: stored as 4-row slices, the two lines interleaved (rows below = first row of each slice)
SUBTITLES = [("Eternal Jura", 150, 232, [26, 34, 42]),
             ("Iscandar Movie Collection", 0, 152, [22, 30, 38, 46])]
# Menu words: (English, x0, x1, y0, y1) in image 4 pixels; letters value 4, shadow value 1 (as the Japanese)
MENU = [("Make Save Data", 80, 176, 52, 64), ("Movies", 176, 228, 52, 64),
        ("Eternal Jura", 80, 164, 64, 76), ("Library", 176, 228, 64, 76)]
CREDIT = ("Translation by shadwolf-labs", 4, 4)  # top-left of the background picture (dark sky)


def nib_off(x, y):
    return VRM + IMG4[4] + y * IMG4[2] * 2 + x // 2


def put4(d, x, y, n):
    o = nib_off(x, y)
    d[o] = (d[o] & 0xF0) | n if x % 2 == 0 else (d[o] & 0x0F) | (n << 4)


def fit_text(text, w, h, path):
    from PIL import Image, ImageDraw, ImageFont
    size = h + 4
    while size > 5:
        f = ImageFont.truetype(path, size)
        box = f.getbbox(text)
        if box[2] - box[0] <= w and box[3] - box[1] <= h:
            break
        size -= 1
    im = Image.new("L", (w, h), 0)
    tw, th = box[2] - box[0], box[3] - box[1]
    ImageDraw.Draw(im).text(((w - tw) // 2 - box[0], (h - th) // 2 - box[1]), text, font=f, fill=255)
    return im


def patch(data00):
    d = bytearray(data00)
    # 1. logo
    x0, y0, x1, y1 = LOGO
    pal = palette(d, 1216)
    used = sorted({d[pixel_offset(x, y)] for y in range(y0, y1) for x in range(x0, x1)} - {0},
                  key=lambda i: lum(pal[i]))
    im, size = render(x1 - x0, y1 - y0)
    for y in range(y0, y1):
        for x in range(x0, x1):
            g = im.getpixel((x - x0, y - y0))
            d[pixel_offset(x, y)] = 0 if g < 24 else used[min(len(used) - 1, g * len(used) // 256)]
    # 2. subtitle lines (4-bit, palette 1129: cyan, its entries not in brightness order)
    p29 = palette(d, 1129)
    ramp = sorted(range(1, 16), key=lambda i: lum(p29[i]))
    for text, xa, xb, bands in SUBTITLES:
        rows = [b + k for b in bands for k in range(4)]
        im = fit_text(text, xb - xa, min(len(rows), 12), SANS)
        for i, y in enumerate(rows):
            for x in range(xa, xb):
                g = im.getpixel((x - xa, i)) if i < im.height else 0
                put4(d, x, y, 0 if g < 24 else ramp[min(14, g * 15 // 256)])
    # 3. menu words: letter 4, shadow 1 right/below
    for text, xa, xb, ya, yb in MENU:
        im = fit_text(text, xb - xa - 1, yb - ya - 1, SANS)
        ink = [[im.getpixel((x, y)) >= 110 for x in range(im.width)] for y in range(im.height)]
        for y in range(ya, yb):
            for x in range(xa, xb):
                ix, iy = x - xa, y - ya
                on = iy < im.height and ix < im.width and ink[iy][ix]
                sh = (0 < iy <= im.height and 0 < ix <= im.width and ink[iy - 1][ix - 1])
                put4(d, x, y, 4 if on else 1 if sh else 0)
    # 4. credit line painted into the background (8-bit, palette 1216): light letters, dark shadow
    text, cx, cy = CREDIT
    bg = palette(d, 1216)
    light = max(range(1, 256), key=lambda i: lum(bg[i]))
    dark = min(range(1, 256), key=lambda i: lum(bg[i]))
    from PIL import ImageFont, ImageDraw, Image
    f = ImageFont.truetype(SANS, 9)
    box = f.getbbox(text)
    im = Image.new("L", (box[2] + 2, box[3] + 2), 0)
    ImageDraw.Draw(im).text((0, 0), text, font=f, fill=255)
    for y in range(im.height):
        for x in range(im.width):
            o = VRM + IMG3[4] + (cy + y) * IMG3[2] * 2 + cx + x
            if im.getpixel((x, y)) >= 100:
                d[o] = light
            elif x and y and im.getpixel((x - 1, y - 1)) >= 100:
                d[o] = dark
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
