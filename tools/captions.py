r"""Picture captions (date / place / ship names shown over scenes) redrawn in English.

Each caption sheet is an 8-bit image in a .vrm file; every caption line is drawn as one sprite (a box of the
sheet) with its own palette, so lines fade separately. Which index is the black background and which the white
letters differs per line (measured from the original pixels); indices 4/8/12 are grey steps used for smoothing.
SHEETS: (archive, sector of the .vrm, image VRAM x, [ (row0, row1, col0, col1, BG, FG, English), ... ])

  python tools/captions.py           re-render tools/fonts/captions.bin (needs Pillow) + previews in captures/
  patches() -> [(archive, sector, function(bytes) -> bytes)] for build.py
"""
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import paths
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vrm import chunks

TTF = os.path.join(HERE, "fonts", "DejaVuSans-BoldOblique.ttf")
BIN = os.path.join(HERE, "fonts", "captions.json")

SHEETS = {
    "pro_A01A": (11, 241, 640, [           # prologue, scn_a01 (pro\A01A.vrm)
        (0, 19, 0, 179, 15, 14, "Aug. 21, 2199 A.D."),        # 西暦2119年8月21日 (2199 as in the game's English caption)
        (20, 39, 0, 159, 16, 15, "Earth Time 16:56"),         # 地球時間16時56分
        (40, 62, 0, 195, 16, 15, "Pluto Sector S-16"),        # 冥王星宙域S-16
        (63, 84, 0, 195, 16, 15, "Earth Federation 32nd Japan Fleet"),   # 地球連合第32日本艦隊
        (85, 103, 0, 175, 16, 0, "Flagship: Command Battleship 225"),    # 旗艦・司令戦艦225号
    ]),
    "pro_sc20": (11, 933, 512, [           # scn_a09: two captions side by side (white bar x 40-43 kept)
        (224, 243, 0, 39, 16, 0, "Next day"),                              # 翌日
        (224, 243, 44, 243, 16, 0, "Earth Command Medical Center"),        # 地球司令部・治療センター
    ]),
    "pro_sc32a": (11, 1933, 512, [         # scn_b06/b10/b13: 冥王星前線基地 | ガミラス軍銀河系侵 ...
        (224, 243, 0, 131, 16, 15, "Pluto Front Base"),
        (224, 243, 132, 251, 16, 15, "=sc32"),        # first part of a line split over two images (SPLITS)
    ]),
    "pro_sc32b": (11, 1933, 640, [         # ... 攻部隊 (continues the line above in the next image)
        (224, 243, 0, 39, 16, 15, "=sc32"),
    ]),
    "pro_SC52": (11, 2631, 640, [          # scn_d44: dark letters on a grey box
        (227, 240, 0, 221, 17, 16, "Gamilas Galactic Invasion Supply Base"),   # ガミラス軍・銀河系侵攻作戦補給基地
    ]),
    # scn_g49: each caption block is cut into vertical slices stored one above the other (left slice first)
    "pro_sc61b": (11, 3027, 576, [         # 同・32日後 / バラン星宙域: 84x32 block = slices 40 + 44 wide
        (0, 31, 68, 107, 16, 15, "=sc61b"),
        (32, 63, 68, 111, 16, 15, "=sc61b"),
    ]),
    "pro_sc61d": (11, 3107, 576, [         # 同・36日後 / ウルジア海峡 / マグネトロン・ウェーブ要塞跡: 168x44 = 3 x 56
        (0, 43, 68, 123, 16, 15, "=sc61d"),
        (44, 87, 68, 123, 16, 15, "=sc61d"),
        (88, 131, 68, 123, 16, 15, "=sc61d"),
    ]),
    # scn_a06: 旧東京地下・地球艦隊司令部 (stored mirrored, over two images) / 作戦司令室 (two slices)
    "pro_SC17a": (11, 760, 512, [
        (72, 91, 116, 255, 22, 21, "=sc17l1"),
        (0, 19, 68, 111, 22, 21, "=sc17l2"),
        (20, 39, 68, 115, 22, 21, "=sc17l2"),
    ]),
    "pro_SC17b": (11, 760, 640, [
        (236, 255, 0, 95, 22, 21, "=sc17l1"),
    ]),
    "pro_a04a": (11, 265, 704, [           # scn_a04: 七日後 (letters 17 on box 18, the whole 72x24 picture)
        (0, 23, 0, 71, 18, 17, "7 days later"),
    ]),
    "pro_SC52b": (11, 2631, 576, [         # the line above it: バラン星北極点
        (224, 239, 0, 99, 17, 16, "Balan North Pole"),
    ]),
}

