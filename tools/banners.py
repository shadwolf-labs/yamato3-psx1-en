"""MISSION banners in English (copied from Saraba, Game 2; Game 3 has one banner, at DATA00 $682C6C) (the red/white brush banner that opens each battle).

Each battle's opening scene (a DATA00 scene block) holds a picture list with one 4-bit image loaded at video
memory (704,256) (palettes $258 red = the MISSION header, $259 white = the mission text, sometimes $25A) and,
after it, a layout table: u32 count, then 32-byte pieces {u16 tpage $1B, u16 palette, u16 mode, u16 clut,
s16 x0 y0 x1 y1 (screen, from the centre), s16 the same x15 (start of the zoom), u8 u0 v0 u1 v1 u1-1 v1-1,
u16 code}. Pieces 1-2 are the header (drawn above and below; rows 0-15 of the image, kept). The other pieces
cut the Japanese text out of the image. Here the image rows from 16 down are redrawn with the English (DejaVu
Serif Bold Italic, light ink 14 with the image's grey ramp, background 15 as before) and the text pieces are
re-pointed: one piece per English line, centred; spare pieces become empty.

  build(data00) -> data00                          python tools/banners.py OUT.png   (preview sheet)
"""
import json
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "DejaVuSerif-BoldItalic.ttf")

# image size (w halfwords, h rows) -> English, in the order the banners are stored
TEXT = [            # Game 3: one banner (敵艦隊を撃破せよ!!), Saraba's English for the same text
    "Destroy the enemy fleet!!",
]
TOP = 16          # first image row of the text (rows 0-15: the MISSION header)
MAXW = 248


def find_lists(d):
    """-> [(list offset, image offset, w, h, layout table offset)] in stored order"""
    out = []
    pat = bytes.fromhex("1b000000c0020001")
    i = d.find(pat)
    while i >= 0:
        w, h, off = struct.unpack_from("<HHI", d, i + 8)
        lst = i - 16
        if 0 < w <= 64 and 0 < h <= 128 and struct.unpack_from("<I", d, lst + 4)[0] == 0x1C:
            tot = struct.unpack_from("<I", d, lst)[0]
            pals = []
            k = lst + 4
            while True:
                t = struct.unpack_from("<I", d, k)[0]
                if t == 0x1B:
                    k += 16
                elif t == 0x1C:
                    pals.append(struct.unpack_from("<H", d, k + 4)[0])
                    k += 12
                elif t == 0x16:
                    k += 4
                else:
                    break
            tab = None
            for o in range(lst + tot, lst + tot + 0x8000, 4):
                n = struct.unpack_from("<I", d, o)[0]
                if 1 <= n <= 10 and struct.unpack_from("<H", d, o + 4)[0] == 0x1B and \
                        struct.unpack_from("<H", d, o + 6)[0] in pals:
                    tab = o
                    break
            out.append((lst, lst + off, w, h, tab))
        i = d.find(pat, i + 1)
    return out


