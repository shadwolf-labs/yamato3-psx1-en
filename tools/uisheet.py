"""Battle interface pictures in English (copied from Saraba, Game 2, whose user-approved choices it keeps; Game 3
addresses: image #1 at DATA00 sector 33 + 35456, image #2 at + 68224 (same pictures), save/load title lists
below; no DATA02 / ground-combat title here) (DATA00 sector 33, image #1 = video memory x 832: 64 halfwords = 256 px,
256 rows, 4-bit; drawn with several palettes).

- Team wheel symbols 戦 航 技 通 (row 0-12) and 他 (x 149-161, y 32-44): 13x13 pieces, outline index 11 and a
  fill that changes by row (a colour ramp in its palette). Each becomes one big letter: B(attle) N(av) T(ech)
  C(omms) O(thers), drawn with the same outline and the same per-row fill indices.
- Button 出力強制UP: two pieces drawn side by side, 出力強 (x 0-35, y 52-63) then 制UP (x 0-19, y 40-51); white
  ink 15 with shadow 14. Becomes "Boost" (Iscandar: Boost Output; the full words do not fit), centred, split at 36 px.

- Crew name labels (image #2): Ohta / Saitou / Katou -> Ota / Saito / Kato (dialogue spelling).

  build(data00) -> data00            python tools/uisheet.py OUT.png   (preview of the changed sheet)
"""
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
OFF = 33 * 2048 + 35456          # image #1 of the sector 33 picture file
W, H = 256, 256
WHEEL = [((36, 0), "B"), ((51, 0), "N"), ((66, 0), "T"), ((80, 0), "C"), ((149, 32), "O")]
BOX = 13
BUTTON = "Boost"
PIECES = [((0, 52), 36), ((0, 40), 20)]     # (x, y) of each piece, width; text runs across them in this order


