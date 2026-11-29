"""Movie gallery menu in English (NOTES.md "Gallery menu pictures").

The list entries are sprites cut from an atlas (image 3 of the .vrm at DATA00 sector 5764, at video memory
(64,256), 4-bit). Sprite table at DATA00 $892CA0: per list entry u32 N, then N x 32 bytes (screen box x0 y0 x1 y1
at +8, the same x15 at +16, atlas box u0 v0 u1 v1 at +24, u1-1 v1-1 at +28). The Japanese titles share pieces
("航路説明・" + place), which forced short English. Now every entry gets its own piece: the atlas is cleared and
refilled with whole English titles, the scene titles in a small hand-drawn font (half the Japanese size, 6 rows),
the prompt and "Play All" in the 12-pixel font as before. Each entry's first sprite is pointed at its new piece
(screen box = text size); a second sprite (old shared piece) becomes a copy of the first.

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
BIG = {57, 59}                                   # entries drawn in the 12-pixel font
TITLES = [
    "Opening", "Battle of Pluto - Mars", "Retreat and Return", "Scrap", "The Ship Reborn", "Before Launch",
    "Giant Missile", "Yamato Launches", "Course: Solar System", "Cross Carrier Attack", "Warp", "Snow on Mars",
    "Floating Continent Destroyed", "Titan, Icy Grave", "Terror of the Reflex Gun", "Pluto Base Destroyed",
    "Course: Alpha Centauri", "Hiss's Report 1", "Hiss's Report 2", "Hiss's Report 3", "Course: Orion",
    "Enter Korsak", "The Orion Trap", "End of the Gas Creature", "Course: Octopus Cluster", "Enter Domel",
    "Dimension Rift", "Gantz's Revenge", "Domel Defeated", "Course: Elderwood Space", "Red Giant Explodes 1",
    "Red Giant Explodes 2", "Crash on Zaras", "Course: Balan System", "Paranodon Falls",
    "Magnetron Wave Fortress", "Sanada Returns", "Terror of the Artificial Sun", "Domel on Trial",
    "Course: Magellan Rim", "Refit after Domel - Course Check", "The Drill Missile!", "Domel's Last Attack",
    "Course: Magellanic Space", "Breaking the Barrier and Factory Forts", "Twin Stars: Gamilas and Iscandar",
    "The Inner Shell Trap", "The End of the Gamilas Empire", "At Iscandar", "Farewell, Mamoru and Starsha",
    "Homeward", "Dessler Again", "Cosmo DNA Activated", "Sorrow - Okita's Lesson", "A Hero Dies - Yamato Returns",
    "Ending Credits", "Bonus", "Choose a title.", "Chariot to Valhalla", "Play All"]

# Small font: 6 rows (0 = ascender/cap top, 1-4 = lowercase body, 5 = descender), capitals rows 0-4.
SMALL = {
    "A": ".#.|#.#|###|#.#|#.#", "B": "##.|#.#|##.|#.#|##.", "C": ".##|#..|#..|#..|.##", "D": "##.|#.#|#.#|#.#|##.",
    "E": "###|#..|##.|#..|###", "F": "###|#..|##.|#..|#..", "G": ".##|#..|#.#|#.#|.##", "H": "#.#|#.#|###|#.#|#.#",
    "I": "###|.#.|.#.|.#.|###", "J": "..#|..#|..#|#.#|.#.", "K": "#.#|#.#|##.|#.#|#.#", "L": "#..|#..|#..|#..|###",
    "M": "#...#|##.##|#.#.#|#...#|#...#", "N": "#..#|##.#|#.##|#..#|#..#", "O": ".#.|#.#|#.#|#.#|.#.",
    "P": "##.|#.#|##.|#..|#..", "Q": ".#.|#.#|#.#|##.|.##", "R": "##.|#.#|##.|#.#|#.#", "S": ".##|#..|.#.|..#|##.",
    "T": "###|.#.|.#.|.#.|.#.", "U": "#.#|#.#|#.#|#.#|###", "V": "#.#|#.#|#.#|#.#|.#.",
    "W": "#...#|#...#|#.#.#|##.##|#...#", "X": "#.#|#.#|.#.|#.#|#.#", "Y": "#.#|#.#|.#.|.#.|.#.",
    "Z": "###|..#|.#.|#..|###",
    "a": "...|.##|#.#|#.#|.##", "b": "#..|##.|#.#|#.#|##.", "c": "...|.##|#..|#..|.##", "d": "..#|.##|#.#|#.#|.##",
    "e": "...|.#.|###|#..|.##", "f": ".##|.#.|###|.#.|.#.", "g": "...|.##|#.#|.##|..#|##.", "h": "#..|##.|#.#|#.#|#.#",
    "i": "#|.|#|#|#", "j": ".#|..|.#|.#|.#|#.", "k": "#..|#.#|##.|##.|#.#", "l": "#|#|#|#|#",
    "m": ".....|####.|#.#.#|#.#.#|#.#.#", "n": "...|##.|#.#|#.#|#.#", "o": "...|.#.|#.#|#.#|.#.",
    "p": "...|##.|#.#|#.#|##.|#..", "q": "...|.##|#.#|#.#|.##|..#", "r": "...|#.#|##.|#..|#..",
    "s": "...|.##|#..|..#|##.", "t": ".#.|###|.#.|.#.|..#", "u": "...|#.#|#.#|#.#|.##", "v": "...|#.#|#.#|#.#|.#.",
    "w": ".....|#...#|#.#.#|#.#.#|.#.#.", "x": "...|#.#|.#.|.#.|#.#", "y": "...|#.#|#.#|.##|..#|##.",
    "z": "...|###|..#|#..|###",
    "0": "###|#.#|#.#|#.#|###", "1": ".#.|##.|.#.|.#.|###", "2": "##.|..#|.#.|#..|###", "3": "##.|..#|.#.|..#|##.",
    "4": "#.#|#.#|###|..#|..#", "5": "###|#..|##.|..#|##.", "6": ".##|#..|###|#.#|###", "7": "###|..#|.#.|.#.|.#.",
    "8": "###|#.#|###|#.#|###", "9": "###|#.#|###|..#|##.",
    ".": ".|.|.|.|#", ",": ".|.|.|.|#|#", ":": ".|#|.|#|.", "'": "#|#|.|.|.", "-": "...|...|###|...|...",
    "!": "#|#|#|.|#", "?": "##.|..#|.#.|...|.#.", " ": "..",
}
SMALL_H = 7                                      # 6 rows + shadow row


def small_image(text):
    """Rows of booleans for text in the small font (no shadow), width = sum of glyphs + 1-pixel gaps."""
    cols = []
    for k, ch in enumerate(text):
        g = SMALL[ch].split("|")
        g += ["." * len(g[0])] * (6 - len(g))
        if k:
            cols.append([False] * 6)
        for x in range(len(g[0])):
            cols.append([g[y][x] == "#" for y in range(6)])
    return [[cols[x][y] for x in range(len(cols))] for y in range(6)]


def big_image(text, h=12):
    """Rows of booleans for text in the 12-pixel font (DejaVu Sans Bold), cropped to its width."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(SANS, 12)
    b = f.getbbox(text)
    w = b[2] - b[0] + 1
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((-b[0], (h - 1 - (b[3] - b[1])) // 2 - b[1]), text, font=f, fill=255)
    return [[im.getpixel((x, y)) >= 110 for x in range(w)] for y in range(h)]


def entries(d):
    """[(offset of the entry's first sprite, N sprites)] in table order."""
    o, out = TABLE, []
    while True:
        n = struct.unpack_from("<I", d, o)[0]
        if not 1 <= n <= 4 or d[o + 4:o + 6] != b"\x11\x00":
            return out
        out.append((o + 4, n))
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


def free_space(boxes):
    """Free shelves after clearing the original pieces: per 12-row strip, its x intervals (pieces are strip-aligned)."""
    strips = {}
    for (u0, v0, u1, v1) in boxes:
        strips.setdefault(v0, []).append((u0, u1))
    out = []
    for v0 in sorted(strips):
        iv = sorted(strips[v0])
        merged = [list(iv[0])]
        for a, b in iv[1:]:
            if a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        out += [[v0, a, b] for a, b in merged]
    return out


def patch(data00):
    d = bytearray(data00)
    base, w = atlas(d)

    def get(x, y):
        return (d[base + y * w * 2 + x // 2] >> ((x & 1) * 4)) & 15

    def put(x, y, n):
        o = base + y * w * 2 + x // 2
        d[o] = (d[o] & 0xF0) | n if x % 2 == 0 else (d[o] & 0x0F) | (n << 4)

    ents = entries(d)
    assert len(ents) == len(TITLES), (len(ents), len(TITLES))
    boxes = []
    for o, n in ents:
        for k in range(n):
            s = tuple(d[o + 32 * k + 24:o + 32 * k + 28])
            if s not in boxes:
                boxes.append(s)
    cnt = {}                                   # letter / shadow values: the two most used in the whole atlas
    for (u0, v0, u1, v1) in boxes:
        for y in range(v0, v1):
            for x in range(u0, u1):
                v = get(x, y)
                if v:
                    cnt[v] = cnt.get(v, 0) + 1
    ink, shadow = sorted(cnt, key=lambda v: -cnt[v])[:2]
    for (u0, v0, u1, v1) in boxes:             # clear every original piece
        for y in range(v0, v1):
            for x in range(u0, u1):
                put(x, y, 0)

    shelves = free_space(boxes)                # [v0, next free x, end x]
    # images with shadow: big ones first, then the long titles first (simple shelf packing)
    imgs = []
    for i, t in enumerate(TITLES):
        on = big_image(t) if i in BIG else small_image(t)
        h = 12 if i in BIG else SMALL_H
        wd = len(on[0]) + 1
        px = [[ink if (y < len(on) and x < len(on[0]) and on[y][x]) else
               shadow if (0 < y <= len(on) and 0 < x <= len(on[0]) and on[y - 1][x - 1]) else 0
               for x in range(wd)] for y in range(h)]
        imgs.append((i, px))
    order = sorted(imgs, key=lambda e: (len(e[1]) != 12, -len(e[1][0])))
    for i, px in order:
        h, wd = len(px), len(px[0])
        sh = next((s for s in shelves if s[2] - s[1] >= wd), None)
        if sh is None:
            raise ValueError("gallery atlas full at " + TITLES[i])
        u0, v0 = sh[1], sh[0]
        sh[1] += wd
        for y in range(h):
            for x in range(wd):
                put(u0 + x, v0 + y, px[y][x])
        top = (12 - h + 1) // 2                # centred in the 12-pixel line
        o, n = ents[i]
        struct.pack_into("<4h4h", d, o + 8, 0, top, wd, top + h, 0, top * 15, wd * 15, (top + h) * 15)
        d[o + 24:o + 30] = bytes([u0, v0, u0 + wd, v0 + h, u0 + wd - 1, v0 + h - 1])
        for k in range(1, n):                  # extra sprites: same as the first (drawn twice, same pixels)
            d[o + 32 * k:o + 32 * k + 32] = d[o:o + 32]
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