# A caption that runs from one image into the next: rendered once at the total width and cut, in order.
SPLITS = {"sc32": "Gamilas Galactic Invasion Force",   # ガミラス軍銀河系侵|攻部隊
          "sc61b": "32 days later\nBalan Region",
          "sc61d": "36 days later\nUrujia Strait\nRuins of the Magnetron Fortress",
          "sc17l1": ("Under Old Tokyo: Earth Fleet HQ", [("pro_SC17b", 0, "v"), ("pro_SC17a", 0, True)]),
          "sc17l2": "Operations Room"}

# Scene captions stored below row 224 of a scene background (black box = index 16, letters 0 or 15,
# drawn as one quad the size of the box). (archive, sector, image VRAM x, English; "\n" = two lines)
STRIPS = [
    (11, 272, 512, "Mars"),                               # pro/sc02.vrm 火星
    (11, 311, 512, "Mars\nObservation Base"),             # pro/sc03.vrm 同・観測基地
    (11, 370, 512, "Near the Martian\nPolar Cap"),        # pro/sc04.vrm 火星極冠付近
    (11, 992, 640, "Central Underground Garden"),         # pro/sc21.vrm 中央地下庭園 (scn_b04)
    (11, 992, 512, "Days later: Earth Command HQ"),       # pro/sc21.vrm 後日、地球司令本部
    (11, 2592, 640, "Pluto"),                             # pro/sc51.vrm 冥王星
    (11, 2674, 640, "Planet Balan"),                      # pro/SC53.vrm バラン星 (scn_d44)
    (11, 2988, 640, "12 days after leaving Iscandar\nRainbow Star Cluster"),   # pro/sc61a.vrm (scn_g49, return trip)
    (11, 3068, 640, "76 days later\nOctopus Star Cluster"),                   # pro/sc61c.vrm 同・76日後 オクトパス星団宙域
    (3, 3214, 384, " button opens the ring menu"),        # pro/tp03.vrm ○ボタンでリングメニューが開きます (○ is an icon)
]


def strip_box(vrm, vx):
    """(row0, row1, col0, col1, bg, fg) of the caption box below row 224"""
    off, W, H = _image(vrm, vx)
    pts = [(r, c) for r in range(224, H) for c in range(W) if vrm[off + r * W + c] == 16]
    r0, r1 = min(r for r, _ in pts), max(r for r, _ in pts)
    c0, c1 = min(c for _, c in pts), max(c for _, c in pts)
    zero = any(vrm[off + r * W + c] == 0 for r in range(r0, r1 + 1) for c in range(c0, c1 + 1))
    return r0, r1, c0, c1, 16, 0 if zero else 15


def _sheets_with_strips():
    out = dict(SHEETS)
    for arc, sec, vx, text in STRIPS:
        out["strip_%d_%d_%d" % (arc, sec, vx)] = (arc, sec, vx, [("auto", text)])
    return out


def _image(vrm, vx):
    img = [c for c in chunks(vrm) if c[0] == "img" and c[1] == vx][0]
    _, x, y, w, h, off = img
    return off, w * 2, h


def _split_pixels(key):
    """pixels of every part of SPLITS[key]: {(sheet, line index): rows}. SPLITS[key] is the text (parts in sheet
    order, left to right) or (text, [(sheet, line index, mirrored), ...] in screen order, left to right)."""
    spec = SPLITS[key]
    sheets = _sheets_with_strips()
    if isinstance(spec, tuple):
        text, order = spec
    else:
        text, order = spec, [(name, k, False) for name, (arc, sec, vx, lines) in sheets.items()
                             for k, ln in enumerate(lines) if ln[0] != "auto" and ln[6] == "=" + key]
    dims = []
    for name, k, mir in order:
        ln = sheets[name][3][k]
        dims.append((name, k, mir, ln[3] - ln[2] + 1, ln[1] - ln[0] + 1))
    full = render_line(text, sum(d[3] for d in dims), dims[0][4])
    out, x = {}, 0
    for name, k, mir, w, h in dims:
        part = [row[x:x + w] for row in full]
        if mir == "v":       # stored upside down (the game flips it vertically when drawing)
            part = part[::-1]
        elif mir:            # stored mirrored (flipped left-right when drawing)
            part = [row[::-1] for row in part]
        out[(name, k)] = part
        x += w
    return out


