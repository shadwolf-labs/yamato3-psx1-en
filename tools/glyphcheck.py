"""Which glyphs did the game draw that are not English?  (diligence check for battle / menu screens)

Every glyph the main font draws goes through $80112728(pixels, code, out_uv) (code = glyph x 18). A Redux run with
tools/redux/plans/glyphlog.lua logs each distinct code once (HIT lines with a1 = code, frame, caller). This reads
those logs and prints every glyph outside our English set (letters 198-251, placeholder punctuation, the game's
digits 1-10, space 0) with its character (script/chars.json), the frame and the caller, so each can be traced
to its text. Text drawn with another font or as pictures does NOT pass here: check screenshots / video memory too.

  python -X utf8 -I tools/glyphcheck.py LOG.txt       (Game 3: one font; glyph routine $80112728)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import enfont
import fonts

ENGLISH = set(enfont.letters().values()) | set(range(0, 11))
_cm = os.path.join(HERE, "..", "work", "cellmap.json")
PAIRS = {g: p for p, g in json.load(open(_cm)).items()} if os.path.exists(_cm) else {}   # letter-pair cells


def main():
    log, k = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0
    tab = json.load(open(os.path.join(HERE, "..", "script", "chars.json"), encoding="utf8"))
    bad = []
    for line in open(log, encoding="utf8", errors="replace"):
        m = re.search(r"HIT \w+ F(\d+) pc=\w+ ra=(\w+) a0=\w+ a1=(\w+)", line)
        if not m:
            continue
        frame, ra, code = int(m.group(1)), m.group(2), int(m.group(3), 16)
        if code & 0x80000000:
            code -= 1 << 32
        g = code // 18 if code % 18 == 0 else None
        if g is None or g < 0:
            bad.append((frame, ra, code, "?", "odd code"))
            continue
        if g in ENGLISH or g in PAIRS:
            continue
        kk = fonts.key(0, g)
        bad.append((frame, ra, g, tab.get(kk, "?"), ""))
    for b in sorted(bad):
        print("F%-6d ra=%s glyph %-5s %s %s" % b)
    print(len(bad), "non-English glyphs")


if __name__ == "__main__":
    main()
