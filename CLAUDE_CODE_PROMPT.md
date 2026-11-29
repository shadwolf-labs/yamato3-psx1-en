# Uchuu Senkan Yamato - Eiyuu no Kiseki (PS1) English fan translation

I want an English fan translation of **Uchuu Senkan Yamato - Eiyuu no Kiseki (Japan)** (PlayStation, SLPS-02952), done exactly the way we just did the Iscandar translation (Uchuu Senkan Yamato - Haruka naru Hoshi Iscandar). It is a translation only, not a port: no gameplay changes or other modifications beyond what the translation needs.

## Where things are
- Disc image (Redump-style, single MODE2/2352 data track, no CD audio): `C:\Users\Tim\Downloads\claude\Yamato PSX\Game 3\Uchuu Senkan Yamato - Eiyuu no Kiseki (Japan).cue` / `.bin` (739,878,048 bytes, 314,574 sectors). Treat it as read-only. Work on copies.
- The finished Iscandar project is in `C:\Users\Tim\Downloads\claude\Yamato PSX\` (docs, tools, script, extracted, work, captures, screenshots). **Read its docs and tools first.** Reuse its ISO rebuild, text extraction/insertion, font, VWF, subtitle and testing pipeline wherever it applies, and follow the same workflow, folder layout and conventions. Don't modify the Iscandar project. Put this game's work in its own folder or repo next to it, in the layout Iscandar uses, and copy shared tools over instead of editing them in place.

## What we already found (a first pass, so verify it)
- Boot file SLPS_029.52 (PS-X EXE, loads at 0x80100000, entry 0x80163928). Volume ID `SPACE_BATTLE_SHIP_YAMATO_FUNDIS`.
- 75 files. The data is in `\D\DATA00-12, 0V, 0Y, 0Z, DD.DAT`. Five directory entries point at LBA 0 (DATA02.DAT, DATA0B.DAT, DATA0D.DAT, DATA0N.DAT, DATA05.EQU) and are dummies or hidden. The EXE still names `\D\DATA02.DAT`, so find out how it's really located. The game may read by a hard-coded LBA table instead of the ISO directory, which matters when files grow or move.
- The DATA files are nested tagged chunk containers: records with a u32 size followed by a u32 type (types seen include 0x05, 0x0b, 0x16, 0x1b, 0x1c, 0x1d). The first record in each file looks like a header or directory. Text-heavy candidates: DATA0V, DATA11, DATADD, DATA08, DATA00, DATA12, DATA09, DATA0Y and DATA0Z.
- The dialogue is **not** plain Shift-JIS. Common words (ヤマト, 古代, 沖田, 艦長, デスラー, 了解) don't appear in SJIS, EUC or UTF-16 anywhere, except in memory-card save headers. So the text uses either a custom font-index table or compression. It does not use Iscandar's text format (see below).
- Save headers show this game's own saves ("宇宙戦艦ヤマト ～永遠のジュラ編～ FILE"). DATA00 also holds the Iscandar and さらば宇宙戦艦ヤマト save titles, likely for save-data import. Those titles need translating too.
- 46 FMVs (\AA \BB \CC \EE \FF \GG \NN *.STR): MDEC video at 320x224 with interleaved XA audio. These are voiced cutscenes and need subtitles, the same way Iscandar handled its movies. \V\V_STR.DAT, JJ_STR.DAT and Y_STR.DAT are data-mode files despite the name. Work out what they are (possibly voice or stream indexes).
- **Not Iscandar's text format (checked).** Iscandar's 16-byte character records (flags 01/11/31, Shift-JIS code,
  $3A67, width/height 15) occur 0 times on this disc, so the engine/encoding is NOT the same as Iscandar's despite
  being a year apart. Don't assume Iscandar's text tools work as they are: find where the program draws a dialogue
  character (breakpoints in PCSX-Redux, as in Iscandar) and work out the real encoding and font from there.
- **44 of the 45 movies shared with Iscandar are identical (checked).** Every movie name on this disc that also exists
  on Iscandar (A3, A8, B2 ... G23_3, OPEN00, END00, WARP, LOGO) has the same size, and 44 of the 45 have identical
  sector contents (compared ignoring sector addresses). So Iscandar's movie subtitles (its tools\moviesubs.py lists,
  already checked by ear) can be reused for those movies; find which one movie differs and check it separately.
  The movie player code still has to be found again in this program, since the program is different.
- `ZZZZ3MIN.BIN` (27.6 MB, a byte-counting 00 01 02 … pattern) is disc padding at the end of the image. That's free space we can use if files need to grow.

## How I want it done (same preferences as my earlier Yamato translations)
- Translate all text: dialogue, menus, battle and status text, save names, and graphics that contain Japanese text. Subtitle every voiced cutscene and any other spoken dialogue. No subtitles or title card for theme songs.
- Follow the Star Blazers dub's wording where a scene matches it. Keep the villain's name as Dessler. Use "Cosmo DNA" for the radiation remover. Countdown captions read "Only N days remain". Keep names and terms consistent with the Iscandar translation's glossary.
- Don't move subtitles to a different spot on screen. If ours overlap the game's own on-screen captions, put a black box behind our text.
- Add "Translation by shadwolf-labs" on the title screen, as before.
- It must work on real PS1 hardware and at different CD speeds, not just in an emulator. Keep original-hardware timing and memory limits in mind.
- Testing and review: I'm not a programmer. Give me on-demand jumps to each cutscene (debug or save states) so I can review cinematics first, then gameplay dialogue. Show me no more than two scenes per review viewing. Batch fixes so I review all pending changes for a group of scenes at once.
- Release: when I say the game is done, package it like the PC Engine Yamato release: a public GitHub repo under shadwolf-labs (I'll confirm the name), with xdelta patches against the Redump image, a README and title-screen screenshots, released as v1.0.

The text ticket rate should be that of the first games. The second was found to be much slower but was sped up to the rate of the first game.
The GitHub repository location is https://github.com/shadwolf-labs/yamato3-psx1-en
The name in English is Space Battleship Yamato The Tracks of Heroes  so The Track of Heroes should become part of the title screen's graphic/text.


## First steps
1. Read the Iscandar project's docs and tools and summarize what carries over directly and what needs work.
2. Confirm the text encoding and container format, extract a full script dump with file and offset references, and estimate the size of the translation (lines and characters).
3. Propose a plan in phases (tooling, script, insertion, FMV subtitles, testing, release) before translating anything at scale.
