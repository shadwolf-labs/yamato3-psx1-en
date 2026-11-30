"""Eternal Jura ending: staff credit cards and the "now on sale" advert, in English (pictures).

The last Jura scene (DATA0Z scene block 26 at $889800) draws them as 32-byte sprite pieces (in the block's main
part: {u16 ?, u16 palette id, u16 tpage, u16 clut, s16 x0 y0 x1 y1 (x from centre), the same x15, u8 u0 v0 u1 v1
u1-1 v1-1, u16 code}) from 8-bit images (Game 2's scene-card layout):
  credits  palette 616, background 17 (clear), letters 1 dark .. 16 bright
           image A = list $897000 image 1 (x640, 124 px wide; tpage $BA), image B = image 2 (x704, 252; tpage $BB)
  advert   list $8AE000 image 1 (x704, 252 x 196; tpage $BB), palette 616, background 28, letters 1 .. 27
Each card's pieces are redrawn in their own boxes; a box too narrow for the English is moved to spare clear space
of the same image (A x 68-124 below row 64: no sprite of the scene draws it) and its sprite re-pointed.
The sprite pieces are in the block's main part, which insert.py copies to DATA03: patch DATA0Z before that.

  patch(data0z) -> data0z            python tools/endcards.py OUT.png   (preview)
"""
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
SERIF_I = os.path.join(HERE, "fonts", "DejaVuSerif-BoldItalic.ttf")
COND = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf")

IMG_A = (0x897000 + 584, 124)        # (pixel offset, bytes a row)
IMG_B = (0x897000 + 30344, 252)
IMG_AD = (0x8AE000 + 116, 252)
TP_A, TP_B = 0xBA, 0xBB

# (sprite entry, image, original uv, new uv or None (same), new tpage or None, background, lines, font, align)
CARDS = [
    # 声の出演 / 井上喜久子
    # (image B's bottom strip is re-shared: 制作 moves to image A, so Matsumoto gets 100 px instead of 72)
    (0x892E54, IMG_B, (164, 224, 216, 240), (192, 224, 244, 240), None, 17, ["Voice"], SERIF_I, "right"),
    (0x892E74, IMG_B, (72, 224, 164, 248), (100, 224, 192, 248), None, 17, ["Kikuko Inoue"], SERIF_I, "right"),
    # 制作 / ㈱バンダイ ㈱ベック開発3部 (two 56-px slices side by side of one 112x32 block)
    (0x892E98, IMG_B, (216, 224, 244, 240), (68, 64, 124, 80), TP_A, 17, ["Production"], SERIF_I, "left"),
    # 原作・総設定・監修 / 松本零士
    (0x892F1C, IMG_A, (0, 224, 104, 240), None, None, 17, ["Creator & Supervisor"], SERIF_I, "right"),
    (0x892EFC, IMG_B, (0, 224, 72, 248), (0, 224, 100, 248), None, 17, ["Leiji Matsumoto"], SERIF_I, "right"),
    # advert 好評発売中!! and the two games
    (0x892F58, IMG_AD, (0, 116, 116, 140), None, None, 28, ["Now on Sale!!"], SERIF_I, "center"),
    (0x892F9C, IMG_AD, (0, 140, 132, 180), None, None, 28,
     ["SLPS 01900", "Space Battleship Yamato", "The Faraway Planet Iscandar"], COND, "center"),
    (0x892FE0, IMG_AD, (136, 108, 236, 148), None, None, 28,
     ["SLPS 02761~3", "Farewell to Space", "Battleship Yamato:", "Soldiers of Love"], COND, "center"),
]
PROD = (0x892EB8, 0x892ED8)          # the two slices: uv (68,0)-(124,32) and (68,32)-(124,64), screen side by side
PROD_TEXT = ["Bandai Co., Ltd.", "BEC Dev. Section 3"]


def get(d, img, x, y):
    return d[img[0] + y * img[1] + x]


def put(d, img, x, y, v):
    d[img[0] + y * img[1] + x] = v


TITLE_PX, NAME_PX = 13, 15            # letter heights (font size) of credit titles / names
MIN_SQUEEZE = 0.72                    # a line wider than its box is narrowed down to this, then made smaller


