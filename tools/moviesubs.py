r"""Movie subtitles, drawn by the game during playback (NOTES.md "Movie subtitles"), ported from Iscandar.

The movie player ($80132A18) decodes 24-bit frames in 16-pixel strips with the MDEC; a DMA callback uploads each
strip with LoadImage (`jal` at $8013314C). The graphics chip cannot draw on 24-bit pictures, so the text is
written into each strip's pixels in RAM just before the upload:

  MOVSTART  (replaces `jal $80165650` at $80132A3C, start of a movie): frame counter = 0, picks this movie's
            subtitle list by disc * 256 + file number (0x250($gp) = index in this disc's file table).
  MOVFRAME  (replaces `jal $80133B3C` at $80132D08, once per frame in the main loop): counts frames; when the
            subtitle changes, renders it into MASK: 320x32 pixels, 2 bits each (0 = picture, 1 = black outline,
            2 = white letter), letters from the 8x15 font (tools/font8.py, as in Iscandar).
  SUBSLICE  (replaces `jal LoadImage` at $8013314C): copies MASK's pixels for this strip into the strip's rows
            BANDY..BANDY+31 (3 bytes per pixel, 48 bytes per row), then jumps to LoadImage.

Subtitles: script/movies.json {"M01": [[start, end, "English"], ...]} (times "m:ss.s" or seconds; 15 frames a
second). Lines are wrapped at 38 letters, at most 2 lines. A movie name may be on several discs (OPEN00).
"""
import json
import os
import re
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
SUBS = os.path.join(HERE, "..", "script", "movies.json")
ENABLED = os.environ.get("YM_MOVIESUBS") != "0"   # YM_MOVIESUBS=0 builds without movie subtitles
FPS = 15
BANDY = 184          # first picture row of the subtitle band (picture is 224 rows)
WIDTH = 38
TITLE_WIDTH = 31     # title-screen voice subtitles: 256-pixel texture
TDIV = 2             # title frames per subtitle tick (the title runs at 30 a second; ticks are 15 a second)
TVX, TVY = 832, 480  # title subtitle texture (4-bit, 64 x 32 halfwords) and palette in video memory
TCX, TCY = 768, 497
TSX, TSY = 32, 4     # on screen

HOOKS = {  # address: (original word, our label)
    0x80132A3C: (0x0C059594, "MOVSTART"),   # jal $80165650 near the start of the movie player $80132A18
    0x80132D08: (0x0C04CECF, "MOVFRAME"),   # jal $80133B3C, once per frame in the main loop
    0x8013314C: (0x0C059665, "SUBSLICE"),   # jal LoadImage in the strip upload callback
}
GPMOVIE = 0x250      # file number of the movie (Iscandar: 0x234); 0x254 = its frame count
DISCBYTE = 0x801C545B

