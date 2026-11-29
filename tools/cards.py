r"""Crew profile cards in the attract demo (pmap\H*.vrm, DATA01): the bio text is redrawn in English.

Each card image (4-bit, colours from a grey ramp drawn additively: 15 = black = nothing, 14 = brightest ink) holds
the Japanese bio in two blocks shown by two sprites: block 1 = the start of every line (top right of the image),
block 2 = the line endings (below it). The English goes into block 1 only (right-aligned, one line per Japanese
line, squeezed or smaller if needed); block 2's letters are erased.
Text: script/cards_en.json.   python tools/cards.py -> previews captures/cards_en_*.png
"""
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import paths
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vrm import chunks

TTF = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
EN = os.path.join(HERE, "..", "script", "cards_en.json")
BIN = os.path.join(HERE, "fonts", "cards.json")   # rendered text (build.py runs without Pillow)
CARDS = {"H00": 0, "H01": 68, "H02": 139, "H03": 211, "H04": 298, "H05": 370, "H06": 441, "H07": 513, "H09": 650,
         "H11": 771}
XTEXT = 100   # the sketch is left of this
XMIN = {"H11": 121}   # leftmost column the first sprite shows (block finder includes sketch there)
RMARGIN = {"H04": 8, "H06": 8}  # the next card (Ota, Aihara) is 8 pixels narrower and shows this strip of video memory
# H12X: Sado's and the Analyzer's cards, whole lines, left-aligned: (x0, y0, x1, y1, text key); erase rows 104..
SPECIAL = {"H12X": (838, 104, [(3, 106, 172, 160, "H12X_sado"), (3, 164, 148, 205, "H12X_analyzer")])}


def _img(vrm):
    c = [k for k in chunks(vrm) if k[0] == "img"][0]
    _, x, y, w, h, off = c
    return off, w * 2, w * 4, h


