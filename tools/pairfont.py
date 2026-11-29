"""Two-letter glyphs for the menu / battle labels (DATA00 texts).

The game lays these labels out itself: one 12-px slot per record, centred (checked: test_u1, "Nav" came out as
"N a v"). So English goes two letters per record: each record's glyph is a picture of a letter pair, 6 px per
letter. The pictures go into font cells that English never needs (the Japanese kana/kanji of glyphs 0-768,
identical in all 22 chapter fonts), see tools/menutext.py. Letters are DejaVu Sans Bold squeezed to 5 px wide,
grey edges (palette $3820 ramp 0-14) and the game's shadow (2, one pixel right and below), like tools/enfont.py.

  python tools/pairfont.py OUT.png "Label one" "Label two" ...      preview (needs Pillow)
"""
import os
import sys
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
TTF = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
CELL = 12
HALF = 6
TOP = 2            # first ink row (letters stand on row 10, like enfont)


@lru_cache(None)
def letter(c):
    """c -> 12 rows of up to 5 grey levels (0-14) wide, ink only (no shadow)"""
    from PIL import Image, ImageDraw, ImageFont
    if c == " ":
        return [[0] * 5 for _ in range(CELL)]
    f = ImageFont.truetype(TTF, 10)
    l, t, r, b = f.getbbox(c)
    w = max(1, r - l)
    im = Image.new("L", (w + 2, 16), 0)
    ImageDraw.Draw(im).text((1 - l, 0), c, font=f, fill=255)
    asc = f.getbbox("H")[1]
    im = im.crop((0, asc, w + 2, asc + 10))                     # cap top .. baseline + descender
    ink = im.getbbox() or (0, 0, 1, 1)
    im = im.crop((ink[0], 0, ink[2], 10))
    tw = min(5, im.width) if c not in "il.,:;'!|" else min(3, im.width)
    im = im.resize((max(1, tw), 10), Image.LANCZOS)
    rows = [[0] * 5 for _ in range(CELL)]
    off = (5 - im.width) // 2
    for y in range(10):
        for x in range(im.width):
            v = im.getpixel((x, y))
            rows[TOP + y][off + x] = 0 if v < 40 else min(14, 3 + v * 12 // 255)
    return rows


def pair(a, b):
    """two characters -> 12x12 grey cell (0 = clear, 2 = shadow, 3-14 ink)"""
    px = [[0] * CELL for _ in range(CELL)]
    for k, c in enumerate((a, b)):
        g = letter(c)
        for y in range(CELL):
            for x in range(5):
                if g[y][x]:
                    px[y][k * HALF + x] = g[y][x]
    for y in range(CELL - 1, -1, -1):                              # shadow: one pixel right and below
        for x in range(CELL - 1, -1, -1):
            if px[y][x] == 0 and y and x and px[y - 1][x - 1] > 2:
                px[y][x] = 2
    return px


def pairs_of(text):
    """one line of text -> list of 2-letter strings (the last padded with a space)"""
    s = text if len(text) % 2 == 0 else text + " "
    return [s[i:i + 2] for i in range(0, len(s), 2)]


if __name__ == "__main__":
    from PIL import Image
    lines = sys.argv[2:] or ["Main Gun 1", "Set Course", "Warp", "Crew", "Navigation", "Cosmo Tiger 1",
                             "Moves left: 10", "Susumu Kodai", "Andromeda", "Repairs", "Wave-Motion Gun"]
    im = Image.new("RGB", (16 * CELL, len(lines) * 16), (10, 20, 60))
    for n, t in enumerate(lines):
        for k, p in enumerate(pairs_of(t)):
            px = pair(*p)
            for y in range(CELL):
                for x in range(CELL):
                    v = px[y][x]
                    if v:
                        c = (0, 0, 0) if v == 2 else (v * 18,) * 3
                        im.putpixel((k * CELL + x, n * 16 + y), c)
    im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(sys.argv[1])
