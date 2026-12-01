# Uchuu Senkan Yamato - Eiyuu no Kiseki (PS1, Japan, SLPS-02952) - technical notes

Original disc (read-only, in this folder): `Uchuu Senkan Yamato - Eiyuu no Kiseki (Japan).bin/.cue`, one
MODE2/2352 data track, no CD audio, 739,878,048 bytes (314,574 sectors), md5 f716bef3c3ff2dbf722d9a62bf2930ba
(compare with Redump before release). (c) Bandai 2000. Volume ID SPACE_BATTLE_SHIP_YAMATO_FUNDIS ("fan disc").

## What the game is (seen in the emulator 2026-11-28, captures/boot, captures/lib)
- Title menu (pictures): 映像集 movie gallery (Iscandar's movies), 資料集 reference library (production
  sketches), セーブデータ作成 make save data (ready-made saves for Iscandar and Saraba), 永遠のジュラ編 the
  playable "Eternal Jura" chapter (story scenes + tactical battles). Title subtitle lines (pictures):
  永遠のジュラ編 / 遥かなる星イスカンダル映像集.
- Attract demo after ~35 s on the title: a battle with an English HUD (Navi / Weapon / Item, HP, ENERGY).
- Reference library: pencil design sheets with the artists' handwritten Japanese notes; page counter, ZOOM IN/OUT,
  Window ON/OFF, EXIT are already English.

## Same engine as Saraba (Game 2)
- Program SLPS_029.52 (PS-X EXE, load $80100000, entry $80163928). Files opened BY NAME through a table of 24-byte
  entries (u32 type 1 = data / 2 = movie, then the name) at program offset $6B490: 0 DATA00, 1 DATA01, 2 DATA02,
  3 DATA03, 4 DATA04, 5 DATA0Y, 6 DATA0V, 7 DATA0Z, 8 V_STR, 9 Y_STR, 10 \LOGO00.STR and 11 \OPEN00.STR (names not
  on this disc: Saraba leftovers), 12 DATA05 ... 19 DATA12, 20-64 the 45 movies, 65 JJ_STR, 66 DATADD.
- Directory entries at LBA 0 (not real files): DATA02.DAT, DATA0B.DAT, DATA0D.DAT, DATA0N.DAT, DATA05.EQU.
  DATA0B/0D/0N/EQU are not in the program's table. DATA02 is (index 2) but its entry points at sector 0: probably
  never opened (to confirm with a breakpoint if it matters). tools/disc.py skips LBA-0 entries.
- ZZZZ3MIN.BIN (27.6 MB, bytes 00 01 02 ...) = padding at the end: free space for grown files.
- Y_STR.DAT is byte-identical to Saraba's (warp callouts). V_STR differs from Saraba's.
- work/disc = every file extracted (tools/disc.py; STR files as raw 2352-byte sectors).

## Text (2026-11-28)
- Saraba's format exactly: 12-byte records {u16 flags ($00 char, $10 new line, $30 new line after a button wait),
  u16 code = glyph x 18, s16 x, s16 y, u8 u, u8 v (0 on disc), u16 palette $3820}, end FFFF 0000.
  Unlike Saraba, many menu messages start at x/y other than 0 (tools/msgscan.py accepts any start).
- Font: DATA03.DAT = ONE font of 995 glyphs (12x12, 4-bit, 72 bytes), same order as Saraba's chapter fonts.
  890 glyphs equal Saraba glyphs (script/chars.json, copied from Saraba, keyed by glyph content); 105 differ
  (other kanji in reused cells); the 60 used by the text were read by eye and added. Every character decodes.
- All text records on the disc are in DATA00, DATA0Y, DATA0Z (checked: no $3820 record anywhere else, and every one
  is inside a found message). No Shift-JIS text except memory-card headers.
- Size: 1,569 messages / 21,689 characters; 877 different texts / 14,878 characters:
  DATA00 1,315 (639 different, 7,715 chars) menus, battle, crew, items, save/memory card, stage and movie titles;
  DATA0Y 20 (528) battle/warp callouts; DATA0Z 234 (218, 6,635) the Jura story.
