"""English title logo (user's title: "Farewell to Space Battleship Yamato, Soldiers of Love").

The title picture file is the .vrm at DATA00 sector 143 (NOTES.md "Title screen"). Pieces redrawn in place, with
the colours each piece already uses (every pixel = the palette entry nearest in brightness):
- さらば (top half of the metallic "さらば / 宇宙戦艦" picture: two 8-bit layers of alternate columns + a faint copy) -> "Farewell to"
- 愛の戦士たち: three layers on the 4-bit logo sheet (page 0,256): outlined grey (u 60-168, v 204-228, drawn tinted
  red), red (u 80-184, v 108-128) and the soft glow behind it (u 80-196, v 76-108) -> "Soldiers of Love"
The red line's layout entries (DATA00 $394D4 ...) move down by SHIFT and right by SHIFT_X pixels (right-aligned under SPACE BATTLESHIP YAMATO), which
is then no longer covered.

  python tools/titlelogo.py OUT_DATA00 [preview.png]      (needs Pillow; reads work/disc1/D/DATA00.DAT)
"""
import os
import struct
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths

VRM = 143 * 2048
IMAGES = [(450, 260, 124, 248, 468), (322, 260, 124, 244, 61972), (194, 260, 124, 240, 122484),
          (66, 260, 124, 244, 182004), (0, 260, 64, 248, 242516)]   # x, y, w, h (halfwords), data offset
CLUTS = {0x3f21: 0x3F21, 0x3f1d: 0x3F1D, 0x3f1c: 0x3F1C, 0x3f1a: 0x3F1A}
SANS = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
SERIF = os.path.join(HERE, "fonts", "DejaVuSerif-Bold.ttf")
RED_ENTRIES = [0x394D4, 0x394F4, 0x39518, 0x39538, 0x3955C]
SHIFT = 16          # pixels down for "Soldiers of Love" (bar letters end at y 108, NEW GAME starts at 123)
SHIFT_X = 53        # pixels right: its last letter ends under the O of YAMATO (user, 2026-11-28; measured 211 -> 264)


