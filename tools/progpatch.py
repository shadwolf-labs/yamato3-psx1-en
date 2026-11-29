"""Program changes for the translation (SLPS_029.52). Each patch checks the original bytes first.

Our code and data live in a block of RESERVE bytes loaded just below the original program (as in Iscandar/Saraba):
  - The EXE header now loads from BASE = $80100000 - RESERVE (the BIOS copies the whole file to RAM), so the
    block sits at BASE.. and the original program stays at exactly the same addresses.
  - The heap (InitHeap($80010000, $F0000) set up at $8010CB80) is shrunk by RESERVE so it ends at BASE.
  - Movie subtitles: tools/moviesubs.py (hooks in the movie player); battle voice subtitles: tools/voicesubs.py.
  - English letters for the gallery's Iscandar scenes (Shift-JIS text, console kanji font): the Krom2RawAdd wrapper
    at $801516D8 (same code as Iscandar's $80168A8C) jumps to GLYPH first; a code below $8140 is two ASCII letters
    built from the 8x15 font (Iscandar's method, tools/gallery.py).

  python -X utf8 -I tools/progpatch.py OUT        writes the patched program (from work/disc/SLPS_029.52)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from mipsasm import assemble

ORIG_BASE = 0x80100000
RESERVE = 0x10000          # 64 KB (the heap size is a lui value: 64 KB steps)
BASE = ORIG_BASE - RESERVE

# (address, original word, new word, why)
PATCHES = [
    # Page after a button wait (loop $80112110..): the game re-lays out the rest of the message, x = 12 px per
    # record (16 with flag bit 0). Keep each record's own x (proportional English) and write only the line's y.
    # Japanese x values are already 12-px steps, so Japanese text is unaffected. (Same fix as Saraba $80111dec;
    # lh, not lw + shift: on the R3000 a loaded value can't be used by the very next instruction.)
    (0x8011214c, 0x8FA20010, 0x87A20012, "lh v0, 18(sp)       (the line's y; was lw v0, 16(sp) = x and y)"),
    (0x80112154, 0xACE20004, 0xA4E20006, "sh v0, 6(a3)        (store y only; was sw v0, 4(a3) = x and y)"),
    # Heap size $F0000 -> $E0000 (InitHeap($80010000, size) at $8010CB80), so the heap ends at BASE.
    (0x8010cb84, 0x3C05000F, 0x3C050000 | ((0xF0000 - RESERVE) >> 16), "lui a1, 0x000e  (heap size)"),
]


GLYPH_ASM = r"""
GLYPH:                      # entered by 'j GLYPH' at $801516D8; a0 = character code
    andi t0, a0, 0xffff
    ori t1, zero, 0x8140    # (sltiu would sign-extend $8140)
    sltu t1, t0, t1
    bne t1, zero, PAIR
    nop
    addiu sp, sp, -32       # the two instructions our jump replaced
    j 0x801516e0
    sw s1, 20(sp)
PAIR:
    la t9, FONT
    srl t1, t0, 8           # left letter
    addiu t1, t1, -32
    sltiu t2, t1, 95
    bne t2, zero, L_OK
    nop
    move t1, zero           # not printable: blank
L_OK:
    sll t2, t1, 4
    subu t1, t2, t1         # * 15
    addu t1, t1, t9         # left glyph
    andi t3, t0, 0xff       # right letter
    addiu t3, t3, -32
    sltiu t2, t3, 95
    bne t2, zero, R_OK
    nop
    move t3, zero
R_OK:
    sll t2, t3, 4
    subu t3, t2, t3
    addu t3, t3, t9         # right glyph
    la v0, GBUF
    move t4, v0
    li t5, 15
GROW:
    lbu t6, 0(t1)
    lbu t7, 0(t3)
    sb t6, 0(t4)
    sb t7, 1(t4)
    addiu t1, t1, 1
    addiu t3, t3, 1
    addiu t5, t5, -1
    bne t5, zero, GROW
    addiu t4, t4, 2
    jr ra
    nop
    .align 2
GBUF:
    .space 32
"""
GLYPH_HOOK = 0x801516D8      # Krom2RawAdd wrapper: addiu sp, sp, -32 / sw s1, 20(sp)


def jal(t):
    return 0x0C000000 | ((t >> 2) & 0x3FFFFFF)


def block(prog):
    import moviesubs
    import voicesubs
    from font8 import font_bytes
    src = (GLYPH_ASM + "    .align 2\n" + moviesubs.asm(prog) + "    .align 2\n" + voicesubs.asm(prog) +
           "    .align 2\nFONT:\n")
    code, sym = assemble(src, BASE)
    data = code + font_bytes()
    assert len(data) <= RESERVE, (len(data), RESERVE)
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
    put(GLYPH_HOOK, 0x27BDFFE0, 0x08000000 | (sym["GLYPH"] >> 2) & 0x3FFFFFF)
    put(GLYPH_HOOK + 4, 0xAFB10014, 0)
    import voicesubs
    for a, (old, label) in list(moviesubs.HOOKS.items()) + list(voicesubs.HOOKS.items()):
        put(a, old, jal(sym[label]))
    return bytes(out)


if __name__ == "__main__":
    src = open(os.path.join(paths.DISCDIR, "SLPS_029.52"), "rb").read()
    out = patch(src)
    open(sys.argv[1], "wb").write(out)
    print(len(PATCHES), "patches + movie hooks ->", sys.argv[1], len(out), "bytes")
