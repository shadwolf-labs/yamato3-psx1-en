r"""Battle voice subtitles (clips of \V\V_STR.DAT have no text box), ported from Saraba (Game 2 tools/voicesubs.py,
without its title-screen and attract-demo parts). Drawn small at the bottom left (last line ends at about
y 182, x 8, wrap 130 px, up to 3 lines), clear of the battle menus and of the Comms bar (user, with Game 2).

Game 3 addresses (found with tools/match.py from Saraba's):
  VREQ    replaces both `jal $80147A38` (voice request: a0 = bank = index in the program's file table, a1 = clip
          number, a2 = clip table {u32 sector, u32 size}) at $80146FA4 and $8014710C: remembers key =
          bank << 16 | sector, then goes on to $80147A38.
  VON     replaces `jal $801472C8` at $80147690 (the voice really starts): looks the key up in VSUBDIR; if found the
          subtitle clock starts (vertical-blank counter $80180260, 15 ticks a second).
  SUBDRAW replaces `jal DrawOTag` ($8014ECC8) in the main loop at $80103140: when a subtitle is running, finds the
          line for the clock; a new line is drawn by BRENDER (small proportional font tools/smallfont.py, white with
          a one-pixel black outline, user's choice C) into a 4-bit 256x32 texture at video memory (832,480),
          palette (768,497), lines bottom-aligned; the texture is sent each frame and a sprite
          at the end of the frame's drawing list (drawn last, on top). The change to the list is undone next frame
          (screens that keep their list would show it forever).

Subtitles: script/voices_v.json {"V:<sector>": [[start, end, "English"], ...]} (sector of the clip in V_STR).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smallfont

HERE = os.path.dirname(os.path.abspath(__file__))
SUBS = os.path.join(HERE, "..", "script", "voices_v.json")
TVX, TVY = 832, 480   # texture (4-bit, 64 x 32 halfwords) and palette in video memory
TCX, TCY = 768, 497
TSX, TSY = 7, 152     # on screen: bottom-left, the last line ends at about y 182 (user + Game 2; texture x 1 = screen x 8)
WRAP = 130            # line width in pixels (small font, tools/smallfont.py), at most 3 lines
VSYNC = 0x80180260    # vertical-blank counter (what VSync(-1) returns)
VREQF = 0x80147A38
VONF = 0x801472C8
DRAWOTAG = 0x8014ECC8
LOADIMAGE = 0x8014E980

HOOKS = {   # address: (original word, label)
    0x80146FA4: (0x0C051E8E, "VREQ"),
    0x8014710C: (0x0C051E8E, "VREQ"),
    0x80147690: (0x0C051CB2, "VON"),
    0x80103140: (0x0C053B32, "SUBDRAW"),
}

ASM = r"""
VREQ:                       # a0 = bank, a1 = clip number, a2 = clip table {u32 sector, u32 size}
    sll t0, a1, 3
    addu t0, t0, a2
    lhu t1, 0(t0)           # sector (low 16 bits)
    andi t3, a0, 0xff
    sll t3, t3, 16
    or t1, t1, t3
    la t0, VPEND
    j VREQF
    sw t1, 0(t0)

VON:
    la t0, VPEND
    lw t1, 0(t0)
    addiu t2, zero, -1
    sw t2, 0(t0)            # use a request once (other key-ons on this channel must not restart it)
    la t2, VSUBDIR
VO_L:
    lw t3, 0(t2)
    addiu t4, zero, -1
    beq t3, t4, VO_GO       # no subtitle for this clip: leave whatever is running
    nop
    bne t3, t1, VO_N
    nop
    lhu t3, 4(t2)
    lw t6, 8(t2)
    la t5, BCNT
    sw t3, 0(t5)
    la t7, BLIST
    sw t6, 0(t7)
    la t0, BIDX
    addiu t4, zero, -1
    sw t4, 0(t0)
    lui t0, VSYNCHI
    lw t4, VSYNCLO(t0)
    la t0, VSTART
    sw t4, 0(t0)
    la t0, BON
    addiu t4, zero, 1
    b VO_GO
    sw t4, 0(t0)
