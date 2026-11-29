r"""Battle voice subtitles (clips of \V\V_STR.DAT have no text box), ported from Saraba (Game 2 tools/voicesubs.py,
without its title-screen and attract-demo parts). Drawn at the top of the screen, clear of the battle menus.

Game 3 addresses (found with tools/match.py from Saraba's):
  VREQ    replaces both `jal $80147A38` (voice request: a0 = bank = index in the program's file table, a1 = clip
          number, a2 = clip table {u32 sector, u32 size}) at $80146FA4 and $8014710C: remembers key =
          bank << 16 | sector, then goes on to $80147A38.
  VON     replaces `jal $801472C8` at $80147690 (the voice really starts): looks the key up in VSUBDIR; if found the
          subtitle clock starts (vertical-blank counter $80180260, 15 ticks a second; renderer SUBTICK of
          tools/moviesubs.py).
  SUBDRAW replaces `jal DrawOTag` ($8014ECC8) in the main loop at $80103140: when a subtitle is running, renders the
          2-bit mask into a 4-bit 256x32 texture at video memory (832,480), palette (768,497), and appends a sprite
          at the end of the frame's drawing list (drawn last, on top). The change to the list is undone next frame
          (screens that keep their list would show it forever).

Subtitles: script/voices_v.json {"V:<sector>": [[start, end, "English"], ...]} (sector of the clip in V_STR).
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SUBS = os.path.join(HERE, "..", "script", "voices_v.json")
WIDTH = 31            # 256-pixel texture, 8-pixel letters
TVX, TVY = 832, 480   # texture (4-bit, 64 x 32 halfwords) and palette in video memory
TCX, TCY = 768, 497
TSX, TSY = 32, 4      # on screen (top)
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
    la t5, CURCNT
    sw t3, 0(t5)
    la t7, CURLIST
    sw t6, 0(t7)
    la t0, FRAMEN
    sw zero, 0(t0)
    la t0, CURIDX
    addiu t4, zero, -1
    sw t4, 0(t0)
    la t0, CONVIDX
    sw t4, 0(t0)
    la t0, MASKON
    sw zero, 0(t0)
    la t0, RCENTER
    addiu t4, zero, 128
    sw t4, 0(t0)
    lui t0, VSYNCHI
    lw t4, VSYNCLO(t0)
    la t0, VSTART
    sw t4, 0(t0)
    la t0, TITLEON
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
    la t0, TITLEON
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
    addiu t1, t1, -1        # SUBTICK adds 1
    la t2, FRAMEN
    jal SUBTICK
    sw t1, 0(t2)
    la t0, MASKON
    lw t1, 0(t0)
    nop
    beq t1, zero, SD_GO
    nop
    la t0, CURIDX
    lw t1, 0(t0)
    la t2, CONVIDX
    lw t3, 0(t2)
    nop
    beq t1, t3, SD_DRAW
    nop
    sw t1, 0(t2)
    la t4, MASK             # 2-bit mask (80 bytes a row) -> 4-bit texture (128 bytes a row), 32 rows
    la t5, TBUF
    addiu t6, zero, 32
SD_ROW:
    move t7, zero
SD_COL:
    srl t8, t7, 1
    addu t8, t8, t4
    lbu t8, 0(t8)
    andi t9, t7, 1
    sll t9, t9, 2
    srlv t8, t8, t9
    andi t9, t8, 3
    srl t8, t8, 2
    andi t8, t8, 3
    sll t8, t8, 4
    or t8, t8, t9
    sb t8, 0(t5)
    addiu t5, t5, 1
    addiu t7, t7, 1
    sltiu t9, t7, 128
    bne t9, zero, SD_COL
    nop
    addiu t6, t6, -1
    bne t6, zero, SD_ROW
    addiu t4, t4, 80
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

    .align 2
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
            t = moviesubs.wrap(text, WIDTH)
            src += "VT_%s_%d:\n    .byte %s, 0\n" % (sector, k, ", ".join(str(ord(c)) for c in t))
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