def addr(tpage, u, v):
    """(byte offset in DATA00, nibble or None) of texture pixel (u, v) of a page."""
    px, py, depth = (tpage & 15) * 64, ((tpage >> 4) & 1) * 256, (tpage >> 7) & 3
    X = px + (u // 4 if depth == 0 else u // 2)
    Y = py + v
    sub = (u % 4) // 2 if depth == 0 else u & 1
    for ix, iy, w, h, off in IMAGES:
        if ix <= X < ix + w and iy <= Y < iy + h:
            o = VRM + off + (Y - iy) * w * 2 + (X - ix) * 2 + sub
            return o, (u & 1) if depth == 0 else None
    raise ValueError((tpage, u, v))


def get(d, tpage, u, v):
    o, nib = addr(tpage, u, v)
    return d[o] if nib is None else (d[o] >> (nib * 4)) & 15


def put(d, tpage, u, v, n):
    o, nib = addr(tpage, u, v)
    if nib is None:
        d[o] = n
    else:
        d[o] = (d[o] & (0xF0 if nib == 0 else 0x0F)) | (n << (nib * 4))


def palette(d, clut, n):
    """Palette colours from the vrm's CLUT chunks: chunk id = clut - $3F00 + $460 (16 colours per id)."""
    cid = clut - 0x3F00 + 0x460
    i = VRM + 4
    while True:
        t = struct.unpack_from("<I", d, i)[0]
        if t == 0x1B:
            i += 16
        elif t == 0x1C:
            r, cnt, off = struct.unpack_from("<HHI", d, i + 4)
            first = (cid - r) * 16
            if 0 <= first < cnt:
                n = min(n, cnt - first)
                return [struct.unpack_from("<H", d, VRM + off + 2 * (first + k))[0] for k in range(n)]
            i += 12
        elif t == 0x16:
            i += 4
        else:
            raise ValueError("palette %x not found" % clut)


def lum(c):
    r, g, b = (c & 31), (c >> 5) & 31, (c >> 10) & 31
    return max(r, g, b) * 8 + (r + g + b)   # brightness (red palette: red channel counts)


def text_mask(s, font, box_w, box_h, max_size, squeeze=0.78):
    """Largest lettering that fits the box; letters may be narrowed down to `squeeze` of their width."""
    for size in range(max_size, 6, -1):
        f = ImageFont.truetype(font, size)
        l, t, r, b = f.getbbox(s)
        if b - t <= box_h and (r - l) * squeeze <= box_w:
            im = Image.new("L", (r - l + 4, b - t + 4), 0)
            ImageDraw.Draw(im).text((2 - l, 2 - t), s, font=f, fill=255)
            im = im.crop(im.getbbox())
            if im.width > box_w:
                im = im.resize((box_w, im.height), Image.LANCZOS)
            out = Image.new("L", (box_w, box_h), 0)
            out.paste(im, ((box_w - im.width) // 2, (box_h - im.height) // 2))
            return out, size
    raise ValueError(s)


def paint(d, tpage, u0, v0, w, h, target, used, pal, keep=None):
    """Write target brightness (0..255, None = transparent) into the piece, nearest palette entry among `used`."""
    lums = {n: lum(pal[n]) for n in used if n}
    lo, hi = min(lums.values()), max(lums.values())
    for y in range(h):
        for x in range(w):
            if keep and keep(x, y):
                continue
            t = target.getpixel((x, y))
            if t is None or t < 0:
                n = 0
            else:
                want = lo + (hi - lo) * t / 255
                n = min(lums, key=lambda k: abs(lums[k] - want))
            put(d, tpage, u0 + x, v0 + y, n)


class Target:
    def __init__(self, w, h):
        self.w, self.h, self.px = w, h, [[-1] * w for _ in range(h)]

    def getpixel(self, xy):
        return self.px[xy[1]][xy[0]]


def lettering(mask, top=255, bottom=170, outline=0, glow=False):
    """Body with a top-to-bottom gradient and a one-pixel dark outline (like the Japanese pieces)."""
    w, h = mask.size
    body = mask.point(lambda p: 255 if p >= 110 else 0)
    ring = body.filter(ImageFilter.MaxFilter(3))
    t = Target(w, h)
    ys = [y for y in range(h) for x in range(w) if body.getpixel((x, y))]
    y0, y1 = (min(ys), max(ys)) if ys else (0, h)
    for y in range(h):
        for x in range(w):
            if body.getpixel((x, y)):
                f = (y - y0) / max(1, y1 - y0)
                t.px[y][x] = int(top + (bottom - top) * f)
            elif ring.getpixel((x, y)):
                t.px[y][x] = outline
    return t


def glow_target(mask, w, h):
    m = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3))
    t = Target(w, h)
    for y in range(h):
        for x in range(w):
            p = m.getpixel((x, y))
            t.px[y][x] = min(255, p * 2) if p > 12 else -1
    return t


def build(d0):
    d = bytearray(d0)
    # --- "Farewell to" in place of さらば (keep 宇宙戦艦 below row CUT and the rule line)
    tp, u0, v0, w, h = 0xB5, 100, 200, 96, 48
    pal = palette(d, 0x3F21, 256)
    used = {get(d, tp, u0 + x, v0 + y) for y in range(h) for x in range(w)}
    # the long rule under さらば: the row in 14..30 with the most ink right of the glyphs (x 70..95)
    top_rows = max(range(14, 31), key=lambda y: sum(1 for x in range(70, 96) if get(d, tp, u0 + x, v0 + y)))
    while sum(1 for x in range(70, 96) if get(d, tp, u0 + x, v0 + top_rows - 1)) > 10:
        top_rows -= 1     # rule is more than one row thick
    mask, size = text_mask("Farewell to", SANS, w - 24, top_rows - 2, 20)
    full = Image.new("L", (w, h), 0)
    full.paste(mask, (0, 0))
    t = lettering(full, top=255, bottom=120)
    paint(d, tp, u0, v0, w, h, t, used, pal, keep=lambda x, y: y >= top_rows)   # faint additive copy
    # The visible picture is two layers drawn on top of each other, each holding alternate columns
    # (page 192 u 76-172 v 92-140, and page 320 u 4-100 v 200-248). The new lettering goes whole into the
    # first; the second's top part is cleared.
    A, B = (0x93, 76, 92), (0x95, 4, 200)
    used = {get(d, l[0], l[1] + x, l[2] + y) for l in (A, B) for y in range(h) for x in range(w)}
    paint(d, A[0], A[1], A[2], w, h, t, used, pal, keep=lambda x, y: y >= top_rows)
    clear = Target(w, h)
    paint(d, B[0], B[1], B[2], w, h, clear, used, pal, keep=lambda x, y: y >= top_rows)
    # Pulsing shine overlays, one per character (layout DATA00 $3A274..., clut $3F23), cut from a copy of the logo
    # on the 4-bit sheet (u 80-244, v 52-76; sheet u = picture column + 78). The さらば part (u 80-148) is
    # redrawn from the new lettering.
    spal = palette(d, 0x3F23, 16)
    su, sw = 80, 68
    sl = full.crop((su - 78, 0, su - 78 + sw, 24))
    st = lettering(sl, top=255, bottom=150)
    sused = {get(d, 0x30, su + x, 52 + y) for y in range(24) for x in range(sw)}
    paint(d, 0x30, su, 52, sw, 24, st, sused | {0}, spal)
    # --- "Soldiers of Love": outlined grey layer (tinted red when drawn), red layer, glow
    for (tp, clut, u0, v0, w, h, kind) in [(0x30, 0x3F1D, 60, 204, 108, 24, "outline"),
                                           (0x30, 0x3F1A, 80, 108, 104, 20, "red"),
                                           (0x30, 0x3F1C, 80, 76, 116, 32, "glow")]:
        pal = palette(d, clut, 16)
        used = {get(d, tp, u0 + x, v0 + y) for y in range(h) for x in range(w)} - {0}
        mask, size = text_mask("Soldiers of Love", SERIF, 104, 18, 20)
        full = Image.new("L", (w, h), 0)
        full.paste(mask, ((w - 104) // 2, (h - 18) // 2))
        t = glow_target(full, w, h) if kind == "glow" else lettering(full, 255, 150 if kind == "red" else 190)
        paint(d, tp, u0, v0, w, h, t, used | {0}, pal)
    # --- move the red line under the bar
    for o in RED_ENTRIES:
        x0, y0, x1, y1, sx0, sy0, sx1, sy1 = struct.unpack_from("<hhhhhhhh", d, o + 8)
        struct.pack_into("<hhhhhhhh", d, o + 8, x0 + SHIFT_X, y0 + SHIFT, x1 + SHIFT_X, y1 + SHIFT, sx0 + 15 * SHIFT_X,
                         sy0 + 15 * SHIFT, sx1 + 15 * SHIFT_X, sy1 + 15 * SHIFT)
    return bytes(d)


def preview(d, out):
    sys.path.insert(0, HERE)
    pieces = [(0xB5, 0x3F21, 100, 200, 96, 48, 8), (0x30, 0x3F1D, 60, 204, 108, 24, 4),
              (0x30, 0x3F1A, 80, 108, 104, 20, 4), (0x30, 0x3F1C, 80, 76, 116, 32, 4)]
    ims = []
    for tp, clut, u0, v0, w, h, bits in pieces:
        pal = palette(d, clut, 256 if bits == 8 else 16)
        im = Image.new("RGB", (w, h), (60, 0, 60))
        for y in range(h):
            for x in range(w):
                c = pal[get(d, tp, u0 + x, v0 + y)]
                if c:
                    im.putpixel((x, y), ((c & 31) * 8, (c >> 5 & 31) * 8, (c >> 10 & 31) * 8))
        ims.append(im.resize((w * 3, h * 3), Image.NEAREST))
    m = Image.new("RGB", (max(i.width for i in ims), sum(i.height + 6 for i in ims)), (30, 30, 30))
    y = 0
    for i in ims:
        m.paste(i, (0, y))
        y += i.height + 6
    m.save(out)


if __name__ == "__main__":
    src = open(os.path.join(paths.discdir(1), "D", "DATA00.DAT"), "rb").read()
    out = build(src)
    open(sys.argv[1], "wb").write(out)
    if len(sys.argv) > 2:
        preview(out, sys.argv[2])