def _get(b, off, W2, x, y):
    v = b[off + y * W2 + x // 2]
    return (v >> 4) if x & 1 else (v & 15)


def _put(b, off, W2, x, y, v):
    a = off + y * W2 + x // 2
    b[a] = (b[a] & 0x0F) | (v << 4) if x & 1 else (b[a] & 0xF0) | v


def blocks(vrm):
    """[(x0, y0, x1, y1)] of the text blocks: ink rows right of x 150 (only text there), separated by >= 3 blank
    rows; each block's left edge = where the ink stops having gaps under 7 pixels, coming from the right."""
    off, W2, W, H = _img(vrm)
    ink = lambda x, y: _get(vrm, off, W2, x, y) != 15
    rows = [y for y in range(min(H, 100)) if any(ink(x, y) for x in range(150, W))]
    out, cur = [], []
    for y in rows:
        if cur and y - cur[-1] > 3:
            out.append(cur)
            cur = []
        cur.append(y)
    if cur:
        out.append(cur)
    res = []
    for g in out:
        cols = [any(ink(x, y) for y in g) for x in range(W)]
        xr = max(x for x in range(W) if cols[x])
        x, gap, x0 = xr, 0, xr
        while x >= XTEXT:
            if cols[x]:
                x0, gap = x, 0
            else:
                gap += 1
                if gap >= 7:
                    break
            x -= 1
        res.append((x0, g[0], xr, g[-1]))
    return res


def render(lines, width, height, left=False):
    """-> rows of levels 0..14 (0 = nothing), lines right-aligned (or left-aligned)"""
    from PIL import Image, ImageDraw, ImageFont
    n = len(lines)
    pitch = height / n
    size = int(pitch * 1.05) + 1
    while True:
        f = ImageFont.truetype(TTF, size * 4)
        dr = ImageDraw.Draw(Image.new("L", (8, 8)))
        wid = max(dr.textlength(t, font=f) for t in lines) / 4
        asc, desc = f.getmetrics()
        if wid * 0.72 <= width - 1 and (asc + desc) / 4 <= pitch + 2:
            break
        size -= 1
    sx = min(1.0, (width - 1) / wid)
    out = [[0] * width for _ in range(height)]
    for i, t in enumerate(lines):
        tw = dr.textlength(t, font=f)
        m = Image.new("L", (int(tw) + 8, (asc + desc) + 8), 0)
        ImageDraw.Draw(m).text((4, 4), t, font=f, fill=255)
        w2 = max(1, int(round(m.width / 4 * sx)))
        h2 = max(1, int(round(m.height / 4)))
        m = m.resize((w2, h2), Image.LANCZOS)
        p = m.load()
        oy = int(round(i * pitch + (pitch - h2) / 2))
        ox = 0 if left else width - w2
        for y in range(h2):
            for x in range(w2):
                if 0 <= oy + y < height and 0 <= ox + x < width:
                    out[oy + y][ox + x] = max(out[oy + y][ox + x], int(round(p[x, y] / 255 * 14)))
    return out


def patch(name):
    sec = CARDS[name]
    en = json.load(open(EN, encoding="utf-8"))[name]["en"]

    def fn(vrm):
        b = bytearray(vrm)
        off, W2, W, H = _img(vrm)
        bl = blocks(vrm)
        x0, y0, x1, y1 = bl[0]
        x0 = max(x0, XMIN.get(name, 0))
        x1 -= RMARGIN.get(name, 0)
        for y in range(y0, y1 + 1):         # erase block 1
            for x in range(max(0, x0 - 8), W):
                _put(b, off, W2, x, y, 15)
        for y in range(y1 + 1, H):          # and the line endings below it (some sit left of x 150)
            for x in range(x0 - 6, W):
                _put(b, off, W2, x, y, 15)
        key = "%s/%dx%d/%s" % (name, x1 - x0 + 1, y1 - y0 + 1, "|".join(en))
        cache = json.load(open(BIN)) if os.path.exists(BIN) else {}
        px = cache.get(key) or render(en, x1 - x0 + 1, y1 - y0 + 1)
        for i, row in enumerate(px):
            for j, v in enumerate(row):
                if v:
                    _put(b, off, W2, x0 + j, y0 + i, 15 - v if False else v)
        return bytes(b)
    return 1, sec, fn


def patch_special(name):
    sec, erase_y, boxes = SPECIAL[name]
    texts = json.load(open(EN, encoding="utf-8"))

    def fn(vrm):
        b = bytearray(vrm)
        off, W2, W, H = _img(vrm)
        for y in range(erase_y, H):
            for x in range(W):
                _put(b, off, W2, x, y, 15)
        cache = json.load(open(BIN)) if os.path.exists(BIN) else {}
        for x0, y0, x1, y1, key in boxes:
            en = texts[key]["en"]
            ck = "%s/%dx%d/%s" % (key, x1 - x0 + 1, y1 - y0 + 1, "|".join(en))
            px = cache.get(ck) or render(en, x1 - x0 + 1, y1 - y0 + 1, left=True)
            for i, row in enumerate(px):
                for j, v in enumerate(row):
                    if v:
                        _put(b, off, W2, x0 + j, y0 + i, v)
        return bytes(b)
    return 1, sec, fn


def patches():
    return [patch(n) for n in CARDS] + [patch_special(n) for n in SPECIAL]


if __name__ == "__main__":
    from PIL import Image
    from refs import refs
    d1 = open(os.path.join(paths.DISCDIR, "DATA01.DAT"), "rb").read()
    tiles, cache = [], {}
    for n, sec in CARDS.items():
        cnt = max(r["count"] for r in refs() if r["arc"] == 1 and r["sector"] == sec)
        v = d1[sec * 2048:(sec + cnt) * 2048]
        x0, y0, x1, y1 = blocks(v)[0]
        x0 = max(x0, XMIN.get(n, 0))
        x1 -= RMARGIN.get(n, 0)
        en = json.load(open(EN, encoding="utf-8"))[n]["en"]
        cache["%s/%dx%d/%s" % (n, x1 - x0 + 1, y1 - y0 + 1, "|".join(en))] = render(en, x1 - x0 + 1, y1 - y0 + 1)
        new = patch(n)[2](v)
        off, W2, W, H = _img(new)
        im = Image.new("L", (W, min(H, 100)))
        p = im.load()
        for y in range(min(H, 100)):
            for x in range(W):
                c = _get(new, off, W2, x, y)
                p[x, y] = 0 if c == 15 else c * 18
        tiles.append(im)
    texts = json.load(open(EN, encoding="utf-8"))
    for n, (sec, ey, boxes) in SPECIAL.items():
        for x0, y0, x1, y1, key in boxes:
            en = texts[key]["en"]
            cache["%s/%dx%d/%s" % (key, x1 - x0 + 1, y1 - y0 + 1, "|".join(en))] = render(en, x1 - x0 + 1, y1 - y0 + 1, left=True)
        cnt = max(r["count"] for r in refs() if r["arc"] == 1 and r["sector"] == sec)
        v = d1[sec * 2048:(sec + cnt) * 2048]
        json.dump(cache, open(BIN, "w"))
        new = patch_special(n)[2](v)
        off, W2, W, H = _img(new)
        im = Image.new("L", (W, H))
        p = im.load()
        for y in range(H):
            for x in range(W):
                c = _get(new, off, W2, x, y)
                p[x, y] = 0 if c == 15 else c * 18
        im.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(HERE, "..", "captures", "cards_h12x.png"))
    json.dump(cache, open(BIN, "w"))
    c = Image.new("L", (2 * 260, 5 * 104), 60)
    for k, im in enumerate(tiles):
        c.paste(im, ((k % 2) * 260, (k // 2) * 104))
    c.resize((c.width * 2, c.height * 2), Image.NEAREST).save(os.path.join(HERE, "..", "captures", "cards_en.png"))
