# Decisions taken without the user

Decisions made while working unattended, each with how to reverse it. Decisions the user made are in docs/PLAN.md.

| Date | Decision | Why | How to reverse |
|---|---|---|---|
| 2026-11-28 | Tools copied from Saraba (Game 2), not Iscandar, as the base | same engine (file table, 12-byte text records, font, scene blocks, voice banks) | copy from ..\tools instead |
| 2026-11-28 | Own git repo in Game 3 (branch main), like Game 2 | separate project and release repo | delete Game 3\.git |
| 2026-11-28 | Emulators, BIOS, ffmpeg, Ghidra, Whisper used from the shared installs (tools/paths.py) | same as Iscandar/Saraba | set YM_EXT |
| 2026-11-28 | PCSX-Redux runs use the US BIOS (SCPH1001) | Redux hangs with SCPH1000 | --bios option of tools/redux.py |
| 2026-11-28 | Dummy directory entries (LBA 0) are not extracted | they point at the start of the disc, not at real files | tools/disc.py extract (lba == 0 check) |
| 2026-11-28 | All slow typing loops (76) set to Iscandar's pace, not only the ones in translated scenes | user asked for the first games' rate; most of the game already used it | TYPE_WAIT / type_speed() in tools/insert.py |
| 2026-11-28 | Punctuation/digits in font cells 754-766 (Saraba used 712-724) | 712-724 hold kanji in this font; 754-766 are empty boxes | FREE in tools/enfont.py |
| 2026-11-28 | "Wave-motion engine", "Large Magellanic Cloud", "our galaxy" in Jura's prologue | Iscandar glossary (Wave-Motion Gun); plain astronomy terms | script/en/DATA0Z.tsv |
| 2026-11-29 | Names: Mela (メラ), "the Siren Planet" (サイレンの星/惑星), Sirenians (サイレン人), Ishizato/Matsuzaki/Moriyama/Yamada/Fujikawa (Okita's dead) | Japanese readings; "Siren" fits the Ulysses line | script/en/DATA0Z.tsv, DATA00.txt |
| 2026-11-29 | Gallery (Iscandar scenes) drawn with Iscandar's letters and English, unchanged | same scenes as the approved Iscandar translation | script/en/gallery.json overrides |
| 2026-11-29 | Gallery messages two letters per cell up to 200 different pairs (Iscandar: 60) | 160 pairs drew clean here; single letters didn't fit | YM_PAIRS / PAIR_LIMIT in tools/gallery.py |
| 2026-11-29 | 11 full gallery pieces moved to the end of DATA05 (references in DATA00/DATA05 updated) | not enough room inside them | GROW / movable rule in tools/gallery.py |
| 2026-11-29 | Title logo text "The Tracks of Heroes" in DejaVu Serif Bold, one line | fits the old logo's space | TEXT/SERIF in tools/title3.py |
| 2026-11-29 | Title subtitle "遥かなる星イスカンダル映像集" -> "Iscandar Movie Collection"; "永遠のジュラ編" -> "Eternal Jura" | the slices are 152 / 82 pixels wide: the full "The Faraway Planet Iscandar Movie Collection" can't fit | SUBTITLES in tools/title3.py |
| 2026-11-29 | Menu words: Movies, Library, Make Save Data, Eternal Jura | short enough for the buttons | MENU in tools/title3.py |
| 2026-11-29 | Credit "Translation by shadwolf-labs" painted into the title background, top left (no code) | bottom is taken by the copyright; no hook needed | CREDIT in tools/title3.py |
| 2026-11-29 | Copyright line on the title left in Japanese | legal notice, not game text | - |
| 2026-11-29 | Save title "ＹＡＭＡＴＯ　Ｊｕｒａ　Ｓｔｏｒｙ　　ＦＩＬＥ" (same length, FILE in the same place); the ready-made Iscandar/Saraba save titles left as those games write them | the game might write a number at a fixed place; Iscandar/Saraba translations kept their Japanese save names | tools/insert.py (save title) |
| 2026-11-29 | Gallery list titles in full (same wording as the DATA00 movie-title list) in a small hand-drawn font, half the Japanese size; each title gets its own space in the picture and its list entry points there; prompt and "Play All" keep the 12-pixel font | user asked for half-size letters so the titles needn't be shortened | TITLES / SMALL / BIG in tools/gallerymenu.py (old shared-piece version in git history, commit 238b922) |
| 2026-11-29 | Jura title: "～永遠のジュラ編～" -> "~ Eternal Jura ~" (green with dark outline like the Japanese); 宇宙戦艦 + ヤマト logo kept | same as the main title, where the 宇宙戦艦ヤマト logo stays and you liked it | JURA_TITLE in tools/pictures3.py |
| 2026-11-29 | NEW GAME notice: "This game / uses the game system of / "Farewell to Space Battleship Yamato: / Soldiers of Love", released / May 2, 2000, to create "Eternal Jura."" | Saraba translation's English title; each line must fit its Japanese line's width | NOTICE in tools/pictures3.py |
| 2026-11-29 | Planet card: "Gamilas Territory: Isolated Yukuresia System, Planet 1" / "Known as "the Siren Planet"" (ユークレシア spelled from the kana) | no official spelling known | PLANET in tools/pictures3.py |
| 2026-11-29 | DATA0V pictures 1450 and 4055 (Japanese captions) left as they are | Saraba leftovers: no Jura scene loads them | - |
| 2026-11-29 | "SPACE BATTLESHIP YAMATO" added as a small line above "The Tracks of Heroes"; Japanese 宇宙戦艦ヤマト logo kept | user: the English series name was missing; Jura's own title screen and Saraba's logo show it under the kanji the same way | TOP / TOP_ROWS in tools/title3.py (TOP_ROWS = 0 and TOP = "" removes it) |
| 2026-11-29 | Logo text redrawn: "SPACE BATTLESHIP YAMATO" (Cabin Condensed Bold, the bigger line) over "The Tracks of Heroes" (DejaVu Serif Bold, narrower), cream with a dark outline using the old logo's colours in the brightness order measured on screen, drawn 4x and scaled down | user: series name should be bigger; the letters looked rough (tinted colours in a wrong order) | TOP/TEXT_W/LOGO_RAMP in tools/title3.py; font tools/fonts/CabinCondensed-Bold.ttf (SIL Open Font License) |
| 2026-11-29 | Our code block moved from below the program (heap shrunk 64 KB) to $801EEC00-$801FB000, above the program's variables (an unused C-library heap area); the EXE grows to ~1 MB (zeros + block) | the story's first battle fills the game heap to the top: the smaller heap froze it | BASE/RESERVE in tools/progpatch.py |
| 2026-11-29 | DATA00 message pointers: no more guessing. Several candidates -> the one inside a pointer table wins; otherwise the message stays Japanese (78, listed as PROBLEM by insert.py) until traced in the game | the old guess overwrote battle data in piece $122800 and the first battle never started | data00.resolve_all in tools/insert.py (data00.resolve = old rule) |
| 2026-11-29 | Title subtitle: "Eternal Jura &" / "Iscandar Movie Collection", one font size | user: same size, "&" shows the menu serves both | SUBTITLES in tools/title3.py |
| 2026-11-29 | Game text white: palette $3820 indices 3-14 stretched to white (Japanese leftovers too) | user: light grey hard to read | ja_p/en_p in tools/insert.py (remove the replace) |
| 2026-11-29 | DATA00 menu/battle/system text rewritten in place with two-letter glyphs (Saraba's menutext), Saraba's English for the 503 texts both games share; the old piece-moving DATA00 pass dropped | user: follow Game 2 for the battle menus; no data moves, no guessed pointers | tools/menutext.py + the menutext block in tools/insert.py (YM_SKIP=D00 leaves DATA00 text Japanese) |
| 2026-11-29 | 8 movie titles in the gallery's text list (DATA00 piece $888000) shortened to fit, e.g. "Inner Shell Trap", "Okita's Lesson" | no room in the piece; the gallery menu itself (pictures) keeps the full titles | script/en/DATA00.txt |
| 2026-11-29 | Battle pictures as approved in Saraba: wheel letters B N T C O, "Boost", Ota/Saito/Kato labels, OPTION/ITEM/STEER/AUTO FIRE/ESCAPE/TARGET, Save/Load titles; MISSION banner "Destroy the enemy fleet!!" | same pictures in both games; user wants consistency | YM_PICS without UI; tools/uisheet.py, tools/banners.py |