- Dump: work/script_ja.txt (tools/dumpscript.py), script/Yamato3_script.xlsx (tools/export_script.py).

## Jura story (DATA0Z)
- 27 scene blocks like Saraba's chapter main parts (u32 size, u32 5, u32 header size, (sector, size) voice clip
  pairs, script, message offset table, messages). Located by a DATA00 table of {u32 file 7, u16 sector, u16 count}
  at DATA00 $122160 (second copy $3096A8) - Saraba's insertion route applies (enlarged main parts moved, table
  repointed).
- Only blocks 0, 25, 26 list voice clips (12 + 15 + 6 = 33) = the 33 clips of \V\JJ_STR.DAT (SPU-ADPCM, ~6 min).
  The other 24 blocks are text only.

## Typing speed
- Saraba's typing loop (40 06 A8 00 ... wait N ticks) exists: DATA0Z 96 copies at N=1 (2 frames per letter =
  Iscandar's pace) and 12 at N=4; DATA0Y 180 at 1 and 64 at 4. tools/insert.py type_speed() can set them.

## Voice
- \V\JJ_STR 33 clips (~6.1 min, Jura scenes with text), \V\V_STR 542 clips (~35.7 min, battle voices: whether
  they show text to check in play), \V\Y_STR 21 clips (= Saraba's warp callouts; DATA0Y holds warp texts).

## Movies
- 45 STR movies (not 46): A3 A8 B2 B3 B6 B7_1 B12 B14 B16 C2 C8_1 C8_2 C21 C22 C24D E8 E12 E19 F5F F9 F10 F13 F17
  F18C F22 G3 G5 G10 G11_1-4 G15 G16 G16B G18 G19 G20 G23_1-3 OPEN00 END00 WARP LOGO.
- 44 are identical to Iscandar's (user data compared sector by sector, 2026-11-28); LOGO.STR differs (company
  logo). Iscandar's checked English subtitles: script/movies_iscandar.json (17 voiced movies). The movie player
  code of this program is still to be found (Iscandar's was $80146574; Saraba's ported version in Game 2).
- DATA00 $890BF0..: movie gallery titles (冥王星会戦～火星 ... エンディングロール).

## Save data
- Own saves BISLPS-02952-FNO<n>, title "宇宙戦艦ヤマト　〜永遠のジュラ編〜　　ＦＩＬＥ" (DATA00 $37AE4 and 5 more copies).
- "Make save data" writes whole ready-made saves for Iscandar (BISLPS-01900-SYSTEM, title at DATA00 $893810 and
  $A6E818..) and Saraba (BISLPS-02733-FNO, titles at DATA00 $8A0018.., 51,200 bytes apart). They must stay
  loadable by our translated Iscandar/Saraba; their header titles can match those translations' save names.

## Pictures
- Same .vrm chunk format as Iscandar/Saraba ($1C/$1B/$16). Rough count of picture files: DATADD 66 (391 images,
  probably the reference library), DATA0V 115, DATA11 101, DATA08 72, DATA01 44, DATA07 43, DATA12 28, DATA09 26.
  Which hold Japanese: survey to do (tools/vrmsurvey.py).

## Test tools (checked 2026-11-28)
- PCSX-Redux headless with --bios us: boots to the title in ~40 s (Bandai logo ~30 s). States:
  captures/lib/title.sstate (title menu). Plans: tools/redux/plans/boot.lua (shot every 5 s), library.lua
  (title -> reference library, YM_KEYS presses).

## Disc rebuild (phase 1, 2026-11-28)
- tools/build_disc.py NAME [--put P=F] [--move P] [--all]: --all rewrites every data file unchanged -> md5 equal to
  the original (checked). Moving DATA03 + DATA0Z into the ZZZZ3MIN padding: the game still finds them (Redux:
  title, Jura chapter title, intro, prologue text all fine; captures/jura_mv).

