"""Star map ("SPACE MAP", Comms team) title in English: サイレンの星 -> "Siren Planet".

The battle's star map is one 4-bit 256x256 picture (DATA00 picture list at $87F800, pixels at $87F854, 128 bytes
a row; the only star map in this game). Its bottom bar reads "TITLE" and then the place name, drawn in the picture
in index 13 (ink) and 12 (edge) on the clear background (15), rows 176-183, with the strokes' feet in the bar
(rows 184-186, indices 10/14 over the bar's 12/11/11). Here the name area is cleared (bar rows restored to their
plain pattern) and the English is drawn above the bar, right-aligned where the Japanese ended.

  patch(data00) -> data00          python tools/mapname.py OUT.png   (preview, needs Pillow)
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
IMG = 0x87F854
TEXT = "Siren Planet"            # DECISIONS: the planet's name as in the story text / planet card
X0, X1 = 150, 222                # the Japanese name's columns (bar rows restored here)
RIGHT = 227                      # right end of the Japanese ink
TOP, BOT = 176, 183              # rows above the bar
BAR = {184: 12, 185: 11, 186: 11}
INK, EDGE, CLEAR = 13, 12, 15
JA_ROW = ("ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
                       "ffffddfffffffffffddfffffdfffffffffffffffffffffffffffffffffffffdddddddfffffffffff")


def get(d, x, y):
    return (d[IMG + y * 128 + x // 2] >> ((x & 1) * 4)) & 15


def put(d, x, y, v):
    o = IMG + y * 128 + x // 2
    d[o] = (d[o] & (0xF0 if x & 1 == 0 else 0x0F)) | (v << ((x & 1) * 4))


def patch(d0):
    from PIL import Image, ImageDraw, ImageFont
    d = bytearray(d0)
    assert "".join("%x" % get(d, x, 176) for x in range(60, 232)) == JA_ROW, "star map not as expected"
    for y in range(TOP, BOT + 1):
        for x in range(X0, RIGHT + 2):
            if get(d, x, y) in (INK, EDGE):
                put(d, x, y, CLEAR)
    for y, v in BAR.items():
        for x in range(X0, X1):
            put(d, x, y, v)
    h = BOT - TOP + 1
    for size in range(12, 7, -1):
        f = ImageFont.truetype(FONT, size)
        l, t, r, b = f.getbbox(TEXT)
        if b - t <= h:
            break
    im = Image.new("L", (r - l + 2, h), 0)
    ImageDraw.Draw(im).text((1 - l, h - b), TEXT, font=f, fill=255)
    x0 = RIGHT + 1 - im.width
    for y in range(h):
        for x in range(im.width):
            a = im.getpixel((x, y))
            if a >= 150:
                put(d, x0 + x, TOP + y, INK)
            elif a >= 60:
                put(d, x0 + x, TOP + y, EDGE)
    return bytes(d)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, HERE)
    import paths
    from PIL import Image
    d = patch(open(os.path.join(paths.DISCDIR, "D", "DATA00.DAT"), "rb").read())
    im = Image.new("L", (256, 40))
    im.putdata([(15 - get(d, x, y)) * 17 for y in range(160, 200) for x in range(256)])
    im.resize((1024, 160), Image.NEAREST).save(sys.argv[1])