def layout(text, h, nbody, span, maxw=MAXW):
    """-> (font size, line height, [(line image, [piece widths])]) that fits: pieces <= nbody, image bands, span.
    A line wider than one piece (248 px) is cut into two pieces side by side, as the original banners do."""
    from PIL import Image, ImageDraw, ImageFont
    best = None
    for size in range(20, 9, -1):
        f = ImageFont.truetype(FONT, size)

        def width(t):
            l, _, r, _ = f.getbbox(t)
            return r - l + 8                   # italic overhang
        lh = size + 5
        for lw in (maxw, 300):
            words, lines, cur = text.split(), [], ""
            for wd in words:
                t = (cur + " " + wd).strip()
                if width(t) <= lw:
                    cur = t
                else:
                    lines.append(cur)
                    cur = wd
            lines.append(cur)
            pieces = sum((width(ln) + maxw - 1) // maxw for ln in lines)
            if pieces <= nbody and TOP + pieces * lh <= h and len(lines) * lh <= span + (8 if len(lines) == 1 else 4) and all(width(ln) <= 300 for ln in lines):
                best = (size, lh, lines, f)
                break
        if best:
            break
    size, lh, lines, f = best
    out = []
    for ln in lines:
        l, t, r, b = f.getbbox(ln)
        im = Image.new("L", (r - l + 8, lh), 0)
        ImageDraw.Draw(im).text((3 - l, (lh - (b - t)) // 2 - t), ln, font=f, fill=255)
        ws = [min(maxw, im.width - k) for k in range(0, im.width, maxw)]
        out.append((im, ws))
    return size, lh, out


def build(d0, report=False):
    d = bytearray(d0)
    seen = {}
    lists = find_lists(bytes(d0))
    keys = []
    for lst, img, w, h, tab in lists:
        k = bytes(d0[img:img + w * h * 2])
        if k not in seen:
            seen[k] = len(seen)
        keys.append(seen[k])
    assert len(seen) == len(TEXT), (len(seen), len(TEXT))
    for (lst, img, w, h, tab), n in zip(lists, keys):
        text = TEXT[n]
        cnt = struct.unpack_from("<I", d, tab)[0]
        ents = [tab + 4 + 32 * e for e in range(cnt)]
        head = [e for e in ents if struct.unpack_from("<H", d, e + 2)[0] == 0x258]
        body = [e for e in ents if e not in head]
        top = struct.unpack_from("<h", d, head[0] + 14)[0]          # header y1 (upper) ... y0 (lower)
        bot = struct.unpack_from("<h", d, head[1] + 10)[0]
        size, lh, lines = layout(text, h, len(body), bot - top, min(MAXW, w * 4 - 2))
        for y in range(TOP, h):                                    # clear the text rows
            d[img + y * w * 2:img + (y + 1) * w * 2] = bytes([0xFF]) * (w * 2)
        y0 = top + (bot - top - len(lines) * lh) // 2
        clut = struct.unpack_from("<H", d, body[0] + 6)[0]
        pieces = []                                                # (screen x0, y0, image band, u0, width)
        band = 0
        for k, (im, ws) in enumerate(lines):
            sx = -(im.width // 2)
            u = 0
            for pw in ws:
                v = TOP + band * lh
                for yy in range(lh):
                    for xx in range(pw):
                        a = im.getpixel((u + xx, yy))
                        if a > 24:
                            q = img + (v + yy) * w * 2 + xx // 2
                            c = 1 + a * 13 // 255
                            d[q] = (d[q] & (0xF0 if xx & 1 == 0 else 0x0F)) | (c << ((xx & 1) * 4))
                pieces.append((sx + u, y0 + k * lh, v, pw))
                u += pw
                band += 1
        for k, e in enumerate(body):
            if k < len(pieces):
                sx, sy, v, pw = pieces[k]
                x0, x1, sy0, sy1 = sx, sx + pw, sy, sy + lh
                u0, v0, u1, v1 = 0, v, pw, v + lh
            else:
                x0 = x1 = sy0 = sy1 = 0
                u0 = v0 = u1 = v1 = 0
            struct.pack_into("<H", d, e + 2, 0x259)
            struct.pack_into("<H", d, e + 6, clut)
            struct.pack_into("<4h", d, e + 8, x0, sy0, x1, sy1)
            struct.pack_into("<4h", d, e + 16, x0 * 15, sy0 * 15, x1 * 15, sy1 * 15)
            struct.pack_into("<6B", d, e + 24, u0, v0, min(u1, 255), v1, max(min(u1, 255) - 1, 0), max(v1 - 1, 0))
        if report:
            print("banner %2d at %x: %d lines, size %d: %s" % (n, lst, len(lines), size, text))
    return bytes(d)


if __name__ == "__main__":
    import sys
    from PIL import Image, ImageDraw
    sys.path.insert(0, HERE)
    import paths
    d0 = open(os.path.join(paths.DISCDIR, "D", "DATA00.DAT"), "rb").read()
    d = build(d0, report=True)
    done, tiles = set(), []
    for lst, img, w, h, tab in find_lists(d):        # draw each banner as the game would: pieces on a canvas
        if img in done:
            continue
        done.add(img)
        cv = Image.new("L", (320, 140), 30)
        cnt = struct.unpack_from("<I", d, tab)[0]
        for e in range(cnt):
            b = tab + 4 + 32 * e
            x0, y0, x1, y1 = struct.unpack_from("<4h", d, b + 8)
            u0, v0, u1, v1 = d[b + 24:b + 28]
            for yy in range(v1 - v0):
                for xx in range(u1 - u0):
                    q = img + (v0 + yy) * w * 2 + (u0 + xx) // 2
                    c = (d[q] >> (((u0 + xx) & 1) * 4)) & 15
                    if c not in (0, 15):
                        cv.putpixel((160 + x0 + xx, 70 + y0 + yy), 255 if c > 12 else 40 + c * 15)
        tiles.append(cv)
    sheet = Image.new("L", (2 * 320, (len(tiles) + 1) // 2 * 140))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 2) * 320, (i // 2) * 140))
    sheet.save(sys.argv[1])