## Jura chapter flow (seen 2026-11-28, tools/redux/plans/jura.lua)
- Main title, DOWN x3, Circle -> Jura title screen (picture: ヤマト logo + ～永遠のジュラ編～; NEW GAME / LOAD GAME /
  OPTION / EXIT already English) -> intro caption picture (このゲームは、2000年5月2日に発売された「さらば宇宙戦艦ヤマト～
  愛の戦士たち～」のゲームシステムを使用して「永遠のジュラ編」を制作したものです - to translate, phase 11) -> block 0
  (Jura's narration) -> "Episode of Jura, the Eternal daughter" (English already) -> Jura on her ship.

## English letters and first English text (phase 3, 2026-11-28)
- tools/enfont.py: Saraba's letters (DejaVu Sans Bold 10, grey edges, shadow). A-Z / a-z in the full-width Latin
  cells 198-251 (219, 241 skipped); punctuation and narrow digits in placeholder cells 18-20, 258-262, 754-766
  (Saraba used 712-724, which hold kanji in this font). Full-width Latin used by Japanese text (YesNo, HELP, HP...)
  now draws narrow until translated.
- Program fix (tools/progpatch.py): page re-layout after a button wait is the loop $80112110..; $8011214C lw -> lh
  v0,18(sp) and $80112154 sw -> sh v0,6(a3) (y only). Checked: later pages keep proportional spacing.
- Boxes: portrait box lines up to 192 px (English wraps at 196), narration box (no portrait) 252 px (English 250),
  4 lines per page. tools/insert.py picks the width from the Japanese message's widest line.
- Typing speed: all 76 slow loops (DATA0Z 12, DATA0Y 64, plus those in moved scene parts) set to 1 tick.
  Measured on test_a1 (captures/a1rate): 2 frames per letter, spaces free.
- tools/insert.py [NAME]: Saraba's insertion (scene part + English appended to DATA03, DATA00 table entries at
  $122160/$3096A8 repointed). Checked on test_a1: Jura block 0 (6 messages) in English, captures/a1/sheet.png.

## DATA00 text: how messages are found (2026-11-29, tools/data00.py)
- DATA00 is a row of pieces located by entries {u32 file 0, u16 sector, u16 count} (piece size = first word).
  Inside a piece, type-5 blocks may be nested. A message's pointer is a u32 offset from the start of the innermost
  block (or piece) that contains it. 1,218 of 1,315 messages resolve to exactly one pointer.
- Insertion (tools/insert.py insert_data00): English appended at the end of the piece, pointer rewritten (offset
  may point past the nested block's end: works), piece moved to the end of DATA03, references in DATA00/program
  repointed {3, sector, count}. Checked: memory-card screen of "make save data" (captures/m1).
- WRONG POINTERS FROZE THE FIRST BATTLE (found 2026-11-29): the old rule took the innermost block's unique hit,
  but a word equal to (message - block start) can be a coincidence. In battle piece $122800 the command menu
  (Main Gun 1-3, Sec. Gun 1-2, Full Salvo) has one table of six pointers (piece-relative, $14560..$14574); for
  three items a stray word in a nested block also matched, was "repointed" (overwriting battle data) and the real
  entry was left alone: the battle loaded to a black screen forever. Found by splitting the piece's changes on
  test discs (references only: fine; message pointers only: frozen; then halves of those).
  Now data00.resolve_all: all candidates at every nesting level; several -> the one in a table (a neighbour word
  points at another known message, same base) wins; still unclear -> not inserted (78 messages, PROBLEM lines).
  It also changed 161 earlier choices (memory card messages, mission names...: they now hit neat tables).
- 97 messages have no unique pointer (item/weapon lists, some menu entries): left Japanese for now; to trace in
  the emulator (read breakpoint on the record) - probably reached by walking a list.
- English keyed by the Japanese: script/en/DATA00.txt ("JAPANESE<TAB>English"); every copy gets the same English.
  {x=N} in English = next letter at x=N (gaps the game fills with numbers; Yes/No choice positions).
- Messages ending in "...ま" are completed by a second message "す。"/"した。" drawn after them (translated ".").

## Movie gallery = Iscandar's scenes (2026-11-29)
- The gallery (映像集) replays Iscandar's story scenes in this engine. Their text (DATA05, 1,684 messages, 67,177
  characters, 1,543 different) is in 12-byte records with Shift-JIS codes (flags $01/$11/$31, palette $3827),
  drawn with the console's kanji font: tools/sjisscan.py (work/sjis_ja.txt). 16-px lines, 4-line scrolling box.