VO_N:
    b VO_L
    addiu t2, t2, 12
VO_GO:
    j VONF
    nop

SUBDRAW:                    # a0 = the frame's drawing list
    addiu sp, sp, -32
    sw ra, 16(sp)
    sw a0, 20(sp)
    la t0, LASTMOD          # undo last frame's link if that item still points at our sprite
    lw t1, 0(t0)
    lw t2, 8(t0)
    beq t1, zero, SD_CLEAN
    nop
    lw t3, 0(t1)
    nop
    bne t3, t2, SD_FORGET
    nop
    lw t3, 4(t0)
    nop
    sw t3, 0(t1)
SD_FORGET:
    sw zero, 0(t0)
SD_CLEAN:
    la t0, BON
    lw t1, 0(t0)
    nop
    beq t1, zero, SD_GO
    nop
    lui t0, VSYNCHI         # clock = vertical blanks since the voice started / 4 (15 ticks a second)
    lw t1, VSYNCLO(t0)
    la t2, VSTART
    lw t3, 0(t2)
    nop
    subu t1, t1, t3
    srl t1, t1, 2
    la t2, BCNT             # which subtitle: start <= clock < end (v0 = index or -1)
    lw t2, 0(t2)
    la t3, BLIST
    lw t3, 0(t3)
    addiu v0, zero, -1
    move t4, zero
SD_FIND:
    beq t4, t2, SD_FOUND
    nop
    lhu t5, 0(t3)
    lhu t6, 2(t3)
    sltu t7, t1, t5
    bne t7, zero, SD_NEXT
    nop
    sltu t7, t1, t6
    beq t7, zero, SD_NEXT
    nop
    b SD_FOUND
    move v0, t4
SD_NEXT:
    addiu t4, t4, 1
    b SD_FIND
    addiu t3, t3, 8
SD_FOUND:
    la t2, BIDX
    lw t3, 0(t2)
    nop
    beq v0, t3, SD_HAVE
    nop
    sw v0, 0(t2)
    bltz v0, SD_GO          # between subtitles: nothing drawn
    nop
    la t2, BLIST
    lw t2, 0(t2)
    sll t3, v0, 3
    addu t2, t2, t3
    lw a0, 4(t2)
    jal BRENDER             # text -> TBUF (small font, outline)
    nop
SD_HAVE:
    la t0, BIDX
    lw t1, 0(t0)
    nop
    bltz t1, SD_GO
    nop
SD_DRAW:
    la a0, STRECT
    la a1, TBUF
    jal LOADIMAGE
    nop
    la a0, STCRECT
    la a1, STPAL
    jal LOADIMAGE
    nop
    la t0, SFLIP2           # two sprites, used in turn (one may still be in a list the chip is drawing)
    lw t1, 0(t0)
    nop
    xori t1, t1, 1
    sw t1, 0(t0)
    la t2, SPRC
    beq t1, zero, SD_ADD
    nop
    la t2, SPRD             # (never `la` in a delay slot: it is two instructions)
SD_ADD:
    lw t3, 20(sp)           # append the sprite at the very end of the frame's list (drawn last)
    lui t5, 0x00ff
    ori t5, t5, 0xffff
    lui t9, 0x8000
    ori t8, zero, 20000     # (guard against a broken list)
SA_L:
    lw t4, 0(t3)
    addiu t8, t8, -1
    beq t8, zero, SD_GO
    and t6, t4, t5
    beq t6, t5, SA_END
    nop
    b SA_L
    or t3, t6, t9
SA_END:
    lui t7, 0x09ff
    ori t7, t7, 0xffff
    sw t7, 0(t2)            # our sprite ends the list
    la t7, LASTMOD          # remember the item we change (undone next frame)
    sw t3, 0(t7)
    sw t4, 4(t7)
    and t8, t2, t5
    lui t9, 0xff00
    and t4, t4, t9
    or t4, t4, t8
    sw t4, 8(t7)
    sw t4, 0(t3)            # the old last item -> our sprite
SD_GO:
    lw a0, 20(sp)
    lw ra, 16(sp)
    addiu sp, sp, 32
    j DRAWOTAG
    nop

