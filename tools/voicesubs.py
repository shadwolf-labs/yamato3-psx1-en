r"""Subtitles for spoken voice that has no text box (NOTES.md "Voice subtitles"); ported from Iscandar's title
subtitles, drawn at the top of the screen.

Voice clips are requested with $8015EA54(a0 = voice bank = index in this disc's file table, a1 = clip number in
the table a2 = {u32 sector, u32 size} per clip). The sound starts later (after the CD read) at $8015E2E4.
  VREQ   (replaces both `jal $8015EA54`, at $8015E190 and $8015E2A0): remembers key = disc << 24 | bank << 16 |
         sector of the clip, then goes on to $8015EA54.
  VON    (replaces `jal $8015E2E4` at $8015E6AC: the voice really starts): looks the key up in VSUBDIR; if found
         the subtitle clock starts (clock from the vertical-blank counter $8018B220, 15 ticks a second;
         shared renderer SUBTICK of tools/moviesubs.py).
  TITLESUB (called by the title credit hook tools/credit.py once per title frame = 15 a second): ticks, renders
         the subtitle mask into a 4-bit 256x32 texture at video memory (832,480), palette (768,497), and links a
         sprite at the top of the screen into the same drawing-list entry as the credit.
Other screens (prologue pictures, chapter-end narration, battles) need their own drawing hook: to do.

Subtitles: script/voices.json {"NA:2840": [[start, end, "English"], ...]} = bank name : sector of the clip in
that bank (as tools/vag.py names the WAVs: NNNN_<byte offset hex>; sector = offset / 2048).
"""
import json
import os
import re
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
SUBS = os.path.join(HERE, "..", "script", "voices.json")
WIDTH = 31            # 256-pixel texture, 8-pixel letters
TVX, TVY = 832, 480   # texture (4-bit, 64 x 32 halfwords) and palette in video memory
TCX, TCY = 768, 497
TSX, TSY = 32, 4      # on screen

HOOKS = {   # address: (original word, label)
    0x8015E190: (0x0C057A95, "VREQ"),
    0x8015E2A0: (0x0C057A95, "VREQ"),
    0x8015E6AC: (0x0C0578B9, "VON"),
}

ASM = r"""
VREQ:                       # a0 = bank, a1 = clip number, a2 = clip table {u32 sector, u32 size}
    sll t0, a1, 3
    addu t0, t0, a2
    lhu t1, 0(t0)           # sector (low 16 bits; banks are smaller than 128 MB)
    lui t2, 0x801c
    lbu t2, 0x545b(t2)      # disc 0-2
    andi t3, a0, 0xff
    sll t2, t2, 24
    sll t3, t3, 16
    or t1, t1, t2
    or t1, t1, t3
    la t0, VPEND
    j 0x8015ea54
    sw t1, 0(t0)

VON:
    la t0, VPEND
    lw t1, 0(t0)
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
    lui t0, 0x8019
    lw t4, -19936(t0)       # vertical-blank counter ($8018B220, what VSync(-1) returns)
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
    j 0x8015e2e4
    nop

TITLESUB:                   # a0 = drawing-list entry; once per title frame
    addiu sp, sp, -24
    sw ra, 16(sp)
    sw a0, 20(sp)
    la t0, TITLEON
    lw t1, 0(t0)
    nop
    beq t1, zero, TS_RET
    nop
    lui t0, 0x8019
    lw t1, -19936(t0)       # clock = vertical blanks since the voice started / 4 (15 ticks a second)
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
    beq t1, zero, TS_RET
    nop
    la t0, CURIDX
    lw t1, 0(t0)
    la t2, CONVIDX
    lw t3, 0(t2)
    nop
    beq t1, t3, TS_DRAW
    nop
    sw t1, 0(t2)
    la t4, MASK             # 2-bit mask (80 bytes a row) -> 4-bit texture (128 bytes a row), 32 rows
    la t5, TBUF
    addiu t6, zero, 32
TS_ROW:
    move t7, zero
TS_COL:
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
    bne t9, zero, TS_COL
    nop
    addiu t6, t6, -1
    bne t6, zero, TS_ROW
    addiu t4, t4, 80
TS_DRAW:
    la a0, STRECT
    la a1, TBUF
    jal 0x80165994          # LoadImage
    nop
    la a0, STCRECT
    la a1, STPAL
    jal 0x80165994
    nop
    la t0, SFLIP
    lw t1, 0(t0)
    nop
    xori t1, t1, 1
    sw t1, 0(t0)
    la t2, SPRA
    beq t1, zero, TS_ADD
    nop
    la t2, SPRB
TS_ADD:
    lw t3, 20(sp)           # drawing-list entry: link our sprite in
    lui t5, 0x00ff
    lw t4, 0(t3)
    ori t5, t5, 0xffff
    and t6, t4, t5
    lui t7, 0x0900
    or t6, t6, t7
    sw t6, 0(t2)
    and t8, t2, t5
    lui t9, 0xff00
    and t4, t4, t9
    or t4, t4, t8
    sw t4, 0(t3)
TS_RET:
    lw ra, 16(sp)
    nop
    jr ra
    addiu sp, sp, 24

    .align 2
VPEND:
    .word -1
VSTART:
    .word 0
STRECT:
    .half TVX, TVY, 64, 32
STCRECT:
    .half TCX, TCY, 16, 1
STPAL:
    .half 0, 0x8000, 0x7fff, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
SPRA:
    .word 0x09000000, 0x2c808080
    .half TSX, TSY, TUV0, TCLUT
    .half TSX2, TSY, TUV1, TTPAGE
    .half TSX, TSY2, TUV2, 0
    .half TSX2, TSY2, TUV3, 0
SPRB:
    .word 0x09000000, 0x2c808080
    .half TSX, TSY, TUV0, TCLUT
    .half TSX2, TSY, TUV1, TTPAGE
    .half TSX, TSY2, TUV2, 0
    .half TSX2, TSY2, TUV3, 0
TBUF:
    .space 4096
"""