ASM = r"""
MOVSTART:                   # a0 belongs to $80165650: keep it
    la t0, RCENTER
    addiu t1, zero, 160
    sw t1, 0(t0)
    la t0, TITLEON
    sw zero, 0(t0)
    la t0, FRAMEN
    sw zero, 0(t0)
    la t0, CURIDX
    addiu t1, zero, -1
    sw t1, 0(t0)
    la t0, MASKON
    sw zero, 0(t0)
    la t5, CURCNT
    sw zero, 0(t5)
    lw t1, GPMOVIE(gp)      # file number of this movie (index in this disc's file table)
    lui t2, 0x801c
    lbu t2, 0x545b(t2)      # disc (0-2): key = disc * 256 + file number
    nop
    sll t2, t2, 8
    addu t1, t1, t2
    la t2, SUBDIR
    ori t4, zero, 0xffff
MS_L:
    lhu t3, 0(t2)
    nop
    beq t3, t4, MS_DONE
    nop
    bne t3, t1, MS_N
    nop
    lhu t3, 2(t2)
    lw t6, 4(t2)
    sw t3, 0(t5)
    la t7, CURLIST
    sw t6, 0(t7)
    b MS_DONE
    nop
MS_N:
    b MS_L
    addiu t2, t2, 8
MS_DONE:
    j 0x80165650            # what the hook replaced (a0 = 0 is set in the delay slot before our jump)
    nop

MOVFRAME:
    addiu sp, sp, -24
    sw ra, 16(sp)
    jal 0x80133b3c          # what we replaced
    nop
    jal SUBTICK
    nop
    lw ra, 16(sp)
    nop
    jr ra
    addiu sp, sp, 24

SUBTICK:                    # next subtitle tick: count, find the subtitle, render it into MASK if it changed
    addiu sp, sp, -48
    sw ra, 44(sp)
    sw s0, 8(sp)
    sw s1, 12(sp)
    sw s2, 16(sp)
    sw s3, 20(sp)
    sw s4, 24(sp)
    sw s5, 28(sp)
    sw s6, 32(sp)
    sw s7, 36(sp)
    la s0, FRAMEN
    lw t0, 0(s0)
    nop
    addiu t0, t0, 1
    sw t0, 0(s0)            # t0 = index of the frame decoded next
    la t1, CURCNT
    lw t2, 0(t1)
    la t1, CURLIST
    lw t3, 0(t1)
    addiu v0, zero, -1
    move t4, zero
MF_FIND:
    beq t4, t2, MF_FOUND
    nop
    lhu t5, 0(t3)
    lhu t6, 2(t3)
    sltu t7, t0, t5
    bne t7, zero, MF_NEXT
    nop
    sltu t7, t0, t6
    beq t7, zero, MF_NEXT
    nop
    b MF_FOUND
    move v0, t4
MF_NEXT:
    addiu t4, t4, 1
    b MF_FIND
    addiu t3, t3, 8
MF_FOUND:
    la t1, CURIDX
    lw t5, 0(t1)
    nop
    beq t5, v0, MF_RET
    nop
    sw v0, 0(t1)
    la t7, MASK
    addiu t6, zero, 640
MF_CLR:
    sw zero, 0(t7)
    addiu t6, t6, -1
    bne t6, zero, MF_CLR
    addiu t7, t7, 4
    la t1, MASKON
    bltz v0, MF_OFF
    nop
    la t1, CURLIST
    lw t2, 0(t1)
    sll t3, v0, 3
    addu t2, t2, t3
    lw s2, 4(t2)            # text
    nop
    move t4, s2
    addiu s3, zero, 16      # one line: lower row
MF_SCAN:
    lbu t5, 0(t4)
    nop
    beq t5, zero, MF_LINE
    addiu t4, t4, 1
    addiu t6, zero, 10
    bne t5, t6, MF_SCAN
    nop
    move s3, zero           # two lines: start at the top
MF_LINE:
    move t4, s2
    move t7, zero
MF_LEN:
    lbu t5, 0(t4)
    nop
    beq t5, zero, MF_LDONE
    addiu t6, zero, 10
    beq t5, t6, MF_LDONE
    nop
    addiu t7, t7, 1
    b MF_LEN
    addiu t4, t4, 1
MF_LDONE:
    sll t7, t7, 2
    la s4, RCENTER
    lw s4, 0(s4)
    nop
    subu s4, s4, t7         # x of the first letter (centred on RCENTER)
MF_CHAR:
    lbu t5, 0(s2)
    nop
    beq t5, zero, MF_DRAWN
    addiu t6, zero, 10
    beq t5, t6, MF_NL
    addiu t5, t5, -32
    sltiu t6, t5, 95
    beq t6, zero, MF_CNEXT
    nop
    sll t6, t5, 4
    subu t6, t6, t5         # * 15
    la t7, FONT
    addu s5, t7, t6
    move s6, zero
MF_GROW:
    lbu s7, 0(s5)
    move t9, zero
MF_GBIT:
    addiu t8, zero, 0x80
    srlv t8, t8, t9
    and t8, t8, s7
    beq t8, zero, MF_GNEXT
    nop
    addu a0, s4, t9
    addu a1, s3, s6
    jal SETWHITE
    addiu a1, a1, 1
MF_GNEXT:
    addiu t9, t9, 1
    sltiu t8, t9, 8
    bne t8, zero, MF_GBIT
    nop
    addiu s5, s5, 1
    addiu s6, s6, 1
    sltiu t8, s6, 15
    bne t8, zero, MF_GROW
    nop
MF_CNEXT:
    addiu s4, s4, 8
    b MF_CHAR
    addiu s2, s2, 1
MF_NL:
    addiu s2, s2, 1
    b MF_LINE
    addiu s3, s3, 16
MF_DRAWN:                   # black outline around every white pixel
    move s6, zero
MF_OY:
    move s7, zero
MF_OX:
    move a0, s7
    jal GETPIX
    move a1, s6
    addiu t8, zero, 2
    bne v1, t8, MF_ONEXT
    nop
    addiu s4, zero, -1
MF_ODY:
    addiu s5, zero, -1
MF_ODX:
    addu a0, s7, s5
    addu a1, s6, s4
    sltiu t8, a0, 320
    beq t8, zero, MF_OSKIP
    sltiu t8, a1, 32
    beq t8, zero, MF_OSKIP
    nop
    jal SETBLACK
    nop
MF_OSKIP:
    addiu s5, s5, 1
    slti t8, s5, 2
    bne t8, zero, MF_ODX
    nop
    addiu s4, s4, 1
    slti t8, s4, 2
    bne t8, zero, MF_ODY
    nop
MF_ONEXT:
    addiu s7, s7, 1
    sltiu t8, s7, 320
    bne t8, zero, MF_OX
    nop
    addiu s6, s6, 1
    sltiu t8, s6, 32
    bne t8, zero, MF_OY
    nop
    addiu t1, zero, 1
    la t2, MASKON
    sw t1, 0(t2)
    b MF_RET
    nop
MF_OFF:
    sw zero, 0(t1)
MF_RET:
    lw ra, 44(sp)
    lw s0, 8(sp)
    lw s1, 12(sp)
    lw s2, 16(sp)
    lw s3, 20(sp)
    lw s4, 24(sp)
    lw s5, 28(sp)
    lw s6, 32(sp)
    lw s7, 36(sp)
    jr ra
    addiu sp, sp, 48

PIXA:                       # a0 = x, a1 = y -> a3 = byte address in MASK, a2 = bit shift (uses v1)
    sll a2, a1, 8
    sll a3, a1, 6
    addu a2, a2, a3
    addu a2, a2, a0
    srl a3, a2, 2
    la v1, MASK
    addu a3, a3, v1
    andi a2, a2, 3
    jr ra
    sll a2, a2, 1

GETPIX:                     # -> v1 = 0/1/2 (keeps t8/t9 and s registers)
    move v0, ra
    jal PIXA
    nop
    move ra, v0
    lbu v1, 0(a3)
    nop
    srlv v1, v1, a2
    jr ra
    andi v1, v1, 3

SETWHITE:
    move v0, ra
    jal PIXA
    nop
    move ra, v0
    lbu v1, 0(a3)
    addiu v0, zero, 2
    sllv v0, v0, a2
    or v1, v1, v0
    jr ra
    sb v1, 0(a3)

SETBLACK:                   # only where nothing is drawn yet
    move v0, ra
    jal PIXA
    nop
    move ra, v0
    lbu v1, 0(a3)
    nop
    srlv v0, v1, a2
    andi v0, v0, 3
    bne v0, zero, SB_RET
    addiu v0, zero, 1
    sllv v0, v0, a2
    or v1, v1, v0
    sb v1, 0(a3)
SB_RET:
    jr ra
    nop

SUBSLICE:                   # a0 = strip rectangle (x in 24-bit units), a1 = strip pixels
    la t0, MASKON
    lw t1, 0(t0)
    nop
    beq t1, zero, SS_GO
    nop
    lh t2, 0(a0)
    nop
    slti t3, t2, 480
    bne t3, zero, SS_1
    nop
    addiu t2, t2, -480
SS_1:
    srl t2, t2, 3           # = strip number * 3
    ori t3, zero, 0x5556
    multu t2, t3
    mflo t2
    srl t2, t2, 16          # strip number
    sll t2, t2, 2           # its 16 pixels = 4 bytes of each MASK row
    la t4, MASK
    addu t4, t4, t2
    addiu t5, a1, BANDOFF
    addiu t6, zero, 32
SS_ROW:
    lw t7, 0(t4)
    nop
    beq t7, zero, SS_NROW
    move t8, t5
    addiu t9, zero, 16
SS_PIX:
    andi t0, t7, 3
    beq t0, zero, SS_SKIP
    addiu t1, zero, 0xff
    addiu t3, zero, 1
    bne t0, t3, SS_W
    nop
    move t1, zero
SS_W:
    sb t1, 0(t8)
    sb t1, 1(t8)
    sb t1, 2(t8)
SS_SKIP:
    srl t7, t7, 2
    addiu t9, t9, -1
    bne t9, zero, SS_PIX
    addiu t8, t8, 3
SS_NROW:
    addiu t4, t4, 80
    addiu t5, t5, 48
    addiu t6, t6, -1
    bne t6, zero, SS_ROW
    nop
SS_GO:
    j 0x80165994            # LoadImage
    nop

    .align 2
TITLEON:
    .word 0
TDIVC:
    .word 0
TICKS:
    .word 0
CONVIDX:
    .word -1
RCENTER:
    .word 160
SFLIP:
    .word 0
    .align 2
FRAMEN:
    .word 0
CURIDX:
    .word -1
MASKON:
    .word 0
CURCNT:
    .word 0
CURLIST:
    .word 0
MASK:
    .space 2560
"""


