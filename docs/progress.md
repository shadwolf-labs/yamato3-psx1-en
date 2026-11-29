# Progress

## 2026-11-28 - Setup and investigation (first steps of the brief; nothing translated or patched yet)

**Finished**
- Game 3 set up like Game 2: CLAUDE.md, NOTES.md, docs/, tools/ (copied from Saraba, the same engine), own git
  repo. Disc extracted to work/disc.
- First-pass findings checked: file list, program file table, dummy LBA-0 entries, ZZZZ3MIN padding, 45 movies
  (44 identical to Iscandar's; LOGO.STR differs).
- Text format confirmed: Saraba's 12-byte records and 12x12 font (one 995-glyph font; 60 glyphs not in Saraba's
  table read by eye). Every character decodes. Script dump: work/script_ja.txt and script/Yamato3_script.xlsx.
- Size: 1,569 messages / 21,689 characters; 877 different texts / 14,878 characters (about a tenth of Iscandar).
  Jura story 234 messages; DATA00 menus/battle/system 1,315; DATA0Y callouts 20.
- Jura story = 27 scene blocks located by a DATA00 table, exactly like Saraba's chapters (insertion route known).
- Voice: JJ_STR 33 clips (~6 min) = the voiced Jura scenes; V_STR 542 clips (~36 min, battle voices); Y_STR =
  Saraba's warp callouts.
- Emulator: boots in PCSX-Redux; title menu, attract battle demo and reference library seen (captures/boot,
  captures/lib).

**Learned**
- This is a fan disc: movie gallery, reference library of sketches, ready-made save data for Iscandar and Saraba,
  and the playable Eternal Jura chapter.
- Most typing loops already run at Iscandar's pace (2 frames per letter); 76 run at 8 frames per letter.

**Didn't work / open**
- DATA02 is named in the program but its directory entry points at sector 0 (probably never used).
- How DATA00 messages are referenced (in place vs pointers) - needed before menu insertion.
- Which picture files hold Japanese text - survey to do.

**Needs the user**: reference library notes (PLAN open decision 1).

**Next step**: phase 1 (rebuilt disc identical) and phase 3 (first English Jura line).