- tools/iscmatch.py: 1,677 match Iscandar's Japanese exactly -> Iscandar's English reused (work/isc_en.json).
- Our 12-px font letters do NOT work there (the gallery loads another font copy; letters came out wrong/green).
  Iscandar's method works: the Krom2RawAdd wrapper at $801516D8 (same code as Iscandar's $80168A8C) jumps to
  GLYPH; a code below $8140 = two ASCII letters from the 8x15 font (tools/progpatch.py, tools/gallery.py).
  Checked (captures/g4): first gallery scene fully in English, Iscandar's letter style.
- Placement (tools/gallery.py): pieces keep their sectors; old message places freed, English packed first-fit into
  them + the spare bytes of the last sector; pointers must lie inside the loaded piece (a false "pointer" outside
  it was once rewritten - fixed). 9 messages still have no room (to shorten).
- The gallery's menu (連続再生, scene list, タイトルを選んで下さい) is not text data: pictures (to do).

## Movie subtitles: hooks found (2026-11-29, tools/match.py, tools/moviesubs.py)
- Same player as Saraba: $80134B5C; hooks MOVSTART $80134B80 (jal $8014E63C), MOVFRAME $80134E50 (jal $80135CA4),
  SUBSLICE $801352B4 (jal LoadImage $8014E980). Movie file number at gp+$278, frame count gp+$27C.
  Code block: 64 KB below the program (heap $F0000 -> $E0000, lui at $8010CB84). Not yet checked on screen.
- Iscandar's 17 subtitle lists in script/movies.json.

## Text colour (2026-11-29)
- Dialogue/menu letters use palette $3820 (video memory row 224, x 512): grey ramp, index 14 = 152/255, set with the
  semi-transparency bit. Two copies in DATA00 ($E24 in the boot piece, $68D5C). insert.py stretches indices 3-14
  to white (user: light grey was hard to read); 1-2 (shadow) unchanged. The replacement must keep the same
  length (a first try was 2 bytes longer, shifted DATA00 and the game never reached the title).

## Jura story order
- The DATA00 table ($122160, 27 entries) is played in order by a counter: NEW GAME = entry 0, then 1, 2 ...
  Test discs (--start N) put blocks N and N+1 into entries 0 and 1. The first battle follows block 11.

## Gallery placement, final (2026-11-29)
- The DATA00/DATA05 tables load some pieces with one sector MORE than their size word says (data00.piece_refs
  slack=1 for DATA05): that sector is usable room. All 1,684 gallery messages placed; 11 full pieces copied to the
  end of DATA05 with room to spare, their 3 references each (2 DATA00 tables, 1 DATA05 table) updated. Checked
  in Redux: a moved piece (first gallery scene) plays correctly.
