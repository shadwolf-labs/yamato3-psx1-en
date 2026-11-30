"""Movie gallery (Iscandar's scenes, DATA11 pictures): place / date captions in English.

1. Captions identical to Iscandar's: tools/fonts/isc_captions.json, made from the finished Iscandar translation
   (../tools/captions.py + its rendered lines ../tools/fonts/captions.json; same English, same pixels). Each entry:
   image offsets in Game 3's DATA11 (found by content), width W (8-bit image), box r0-r1 / c0-c1, box / letter
   indices, a hash of the original pixels (checked before patching) and the rendered levels 0-4.
2. The prologue card (DATA11 sector 241, 4-bit 248x192 image) is reworded in this game (地球防衛軍, 旗艦えいゆう), so
   it gets its own English in Iscandar's style (DejaVu Sans Bold Oblique, grey ramp 1-14 on 15 = clear; palette
   row 600). Each line is redrawn inside the Japanese line's ink box, left-aligned like the Japanese.

  patch(data11) -> data11            python tools/gallerycaps.py OUT.png   (preview of the prologue card)
"""
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TTF = os.path.join(HERE, "fonts", "DejaVuSans-BoldOblique.ttf")
TABLE = os.path.join(HERE, "fonts", "isc_captions.json")
GREY = {1: 4, 2: 8, 3: 12}            # Iscandar: level -> palette index of the 8-bit captions

PROLOGUE = 241 * 2048 + 84            # pixels of the 4-bit 248x192 image (62 halfwords a row)
PW = 124                              # bytes a row
PRO_LINES = [  # (row0, row1, col0, col1, English)
    (1, 14, 4, 122, "Aug. 21, 2199 A.D."),                      # 西暦2199年8月21日 (Iscandar's wording)
    (1, 14, 132, 243, "Earth Time 16:56"),                      # 地球時間16時56分
    (145, 157, 4, 157, "E.D.F. 32nd Japan Fleet"),             # 地球防衛軍第32日本艦隊 (Earth Defense Force; box 154 px)
    (160, 173, 2, 238, "Flagship: M-21741 Command Battleship EIYU"),   # 旗艦・M-21741式指揮戦艦「えいゆう」
    (177, 189, 4, 150, "Pluto Sector, Area S-16"),              # 冥王星宙域 S-16エリア
]
PRO_RAMP = {4: 14, 3: 10, 2: 7, 1: 4}
# Captions Iscandar's list does not have (its finder only looked below row 224); found by a whole-picture search
# (box 16 + letters, only indices <= 16). (image pixel offset in DATA11, W, row0, row1, col0, col1, English);
# box 16, letters 15 or 0 (0 if the box holds any 0, as Iscandar's strip_box), greys 4/8/12
EXTRA = [
    (9211196, 248, 200, 227, 152, 247, "144 days later\nMilky Way, Orion"),   # 同・144日後 / 銀河系・オリオン
                                                                           # (DATA11 sector 4483, image x576)
    (1698060, 244, 36, 55, 160, 235, "Officer Academy"),       # 士官学校 (DATA11 sector 829, image x640)
    (1698060, 244, 60, 79, 72, 227, "Earth Fleet Command"),    # 同・地球艦隊司令部 (Iscandar's term; 同 dropped)
]