def frames(t):
    if isinstance(t, (int, float)):
        return int(round(t * FPS))
    m = re.match(r"^(?:(\d+):)?(\d+(?:\.\d+)?)$", t)
    return int(round((int(m.group(1) or 0) * 60 + float(m.group(2))) * FPS))


def keys_of(name, tables):
    """[disc * 256 + file number] for every disc whose file table has this movie"""
    out = []
    for disc, names in tables.items():
        for k, n in enumerate(names):
            if n.rsplit(".", 1)[0].upper() == name.upper():
                out.append((disc - 1) * 256 + k)
    if not out:
        raise ValueError("movie %s not on any disc" % name)
    return out


def wrap(text, width=WIDTH):
    out = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split():
            if cur and len(cur) + 1 + len(w) > width:
                out.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        out.append(cur)
    if len(out) > 2 or any(len(x) > (40 if width == WIDTH else width) for x in out):
        raise ValueError("subtitle too long: %r" % text)
    return "\n".join(out)


def tables(program):
    """disc -> file names of the program's per-disc file tables (24-byte entries: u32 kind, name)"""
    out = {}
    for disc, o in ((1, 0x81D50), (2, 0x82230), (3, 0x82710)):
        names = []
        while struct.unpack_from("<I", program, o)[0] in (1, 2):
            names.append(program[o + 4:o + 24].split(b"\0")[0].decode().split("\\")[-1])
            o += 24
        out[disc] = names
    return out