def line_pixels(name, k, text, width, height):
    if text.startswith("="):
        return _split_pixels(text[1:])[(name, k)]
    return render_line(text, width, height)


def render_line(text, width, height):
    """-> rows of levels: 0 = background, 1/2/3 = grey steps, 4 = letter"""
    from PIL import Image, ImageDraw, ImageFont
    size = height
    while True:
        m = Image.new("L", (width * 3, height * 3), 0)
        d = ImageDraw.Draw(m)
        bb = d.multiline_textbbox((0, 0), text, font=ImageFont.truetype(TTF, size * 3), align="center", spacing=0)
        if bb[2] - bb[0] <= (width - 6) * 3 and bb[3] - bb[1] <= (height - 5) * 3:
            break
        size -= 1
    f3 = ImageFont.truetype(TTF, size * 3)
    d.multiline_text(((width * 3 - (bb[2] - bb[0])) // 2 - bb[0] if "\n" in text else 6 - bb[0],
                      (height * 3 - (bb[3] - bb[1])) // 2 - bb[1]), text, font=f3, fill=255, align="center", spacing=0)
    m = m.resize((width, height), Image.LANCZOS)
    p = m.load()
    ink = [[p[x, y] for x in range(width)] for y in range(height)]
    return [[4 if c >= 150 else 3 if c >= 95 else 2 if c >= 55 else 1 if c >= 28 else 0 for c in row] for row in ink]


GREY = {1: 4, 2: 8, 3: 12}   # level -> palette index (dark to light)


def rendered():
    return json.load(open(BIN)) if os.path.exists(BIN) else None


def _lines(vrm, vx, lines):
    out = []
    for ln in lines:
        if ln[0] == "auto":
            out.append(strip_box(vrm, vx) + (ln[1],))
        else:
            out.append(ln)
    return out


def patch_sheet(name):
    arc, sec, vx, lines = _sheets_with_strips()[name]
    cache = rendered() or {}

    def fn(vrm):
        b = bytearray(vrm)
        off, W, H = _image(vrm, vx)
        for k, (r0, r1, c0, c1, bg, fg, text) in enumerate(_lines(vrm, vx, lines)):
            key = "%s/%d" % (name, k)
            px = cache.get(key) or line_pixels(name, k, text, c1 - c0 + 1, r1 - r0 + 1)
            for i, r in enumerate(range(r0, r1 + 1)):
                for j, c in enumerate(range(c0, c1 + 1)):
                    v = px[i][j]
                    if bg != 16:   # not the usual black box: no grey steps (they assume black -> white)
                        b[off + r * W + c] = fg if v >= 2 else bg
                    else:
                        b[off + r * W + c] = bg if v == 0 else fg if v == 4 else GREY[v]
        return bytes(b)
    return arc, sec, fn


def patches():
    return [patch_sheet(n) for n in _sheets_with_strips()]


if __name__ == "__main__":
    from PIL import Image
    cache = {}
    os.makedirs(os.path.join(HERE, "..", "captures", "captions"), exist_ok=True)
    for name, (arc, sec, vx, lines) in _sheets_with_strips().items():
        from refs import refs
        cnt = max(r["count"] for r in refs() if r["arc"] == arc and r["sector"] == sec)
        d = open(os.path.join(paths.DISCDIR, "DATA%02d.DAT" % arc), "rb").read()
        vrm = d[sec * 2048:(sec + cnt) * 2048]
        for k, (r0, r1, c0, c1, bg, fg, text) in enumerate(_lines(vrm, vx, lines)):
            px = line_pixels(name, k, text, c1 - c0 + 1, r1 - r0 + 1)
            cache["%s/%d" % (name, k)] = px
            im = Image.new("RGB", (len(px[0]), len(px)))
            for y, row in enumerate(px):
                for x, v in enumerate(row):
                    im.putpixel((x, y), (v * 63,) * 3)
            im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(
                os.path.join(HERE, "..", "captures", "captions", "%s_%d.png" % (name, k)))
    json.dump(cache, open(BIN, "w"))
    print("rendered", len(cache), "caption lines")
