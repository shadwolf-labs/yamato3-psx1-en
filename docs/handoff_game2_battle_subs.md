# Battle voice subtitles, small bottom-left: hand-over to Game 2 (Saraba)

Built and checked in Game 3 (2026-11-29). The user chose option C (`captures/battle_subs_choice_C.png`); Game 2's
change (raise the block so it clears the Comms bar) is included.

## The look (all measured on Game 3 screenshots, 320x224)
- Only battle voices (Game 2: bank V, today's TOPBANKS). Story, title, attract, credits and movies are unchanged.
- Font: DejaVu Sans Bold at 8 px, one-bit (ink threshold 100 of 255), letters of their own width (ink width + 1
  px), space 3 px. Cap tops on glyph row 1, baseline under row 6, descenders rows 7-8; glyph cell 9 rows.
- White letters, a one-pixel black outline (right, below, left, above), no box, opaque.
- Lines 10 px apart, wrapped at 130 px (word wrap at build time with the same widths), at most 3 lines.
- Bottom-aligned block: the last line's ink ends at y 181 (outline 182) whatever the line count; left ink edge
  x 8. Measured: 3 lines ink y 153-179 (no descender on the last line), 1 line y 174-181.

## Files to copy from Game 3 (`..\Game 3\tools`)
- `smallfont.py` and `fonts/small8.bin` (950 bytes: 95 glyphs ' '..'~', 9 row bytes, bit 7 = leftmost, then the
  advance). `smallfont.wrap(text, 130)` -> lines; `smallfont.data()` -> the bytes.

## Code (Game 3 `tools/voicesubs.py`, commit with this file)
Game 3's version is the smaller one (no title/attract/bottom parts), so port the pieces, not the file:
1. `BRENDER` (a0 = text, lines separated by byte 10): clears TBUF (4-bit 256x32 = 4096 bytes), counts lines
   (max 3), first line y = 1 + (3 - lines) * 10, x = 1; for each ink bit calls `INK(x, y)`; advance from the
   glyph's 10th byte. `INK` writes white (2) at (x, y) and black (1) at the four neighbours and (x+1, y+1) where
   still empty (`PX`: read-modify-write of the 4-bit pixel). Palette as before: 0 clear, 1 = $8000 black,
   2 = $7FFF white. Cost: only when the line changes (one draw per subtitle line).
2. Its own clock/lookup in SUBDRAW (no SUBTICK/MASK for these clips): clock = (VSync counter - VSTART) / 4;
   find the entry with start <= clock < end in the clip's list {u16 start, u16 end, u32 text}; when the index
   changes, call BRENDER; when it is -1, draw nothing. Variables BON / BIDX / BCNT / BLIST set by VON.
3. Sprite: same 256x32 texture and sprite as before, at screen x 7, y 152 (TSX, TSY), so texture x 1 = screen
   x 8 and texture row 30 = screen y 182.
4. Data: each text pre-wrapped with `smallfont.wrap(text, 130)`, joined with "\n" (byte 10), build error if more
   than 3 lines; `BFONT: .byte <smallfont.data()>`.
In Game 2, the simplest fit: for TOPBANKS clips (VY marks them) take this BRENDER path and sprite position
instead of the MASK -> texture conversion; everything else keeps the current path. Check the code block size
(Game 3: +1.2 KB code + 950 bytes font).

## How it was checked in Game 3
- Redux, first story battle, from a checkpoint before the battle with the new code loaded: "Output up 20
  percent.", "Hold together, engine!", "We can warp now.", "It's reckless, but no choice." (with the Others
  menu open) at the bottom left; a test-only build swapped in 3-line texts ("Stern torpedo guidance unit /
  repaired. Accuracy / restored.") - captures/s17_sheet.png, captures/s17m_sheet.png.
- Full run from power-on of test_t17 into the battle: see docs/progress.md.

## Update 2026-11-29: round "o"
Game 2 found that at 8 px "o" read like "a" ("Andramada"). Fixed in `tools/smallfont.py` (FIX table: o = .###. /
##.## / ##.## / .###., advance unchanged) and `fonts/small8.bin` re-rendered; checked on screen (test_t21,
captures/s21_zoom.png: "Hold together, engine!", "Output at 120 percent."). Only the "o" bytes changed.
