r"""Menu labels drawn into 4-bit textures (bridge command menus, ground-combat legends) redrawn in English.

The labels are white (index 15) on transparent (index 0) in a 4-bit image of a .vrm file, each drawn by the
game as a sprite over the green menu panel. A label is replaced inside the box its Japanese letters used:
the box is cleared to 0 and the English is drawn in 15 (1-bit, like the Japanese). Text wider than the box is
squeezed horizontally (down to SQUEEZE), then the font gets smaller.

LABELS: name -> (archive, sector of the .vrm, image video-memory x, [(x0, y0, x1, y1, English), ...])
  boxes in pixels of the image, inclusive.
  python tools/uitext.py      re-render tools/fonts/uitext.json (needs Pillow) + previews captures/uitext_*.png
  patches() -> [(archive, sector, function(bytes) -> bytes)] for build.py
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
BIN = os.path.join(HERE, "fonts", "uitext.json")
SQUEEZE = 0.72

# rows of the bridge menus: glyphs on y, y+12 (13 rows); 16-pixel steps
LABELS = {
    # auto-fire tutorial / battle: weapon list, commands, button legend
    "sc00c": (11, 3479, 384, [
        (0, 108, 87, 122, "Bow Torpedo"),
        (0, 124, 63, 138, "Main Gun 1"),
        (0, 140, 63, 154, "Main Gun 2"),
        (0, 156, 63, 170, "Main Gun 3"),
        (0, 172, 63, 186, "Sub Gun 1"),
        (0, 188, 63, 202, "Sub Gun 2"),
        (0, 204, 89, 218, "Port AA Guns"),
        (0, 220, 30, 234, "Select"),
        (32, 220, 87, 234, "Auto On/Off"),
        (0, 236, 30, 250, "OK"),
        (176, 36, 251, 50, "Move Crew"),
        (176, 52, 251, 66, "Manual Fire"),
        (176, 68, 251, 82, "Auto Fire"),
    ]),
    # steering / navigation
    "sc00d": (11, 3568, 384, [
        (0, 105, 71, 119, "Move Crew"),
        (0, 121, 71, 135, "Steer Ship"),
        (0, 137, 71, 151, "Destination"),
        (0, 153, 71, 167, "Warp Prep"),
        (72, 105, 157, 119, "Move Cursor"),
        (72, 121, 143, 135, "Set Target"),
        (72, 137, 129, 151, "Altitude"),
        (72, 153, 129, 167, "Angle"),
        (72, 169, 129, 183, "Heading"),
        (217, 60, 246, 74, "Select"),
        (217, 76, 246, 90, "OK"),
    ]),
    # warp
    "sc00e": (11, 3666, 384, [
        (0, 105, 71, 119, "Move Crew"),
        (0, 121, 71, 135, "Steer Ship"),
        (0, 137, 71, 151, "Destination"),
        (0, 153, 71, 167, "Warp"),
        (74, 105, 147, 119, "Set Dest."),
        (156, 137, 243, 151, "Move Cursor"),
        (156, 153, 243, 167, "Boost Output"),
        (156, 169, 243, 183, "Set Warp Point"),
        (217, 60, 246, 74, "Select"),
        (217, 76, 246, 90, "OK"),
    ]),
    # ground combat legends: the game cuts these into pieces (measured with a ruler test disc):
    # [選択][・][解除] = x 99-128 / 129-142 / 143-170 and [全] alone; "select/deselect" = 選択+・+解除,
    # "select all / deselect all" = 全+選択+・+全+選択+解除.  "^" at the start = centred.
    "sc98": (11, 3221, 576, [
        (99, 112, 128, 124, "Select"),
        (129, 112, 142, 124, "^/"),
        (143, 112, 170, 124, "Clear"),
        (156, 192, 171, 203, "^All"),
        (171, 112, 231, 126, "^Up/Down"),
    ]),
    # ground combat soldier classes (menu\menu01.vrm)
    "menu01": (0, 1641, 320, [
        (66, 123, 149, 135, "Cosmo Gunner"),
        (150, 123, 223, 135, "Rifleman"),
        (66, 137, 149, 151, "Machine Gunner"),
        (150, 137, 191, 151, "Engineer"),
        (192, 137, 235, 151, "Medic"),
    ]),
}


def _image(vrm, vx):
    img = [c for c in chunks(vrm) if c[0] == "img" and c[1] == vx][0]
    _, x, y, w, h, off = img
    return off, w * 2, h


def render(text, width, height):
    """-> rows of 0/1 (1 = letter), width x height ("^text" = centred)"""
    from PIL import Image, ImageDraw, ImageFont
    centre = text.startswith("^")
    text = text.lstrip("^")
    size = 12
    while True:
        f = ImageFont.truetype(TTF, size * 4)
        bb = ImageDraw.Draw(Image.new("L", (8, 8))).textbbox((0, 0), text, font=f)
        tw, th = (bb[2] - bb[0]) / 4.0, (bb[3] - bb[1]) / 4.0
        if th <= height - 2 and tw * SQUEEZE <= width - 1:
            break
        size -= 1
    m = Image.new("L", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), 0)
    ImageDraw.Draw(m).text((4 - bb[0], 4 - bb[1]), text, font=f, fill=255)
    sx = min(1.0, (width - 1) / tw)
    w2 = max(1, int(round(m.width / 4.0 * sx)))
    h2 = max(1, int(round(m.height / 4.0)))
    m = m.resize((w2, h2), Image.LANCZOS)
    out = [[0] * width for _ in range(height)]
    oy = (height - h2) // 2 + 1
    ox = max(0, (width - w2) // 2) if centre else 0
    p = m.load()
    for y in range(h2):
        for x in range(w2):
            if p[x, y] >= 110 and 0 <= y + oy < height and x + ox < width:
                out[y + oy][x + ox] = 1
    return out


def rendered():
    return json.load(open(BIN)) if os.path.exists(BIN) else None


def patch(name):
    arc, sec, vx, labels = LABELS[name]
    cache = rendered() or {}

    def fn(vrm):
        b = bytearray(vrm)
        off, W, H = _image(vrm, vx)
        for k, (x0, y0, x1, y1, text) in enumerate(labels):
            key = "%s/%d/%s" % (name, k, text)
            px = cache.get(key) or render(text, x1 - x0 + 1, y1 - y0 + 1)
            for i, y in enumerate(range(y0, y1 + 1)):
                for j, x in enumerate(range(x0, x1 + 1)):
                    a = off + y * W + x // 2
                    v = 15 if px[i][j] else 0
                    b[a] = (b[a] & 0x0F) | (v << 4) if x & 1 else (b[a] & 0xF0) | v
        return bytes(b)
    return arc, sec, fn


def patches():
    return [patch(n) for n in LABELS]


if __name__ == "__main__":
    from PIL import Image
    out = {}
    for name, (arc, sec, vx, labels) in LABELS.items():
        for k, (x0, y0, x1, y1, text) in enumerate(labels):
            out["%s/%d/%s" % (name, k, text)] = render(text, x1 - x0 + 1, y1 - y0 + 1)
    json.dump(out, open(BIN, "w"))
    # previews: the patched image, 3x, white on dark green
    from refs import refs
    for name, (arc, sec, vx, labels) in LABELS.items():
        cnt = max(r["count"] for r in refs() if r["arc"] == arc and r["sector"] == sec)
        d = open(os.path.join(paths.DISCDIR, "DATA%02d.DAT" % arc), "rb").read()[sec * 2048:(sec + cnt) * 2048]
        new = patch(name)[2](d)
        off, W, H = _image(new, vx)
        im = Image.new("RGB", (W * 2, H))
        p = im.load()
        for y in range(H):
            for x in range(W * 2):
                bb = new[off + y * W + x // 2]
                v = (bb >> 4) if x & 1 else (bb & 15)
                p[x, y] = (255, 255, 255) if v == 15 else (20, 70, 40) if v == 0 else (v * 12, v * 12, v * 12)
        im.resize((W * 6, H * 3), Image.NEAREST).save(os.path.join(HERE, "..", "captures", "uitext_%s.png" % name))
    print(len(out), "labels rendered")
