"""'Translation by shadwolf-labs' on the title screen (bitmap from tools/titlecredit.py, as in Iscandar).

The title is built by the game's object renderer $80144860 (called at $80145284: a0 = object, a1 = primitive
buffer, 16(sp) = its piece list, 20(sp) = its drawing-list entry). CREDHOOK replaces that call: after the
original, if the object is the copyright notice (first piece palette $3F4E, only on the title) it uploads our
4-bit bitmap + palette to free video memory (768,480)/(768,496) with LoadImage and links one textured quad into
the same drawing-list entry. Two copies of the quad, used in turn (the game builds a new list every frame).
"""
import titlecredit as tc

SY = 174                    # between OPTION (ends ~161) and the copyright lines (start 192)
HOOK = 0x80145284           # jal $80144860
HOOK_ORIG = 0x0C051218
COPYRIGHT_CLUT = 0x3F4E

ASM = r"""
CREDHOOK:
    la t0, CSAVE
    sw ra, 0(t0)
    lw t1, 16(sp)           # caller's piece list (stack argument of $80144860)
    lw t3, 20(sp)           # caller's drawing-list entry
    lhu t2, 6(t1)           # palette of the first piece
    sw t3, 8(t0)
    jal 0x80144860
    sw t2, 4(t0)
    la t0, CSAVE
    lw ra, 0(t0)
    lw t2, 4(t0)
    ori t4, zero, CLUTCOPY
    bne t2, t4, C_OUT
    nop
    addiu sp, sp, -32
    sw ra, 16(sp)
    sw v0, 20(sp)
    la a0, CRECT
    la a1, CPIX
    jal 0x80165994          # LoadImage
    nop
    la a0, CLRECT
    la a1, CPAL
    jal 0x80165994
    nop
    la t0, CFLIP
    lw t1, 0(t0)
    nop
    xori t1, t1, 1
    sw t1, 0(t0)
    la t2, PRIMA
    beq t1, zero, C_A
    nop
    la t2, PRIMB
C_A:
    la t0, CSAVE
    lw t3, 8(t0)            # drawing-list entry
    lui t5, 0x00ff
    lw t4, 0(t3)
    ori t5, t5, 0xffff
    and t6, t4, t5
    lui t7, 0x0900
    or t6, t6, t7
    sw t6, 0(t2)            # our quad -> what the entry pointed to
    and t8, t2, t5
    lui t9, 0xff00
    and t4, t4, t9
    or t4, t4, t8
    sw t4, 0(t3)            # entry -> our quad
    jal TITLESUB            # title-screen voice subtitles (tools/voicesubs.py), same entry
    move a0, t3
    lw ra, 16(sp)
    lw v0, 20(sp)
    addiu sp, sp, 32
C_OUT:
    jr ra
    nop
    .align 2
CSAVE:
    .word 0, 0, 0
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
    .half PALWORDS
CPIX:
PIXBYTES
"""


def asm():
    import re
    pix, pal, w, h = tc.bitmap()
    v0 = tc.VY - 256
    sx = (320 - w) // 2
    c = dict(CLUTCOPY=COPYRIGHT_CLUT, VX=tc.VX, VY=tc.VY, CY=tc.CY, CW4=w // 4, CH=h, SX=sx, SY=SY, SX2=sx + w,
             SY2=SY + h, UV0=v0 << 8, UV1=w | v0 << 8, UV2=(v0 + h) << 8, UV3=w | (v0 + h) << 8,
             CLUTW=(tc.CY << 6) | (tc.VX >> 4), TPAGE=(tc.VX // 64) | (1 << 4))
    src = ASM
    for k in sorted(c, key=len, reverse=True):
        src = re.sub(r"\b%s\b" % k, str(c[k]), src)
    pals = ", ".join(str(x) for x in __import__("struct").unpack("<16H", pal))
    rows = "".join("    .byte %s\n" % ", ".join(str(b) for b in pix[i:i + 16]) for i in range(0, len(pix), 16))
    return src.replace("PALWORDS", pals).replace("PIXBYTES", rows)
