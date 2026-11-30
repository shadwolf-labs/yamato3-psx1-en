# Plan

Each phase ends with something you can see in the emulator (a test disc plus jumps or save states).
Test discs are always new copies; the original .bin/.cue is never changed. Most tools come from Saraba (Game 2),
which uses the same engine; the movie subtitles come from Iscandar (44 of 45 movies are the same files).

## Phases

1. **Tooling: rebuilt disc identical.** Saraba's disc builder adapted (files by name, grown files into the
   ZZZZ3MIN padding, EDC/ECC). Proof: rebuilt disc = original md5; boots to the title.
2. **Script dump** (done in a first version): every message with file/offset in script/Yamato3_script.xlsx.
   Still to do: where each DATA00 message is used and how it is referenced (in place or by pointer), which voice
   clip goes with which Jura page.
3. **English letters and first English line.** Saraba's English font (enfont.py) and record maker (entext.py),
   page-layout fix (progpatch.py) re-found in this program. Typing at Iscandar's pace. Proof: first Jura line in
   English on screen.
4. **Insertion.** Jura scenes (enlarged scene parts moved, DATA00 table repointed, as in Saraba); DATA00 menu and
   battle text. Proof: first Jura scene and a menu fully in English.
5. **Jumps for review** (test discs only): open each Jura scene and each movie directly; save states for menus.
6. **Title screen**: "The Tracks of Heroes" in the title graphic, the two subtitle lines ("Eternal Jura" /
   "The Faraway Planet Iscandar - Movie Collection"), the four menu buttons, "Translation by shadwolf-labs".
7. **Movie subtitles**: find this program's movie player, port Iscandar's subtitle hook, reuse Iscandar's checked
   subtitles for the 17 voiced movies (44 movies are identical; LOGO.STR, the one that differs, to be checked for
   speech). Movie gallery titles translated.
8. **Jura story translation** (234 messages), reviewed two scenes at a time; voiced Jura scenes (JJ_STR, 33 clips)
   already have on-screen text.
9. **Menus, battle, items, crew, save/memory-card text** (DATA00) and in-battle callouts (DATA0Y).
10. **Voice without text**: battle voices (V_STR, 542 clips ~36 min) and anything else spoken with no text -
    check in play what shows text, measure, report before starting.
11. **Pictures with Japanese text**: survey all picture files; menus/labels redrawn; the reference library
    (left as it is, decision 5).
12. **Save data**: own save title; the ready-made Iscandar/Saraba saves keep working with our translated
    Iscandar/Saraba (titles matched to those translations if possible).
13. **Whole-game checks**: memory, glyph cache, 1x/2x CD speed, real-hardware rules, play-through.
14. **Release**: disc checked against Redump, xdelta patch, README with title-screen screenshots, public repo
    github.com/shadwolf-labs/yamato3-psx1-en, v1.0 - when you say the game is done. The README must not mention
    the first battle being unwinnable (user, 2026-11-30).

## Decisions made by the user (2026-11-28)
1. English title: Space Battleship Yamato: The Tracks of Heroes; "The Tracks of Heroes" goes into the title graphic.
2. Text typing speed: Iscandar's (2 frames per letter), as Saraba was set to.
3. Release repository: https://github.com/shadwolf-labs/yamato3-psx1-en (publish only when the user says so).
4. Dessler, Cosmo DNA, "Only N days remain", Japanese names, Star Blazers wording where a scene matches; Iscandar
   and Saraba glossaries for shared terms; no subtitles or title card for songs; black box behind our text where it
   overlaps the game's captions.
5. Reference library (production sketches with handwritten Japanese notes): leave the sketches as they are
   (user, 2026-11-28). Its controls are already English.

## Still open (for the user)
1. Names new to this game: ジュラ (Jura), サイレンの星 (Planet Siren / "Siren Star"?), and other Jura-chapter names
   - list to be prepared once the Jura script is translated in draft.
