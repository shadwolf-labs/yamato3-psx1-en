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
LOGO = (68, 0, 252, 39)                     # logo area in image 2 (8-bit pixels): x0, y0, x1, y1 (x 0-67: another picture)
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


LOGO_RAMP = [(56, 1), (64, 34), (72, 3), (88, 35), (96, 6), (96, 8), (104, 21), (120, 4), (120, 7), (128, 28),
             (136, 9), (136, 13), (144, 5), (160, 10), (160, 15), (160, 18), (176, 2), (176, 24), (184, 14),
             (184, 17), (200, 22), (200, 23), (200, 25), (200, 29), (232, 11), (232, 19), (256, 12), (256, 20),
             (264, 27), (272, 30), (280, 16), (288, 36), (312, 26), (312, 33), (312, 37), (336, 32), (336, 39),
             (360, 41), (368, 31), (400, 42), (408, 38), (432, 40), (432, 47), (456, 57), (464, 44), (477, 48),
             (496, 43), (504, 62), (512, 45), (538, 56), (552, 46), (560, 53), (568, 49), (592, 50), (592, 59),
             (616, 61), (632, 51), (640, 60), (656, 54), (669, 52), (680, 55), (712, 58)]
LOGO_OUTLINE = 63
TOP = "SPACE BATTLESHIP YAMATO"               # the series name, bigger than TEXT (user request)
TOP_ROWS = 22                                # rows of the logo area for TOP; the rest for TEXT
TEXT_W = 150                                 # TEXT kept narrower than TOP (smaller letters)
CONDENSED = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf")   # SIL Open Font License (Windows copy)
SS = 4                                       # drawn 4x larger, then scaled down: smooth edges


def _fit(text, path, w, h):
    from PIL import ImageFont
    size = h * SS * 2
    while True:
        f = ImageFont.truetype(path, size)
        box = f.getbbox(text)
        if box[2] - box[0] <= (w - 2) * SS and box[3] - box[1] <= (h - 2) * SS:
            return f, box, size // SS
        size -= 1


def render(w, h):
    """Greyscale (0-255) of the logo text fitted into w x h: TOP (condensed capitals), TEXT below (serif)."""
    from PIL import Image, ImageDraw
    im = Image.new("L", (w * SS, h * SS), 0)
    dr = ImageDraw.Draw(im)
    f, box, _ = _fit(TOP, CONDENSED, w, TOP_ROWS)
    tw, th = box[2] - box[0], box[3] - box[1]
    dr.text(((w * SS - tw) // 2 - box[0], (TOP_ROWS * SS - th) // 2 - box[1]), TOP, font=f, fill=255)
    h2 = h - TOP_ROWS
    f, box, size = _fit(TEXT, SERIF, TEXT_W, h2)
    tw, th = box[2] - box[0], box[3] - box[1]
    dr.text(((w * SS - tw) // 2 - box[0], TOP_ROWS * SS + (h2 * SS - th) // 2 - box[1]), TEXT, font=f, fill=255)
    return im.resize((w, h), Image.LANCZOS), size


IMG4 = (0, 256, 64, 252, 185304)            # 4-bit: copyright, menu words, button bars, subtitle slices
IMG3 = (64, 256, 126, 240, 124824)          # 8-bit: left 252 pixels of the background picture (palette 1216)
SANS = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
# Subtitle lines: stored as 4-row slices, the two lines interleaved (rows below = first row of each slice)
SUBTITLES = [("Eternal Jura &", 150, 232, [26, 34, 42]),        # one size for both lines, "&": the menu serves both (user)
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


def fit_size(text, w, h, path):
    from PIL import ImageFont
    size = h + 4
    while size > 5:
        box = ImageFont.truetype(path, size).getbbox(text)
        if box[2] - box[0] <= w and box[3] - box[1] <= h:
            break
        size -= 1
    return size


def fit_text(text, w, h, path, size=None):
    """text drawn into w x h, at `size` or the largest size that fits"""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(path, size or fit_size(text, w, h, path))
    box = f.getbbox(text)
    im = Image.new("L", (w, h), 0)
    tw, th = box[2] - box[0], box[3] - box[1]
    ImageDraw.Draw(im).text(((w - tw) // 2 - box[0], (h - th) // 2 - box[1]), text, font=f, fill=255)
    return im


def patch(data00):
    d = bytearray(data00)
    # 1. logo
    x0, y0, x1, y1 = LOGO
    pal = palette(d, 1216)
    # colours measured on the original title screen (captures/b0, texels aligned to the screenshot): screen
    # brightness (r+g+b) of each index the old logo used; 1..62 = dim -> bright cream, 63 = the dark outline
    ramp = sorted((b, i) for b, i in LOGO_RAMP)
    im, size = render(x1 - x0, y1 - y0)
    w, h = x1 - x0, y1 - y0
    ink = lambda x, y: 0 <= x < w and 0 <= y < h and im.getpixel((x, y)) >= 96
    for y in range(y0, y1):
        for x in range(x0, x1):
            g = im.getpixel((x - x0, y - y0))
            if g >= 40:
                v = min(ramp, key=lambda e: abs(e[0] - 760 * g / 255))[1]
            elif any(ink(x - x0 + a, y - y0 + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                v = LOGO_OUTLINE
            else:
                v = 0
            d[pixel_offset(x, y)] = v
    # 2. subtitle lines (4-bit, palette 1129: cyan, its entries not in brightness order)
    p29 = palette(d, 1129)
    ramp = sorted(range(1, 16), key=lambda i: lum(p29[i]))
    size = min(fit_size(t, xb - xa, min(4 * len(bands), 12), SANS) for t, xa, xb, bands in SUBTITLES)
    for text, xa, xb, bands in SUBTITLES:
        rows = [b + k for b in bands for k in range(4)]
        im = fit_text(text, xb - xa, min(len(rows), 12), SANS, size)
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