def render_multi(text, width, height, size=None, fit_only=False):
    """centred lines (Iscandar's captions.render_line for two-line strips) -> levels 0-4 (fit_only: the size)"""
    from PIL import Image, ImageDraw, ImageFont
    fixed = size is not None
    size = size or height
    while True:
        f = ImageFont.truetype(TTF, size * 3)
        m = Image.new("L", (width * 3, height * 3), 0)
        dr = ImageDraw.Draw(m)
        bb = dr.multiline_textbbox((0, 0), text, font=f, align="center", spacing=0)
        if fixed or (bb[2] - bb[0] <= (width - 6) * 3 and bb[3] - bb[1] <= (height - 5) * 3):
            break
        size -= 1
    if fit_only:
        return size
    dr.multiline_text(((width * 3 - (bb[2] - bb[0])) // 2 - bb[0], (height * 3 - (bb[3] - bb[1])) // 2 - bb[1]),
                      text, font=f, fill=255, align="center", spacing=0)
    m = m.resize((width, height), Image.LANCZOS)
    p = m.load()
    return [[4 if c >= 150 else 3 if c >= 95 else 2 if c >= 55 else 1 if c >= 28 else 0
             for c in (p[x, y] for x in range(width))] for y in range(height)]   # level -> index (palette 600: 1 dark .. 14 bright, 15 clear)


def fit(text, width, height):
    from PIL import ImageFont
    size = height + 2
    while True:
        l, t, r, b = ImageFont.truetype(TTF, size * 3).getbbox(text)
        if r - l <= (width - 2) * 3 and b - t <= (height - 1) * 3:
            return size
        size -= 1


def render_line(text, width, height, left=True, size=None):
    """-> rows of levels 0-4 (Iscandar's captions.render_line, left-aligned option)"""
    from PIL import Image, ImageDraw, ImageFont
    size = size or fit(text, width, height)
    f = ImageFont.truetype(TTF, size * 3)
    l, t, r, b = f.getbbox(text)
    m = Image.new("L", (width * 3, height * 3), 0)
    x = (1 * 3 - l) if left else ((width * 3 - (r - l)) // 2 - l)
    ImageDraw.Draw(m).text((x, (height * 3 - (b - t)) // 2 - t), text, font=f, fill=255)
    m = m.resize((width, height), Image.LANCZOS)
    p = m.load()
    return [[4 if c >= 150 else 3 if c >= 95 else 2 if c >= 55 else 1 if c >= 28 else 0
             for c in (p[x, y] for x in range(width))] for y in range(height)]


def _get4(d, x, y):
    return (d[PROLOGUE + y * PW + x // 2] >> ((x & 1) * 4)) & 15


def _put4(d, x, y, v):
    o = PROLOGUE + y * PW + x // 2
    d[o] = (d[o] & (0xF0 if x & 1 == 0 else 0x0F)) | (v << ((x & 1) * 4))


def patch(d11):
    d = bytearray(d11)
    for e in json.load(open(TABLE)):
        W = e["W"]
        for img in e["imgs"]:
            orig = b"".join(bytes(d[img + r * W + e["c0"]:img + r * W + e["c1"] + 1]) for r in range(e["r0"], e["r1"] + 1))
            assert hashlib.sha1(orig).hexdigest() == e["orig"], (e["name"], e["line"])
            for i, r in enumerate(range(e["r0"], e["r1"] + 1)):
                for j, c in enumerate(range(e["c0"], e["c1"] + 1)):
                    v = e["px"][i][j]
                    if e["bg"] != 16:
                        d[img + r * W + c] = e["fg"] if v >= 2 else e["bg"]
                    else:
                        d[img + r * W + c] = e["bg"] if v == 0 else e["fg"] if v == 4 else GREY[v]
    sizes = {}                         # captions of one picture are shown together: one size (the smallest fit)
    for img, W, r0, r1, c0, c1, text in EXTRA:
        sizes[img] = min(sizes.get(img, 99), render_multi(text, c1 - c0 + 1, r1 - r0 + 1, fit_only=True))
    for img, W, r0, r1, c0, c1, text in EXTRA:
        box = [d[img + r * W + c] for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]
        assert max(box) <= 16 and box.count(16) > len(box) // 3, text
        fg = 0 if 0 in box else 15
        px = render_multi(text, c1 - c0 + 1, r1 - r0 + 1, sizes[img])
        for i, r in enumerate(range(r0, r1 + 1)):
            for j, c in enumerate(range(c0, c1 + 1)):
                v = px[i][j]
                d[img + r * W + c] = 16 if v == 0 else fg if v == 4 else GREY[v]
    assert struct.unpack_from("<HHHH", d, 241 * 2048 + 4 + 12 + 4)[:4] == (640, 256, 62, 192)
    groups = {}                        # one size per row group (the two top lines; the three bottom lines)
    for r0, r1, c0, c1, text in PRO_LINES:
        g = r0 < 100
        groups[g] = min(groups.get(g, 99), fit(text, c1 - c0 + 1, r1 - r0 + 1))
    for r0, r1, c0, c1, text in PRO_LINES:
        for y in range(r0, r1 + 1):
            for x in range(c0, c1 + 1):
                if _get4(d, x, y) not in (0, 15):
                    _put4(d, x, y, 15)
        px = render_line(text, c1 - c0 + 1, r1 - r0 + 1, size=groups[r0 < 100])
        for i, row in enumerate(px):
            for j, v in enumerate(row):
                if v:
                    _put4(d, c0 + j, r0 + i, PRO_RAMP[v])
    return bytes(d)


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    import paths
    from PIL import Image
    d = patch(open(os.path.join(paths.DISCDIR, "D", "DATA11.DAT"), "rb").read())
    im = Image.new("L", (248, 192))
    im.putdata([0 if _get4(d, x, y) in (0, 15) else _get4(d, x, y) * 18 for y in range(192) for x in range(248)])
    im.resize((744, 576), Image.NEAREST).save(sys.argv[1])
