"""Eternal Jura pictures with Japanese, redrawn in English (NOTES.md "Jura pictures").

  JURA_TITLE  DATA00 sector 5516 (Jura title screen sheet), image 4 at (0,260), 4-bit: "～永遠のジュラ編～" in rows 0-13,
              x 4-115; values 1 (bright) .. 15 (dim), 0 = clear.
  NOTICE      DATA0Z sector 127 (shown after NEW GAME), one 4-bit image 216x80: five lines, 16 rows each, every line
              its own sprite (centred on screen, so the English is centred in the Japanese line's width); palette
              1..14 dark -> bright, 0 clear.
  PLANET      DATA0V sector 5789 (Siren Planet card, scene block 7/26), 8-bit, palette row 600: line 1 = strip rows
              224-239, x 0-239 of image (704,256); line 2 = three 52x20 slices stacked at x 68-119, rows 0-59 of image
              (640,256), left to right = top to bottom. Caption palette row 616: 1..24 dark -> white, 25 background.

  python -X utf8 tools/pictures3.py      previews in captures/pictures3_*.png
  patch_data00 / patch_data0z / patch_data0v (bytes -> bytes) are used by insert.py
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths
from vrm import chunks

SERIF_I = os.path.join(HERE, "fonts", "DejaVuSerif-BoldItalic.ttf")
SERIF = os.path.join(HERE, "fonts", "DejaVuSerif-Bold.ttf")

JURA_TITLE = (5516, 0, (4, 0, 116, 14), "~ Eternal Jura ~")
NOTICE = (127, ["This game", "uses the game system of",
                "\"Farewell to Space Battleship Yamato:",
                "Soldiers of Love\", released",
                "May 2, 2000, to create \"Eternal Jura.\""])
PLANET = (5789, "Gamilas Territory: Isolated Yukuresia System, Planet 1", "Known as \"the Siren Planet\"")


def _img(v, vx):
    c = [c for c in chunks(v) if c[0] == "img" and c[1] == vx][0]
    return c[5], c[3] * 2            # data offset, row length in bytes


def render(text, w, h, path=SERIF_I, maxsize=None, align="center", scale=4):
    """Greyscale rows (0-255) of text fitted into w x h (drawn 4x larger and scaled down: smooth edges)."""
    from PIL import Image, ImageDraw, ImageFont
    size = (maxsize or h) * scale
    while True:
        f = ImageFont.truetype(path, size)
        b = f.getbbox(text)
        if b[2] - b[0] <= (w - 2) * scale and b[3] - b[1] <= (h - 2) * scale:
            break
        size -= 1
    im = Image.new("L", (w * scale, h * scale), 0)
    x = ((w * scale - (b[2] - b[0])) // 2 if align == "center" else scale) - b[0]
    ImageDraw.Draw(im).text((x, (h * scale - (b[3] - b[1])) // 2 - b[1]), text, font=f, fill=255)
    im = im.resize((w, h), Image.LANCZOS)
    return [[im.getpixel((x, y)) for x in range(w)] for y in range(h)], size / scale


def _put4(d, off, rowlen, x, y, n):
    o = off + y * rowlen + x // 2
    d[o] = (d[o] & 0xF0) | n if x % 2 == 0 else (d[o] & 0x0F) | (n << 4)


def patch_data00(data00):
    d = bytearray(data00)
    sec, vx, (x0, y0, x1, y1), text = JURA_TITLE
    v0 = sec * 2048
    sz = struct.unpack_from("<I", d, v0)[0]
    off, rowlen = _img(bytes(d[v0:v0 + sz]), vx)
    # measured on screen: values 2..9 bright -> dim green, 10 = dark outline (11-15 are another ramp: unused)
    w, h = x1 - x0, y1 - y0
    px, _ = render(text, w, h, maxsize=h - 2)
    ink = lambda x, y: 0 <= x < w and 0 <= y < h and px[y][x] >= 100
    for y in range(h):
        for x in range(w):
            g = px[y][x]
            if g >= 40:
                n = 2 + (255 - g) * 7 // 215
            elif any(ink(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):
                n = 10
            else:
                n = 0
            _put4(d, v0 + off, rowlen, x0 + x, y0 + y, n)
    return bytes(d)


def notice_rows(v):
    """[(y0, x1)] per line band: Japanese width (last used column + 1) of each 16-row line."""
    off, rowlen = _img(v, 704)
    out = []
    for k in range(5):
        xs = [x for y in range(16 * k, 16 * k + 16) for x in range(rowlen * 2)
              if (v[off + y * rowlen + x // 2] >> ((x & 1) * 4)) & 15 not in (0, 15)]
        out.append((16 * k, max(xs) + 2))
    return out


def patch_data0z(data0z):
    d = bytearray(data0z)
    sec, lines = NOTICE
    v0 = sec * 2048
    sz = struct.unpack_from("<I", d, v0)[0]
    v = bytes(d[v0:v0 + sz])
    off, rowlen = _img(v, 704)
    rows = notice_rows(v)
    size = min(render(text, x1, 16, maxsize=12)[1] for (y0, x1), text in zip(rows, lines))  # one size for all
    for (y0, x1), text in zip(rows, lines):
        px, _ = render(text, x1, 16, maxsize=size)
        for y in range(16):
            for x in range(rowlen * 2):
                g = px[y][x] if x < x1 else 0
                _put4(d, v0 + off, rowlen, x, y0 + y, 0 if g < 40 else 1 + (g - 40) * 13 // 215)
    return bytes(d)


def patch_data0v(data0v):
    d = bytearray(data0v)
    sec, line1, line2 = PLANET
    v0 = sec * 2048
    sz = struct.unpack_from("<I", d, v0)[0]
    v = bytes(d[v0:v0 + sz + 0x1000])
    # the caption sprites use palette row 616 (32 colours): 1..24 grey ramp dark -> white, 25 = black (adds nothing)
    def index(g):
        return 25 if g < 40 else 1 + (g - 40) * 23 // 215
    # line 1: strip in the big image
    off, rowlen = _img(v, 704)
    px, _ = render(line1, 240, 16, maxsize=13)
    for y in range(16):
        for x in range(240):
            d[v0 + off + (224 + y) * rowlen + x] = index(px[y][x])
    # line 2: three slices
    off, rowlen = _img(v, 640)
    px, _ = render(line2, 156, 20, maxsize=15)
    for k in range(3):
        for y in range(20):
            for x in range(52):
                d[v0 + off + (20 * k + y) * rowlen + 68 + x] = index(px[y][52 * k + x])
    return bytes(d)


if __name__ == "__main__":
    from PIL import Image
    dd = os.path.join(paths.DISCDIR, "D")
    # previews: notice and planet lines as grey pictures
    v0 = 127 * 2048
    z = patch_data0z(open(os.path.join(dd, "DATA0Z.DAT"), "rb").read())
    sz = struct.unpack_from("<I", z, v0)[0]
    v = z[v0:v0 + sz]
    off, rowlen = _img(v, 704)
    im = Image.new("L", (rowlen * 2, 80))
    im.putdata([((v[off + y * rowlen + x // 2] >> ((x & 1) * 4)) & 15) * 17 for y in range(80) for x in range(rowlen * 2)])
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save("captures/pictures3_notice.png")
    print("notice line widths", notice_rows(v))
    a = patch_data00(open(os.path.join(dd, "DATA00.DAT"), "rb").read())
    v0 = 5516 * 2048
    off, rowlen = _img(a[v0:v0 + 0x40000], 0)
    im = Image.new("L", (128, 16))
    im.putdata([(15 - ((a[v0 + off + y * rowlen + x // 2] >> ((x & 1) * 4)) & 15)) * 17 if (a[v0 + off + y * rowlen + x // 2] >> ((x & 1) * 4)) & 15 else 0
                for y in range(16) for x in range(128)])
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save("captures/pictures3_juratitle.png")
    p = patch_data0v(open(os.path.join(dd, "DATA0V.DAT"), "rb").read())
    v0 = 5789 * 2048
    v = p[v0:v0 + 0x30000]
    pal = [c for c in chunks(v) if c[0] == "clut" and c[2] == 256][0]
    pal = [struct.unpack_from("<H", v, pal[3] + 2 * k)[0] for k in range(256)]
    col = lambda i: ((pal[i] & 31) * 8, (pal[i] >> 5 & 31) * 8, (pal[i] >> 10 & 31) * 8)
    off, rowlen = _img(v, 704)
    im = Image.new("RGB", (240, 40))
    for y in range(16):
        for x in range(240):
            im.putpixel((x, y), col(v[off + (224 + y) * rowlen + x]))
    off, rowlen = _img(v, 640)
    for k in range(3):
        for y in range(20):
            for x in range(52):
                im.putpixel((42 + 52 * k + x, 20 + y), col(v[off + (20 * k + y) * rowlen + 68 + x]))
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save("captures/pictures3_planet.png")
