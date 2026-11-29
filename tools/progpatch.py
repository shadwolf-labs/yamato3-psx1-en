"""Program changes for the translation (the three discs' SLPS_027.6N are identical, so one patched program
serves all). Each patch checks the original bytes first.

Our code and data live in a block of RESERVE bytes loaded just below the original program (as in Iscandar):
  - The EXE header now loads from BASE = $80100000 - RESERVE (the BIOS copies the whole file to RAM), so the
    block sits at BASE.. and the original program stays at exactly the same addresses.
  - The heap (InitHeap($80010000, $F0000) at $8010C8B8) is shrunk by RESERVE so it ends at BASE.
    (First bridge scene: heap used up to $800A4C18; busiest scenes to be measured.)
  - Movie subtitles: tools/moviesubs.py (hooks in the movie player).
  - Title credit line: tools/credit.py (hook in the object renderer).

  python -X utf8 -I tools/progpatch.py OUT        writes the patched program (from work/disc1/SLPS_027.61)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from mipsasm import assemble

ORIG_BASE = 0x80100000
RESERVE = 0x10000          # 64 KB: heap size $F0000 -> $E0000 (one `lui` changes)
BASE = ORIG_BASE - RESERVE

# (address, original word, new word, why)
PATCHES = [
    # Page after a button wait ($80111da0): the game re-lays out the rest of the message, x = 12 px per record.
    # Keep each record's own x (proportional English) and write only the line's y.
    # (lh, not lw + shift: on the R3000 a loaded value can't be used by the very next instruction)
    (0x80111dec, 0x8FA20010, 0x87A20012, "lh v0, 18(sp)       (the line's y; was lw v0, 16(sp) = x and y)"),
    (0x80111df4, 0xACE20004, 0xA4E20006, "sh v0, 6(a3)        (store y only; was sw v0, 4(a3) = x and y)"),
    # Heap size $F0000 -> $E0000 (InitHeap($80010000, size)), so the heap ends at BASE.
    (0x8010c8bc, 0x3C05000F, 0x3C050000 | ((0xF0000 - RESERVE) >> 16), "lui a1, 0x000e  (heap size)"),
]


def jal(t):
    return 0x0C000000 | ((t >> 2) & 0x3FFFFFF)


def block(prog):
    import moviesubs
    from font8 import font_bytes
    import credit
    import voicesubs
    src = (moviesubs.asm(prog) + "    .align 2\n" + credit.asm() + "    .align 2\n" + voicesubs.asm(prog) +
           "    .align 2\nFONT:\n")
    code, sym = assemble(src, BASE)
    data = code + font_bytes()
    assert len(data) <= RESERVE, len(data)
    return data + bytes(RESERVE - len(data)), sym


def patch(prog):
    import moviesubs
    hdr, text = prog[:0x800], prog[0x800:]
    t_addr, t_size = struct.unpack_from("<II", hdr, 0x18)
    assert t_addr == ORIG_BASE, "program already patched?"
    blk, sym = block(prog)
    out = bytearray(hdr) + blk + text
    struct.pack_into("<II", out, 0x18, BASE, t_size + RESERVE)

    def put(a, old, new):
        o = 0x800 + a - BASE
        cur = struct.unpack_from("<I", out, o)[0]
        assert cur == old, "%08x: %08x, expected %08x" % (a, cur, old)
        struct.pack_into("<I", out, o, new)

    for a, old, new, _ in PATCHES:
        put(a, old, new)
    for a, (old, label) in moviesubs.HOOKS.items():
        put(a, old, jal(sym[label]))
    import credit
    put(credit.HOOK, credit.HOOK_ORIG, jal(sym["CREDHOOK"]))
    import voicesubs
    for a, (old, label) in voicesubs.HOOKS.items():
        put(a, old, jal(sym[label]))
    return bytes(out)


if __name__ == "__main__":
    src = open(os.path.join(paths.discdir(1), "SLPS_027.61"), "rb").read()
    out = patch(src)
    open(sys.argv[1], "wb").write(out)
    print(len(PATCHES), "patches + movie hooks ->", sys.argv[1], len(out), "bytes")
