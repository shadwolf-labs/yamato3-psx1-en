"""Battle results screen header in English: 戦績 -> "RESULTS".

The results screen (DATA00 piece $371800, its sprite list at $3759BC/$3759DC: the header and its shadow, screen
(40,4)) cuts 戦績 from a 4-bit 256x256 sheet (DATA00 $38A258, 128 bytes a row; tpage 31) at uv (80,232)-(128,252),
next to the sheet's English labels DAMAGE / BEAT DOWN / VISIT IN / TIME. Ink there is 1 (dim) .. 14 (bright) on
0, like the labels. The English is drawn into the same box (the sprites are unchanged), squeezed to fit.
The other Japanese pieces on the battle sheets (allied ship types 高速輸送空母 / アンドロメダ / 主力戦巡洋, 読, 込,
パトロール) are used by no sprite table in any file: left as they are (see NOTES.md).

  build(data00) -> data00            python tools/resultsheet.py OUT.png   (preview)
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "DejaVuSerif-BoldItalic.ttf")
IMG = 0x38A258
BOX = (80, 232, 128, 251)       # u0 v0 u1 v1 (row 251 is the last clear row; 252 starts the next piece)
TEXT = "RESULTS"
ENTRIES = (0x3759BC, 0x3759DC)


def get(d, x, y):
    return (d[IMG + y * 128 + x // 2] >> ((x & 1) * 4)) & 15


def put(d, x, y, v):
    o = IMG + y * 128 + x // 2
    d[o] = (d[o] & (0xF0 if x & 1 == 0 else 0x0F)) | (v << ((x & 1) * 4))


def build(d0):
    from PIL import Image, ImageDraw, ImageFont
    d = bytearray(d0)
    for o in ENTRIES:
        assert d[o:o + 2] == bytes([31, 0]) and d[o + 24:o + 28] == bytes([80, 232, 128, 252])
    u0, v0, u1, v1 = BOX
    w, h = u1 - u0, v1 - v0 - 2
    f = ImageFont.truetype(FONT, 18)
    l, t, r, b = f.getbbox(TEXT)
    big = Image.new("L", (r - l + 4, b - t + 2), 0)
    ImageDraw.Draw(big).text((2 - l, 1 - t), TEXT, font=f, fill=255)
    im = big.resize((w, min(h, big.height)), Image.LANCZOS)
    for y in range(v0, v1):
        for x in range(u0, u1):
            put(d, x, y, 0)
    for y in range(im.height):
        for x in range(im.width):
            a = im.getpixel((x, y))
            if a >= 24:
                put(d, u0 + x, v0 + 1 + y, max(1, min(14, round(a * 14 / 255))))
    return bytes(d)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    import paths
    d = build(open(os.path.join(paths.DISCDIR, "D", "DATA00.DAT"), "rb").read())
    from PIL import Image
    im = Image.new("L", (96, 32))
    im.putdata([get(d, x, y) * 17 for y in range(224, 256) for x in range(40, 136)])
    im.resize((576, 192), Image.NEAREST).save(sys.argv[1])
