"""Make-save-data / memory card screens: the title pictures and game names in English.

The screens' picture sheet is one 4-bit 256x256 image in DATA00 (pixels at $B297E4, 128 bytes a row; video
memory (704,256), tpage 27), grey ramp 1-15 on 0. Its sprite entries (32 bytes: tpage, clut, ..., screen
x0 y0 x1 y1 at +8, the same x15 at +16, u0 v0 u1 v1 u1-1 v1-1 at +24) are in DATA00:
  ゲームタイトル (uv 0,0-112,16) at $6D604, screen right edge 304   -> "Game Title"
  セーブデータ   (uv 112,0-216,16) at $69250, $6B860, right edge 304 -> "Save Data"
  フォーマット   7 pieces cut from other titles, $6EC84..$6ED44      -> "Format" (first piece; the rest emptied)
  game names on a card (two lines each, 12 px; screen x 24 .. 184):
    さらば宇宙戦艦ヤマト / ～愛の戦士たち             $69330, $69350 (uv row 228)
    宇宙戦艦ヤマト / ～遥かなる星イスカンダル        $6B960, $6B980 (uv row 240)
No free space on the sheet, so "Game Title" and "Format" share the old ゲームタイトル box (Format at its left,
Game Title at its right). Titles in DejaVu Serif Bold Italic like the Save / Load titles (tools/uisheet.py), game
names in Cabin Condensed Bold (narrow, so the English titles fit the 160-px lines).

  build(data00) -> data00            python tools/savesheet.py OUT.png   (preview of the changed sheet)
"""
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
TITLE = os.path.join(HERE, "fonts", "DejaVuSerif-BoldItalic.ttf")
NAMEF = os.path.join(HERE, "fonts", "CabinCondensed-Bold.ttf")
IMG = 0xB297E4
GAME_TITLE = 0x6D604
SAVE_DATA = [0x69250, 0x6B860]
FORMAT = [0x6EC84 + 32 * k for k in range(7)]
NAMES = [  # (line-1 entry, line-2 entry, sheet row, English lines)
    (0x69330, 0x69350, 228, ("Farewell to Space Battleship Yamato", "Soldiers of Love")),
    (0x6B960, 0x6B980, 240, ("Space Battleship Yamato", "The Faraway Planet Iscandar")),
]
LEFT, RIGHT = 24, 184           # screen span of the name lines (as the Japanese)


def get(d, x, y):
    return (d[IMG + y * 128 + x // 2] >> ((x & 1) * 4)) & 15


def put(d, x, y, v):
    o = IMG + y * 128 + x // 2
    d[o] = (d[o] & (0xF0 if x & 1 == 0 else 0x0F)) | (v << ((x & 1) * 4))


def width(text, font, size):
    from PIL import ImageFont
    l, t, r, b = ImageFont.truetype(font, size).getbbox(text)
    return r - l + 2


def fits(font, h, size, groups):
    """every group of texts fits its width at this size (and the letters fit the height)"""
    from PIL import ImageFont
    f = ImageFont.truetype(font, size)
    if any(f.getbbox(t)[3] - f.getbbox(t)[1] > h for g, w in groups for t in g):
        return False
    return all(sum(width(t, font, size) for t in g) <= w for g, w in groups)


def common_size(font, h, groups):
    return next(sz for sz in range(h + 2, 6, -1) if fits(font, h, sz, groups))


def text_image(text, font, h, size):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(font, size)
    l, t, r, b = f.getbbox(text)
    im = Image.new("L", (r - l + 2, h), 0)
    ImageDraw.Draw(im).text((1 - l, (h - (b - t)) // 2 - t), text, font=f, fill=255)
    return im


def title_index(a):
    """titles' palette: 1 brightest .. 14 darkest (brightness 31 - 2i), 15 white"""
    if a < 24:
        return 0
    if a >= 240:
        return 15
    return max(1, min(14, round((31 - a * 31 / 255) / 2)))


def name_index(a):
    """game names' palette: 1 darkest .. 14 brightest (15 is black: unused)"""
    return 0 if a < 24 else max(1, min(14, round(a * 14 / 255)))


def draw(d, im, u0, v0, index):
    for y in range(im.height):
        for x in range(im.width):
            put(d, u0 + x, v0 + y, index(im.getpixel((x, y))))


def piece(d, o, uv=None, xy=None):
    if uv is None:
        struct.pack_into("<8h", d, o + 8, 0, 0, 0, 0, 0, 0, 0, 0)
        d[o + 24:o + 30] = bytes(6)
        return
    u0, v0, u1, v1 = uv
    x0, y0 = xy
    x1, y1 = x0 + u1 - u0, y0 + v1 - v0
    struct.pack_into("<8h", d, o + 8, x0, y0, x1, y1, x0 * 15, y0 * 15, x1 * 15, y1 * 15)
    d[o + 24:o + 30] = bytes([u0, v0, u1, v1, u1 - 1, v1 - 1])


def build(d0):
    d = bytearray(d0)
    assert d[GAME_TITLE + 24:GAME_TITLE + 28] == bytes([0, 0, 112, 16])
    assert all(d[o + 24:o + 28] == bytes([112, 0, 216, 16]) for o in SAVE_DATA)
    assert d[FORMAT[-1] + 24:FORMAT[-1] + 28] == bytes([80, 0, 92, 16])
    for y in range(16):                                   # clear both title boxes
        for x in range(216):
            put(d, x, y, 0)
    ts = common_size(TITLE, 16, [(("Format", "Game Title"), 112), (("Save Data",), 104)])
    gt = text_image("Game Title", TITLE, 16, ts)
    fm = text_image("Format", TITLE, 16, ts)
    sd = text_image("Save Data", TITLE, 16, ts)
    draw(d, fm, 0, 0, title_index)
    draw(d, gt, 112 - gt.width, 0, title_index)
    draw(d, sd, 112, 0, title_index)
    piece(d, GAME_TITLE, (112 - gt.width, 0, 112, 16), (304 - gt.width, 12))
    for o in SAVE_DATA:
        piece(d, o, (112, 0, 112 + sd.width, 16), (304 - sd.width, 12))
    piece(d, FORMAT[0], (0, 0, fm.width, 16), (300 - fm.width, 12))
    for o in FORMAT[1:]:
        piece(d, o)
    ns = common_size(NAMEF, 12, [((n[3][0], n[3][1]), 256) for n in NAMES] +
                     [((t,), RIGHT - LEFT) for n in NAMES for t in n[3]])
    for e1, e2, row, (l1, l2) in NAMES:
        y1 = struct.unpack_from("<h", d, e1 + 10)[0]
        y2 = struct.unpack_from("<h", d, e2 + 10)[0]
        for y in range(row, row + 12):
            for x in range(256):
                put(d, x, y, 0)
        a = text_image(l1, NAMEF, 12, ns)
        b = text_image(l2, NAMEF, 12, ns)
        assert a.width + b.width <= 256, (l1, l2)
        draw(d, a, 0, row, name_index)
        draw(d, b, a.width, row, name_index)
        piece(d, e1, (0, row, a.width, row + 12), (LEFT, y1))
        piece(d, e2, (a.width, row, a.width + b.width, row + 12), (RIGHT - b.width, y2))
    return bytes(d)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    import paths
    from PIL import Image
    d = build(open(os.path.join(paths.DISCDIR, "D", "DATA00.DAT"), "rb").read())
    im = Image.new("L", (256, 256))
    im.putdata([get(d, x, y) * 17 for y in range(256) for x in range(256)])
    im.resize((768, 768), Image.NEAREST).save(sys.argv[1])