BRENDER:                    # a0 = text (lines split by 10): drawn into TBUF (4-bit 256x32: 1 black, 2 white)
    addiu sp, sp, -40
    sw ra, 36(sp)
    sw s0, 8(sp)
    sw s1, 12(sp)
    sw s2, 16(sp)
    sw s3, 20(sp)
    sw s4, 24(sp)
    sw s5, 28(sp)
    sw s6, 32(sp)
    move s0, a0
    la t0, TBUF
    addiu t1, zero, 1024
BR_CLR:
    sw zero, 0(t0)
    addiu t1, t1, -1
    bne t1, zero, BR_CLR
    addiu t0, t0, 4
    move t0, s0             # count the lines (at most 3: the block ends at the texture's bottom)
    addiu t1, zero, 1
BR_CNT:
    lbu t2, 0(t0)
    addiu t0, t0, 1
    beq t2, zero, BR_CNTD
    addiu t3, t2, -10
    bne t3, zero, BR_CNT
    nop
    b BR_CNT
    addiu t1, t1, 1
BR_CNTD:
    sltiu t3, t1, 4
    bne t3, zero, BR_N
    nop
    addiu t1, zero, 3
BR_N:
    addiu t3, zero, 3
    subu t3, t3, t1
    sll t4, t3, 3
    sll t3, t3, 1
    addu t3, t3, t4         # (3 - lines) * 10
    addiu s2, t3, 1         # y of the first line
    addiu s1, zero, 1       # x
BR_CH:
    lbu t0, 0(s0)
    addiu s0, s0, 1
    beq t0, zero, BR_RET
    addiu t1, t0, -10
    bne t1, zero, BR_GL
    nop
    addiu s1, zero, 1
    b BR_CH
    addiu s2, s2, 10
BR_GL:
    addiu t0, t0, -32
    sltiu t1, t0, 95
    bne t1, zero, BR_G2
    nop
    move t0, zero
BR_G2:
    sll t1, t0, 3
    sll t0, t0, 1
    addu t0, t0, t1         # * 10 bytes a glyph
    la t1, BFONT
    addu s3, t0, t1
    move s4, zero           # row
BR_ROW:
    addu t0, s3, s4
    lbu s5, 0(t0)
    move s6, zero           # column
BR_COL:
    beq s5, zero, BR_ROWN
    andi t0, s5, 0x80
    beq t0, zero, BR_COLN
    nop
    addu a1, s1, s6
    jal INK
    addu a2, s2, s4
BR_COLN:
    sll s5, s5, 1
    andi s5, s5, 0xff
    b BR_COL
    addiu s6, s6, 1
BR_ROWN:
    addiu s4, s4, 1
    sltiu t0, s4, 9
    bne t0, zero, BR_ROW
    nop
    lbu t0, 9(s3)           # advance
    nop
    b BR_CH
    addu s1, s1, t0
BR_RET:
    lw ra, 36(sp)
    lw s0, 8(sp)
    lw s1, 12(sp)
    lw s2, 16(sp)
    lw s3, 20(sp)
    lw s4, 24(sp)
    lw s5, 28(sp)
    lw s6, 32(sp)
    jr ra
    addiu sp, sp, 40

INK:                        # a1 = x, a2 = y: white pixel, black outline around it (right, below, left, above)
    addiu sp, sp, -24
    sw ra, 20(sp)
    jal PX
    addiu a3, zero, 2
    addiu a3, zero, 1
    addiu a1, a1, 1
    jal PX
    nop
    addiu a2, a2, 1
    jal PX
    nop
    addiu a1, a1, -1
    jal PX
    nop
    addiu a2, a2, -2
    jal PX
    nop
    addiu a1, a1, -1
    jal PX
    addiu a2, a2, 1
    lw ra, 20(sp)
    nop
    jr ra
    addiu sp, sp, 24

PX:                         # TBUF pixel (a1, a2) = a3; a3 = 1 (outline) only where still empty
    sll t0, a2, 7
    srl t1, a1, 1
    addu t0, t0, t1
    la t1, TBUF
    addu t0, t0, t1
    lbu t2, 0(t0)
    andi t3, a1, 1
    sll t3, t3, 2
    srlv t4, t2, t3
    andi t4, t4, 15
    addiu t5, zero, 2
    beq a3, t5, PX_W
    nop
    bne t4, zero, PX_R
    nop