def get(d, x, y):
    b = d[OFF + y * 128 + x // 2]
    return (b >> ((x & 1) * 4)) & 15


def put(d, x, y, v):
    o = OFF + y * 128 + x // 2
    d[o] = (d[o] & (0xF0 if x & 1 == 0 else 0x0F)) | (v << ((x & 1) * 4))


def wheel_letter(d, x0, y0, ch):
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    fills = []
    for y in range(BOX):                      # per-row fill index of the original symbol
        c = {}
        for x in range(BOX):
            v = get(d, x0 + x, y0 + y)
            if v not in (0, 11):
                c[v] = c.get(v, 0) + 1
        fills.append(max(c, key=c.get) if c else None)
    for y in range(BOX):
        if fills[y] is None:
            fills[y] = next((f for f in fills[y:] + fills[::-1] if f is not None), 15)
    f = ImageFont.truetype(FONT, 13)
    l, t, r, b = f.getbbox(ch)
    m = Image.new("L", (BOX, BOX), 0)
    ImageDraw.Draw(m).text(((BOX - (r - l)) // 2 - l, (BOX - (b - t)) // 2 - t), ch, font=f, fill=255)
    m = m.point(lambda v: 255 if v >= 110 else 0)
    ring = m.filter(ImageFilter.MaxFilter(3))
    for y in range(BOX):
        for x in range(BOX):
            v = fills[y] if m.getpixel((x, y)) else (11 if ring.getpixel((x, y)) else 0)
            put(d, x0 + x, y0 + y, v)


def button(d):
    from PIL import Image, ImageDraw, ImageFont
    total = sum(w for _, w in PIECES)
    f = ImageFont.truetype(FONT, 10)
    l, t, r, b = f.getbbox(BUTTON)
    big = Image.new("L", (r - l + 2, 12), 0)
    ImageDraw.Draw(big).text((1 - l, (11 - (b - t)) // 2 - t), BUTTON, font=f, fill=255)
    m = big.point(lambda v: 255 if v >= 100 else 0)
    x = -((total - 1 - m.width) // 2)             # centred across the two pieces
    for (px, py), w in PIECES:
        for yy in range(12):
            for xx in range(w):
                put(d, px + xx, py + yy, 0)
        for yy in range(12):
            for xx in range(w):
                sx = x + xx
                if 0 <= sx < m.width and m.getpixel((sx, yy)):
                    put(d, px + xx, py + yy, 15)
                elif yy and 0 < sx <= m.width and m.getpixel((sx - 1, yy - 1)):
                    put(d, px + xx, py + yy, 14)          # shadow, one pixel right and below
        x += w


OFF2 = 33 * 2048 + 68224         # image #2 (video memory x 768): crew name labels, capital letter at x 204-210,
# the rest from x 211 in 5-px letters, rows of 8 from y 148. The game's own spellings Ohta / Saitou / Katou ->
# Ota / Saito / Kato as in the dialogue: (row y, first column to drop, columns to drop, end of the name)
NAMES = [(196, 211, 5, 226), (212, 229, 5, 234), (220, 226, 5, 231)]


SPANS = {}
MOVE_INK = OPT_INK = None


def fix_names(d):
    def g(x, y):
        return (d[OFF2 + y * 128 + x // 2] >> ((x & 1) * 4)) & 15

    def p(x, y, v):
        o = OFF2 + y * 128 + x // 2
        d[o] = (d[o] & (0xF0 if x & 1 == 0 else 0x0F)) | (v << ((x & 1) * 4))
    for y0, x0, n, end in NAMES:
        for y in range(y0, y0 + 8):
            for x in range(x0, end):
                p(x, y, g(x + n, y) if x + n < end else 0)


# Title words on image #2 (anti-aliased white, grey ramp 0-14 on 0), drawn whole in their own boxes
WORDS = [((48, 216, 132, 232), "OPTION"), ((132, 216, 204, 232), "ITEM"), ((68, 232, 116, 252), "STEER"),
         ((116, 232, 204, 252), "AUTO FIRE"), ((160, 176, 204, 196), "ESCAPE"), ((160, 196, 204, 216), "TARGET")]
TITLE = os.path.join(HERE, "fonts", "DejaVuSerif-BoldItalic.ttf")


def put2(d, x, y, v):
    o = OFF2 + y * 128 + x // 2
    d[o] = (d[o] & (0xF0 if x & 1 == 0 else 0x0F)) | (v << ((x & 1) * 4))


def word_image(text, w, h, size=None):
    from PIL import Image, ImageDraw, ImageFont
    for sz in ([size] if size else range(h, 6, -1)):
        f = ImageFont.truetype(TITLE, sz)
        l, t, r, b = f.getbbox(text)
        if r - l + 2 <= w and b - t <= h:
            break
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text(((w - (r - l)) // 2 - l, (h - (b - t)) // 2 - t), text, font=f, fill=255)
    return im


def draw_box(d, box, im):
    u0, v0, u1, v1 = box
    for y in range(v1 - v0):
        for x in range(u1 - u0):
            a = im.getpixel((x, y)) if x < im.width and y < im.height else 0
            put2(d, u0 + x, v0 + y, a * 14 // 255)


def words(d):
    for box, text in WORDS:
        draw_box(d, box, word_image(text, box[2] - box[0], box[3] - box[1]))


# Save / Load titles: made of single kana pieces (セ ー ブ, ロ ー ド). "Save" and "Lo" go in the セブド boxes
# (u 0-48, v 224-240), "ad" in the ロ box (u 4-18, v 240-252); the layout entries are re-pointed (SAVELOAD).
def save_load(d):
    from PIL import Image, ImageDraw, ImageFont
    for size in range(13, 8, -1):
        f = ImageFont.truetype(TITLE, size)
        ws = {t: f.getbbox(t)[2] - f.getbbox(t)[0] + 1 for t in ("Save", "Lo", "ad")}
        if ws["Save"] + ws["Lo"] + 2 <= 48 and ws["ad"] <= 14:
            break
    top = f.getbbox("L")[1]
    spans = {}
    big = Image.new("L", (48, 16), 0)
    x = 0
    for t in ("Save", "Lo"):
        ImageDraw.Draw(big).text((x - f.getbbox(t)[0], 2 - top), t, font=f, fill=255)
        spans[t] = (x, 224, x + ws[t], 240)
        x += ws[t] + 2
    draw_box(d, (0, 224, 48, 240), big)
    small = Image.new("L", (14, 12), 0)
    ImageDraw.Draw(small).text((-f.getbbox("ad")[0], 0 - top), "ad", font=f, fill=255)
    draw_box(d, (4, 240, 18, 252), small)
    spans["ad"] = (4, 240, 4 + ws["ad"], 252)
    spans["size"] = size
    return spans


SAVE_TITLES = [0x31DD68]                 # DATA00: the save screen's 4 title pieces (セ, part of セ, ー, ブ)
LOAD_TITLES = [0x3DE6C, 0x312244]        # the load screens' 3 pieces (ー, ロ, ド)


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


def titles(d, sp):
    for o in SAVE_TITLES:
        assert struct.unpack_from("<H", d, o)[0] == 0x0C and d[o + 24:o + 28] == bytes([0, 224, 12, 240])
        w = sp["Save"][2] - sp["Save"][0]
        piece(d, o, sp["Save"], (300 - w, 12))
        for k in (1, 2, 3):
            piece(d, o + 32 * k)
    for o in LOAD_TITLES:
        assert struct.unpack_from("<H", d, o)[0] == 0x0C and d[o + 24:o + 28] == bytes([52, 232, 68, 240])
        wl = sp["Lo"][2] - sp["Lo"][0]
        wa = sp["ad"][2] - sp["ad"][0]
        x = 296 - wl - wa
        piece(d, o, sp["Lo"], (x, 12))
        piece(d, o + 32, sp["ad"], (x + wl, 14))
        piece(d, o + 64)


ANALYZER = (124, 48, 180, 60)   # image #1: アナライザー in the crew pop-up lists (white 15, shadow 14) -> Analyzer
                                # (Saraba commit 3930d2f; the same pixels in Game 3)


def analyzer(d):
    from PIL import Image, ImageDraw, ImageFont
    u0, v0, u1, v1 = ANALYZER
    f = ImageFont.truetype(os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf"), 10)
    m = Image.new("L", (u1 - u0, v1 - v0), 0)
    ImageDraw.Draw(m).text((1 - f.getbbox("Analyzer")[0], 1 - f.getbbox("A")[1]), "Analyzer", font=f, fill=255)
    for y in range(v1 - v0):
        for x in range(u1 - u0):
            on = m.getpixel((x, y)) >= 110
            sh = x and y and m.getpixel((x - 1, y - 1)) >= 110
            put(d, u0 + x, v0 + y, 15 if on else (14 if sh else 0))


def build(d0):
    d = bytearray(d0)
    analyzer(d)
    fix_names(d)
    words(d)
    SPANS.update(save_load(d))
    titles(d, SPANS)
    # (Saraba also drew MOVE here for its DATA02 ground-combat title; Game 3 has no DATA02)
    for (x, y), ch in WHEEL:
        wheel_letter(d, x, y, ch)
    button(d)
    return bytes(d)


if __name__ == "__main__":
    import sys
    from PIL import Image
    sys.path.insert(0, HERE)
    import paths
    d = build(open(os.path.join(paths.DISCDIR, "D", "DATA00.DAT"), "rb").read())
    im = Image.new("L", (W, H))
    im.putdata([get(d, x, y) * 17 for y in range(H) for x in range(W)])
    im.crop((0, 0, 170, 70)).resize((680, 280), Image.NEAREST).save(sys.argv[1])


MOVE_OPTION = 0x24F520     # DATA02: ground-combat controls title 移動オプション = pieces オプション, 動, 移
MOVE_BOX = (0, 36, 55, 48)  # unused blank area of image #2 (no piece in DATA00-04 touches it): "MOVE"


def ink_box(d, box):
    u0, v0, u1, v1 = box
    xs, ys = [], []
    for y in range(v0, v1):
        for x in range(u0, u1):
            if (d[OFF2 + y * 128 + x // 2] >> ((x & 1) * 4)) & 15:
                xs.append(x)
                ys.append(y)
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def move_word(d):
    """draw MOVE in MOVE_BOX in the same size as OPTION; -> (MOVE ink box, OPTION ink box)"""
    from PIL import ImageFont
    box = WORDS[0][0]
    w, h = box[2] - box[0], box[3] - box[1]
    for sz in range(h, 6, -1):
        f = ImageFont.truetype(TITLE, sz)
        l, t, r, b = f.getbbox("OPTION")
        if r - l + 2 <= w and b - t <= h:
            break
    im = word_image("MOVE", 55, 16, sz)
    ink = im.getbbox()
    im = im.crop((ink[0], ink[1], ink[2], ink[1] + 12))
    draw_box(d, MOVE_BOX, im)
    return (0, 36, ink[2] - ink[0], 36 + min(12, ink[3] - ink[1])), ink_box(d, box)


def build02(d0):
    """DATA02: the controls title 移動オプション becomes MOVE OPTION (動 is cut from 自動砲撃, now AUTO FIRE).
    Needs build() of DATA00 first (it draws MOVE into the interface sheet)."""
    d = bytearray(d0)
    o = MOVE_OPTION
    assert d[o + 24:o + 28] == bytes([48, 216, 132, 232])
    assert d[o + 32 + 24:o + 32 + 28] == bytes([136, 232, 158, 252])
    mv, op = MOVE_INK, OPT_INK
    wm, wo = mv[2] - mv[0], op[2] - op[0]
    x = 304 - wo
    y = 14
    piece(d, o, op, (x, y))
    piece(d, o + 32, mv, (x - 6 - wm, y))
    piece(d, o + 64)
    return bytes(d)