def render(lines, w, h, font, align, bg, size=None):
    """-> rows of indices (bg = clear, 1 .. bg-1 dark -> bright). size: font size in pixels (None: fit)"""
    from PIL import Image, ImageDraw, ImageFont
    lh = h // len(lines)
    size = size or lh + 4
    while True:
        f = ImageFont.truetype(font, size * 4)
        asc = f.getbbox("Hg")
        hh = asc[3] - asc[1]
        ws = [f.getbbox(t)[2] - f.getbbox(t)[0] for t in lines]
        if hh <= (lh - 1) * 4 and max(ws) * MIN_SQUEEZE <= (w - 2) * 4:
            break
        size -= 1
    out = Image.new("L", (w * 4, h * 4), 0)
    for k, t in enumerate(lines):
        l, tt, r, b = f.getbbox(t)
        im = Image.new("L", (r - l + 8, lh * 4), 0)
        ImageDraw.Draw(im).text((4 - l, (lh * 4 - hh) // 2 - asc[1]), t, font=f, fill=255)
        if im.width > (w - 2) * 4:
            im = im.resize(((w - 2) * 4, im.height), Image.LANCZOS)
        x = {"left": 0, "right": w * 4 - im.width, "center": (w * 4 - im.width) // 2}[align]
        out.paste(im, (x, k * lh * 4))
    out = out.resize((w, h), Image.LANCZOS)
    return [[bg if out.getpixel((x, y)) < 40 else max(1, min(bg - 1, round(out.getpixel((x, y)) * (bg - 1) / 255)))
             for x in range(w)] for y in range(h)]


def fill(d, img, box, px):
    u0, v0, u1, v1 = box
    for y in range(v1 - v0):
        for x in range(u1 - u0):
            put(d, img, u0 + x, v0 + y, px[y][x])


def clear(d, img, box, bg):
    u0, v0, u1, v1 = box
    for y in range(v0, v1):
        for x in range(u0, u1):
            put(d, img, x, y, bg)


def repoint(d, o, uv, tpage=None, right=False):
    x0, y0, x1, y1 = struct.unpack_from("<4h", d, o + 8)
    u0, v0, u1, v1 = uv
    if right:                    # keep the right edge (right-aligned credits)
        x0 = x1 - (u1 - u0)
    else:
        x1 = x0 + (u1 - u0)
    y1 = y0 + (v1 - v0)
    struct.pack_into("<8h", d, o + 8, x0, y0, x1, y1, x0 * 15, y0 * 15, x1 * 15, y1 * 15)
    d[o + 24:o + 30] = bytes([u0, v0, u1, v1, u1 - 1, v1 - 1])
    if tpage is not None:
        struct.pack_into("<H", d, o + 4, tpage)


def patch(d0):
    d = bytearray(d0)
    for o, img, uv, new, tp, bg, lines, font, align in CARDS:     # first clear every old piece
        assert tuple(d[o + 24:o + 28]) == uv, hex(o)
        clear(d, img, uv, bg)
    for o, img, uv, new, tp, bg, lines, font, align in CARDS:
        box = new or uv
        dest = IMG_A if tp == TP_A else img
        if new:
            # targets are spare: image A columns 68-124 below row 64 are drawn by no sprite of this scene (the
            # background uses A x 0-68 and B rows 0-224); B's strip is shared out again among its own pieces
            repoint(d, o, new, tp, right=(align == "right"))
        size = None if bg != 17 else NAME_PX if box[3] - box[1] > 16 else TITLE_PX
        fill(d, dest, box, render(lines, box[2] - box[0], box[3] - box[1], font, align, bg, size))
    for o, uv in zip(PROD, ((68, 0, 124, 32), (68, 32, 124, 64))):
        assert tuple(d[o + 24:o + 28]) == uv, hex(o)
    block = render(PROD_TEXT, 112, 32, SERIF_I, "left", 17, TITLE_PX)
    fill(d, IMG_A, (68, 0, 124, 32), [row[:56] for row in block])
    fill(d, IMG_A, (68, 32, 124, 64), [row[56:] for row in block])
    return bytes(d)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    import paths
    from PIL import Image
    d = patch(open(os.path.join(paths.DISCDIR, "D", "DATA0Z.DAT"), "rb").read())
    sheet = Image.new("L", (628, 248))
    for k, (img, w, h) in enumerate([(IMG_A, 124, 240), (IMG_B, 252, 248), (IMG_AD, 252, 196)]):
        bg = 28 if img == IMG_AD else 17
        im = Image.new("L", (w, h))
        im.putdata([0 if get(d, img, x, y) == bg else 60 + get(d, img, x, y) * 195 // (bg - 1)
                    if get(d, img, x, y) < bg else 30 for y in range(h) for x in range(w)])
        sheet.paste(im, ((0, 124, 376)[k], 0))
    sheet.resize((1256, 496), Image.NEAREST).save(sys.argv[1])