PX_W:
    addiu t6, zero, 15
    sllv t6, t6, t3
    nor t6, t6, zero
    and t2, t2, t6
    sllv t7, a3, t3
    or t2, t2, t7
    sb t2, 0(t0)
PX_R:
    jr ra
    nop

    .align 2
BON:
    .word 0
BIDX:
    .word -1
BCNT:
    .word 0
BLIST:
    .word 0
VPEND:
    .word -1
VSTART:
    .word 0
LASTMOD:
    .word 0, 0, 0           # item changed, its old tag, the tag we wrote
STRECT:
    .half TVX, TVY, 64, 32
STCRECT:
    .half TCX, TCY, 16, 1
STPAL:
    .half 0, 0x8000, 0x7fff, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
SPRC:
    .word 0x09000000, 0x2c808080
    .half TSX, TSY, TUV0, TCLUT
    .half TSX2, TSY, TUV1, TTPAGE
    .half TSX, TSY2, TUV2, 0
    .half TSX2, TSY2, TUV3, 0
SPRD:
    .word 0x09000000, 0x2c808080
    .half TSX, TSY, TUV0, TCLUT
    .half TSX2, TSY, TUV1, TTPAGE
    .half TSX, TSY2, TUV2, 0
    .half TSX2, TSY2, TUV3, 0
SFLIP2:
    .word 0
TBUF:
    .space 4096
"""


def data_asm(program):
    import moviesubs
    subs = json.load(open(SUBS, encoding="utf-8"))
    subs = {k: v for k, v in subs.items() if not k.startswith("_") and v}
    names = moviesubs.tables(program)[1]
    bank = names.index("V_STR.DAT")
    src = "    .align 2\nVSUBDIR:\n"
    for clip in sorted(subs):
        b, sector = clip.split(":")
        assert b == "V"
        src += "    .word %d\n    .half %d, 0\n    .word VL_%s\n" % (bank << 16 | int(sector), len(subs[clip]), sector)
    src += "    .word -1\n    .half 0, 0\n    .word 0\n"
    for clip in sorted(subs):
        sector = clip.split(":")[1]
        src += "    .align 2\nVL_%s:\n" % sector
        for k, (a, b, text) in enumerate(subs[clip]):
            src += "    .half %d, %d\n    .word VT_%s_%d\n" % (moviesubs.frames(a), moviesubs.frames(b), sector, k)
        for k, (a, b, text) in enumerate(subs[clip]):
            lines = smallfont.wrap(text, WRAP)
            if len(lines) > 3:
                raise ValueError("battle subtitle longer than 3 lines: %r" % text)
            t = "\n".join(lines)
            src += "VT_%s_%d:\n    .byte %s, 0\n" % (sector, k, ", ".join(str(ord(c)) for c in t))
    src += "    .align 2\nBFONT:\n    .byte %s\n" % ", ".join(str(x) for x in smallfont.data())
    return src


def asm(program):
    v0 = TVY - 256
    c = dict(TVX=TVX, TVY=TVY, TCX=TCX, TCY=TCY, TSX=TSX, TSY=TSY, TSX2=TSX + 256, TSY2=TSY + 31, TUV0=v0 << 8,
             TUV1=255 | v0 << 8, TUV2=(v0 + 31) << 8, TUV3=255 | (v0 + 31) << 8,
             TCLUT=(TCY << 6) | (TCX >> 4), TTPAGE=(TVX // 64) | (1 << 4),
             VSYNCHI=(VSYNC + 0x8000) >> 16 & 0xFFFF, VSYNCLO=VSYNC & 0xFFFF, VREQF=VREQF, VONF=VONF,
             DRAWOTAG=DRAWOTAG, LOADIMAGE=LOADIMAGE)
    src = ASM
    for k in sorted(c, key=len, reverse=True):
        src = re.sub(r"\b%s\b" % k, str(c[k]), src)
    return src + data_asm(program)
