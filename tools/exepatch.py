"""Build the patched game program SLPS_019.00 (bytes). Translation code and data live in a block of RESERVE
bytes loaded just below the original program:

  - The EXE header now loads from BASE = $8010E800 - RESERVE (the BIOS copies the whole file to RAM),
    so our block sits at BASE.. and the original program stays at exactly the same addresses.
  - The heap (InitHeap($80010000, $FE800) at $8011C4F0) is shrunk by RESERVE so it ends at BASE.
    (In the scenes measured the top ~230 KB of the heap was never used: NOTES.md.)
  - English font: the library routine at $80168A8C (Krom2RawAdd wrapper: Shift-JIS code -> 16x15 1-bit glyph,
    2 bytes per row, bit 7 of the first byte = leftmost pixel) now jumps to GLYPH first. A code below $8140
    (never valid Shift-JIS) is two ASCII letters: high byte = left letter, low byte = right letter; GLYPH builds
    the 16x15 cell from the 8x15 font in tools/font8.py. Other codes go on to the original routine.

  python -I tools/exepatch.py OUT.EXE      write the patched program (for checks)
"""
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from mipsasm import assemble

import reloc
ORIG_BASE = reloc.load_addr()          # 0x8010E800 original release, 0x8010DF00 Rev 1
RESERVE = 0x6000   # 24 KB (was 16 KB; movie + title voice subtitles need the room)
BASE = ORIG_BASE - RESERVE

ASM = r"""
GLYPH:                      # entered by 'j GLYPH' at $80168A8C; a0 = character code
    andi t0, a0, 0xffff
    ori t1, zero, 0x8140    # (sltiu would sign-extend $8140)
    sltu t1, t0, t1
    bne t1, zero, PAIR
    nop
    addiu sp, sp, -32       # the two instructions our jump replaced
    j 0x80168a94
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
    la v0, BUF
    move t4, v0
    li t5, 15
ROW:
    lbu t6, 0(t1)
    lbu t7, 0(t3)
    sb t6, 0(t4)
    sb t7, 1(t4)
    addiu t1, t1, 1
    addiu t3, t3, 1
    addiu t5, t5, -1
    bne t5, zero, ROW
    addiu t4, t4, 2
    jr ra
    nop
    .align 2
BUF:
    .space 32
FONT:
"""


JUMP_ADDR = BASE + RESERVE - 4   # test builds: 16-bit scene number for the jump hook (cheat code target)

JUMP_ASM = r"""
JUMPHOOK:                   # replaces 'jal malloc' at $8011B480 in the scene loader (a0 = s3 = bytes)
    la t0, JUMPIDX
    lhu t1, 0(t0)
    nop                     # load delay slot
    beq t1, zero, J_GO
    ori t2, zero, 5
    bne s4, t2, J_GO        # not DATA05
    andi t3, s5, 0xffff
    ori t2, zero, A01SEC
    bne t3, t2, J_GO        # not the prologue scene scn_a01 (only loaded by NEW GAME)
    sll t1, t1, 2
    la t0, JTABLE-4
    addu t0, t0, t1
    lhu s5, 0(t0)           # sector of the wanted scene file
    lhu t4, 2(t0)
    nop                     # load delay slot
    sll s3, t4, 11          # its size in bytes (sectors * 2048)
    move a0, s3
J_GO:
    j 0x80147a9c
    nop
"""


CREDIT_ASM = r"""
CREDHOOK:                   # replaces 'jal AddPrim' at $80157C08 (a0 = list entry, a1 = command)
    lbu t0, 12(a1)
    lbu t1, 13(a1)
    lhu t2, 14(a1)
    ori t3, zero, 4
    bne t0, t3, C_OUT
    ori t3, zero, 228
    bne t1, t3, C_OUT
    ori t3, zero, 0x39d1
    bne t2, t3, C_OUT       # not the title logo's subtitle (first slice)
    nop
    addiu sp, sp, -24
    sw ra, 16(sp)
    sw a0, 20(sp)
    jal 0x8016924c          # add the game's command first
    nop
    la a0, CRECT            # upload the credit bitmap and its palette (LoadImage)
    la a1, CPIX
    jal 0x80166094
    nop
    la a0, CLRECT
    la a1, CPAL
    jal 0x80166094
    nop
    la t0, CFLIP            # two copies of our command, used in turn (double-buffered drawing lists)
    lw t1, 0(t0)
    nop
    xori t1, t1, 1
    sw t1, 0(t0)
    la a1, PRIMA
    beq t1, zero, C_ADD
    nop
    la a1, PRIMB
C_ADD:
    lw a0, 20(sp)
    jal 0x8016924c
    nop
TITLESUBCALL
    lw ra, 16(sp)
    addiu sp, sp, 24
    jr ra
    nop
C_OUT:
    j 0x8016924c
    nop
    .align 2
CFLIP:
    .word 0
CRECT:
    .half VX, VY, CW4, CH
CLRECT:
    .half VX, CY, 16, 1
PRIMA:
    .word 0x09000000, 0x2c808080
    .half SX, SY, UV0, CLUTW
    .half SX2, SY, UV1, TPAGE
    .half SX, SY2, UV2, 0
    .half SX2, SY2, UV3, 0
PRIMB:
    .word 0x09000000, 0x2c808080
    .half SX, SY, UV0, CLUTW
    .half SX2, SY, UV1, TPAGE
    .half SX, SY2, UV2, 0
    .half SX2, SY2, UV3, 0
CPAL:
    .space 32
CPIX:
"""