- Glyph cache for the kanji-font path: a message with 160 different letter pairs drew cleanly (captures/c1);
  PAIR_LIMIT 200 (largest real message: Starsha's, 174 pairs - to look at in review).

## Title screen (2026-11-29, tools/title3.py)
- Title sheet: DATA00 sector 5853 (.vrm, 4 images at video memory (0..446, 256)). Image 2 (192,256) 8-bit: the
  英雄の軌跡 logo in rows 0-38, pixels 64-251, drawn additively (index 0 black = nothing). Redrawn as
  "The Tracks of Heroes" (DejaVu Serif Bold) with the logo's own indices by brightness. Checked on screen.
- Image 4 (0,256) 4-bit: copyright, menu words (映像集, 資料集, セーブデータ作成, 永遠のジュラ編), button bars,
  宇宙戦艦/ヤマト series logo (kept). The two subtitle lines (永遠のジュラ編 / 遥かなる星イスカンダル映像集) are in
  image 4 rows 24-48 as interleaved slices (shimmer effect?): layout to decode before redrawing.
- After the logo is gone, a bit of the ship's mast shows right of "Heroes" (it was under the old logo).
- Title done (tools/title3.py, checked on screen captures/t3): subtitle slices = 4-row bands, line 1 (x 150-232)
  in bands at rows 26/34/42, line 2 (x 0-152) at 22/30/38/46, palette 1129 (cyan, entries not in brightness
  order: map by luminance). Menu words in image 4: x 80-176 / 176-228 rows 52-63, x 80-164 / 176-228 rows 64-75
  (letter value 4, shadow 1). Credit painted into image 3 (background, palette 1216) at (4,4).

## Gallery menu pictures (found 2026-11-29, not done)
- Gallery screen sheet: DATA00 sector 5764 (.vrm, images at video memory (0..374, 256)).
  Image 3 (64,256) 4-bit: ATLAS of all scene titles (オープニング冥王星会戦～火星敗走と帰還鉄屑...) written back to back
  in 12-pixel rows, palette 1149; each list entry is a sprite cut from it (table to find: u, v, width per title).
  Image 4 (0,256) 4-bit: frame, "ムービー・映像集", "宇宙戦艦ヤマト～遥かなる星イスカンダル～", 連続再生, Title,
  OK/EXIT, prompt タイトルを選んで下さい. The DATA00 movie-title messages (piece $888000) are NOT what the list shows.
- Save title: own save header (6 copies in DATA00) replaced, same length (not yet seen on a memory card screen).
- Gallery list sprite table: DATA00 $892CA0. Entry = u32 N (sprites), then N x 32 bytes: u16 tpage $11, u16 clut id
  $470, u16 mode, u16 clut $3F10, s16 x0 y0 x1 y1 (screen box, 12 px tall), 8 bytes, u8 u0 v0 u1 v1 (atlas box in
  image 3), u8 u1-1 v1-1, u16 GPU code $2C. Titles share atlas pieces (e.g. ヒスの報告 + digit piece), so the
  English must be planned per atlas piece (unique u/v box), then each title = its pieces in order.
- Gallery header (not done): image 4 of sheet 5764 (0,256, 58 halfwords wide): rows ~168-194 "ムービー・映像集"
  (only 映像集 shown), rows ~232-251 "宇宙戦艦ヤマト～遥かなる星イスカンダル" (shown as two lines, ～ reused). The strips
  have a framed background: find their sprite entries (same table format as the list) before redrawing.

## Jura pictures (2026-11-29, tools/pictures3.py)
- Jura title screen sheet = DATA00 sector 5516. Image 4 (0,260) 4-bit: "～永遠のジュラ編～" rows 0-13, x 4-115; values 2..9
  bright -> dim green, 10 dark outline, 11-15 another ramp, 0 clear (measured by aligning texels to a screenshot).
  Also holds 宇宙戦艦 (twice, logo, kept), SPACE BATTLESHIP / YAMATO, NEW GAME etc. (English already), copyright.
- NEW GAME notice "このゲームは…" = DATA0Z sector 127, one 4-bit image 216x80 (704,256), five 16-row lines, each
  drawn centred as its own sprite (lines fade in one by one); palette row 600: 1..14 dark -> bright.
- Story backgrounds: DATA0V; scene blocks use sheets 5418-5868 only (refs {u32 6, u16 sector, u16 count} in DATA0Z).
  The only one with Japanese is 5789, the Siren Planet card (before Jura's first scene with Dessler): line 1 =
  rows 224-239, x 0-239 of image (704,256); line 2 = three 52x20 slices at x 68-119, rows 0-59 of image (640,256),
  shown left to right in top-to-bottom order. The caption sprites use palette row 616 (32 colours): 1..24 greys dark
  -> white, 25 black (drawn additively = invisible). The caption appears by itself (user, review 2; earlier note said after a button press: wrong).
- DATA0V 1450 (ship card) and 4055 (text card) have Japanese but are Saraba leftovers no Jura block loads: left alone.
- No LoadImage call while the card shows: backgrounds are 8-bit sheets drawn as sprites into the frame buffer.
- Debug plan: tools/redux/plans/bp_keys.lua (log calls to an address while pressing keys; YM_NOTRA skips a caller).

## Battle voice subtitles (2026-11-29, tools/voicesubs.py)
- V_STR: 542 SPU-ADPCM clips (tools/vag.py splits them). 540 are byte-identical to Saraba's V_STR clips, so Saraba's
  checked subtitles (Game 2 script/voices_v.json) are reused, re-keyed by this disc's sector (script/voices_v.json).
  New: V:1662 (Kato, Black Tiger Squadron 1) and V:1695 (Yamamoto, Squadron 2), Whisper large-v3 on the CPU
  (`--device cpu --compute_type int8`; the GPU build fails with a cuBLAS error).
- Addresses (tools/match.py from Saraba): voice request $80147A38 called at $80146FA4 / $8014710C; voice start
  `jal $801472C8` at $80147690; main loop `jal DrawOTag ($8014ECC8)` at $80103140; vertical-blank counter $80180260;
  V_STR = file table index 8. Code block now 45 KB of 64 KB.
- Redux stalls when the story's first battle loads (after "All hands, battle stations!"), on t4 and t9; the attract
  demo battle runs. Original disc being checked at the same point.

## Menu / battle / system text the Saraba way (2026-11-29, tools/menutext.py)
- Same engine as Saraba: every DATA00 message sits in a message table (u32 offsets from a base, 0 word, the
  messages). tools/msgtables.py: 82 tables cover all 1,453 DATA00 messages (639 distinct texts) - none hidden.
- tools/menutext.py (from Saraba) rewrites each table's messages in place, two letters per 12-px slot (letter-pair
  pictures, tools/pairfont.py, in font cells English never needs: 628 of 849, least-used kanji first). This
  replaces the old pointer-guessing DATA00 pass (insert_data00 is now only used for DATA0Y); battle piece
  $122800 and all others stay where they are, same size.
- English: Saraba's script/data00_en.json for the 503 texts both games share (same wording in both games), the
  rest from script/en/DATA00.txt ({x=N} marks -> "|" part breaks).
- Room: a piece may use the spare bytes of its last sector (as Saraba / our gallery, checked on screen);
  identical English texts are stored once (the 4 enemy-list copies and the comms piece needed it); 8 movie
  titles in the gallery's text list (piece $888000) shortened (the gallery menu itself is pictures, unchanged).
- Glyph routine $80112728 (= Saraba $801121AC, tools/match.py --n 6). tools/glyphcheck.py + plans/glyphlog.lua
  (start before the battle: labels are cached at battle start; YM_REDUX_ARGS="-interpreter -debugger").
- Pictures from Saraba (user-approved there): tools/banners.py (one MISSION banner here, 敵艦隊を撃破せよ!! ->
  "Destroy the enemy fleet!!", DATA00 $682C6C); tools/uisheet.py (interface sheet = Saraba's: image #1 at
  sector 33 + 35456, #2 at + 68224; wheel letters B N T C O, Boost, crew names, OPTION/ITEM/STEER/AUTO FIRE/
  ESCAPE/TARGET, Save / Load titles at $31DD68 / $3DE6C, $312244).

## Battle voice subtitles, small bottom-left (2026-11-29)
- tools/voicesubs.py: own clock + lookup in SUBDRAW, BRENDER draws the line into the 4-bit 256x32 texture with
  the small font (tools/smallfont.py, fonts/small8.bin) and a black outline; sprite at (7,152): ink ends at y 181
  / outline 182, x 8. Up to 3 lines, wrapped at 130 px at build time. Hand-over for Game 2:
  docs/handoff_game2_battle_subs.md.
- Testing new code from an older save state: tools/redux/drive.lua `load` puts the new block at $801EEC00 and
  `poke` sets the hook calls (labels move): captures/t17/plan.lua.

## Leftover Japanese pictures: which screens use them (2026-11-29)
- Method: search every file (DATA*.DAT, program) for 32-byte sprite entries (tpage at +0, screen box at +8,
  uv u0 v0 u1 v1 u1-1 v1-1 at +24) whose uv lies inside the Japanese piece; sheets located by matching video
  memory rows to DATA00 (image #2 = tpage 12, the tpage-14 sheet at DATA00 $11280, results sheet $38A258 tpage 31).
- Used: 戦績 only - results screen header (piece $371800, entries $3759BC + shadow $3759DC) -> "RESULTS"
  (tools/resultsheet.py). Also 0x15B7D8 uses only "TEAM" of "TEAM パトロール".
- Not used by any sprite table: allied ship types 高速輸送空母 / アンドロメダ / 主力戦巡洋 (image #2 x 176-256,
  y 32-68), 読 / 込, パトロール - left over from Saraba's sheets (no allied ships in Jura's battle). Assumed unused:
  the program could still build such uv itself (not checked).
- Star map title and save screen pictures: tools/mapname.py, tools/savesheet.py.

## Whole-game checks (2026-11-30)
- Memory: game heap $80010000-$80100000 = chain of blocks {next, prev, size words | bit 31 used}, ending with
  next = 0; free = the top (end of the chain to $80100000) + gaps. Translated Jura scenes grow by up to 17 KB
  (block 8, $3A3800); least free heap seen during the three biggest (blocks 8 / 21 / 25, jump discs, dumps every
  15 s): 371 / 285 / 214 KB. The first battle fills the heap to the top (checked earlier): untouched by us.
  (tools/heapwalk.py still has Saraba's globals; the walk above is the Game 3 one.)
- Real hardware: our code $801EEC00-$801FB000 (46.5 of 50 KB used), above the program's variables (cleared
  $80181270-$801EEB30 at start-up); stack measured down to $801FFB50 (~19 KB margin). EXE 1,030,144 bytes.
  The assembler rejects load-delay hazards. Subtitle texture uploaded with LoadImage before DrawOTag; the drawing
  list link we add is undone the next frame.
- CD timing: all user play-throughs ran in DuckStation at default (real console) CD timing; Redux runs too.
- Gallery captions found by a whole-picture search (box 16 + letters 15/0, only indices <= 16): 3 more than
  Iscandar's list (Officer Academy, Earth Fleet Command, 144 days later / Milky Way, Orion). The same pictures
  are on Iscandar's disc (DATA11 sectors 845, 848, 4537) and are not in its caption list: probably still
  Japanese in the Iscandar translation (not changed: other project).
- DATA0V sector 3051 (サーベラー caption, a Saraba picture) is referenced by nothing: unused leftover.

## Gallery ending credits (2026-11-30)
- END00 (Iscandar's ending, file 64 here) has a burned-in staff roll. Ported from the Iscandar project
  (commit 6f4799c there): its timed English (script/movies.json END00, "[box]" prefix) and the black-box code in
  tools/moviesubs.py (BOXHW/BOXY0). Code block grown to 54 KB ($801EEC00-$801FC000): $801FB000-$801FC000 is zero
  in all 100 memory dumps, the stack never seen below $801FFB50.
- Checked from power-on on test_t28 (captures/endcred2): Movies -> 57 x Down -> Ending Credits; English boxes in
  step with the cards and the scroll. Runs from an older save state keep the old code (no subtitles): not a bug.

## Kept checkpoints (captures/keep, 2026-11-30 clean-up)
- title_t17.sstate (title screen, our build; menu presses need ~180 frames apart), prebattle_t17.sstate (just
  before the first battle), teammenu_t22.sstate (battle team menu), title_original / prebattle_original /
  teammenu_original (original disc), user_battle_stuck.sav (user's DuckStation save in the first battle).
- States hold the code block of the disc they were made with: test new code from power-on, or load the new block
  into memory (drive.lua `load`). Older capture folders were deleted (results are in these notes / progress).