def data_asm(program):
    import moviesubs
    subs = json.load(open(SUBS, encoding="utf-8")) if os.path.exists(SUBS) else {}
    subs = {k: v for k, v in subs.items() if not k.startswith("_")}
    tabs = moviesubs.tables(program)
    src = "    .align 2\nVSUBDIR:\n"
    for clip in sorted(subs):
        bank, sector = clip.split(":")
        for disc, names in tabs.items():
            if bank.upper() + "_STR.DAT" in names:
                key = (disc - 1) << 24 | names.index(bank.upper() + "_STR.DAT") << 16 | int(sector)
                src += "    .word %d\n    .half %d, 0\n    .word VL_%s_%s\n" % (key, len(subs[clip]), bank, sector)
    src += "    .word -1\n    .half 0, 0\n    .word 0\n"
    for clip in sorted(subs):
        bank, sector = clip.split(":")
        src += "    .align 2\nVL_%s_%s:\n" % (bank, sector)
        for k, (a, b, text) in enumerate(subs[clip]):
            src += "    .half %d, %d\n    .word VT_%s_%s_%d\n" % (moviesubs.frames(a), moviesubs.frames(b), bank, sector, k)
        for k, (a, b, text) in enumerate(subs[clip]):
            t = moviesubs.wrap(text, WIDTH)
            src += "VT_%s_%s_%d:\n    .byte %s, 0\n" % (bank, sector, k, ", ".join(str(ord(c)) for c in t))
    return src


def asm(program):
    v0 = TVY - 256
    c = dict(TVX=TVX, TVY=TVY, TCX=TCX, TCY=TCY, TSX=TSX, TSY=TSY, TSX2=TSX + 256, TSY2=TSY + 31, TUV0=v0 << 8,
             TUV1=255 | v0 << 8, TUV2=(v0 + 31) << 8, TUV3=255 | (v0 + 31) << 8,
             TCLUT=(TCY << 6) | (TCX >> 4), TTPAGE=(TVX // 64) | (1 << 4))
    src = ASM
    for k in sorted(c, key=len, reverse=True):
        src = re.sub(r"\b%s\b" % k, str(c[k]), src)
    return src + data_asm(program)
