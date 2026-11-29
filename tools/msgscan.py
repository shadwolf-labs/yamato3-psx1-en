"""Find every text message (lists of 12-byte character records) in the extracted disc files.

Record (little-endian): u16 flags (0 char, $10 new line, $30 new line after a button wait), u16 code (= glyph number
x 18; the glyph's 12x12 4-bit pixels are at font + code*4, font = DATA03), s16 x, s16 y, u8 u, u8 v (cell in the
glyph cache, 0 on disc), u16 palette ($3820 for all real text; other values were false hits in picture data). A message ends with FFFF 0000 (4 bytes).

  python -X utf8 -I tools/msgscan.py      summary; writes work/messages.json
"""
import glob, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

NGLYPH = 2000
# Directory entries at LBA 0 (not real files; DATA02 is named by the program but never found on disc)
DUMMIES = {"DATA02.DAT", "DATA0B.DAT", "DATA0D.DAT", "DATA0N.DAT"}


def valid(d, o):
    if o < 0 or o + 12 > len(d):
        return False
    fl, code, x, y, u, v, pal = struct.unpack_from("<HHhhBBH", d, o)
    return (fl & 0xFF0F) == 0 and code % 18 == 0 and code // 18 < NGLYPH and u == 0 and v == 0 \
        and 0 <= x < 512 and 0 <= y < 512 and pal == 0x3820


def scan(d):
    """Yield (offset, [(flags, glyph, x, y, palette)]) for each message."""
    end = d.find(b"\xff\xff\x00\x00")
    while end >= 0:
        o = end - 12
        recs = []
        while valid(d, o):
            recs.append(struct.unpack_from("<HHhhBBH", d, o))
            o -= 12
        if recs:   # Game 3: messages may start at any x/y (menu items, Yes/No)
            recs.reverse()
            yield o + 12, [(r[0], r[1] // 18, r[2], r[3], r[6]) for r in recs]
        end = d.find(b"\xff\xff\x00\x00", end + 2)


def main():
    out = {}
    n = 1
    if True:
        for f in sorted(glob.glob(os.path.join(paths.DISCDIR, "D", "*.DAT"))):
            name = os.path.basename(f)
            if name in DUMMIES:
                continue
            d = open(f, "rb").read()
            msgs = list(scan(d))
            if msgs:
                out[name] = [[o, recs] for o, recs in msgs]
                chars = sum(len(r) for _, r in msgs)
                print(f"disc{n} {name}: {len(msgs)} messages, {chars} characters")
    tot = sum(len(v) for v in out.values())
    print("total", tot, "messages,", sum(len(r) for v in out.values() for _, r in v), "characters")
    json.dump(out, open(os.path.join(paths.ROOT, "work", "messages.json"), "w"))


if __name__ == "__main__":
    main()
