"""Movie gallery menu in English (NOTES.md "Gallery menu pictures").

The list entries are sprites cut from an atlas (image 3 of the .vrm at DATA00 sector 5764, at video memory
(64,256), 4-bit): table at DATA00 $892CA0 (work/gallery_menu.json from the parse: entries -> pieces u0 v0 u1 v1).
Pieces are shared between titles ("航路説明・" + place, "ヒスの報告" + digit), so the English is given per piece
(PIECES, in the order of first use) and drawn into the piece's own box (12 pixels per Japanese character wide,
12 rows), with the piece's letter and shadow values, font shrunk to fit.

  python -X utf8 tools/gallerymenu.py [preview.png]      patch(data00) is used by insert.py
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths

VRM = 5764 * 2048
TABLE = 0x892CA0
SANS = os.path.join(HERE, "fonts", "DejaVuSans-Bold.ttf")
PIECES = [
    "Opening", "Pluto to Mars", "Retreat", "Junk", "The Ship Reborn", "Prep", "Giant Missile", "Launch!",
    "Solar", "Cross Carriers", "Warp", "Mars Snow", "Floating Land", "Titan, Icy Grave",
    "The Reflex Gun", "Pluto Base Falls", "Course:", "Alpha Centauri", "Hiss Report", "1", "2", "3", "Orion",
    "Enter Korsak", "Orion Trap", "Gas Creature's End", "Octopus Cluster", "Enter Domel", "Rift",
    "Gantz's Revenge", "Domel Beaten", "Elderwood Space", "Red Giant Blast", "Crash on Zaras", "Balan",
    "Paranodon Falls", "Magnetron Wave Fortress", "Sanada Returns", "Artificial Sun", "Domel's Trial",
    "Magellan Edge", "Refit after Domel", "Drill Missile!", "Domel Attacks", "Magellanic Space",
    "Through the Barrier Forts", "Twin Planets: Gamilas, Iscandar", "Shell Trap", "End of Gamilas",
    "At Iscandar", "Farewell, Mamoru", "Home", "Dessler Again", "Cosmo DNA On", "Sorrow: Okita",
    "A Hero's Death", "Ending", "Extras", "Choose a title.", "Valhalla Chariot", "Play All"]


def pieces(d):
    """Unique atlas boxes (u0, v0, u1, v1) in order of first use in the table."""
    o, out = TABLE, []
    while True:
        n = struct.unpack_from("<I", d, o)[0]
        if not 1 <= n <= 4 or d[o + 4:o + 6] != b"\x11\x00":
            return out
        for k in range(n):
            s = tuple(d[o + 4 + 32 * k + 24:o + 4 + 32 * k + 28])
            if s not in out:
                out.append(s)
        o += 4 + 32 * n


def atlas(d):
    """(offset, width in halfwords) of image 3 (the atlas at video memory x 64) in DATA00."""
    i = VRM + 4
    while True:
        t = struct.unpack_from("<I", d, i)[0]
        if t == 0x1B:
            x, y, w, h, off = struct.unpack_from("<HHHHI", d, i + 4)
            if x == 64:
                return VRM + off, w
            i += 16
        elif t == 0x1C:
            i += 12
        elif t == 0x16:
            i += 4
        else:
            raise ValueError("atlas not found")


def text_image(text, w, h):
    from PIL import Image, ImageDraw, ImageFont
    size = 12
    while size > 6:
        f = ImageFont.truetype(SANS, size)
        b = f.getbbox(text)
        if b[2] - b[0] <= w - 1 and b[3] - b[1] <= h - 1:
            break
        size -= 1
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((0 - b[0], (h - 1 - (b[3] - b[1])) // 2 - b[1]), text, font=f, fill=255)
    return im


def patch(data00):
    d = bytearray(data00)
    base, w = atlas(d)

    def get(x, y):
        b = d[base + y * w * 2 + x // 2]
        return (b >> ((x & 1) * 4)) & 15

    def put(x, y, n):
        o = base + y * w * 2 + x // 2
        d[o] = (d[o] & 0xF0) | n if x % 2 == 0 else (d[o] & 0x0F) | (n << 4)

    ps = pieces(d)
    assert len(ps) == len(PIECES), (len(ps), len(PIECES))
    cnt = {}                                   # letter / shadow values: the two most used in the whole atlas
    for (u0, v0, u1, v1) in ps:
        for y in range(v0, v1):
            for x in range(u0, u1):
                v = get(x, y)
                if v:
                    cnt[v] = cnt.get(v, 0) + 1
    ink, shadow = sorted(cnt, key=lambda v: -cnt[v])[:2]
    # big pieces first; a piece that contains smaller ones (same row) writes its text only in the part they
    # don't cover (e.g. "航路説明・太陽系" = shared "航路説明・" + its own "太陽系")
    order = sorted(range(len(ps)), key=lambda i: -(ps[i][2] - ps[i][0]))
    for i in order:
        u0, v0, u1, v1 = ps[i]
        inner = [q for q in ps if q != ps[i] and q[1] == v0 and u0 <= q[0] and q[2] <= u1]
        a, b = u0, u1
        for q in inner:                        # keep the largest span not covered by contained pieces
            if q[0] - a >= b - q[2]:
                b = min(b, q[0])
            else:
                a = max(a, q[2])
        im = text_image(PIECES[i], b - a, v1 - v0)
        on = [[im.getpixel((x, y)) >= 110 for x in range(im.width)] for y in range(im.height)]
        for y in range(v1 - v0):
            for x in range(b - a):
                put(a + x, v0 + y, ink if on[y][x] else shadow if (x and y and on[y - 1][x - 1]) else 0)
    return bytes(d)


if __name__ == "__main__":
    from PIL import Image
    d = patch(open(os.path.join(paths.DISCDIR, "D", "DATA00.DAT"), "rb").read())
    base, w = atlas(d)
    im = Image.new("L", (w * 4, 252), 255)
    for y in range(252):
        for x in range(w * 4):
            b = d[base + y * w * 2 + x // 2]
            v = (b >> ((x & 1) * 4)) & 15
            im.putpixel((x, y), 255 - v * 17)
    im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(sys.argv[1] if len(sys.argv) > 1 else "captures/gallerymenu.png")