def credit_asm():
    """assembly + symbols for the title credit (u, v are bytes: UVn = u | v << 8)"""
    import titlecredit as tc
    pix, pal, w, h = tc.bitmap()
    v0 = tc.VY - 256
    sym = dict(VX=tc.VX, VY=tc.VY, CY=tc.CY, CW4=w // 4, CH=h, CW=w, SX=tc.SX, SY=tc.SY, SX2=tc.SX + w,
               SY2=tc.SY + h, UV0=v0 << 8, UV1=w | v0 << 8, UV2=(v0 + h) << 8, UV3=w | (v0 + h) << 8, CLUTW=(tc.CY << 6) | (tc.VX >> 4),
               TPAGE=(tc.VX // 64) | (1 << 4))
    return CREDIT_ASM, sym, pal, pix


def relocate_src(src):
    """j/jal to original-release addresses -> the version being built (tools/reloc.py)"""
    return re.sub(r"\b(j|jal)(\s+)0x([0-9a-fA-F]{8})\b",
                  lambda m: "%s%s0x%08x" % (m.group(1), m.group(2), reloc.R(int(m.group(3), 16))), src)


def jal(t):
    return 0x0C000000 | (t >> 2) & 0x3FFFFFF


def block(jump=None):
    """jump: None (release) or (scn_a01 sector, [(sector, count), ...] for scene numbers 1..n, start number)"""
    from font8 import font_bytes
    casm, csym, cpal, cpix = credit_asm()
    pixrows = "".join("    .byte %s\n" % ", ".join(str(b) for b in cpix[i:i + 16]) for i in range(0, len(cpix), 16))
    src = ASM.replace("FONT:", casm.replace("CPIX:", "CPIX:\n" + pixrows) + "    .align 2\nFONT:")
    import moviesubs
    src = src.replace("TITLESUBCALL", "    jal TITLESUB\n    nop" if moviesubs.ENABLED else "")
    if moviesubs.ENABLED:
        prog = open(os.path.join(paths.DISCDIR, "SLPS_019.00"), "rb").read()
        src = src.replace("FONT:", moviesubs.asm(prog) + "    .align 2\nFONT:")
    ext = dict(csym)
    if jump:
        a01, table, start = jump
        rows = "".join("    .half %d, %d\n" % st for st in table)
        src = src.replace("FONT:", JUMP_ASM + "    .align 2\nJTABLE:\n" + rows + "FONT:")
        ext.update({"A01SEC": a01, "JUMPIDX": JUMP_ADDR})
    src = relocate_src(src)
    code, sym = assemble(src, BASE, ext)
    o = sym["CPAL"] - BASE
    code = code[:o] + cpal + code[o + 32:]
    data = code + font_bytes()
    assert len(data) <= RESERVE - 4, len(data)
    data = data + bytes(RESERVE - len(data))
    if jump:
        data = data[:-4] + struct.pack("<I", jump[2])
    return data, sym


def build(orig=None, jump=None):
    p = bytearray(orig or open(os.path.join(paths.DISCDIR, "SLPS_019.00"), "rb").read())
    hdr, text = p[:0x800], p[0x800:]
    t_addr, t_size = struct.unpack_from("<II", hdr, 0x18)
    assert t_addr == ORIG_BASE, "program already patched?"
    blk, sym = block(jump)
    out = bytearray(hdr) + blk + text
    struct.pack_into("<II", out, 0x18, BASE, t_size + RESERVE)

    def put(addr, words, expect=None, raw=False):
        addr = addr if raw else reloc.R(addr)
        o = 0x800 + addr - BASE
        if expect is not None:
            got = struct.unpack_from("<%dI" % len(expect), out, o)
            assert list(got) == expect, "unexpected code at %08x: %s" % (addr, [hex(g) for g in got])
        struct.pack_into("<%dI" % len(words), out, o, *words)

    # heap size $FE800 -> $FE800 - RESERVE  (ori a1, a1, 0xe800)
    heap = 0xF0000 | reloc.word_at(reloc.R(0x8011C4F8)) & 0xFFFF   # InitHeap size (ends at the program)
    assert 0x80010000 + heap == ORIG_BASE, hex(heap)
    put(0x8011C4F8, [0x34A50000 | ((heap - RESERVE) & 0xFFFF)], [0x34A50000 | heap & 0xFFFF])
    assert (heap - RESERVE) >> 16 == 0xF, "lui a1, 0x000f would need changing too"
    # font hook
    put(0x80168A8C, [0x08000000 | (sym["GLYPH"] >> 2) & 0x3FFFFFF, 0], [0x27BDFFE0, 0xAFB10014])
    # title credit line
    put(0x80157C08, [jal(sym["CREDHOOK"])], [jal(reloc.R(0x8016924C))])
    # movie subtitles (tools/moviesubs.py)
    import moviesubs
    for addr, (orig_word, label) in (moviesubs.HOOKS.items() if moviesubs.ENABLED else []):
        put(addr, [jal(sym[label])], [jal(reloc.R((orig_word & 0x3FFFFFF) << 2 | 0x80000000))])
    if moviesubs.ENABLED:   # script command 0x45 (XA voice) -> VOICEHOOK, for the title-screen voice subtitles
        tab = [a for a in reloc.find_word(reloc.R(0x8014C0E4)) if a >= 0x80180000]   # command table entry 0x45
        assert len(tab) == 1, tab
        put(tab[0], [sym["VOICEHOOK"]], [reloc.R(0x8014C0E4)], raw=True)
    if jump:  # test builds only
        site = reloc.R(0x8011B2BC) + (0x8011B480 - 0x8011B2BC)    # 'jal malloc' in the scene loader
        put(site, [jal(sym["JUMPHOOK"])], [jal(reloc.R(0x80147A9C))], raw=True)
    return bytes(out)


if __name__ == "__main__":
    open(sys.argv[1], "wb").write(build())
    print("written", sys.argv[1])
