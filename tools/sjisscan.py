"""Find the second kind of message: 12-byte records with Shift-JIS codes (Iscandar's scenes in the movie gallery,
drawn with the console's kanji font).

Record (little-endian): u16 flags ($01 character, $11 new line, $31 new line after a button wait), u16 Shift-JIS
code, s16 x, s16 y, u8 u, u8 v (0 on disc), u16 palette ($3827). End FFFF 0000.
  python -X utf8 -I tools/sjisscan.py      summary; writes work/sjis_messages.json and work/sjis_ja.txt
"""
import collections
import glob
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

DUMMIES = {"DATA02.DAT", "DATA0B.DAT", "DATA0D.DAT", "DATA0N.DAT"}


def valid(d, o):
    if o < 0 or o + 12 > len(d):
        return False
    fl, code, x, y, u, v, pal = struct.unpack_from("<HHhhBBH", d, o)
    return fl in (0x01, 0x11, 0x31) and 0x8140 <= code < 0xEB00 and u == 0 and v == 0 and 0 <= x < 512 \
        and 0 <= y < 512 and (pal & 0xFFF0) == 0x3820


def scan(d):
    end = d.find(b"\xff\xff\x00\x00")
    while end >= 0:
        o = end - 12
        recs = []
        while valid(d, o):
            recs.append(struct.unpack_from("<HHhhBBH", d, o))
            o -= 12
        if recs:
            recs.reverse()
            yield o + 12, recs
        end = d.find(b"\xff\xff\x00\x00", end + 2)


def text(recs):
    s = ""
    for r in recs:
        if r[0] == 0x11:
            s += "/"
        elif r[0] == 0x31:
            s += "▼"
        try:
            s += struct.pack(">H", r[1]).decode("shift_jis")
        except UnicodeDecodeError:
            s += "〓"
    return s


def main():
    out = {}
    lines = []
    seen = set()
    for f in sorted(glob.glob(os.path.join(paths.DISCDIR, "D", "*.DAT"))):
        name = os.path.basename(f)
        if name in DUMMIES:
            continue
        d = open(f, "rb").read()
        msgs = list(scan(d))
        if not msgs:
            continue
        out[name] = [[o, [list(r) for r in recs]] for o, recs in msgs]
        pal = collections.Counter(r[6] for _, recs in msgs for r in recs)
        un = uc = 0
        for o, recs in msgs:
            t = text(recs)
            lines.append("%s\t%06x\t%s" % (name, o, t))
            if t not in seen:
                seen.add(t); un += 1; uc += len(recs)
        print("%s: %d messages, %d characters; different %d / %d; palettes %s" % (
            name, len(msgs), sum(len(r) for _, r in msgs), un, uc, dict(pal)))
    json.dump(out, open(os.path.join(paths.ROOT, "work", "sjis_messages.json"), "w"))
    open(os.path.join(paths.ROOT, "work", "sjis_ja.txt"), "w", encoding="utf8").write("\n".join(lines) + "\n")
    print("total different texts:", len(seen))


if __name__ == "__main__":
    main()
