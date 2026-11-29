"""English letters for the game's 12x12 font (DATA03), drawn proportionally (each letter has its own width).

The letters replace glyphs English never needs: the full-width A-Z / a-z cells (198-251) get narrow letters
in the same order, punctuation and narrow digits go into the font's empty placeholder cells (boxes). Glyphs 0-768
are the same in all 22 chapter fonts, so every copy is patched; the file keeps its size (no memory change).
The game's full-width digits 0-9 (glyphs 1-10) stay as they are: number displays use them.

Letters are rendered from DejaVu Sans Bold with grey edges (palette $3820 is a grey ramp, index 14 brightest) and
the game's shadow (index 2, one pixel right and below).

  python tools/enfont.py [OUT.png]     (needs Pillow, no -I) writes tools/fonts/enfont.json (glyph, width per
                                       letter, pixels) + a preview; tools/enfont.py patch() uses the json.
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TTF = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
JSON = os.path.join(HERE, "fonts", "enfont.json")

UPPER = [g for g in range(198, 225) if g != 219]   # A-Z (219 is a junk cell)
LOWER = [g for g in range(225, 252) if g != 241]   # a-z (241 junk)
FREE = [18, 19, 20, 258, 259, 260, 261, 262] + list(range(712, 725)) + [767, 768]  # placeholder boxes
EXTRA = ".,'\"!?-:;()0123456789"
SPACE = 3          # width of a space in pixels
GAP = 1            # pixels between letters (shadow column)


def letters():
    m = {}
    for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
        m[c] = UPPER[i]
    for i, c in enumerate("abcdefghijklmnopqrstuvwxyz"):
        m[c] = LOWER[i]
    for i, c in enumerate(EXTRA):
        m[c] = FREE[i]
    return m


def render(size=10, top=0):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(TTF, size)
    asc = f.getmetrics()[0]
    out = {}
    for c, g in letters().items():
        im = Image.new("L", (24, 24), 0)
        d = ImageDraw.Draw(im)
        d.text((1, top + 9 - asc + 1), c, font=f, fill=255)   # baseline at row 9 (descenders rows 10-11)
        box = im.getbbox()
        x0 = box[0] if box else 1
        w = (box[2] - box[0]) if box else 2
        cov = [[im.getpixel((x0 + x, y)) if x < w else 0 for x in range(11)] for y in range(12)]
        ink = [[0] * 12 for _ in range(12)]
        for y in range(12):
            for x in range(11):
                a = cov[y][x]
                if a >= 40:
                    ink[y][x] = max(4, min(14, round(a * 14 / 255)))
        for y in range(11, -1, -1):        # shadow: right and below each ink pixel
            for x in range(11, -1, -1):
                if not ink[y][x] and ((x and ink[y][x - 1] >= 8) or (y and ink[y - 1][x] >= 8)
                                      or (x and y and ink[y - 1][x - 1] >= 8)):
                    ink[y][x] = 2
        lost = any(im.getpixel((x, y)) >= 40 for y in range(12, 24) for x in range(24)) or any(
            im.getpixel((x, y)) >= 40 for y in range(24) for x in range(x0 + 11, 24))
        out[c] = {"glyph": g, "width": min(w, 11) + GAP, "pix": ink, "clipped": lost}
    return out


def cell_bytes(pix):
    b = bytearray(72)
    for y in range(12):
        for x in range(12):
            b[y * 6 + x // 2] |= pix[y][x] << ((x & 1) * 4)
    return bytes(b)


def load():
    return json.load(open(JSON, encoding="utf8"))


def patch(data03):
    """Return DATA03 with the English letters written into all 22 chapter fonts."""
    import fonts
    d = bytearray(data03)
    for c, e in load()["letters"].items():
        cb = cell_bytes(e["pix"])
        for s, n in fonts.SECTORS:
            o = s * 2048 + e["glyph"] * 72
            d[o:o + 72] = cb
    return bytes(d)


def main():
    from PIL import Image
    g = render()
    json.dump({"space": SPACE, "letters": g}, open(JSON, "w", encoding="utf8"), ensure_ascii=False)
    bad = [c for c, e in g.items() if e["clipped"]]
    if bad:
        print("clipped:", "".join(bad))
    pal = [(0, 0, 60)] + [(min(255, i * 20), min(255, i * 20), min(255, i * 20)) for i in range(1, 16)]
    text = ["The quick brown fox jumps over", "the lazy dog. SPACE BATTLESHIP", "YAMATO! (Kodai, 2201: \"Fire?\")",
            "Passing Mars orbit; we'll reach"]
    sc = 4
    im = Image.new("RGB", (260 * sc, 13 * len(text) * sc), pal[0])
    for row, t in enumerate(text):
        x = 2
        for c in t:
            if c == " ":
                x += SPACE
                continue
            e = g[c]
            for yy in range(12):
                for xx in range(12):
                    v = e["pix"][yy][xx]
                    if v:
                        for a in range(sc):
                            for b in range(sc):
                                im.putpixel(((x + xx) * sc + a, (row * 13 + yy) * sc + b), pal[v])
            x += e["width"]
        print(row, x, "px")
    im.save(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "captures", "enfont.png"))


if __name__ == "__main__":
    main()
