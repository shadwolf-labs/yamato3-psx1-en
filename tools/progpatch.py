"""Program changes for the translation (SLPS_029.52). Each patch checks the original bytes first.

So far only small in-place changes. When code is needed (movie subtitles, title credit), it goes in a block loaded
below the program as in Saraba/Iscandar (Game 2 tools/progpatch.py: EXE header base lowered, heap shortened;
InitHeap call here at $8010CB78) - to add then.

  python -X utf8 -I tools/progpatch.py OUT        writes the patched program (from work/disc/SLPS_029.52)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

BASE = 0x80100000

# (address, original word, new word, why)
PATCHES = [
    # Page after a button wait (loop $80112110..): the game re-lays out the rest of the message, x = 12 px per
    # record (16 with flag bit 0). Keep each record's own x (proportional English) and write only the line's y.
    # Japanese x values are already 12-px steps, so Japanese text is unaffected. (Same fix as Saraba $80111dec;
    # lh, not lw + shift: on the R3000 a loaded value can't be used by the very next instruction.)
    (0x8011214c, 0x8FA20010, 0x87A20012, "lh v0, 18(sp)       (the line's y; was lw v0, 16(sp) = x and y)"),
    (0x80112154, 0xACE20004, 0xA4E20006, "sh v0, 6(a3)        (store y only; was sw v0, 4(a3) = x and y)"),
]


def patch(prog):
    out = bytearray(prog)
    t_addr = struct.unpack_from("<I", out, 0x18)[0]
    assert t_addr == BASE, "program already patched?"
    for a, old, new, _ in PATCHES:
        o = 0x800 + a - BASE
        cur = struct.unpack_from("<I", out, o)[0]
        assert cur == old, "%08x: %08x, expected %08x" % (a, cur, old)
        struct.pack_into("<I", out, o, new)
    return bytes(out)


if __name__ == "__main__":
    src = open(os.path.join(paths.DISCDIR, "SLPS_029.52"), "rb").read()
    open(sys.argv[1], "wb").write(patch(src))
    print(len(PATCHES), "patches ->", sys.argv[1])