def data_asm(program):
    subs = json.load(open(SUBS, encoding="utf-8")) if os.path.exists(SUBS) else {}
    subs = {k: v for k, v in subs.items() if not k.startswith("_")}
    tabs = tables(program)
    src = "    .align 2\nSUBDIR:\n"
    for movie in sorted(subs):
        for key in keys_of(movie, tabs):
            src += "    .half %d, %d\n    .word SL_%s\n" % (key, len(subs[movie]), movie)
    src += "    .half 0xffff, 0\n    .word 0\n"
    for movie in sorted(subs):
        src += "    .align 2\nSL_%s:\n" % movie
        for k, (a, b, text) in enumerate(subs[movie]):
            src += "    .half %d, %d\n    .word ST_%s_%d\n" % (frames(a), frames(b), movie, k)
        for k, (a, b, text) in enumerate(subs[movie]):
            t = wrap(text, WIDTH)
            src += "ST_%s_%d:\n    .byte %s, 0\n" % (movie, k, ", ".join(str(ord(c)) for c in t))
    return src


def asm(program):
    c = dict(GPMOVIE=GPMOVIE, BANDOFF=BANDY * 48)
    src = ASM
    for k in sorted(c, key=len, reverse=True):
        src = re.sub(r"\b%s\b" % k, str(c[k]), src)
    return src + data_asm(program)
