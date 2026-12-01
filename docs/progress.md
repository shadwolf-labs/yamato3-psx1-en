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

## 2026-11-28 - Phase 1 (disc rebuild) and phase 3 (first English text) - done

**Finished**
- Disc rebuild: identical to the original (same md5); moved files are found by the game (checked in Redux).
- English letters in the game's font (same style as Saraba, which the user approved there), the page-spacing
  program fix found again in this program, insertion tool adapted, typing at Iscandar's pace.
- First English: the Jura prologue (block 0, 6 messages) on test_a1, played in Redux from a cold boot:
  narration box and portrait box both fine, later pages spaced correctly, typing measured at 2 frames per letter.
- User decision: reference library sketches stay as they are.

**Learned**
- The Jura chapter has its own title screen (menu already English) and a Japanese intro caption picture.
- The two box widths: 196 px with a portrait, 250 px without; 4 lines per page.

**Didn't work**: first English draft of two pages was 5 lines long (the tool flagged it); shortened.

**Next step**: phase 5 (jumps to each Jura scene and movie for review) and phase 4 (rest of the Jura story,
menus); then the first review: Jura prologue.

## 2026-11-28/29 - Overnight (working unattended)

**Finished**
- Whole Jura story translated (234 messages); every page fits (tool checks lines per page and page counts).
  Played in Redux from NEW GAME through scene 11 (just before the first battle): all English, no glitches.
- Review jumps: test discs can open any Jura scene pair (insert.py NAME --start N).
- DATA00 (menus, battle commands, ships, crew, items, damage, rewards, save screens, movie titles): 639 texts
  translated; 1,218 of 1,315 messages inserted (pointer rules found); checked on the memory-card screen.
- Big discovery: the movie gallery replays ISCANDAR'S STORY SCENES with their own text (1,684 messages). 1,677
  match Iscandar's Japanese exactly, so your approved Iscandar English is reused, drawn exactly the Iscandar way.
  Checked: the first gallery scene (Battle of Pluto) plays fully in English.
- Movie subtitle code ported (hooks found); not yet checked on screen.

**Learned**
- This game draws two kinds of text: its own 12-px font (Jura, menus) and the console's kanji font (gallery).
- The gallery menu itself and several screens are pictures (to translate as pictures).

**Didn't work**
- Our 12-px letters in gallery scenes (wrong font copy there) -> switched to Iscandar's method.
- One pointer search picked a false match outside its piece and corrupted data; fixed with a stricter rule.

**Open / next**
- 97 DATA00 messages without a unique pointer (item and weapon lists): trace in the emulator.
- 9 gallery messages without room; 7 gallery lines differing from Iscandar's Japanese (need English).
- Check movie subtitles on screen; battle screens (first battle after scene 11); DATA0Y callouts (20).
- Pictures: title logo + "The Tracks of Heroes", menus, gallery menu, Jura intro caption; save titles.
- Disk space: 28 GB free; keep few test discs.

## 2026-11-29 - Overnight, part 2

**Finished**
- Movie gallery fully English: all 1,684 Iscandar-scene messages (your approved Iscandar English), checked in Redux.
- Movie subtitles checked on screen (C22: lines appear on time, Iscandar style).
- DATA0Y battle/warp/mining callouts (20) translated and inserted.
- Title logo: "The Tracks of Heroes" replaces 英雄の軌跡 (checked on screen).
- First review disc: test_review1/Yamato3_review1.cue (cold boot checked: title, Jura title, intro, narration).

**Didn't work / open**
- Title subtitle lines and the four menu buttons: still Japanese (slice layout to decode); credit line not yet.
- Gallery menu, "make save data" header, Jura intro caption, reference library title: pictures, not done.
- 97 DATA00 item/weapon list texts still Japanese (no unique pointer).
- First battle not yet seen in English (play-through reached scene 11; the run was stopped).
- Save-file titles (Shift-JIS headers) not translated yet.

**Needs the user**
- Review 1: test_review1 - main title (logo wording/size), then Jura chapter NEW GAME: scenes 0 and 1
  (Jura's prologue and Kodai's dream of his brother). Also confirm the names Mela and "the Siren Planet".

**Next step**: title subtitle lines, menu buttons and credit; first battle; remaining DATA00 lists; other pictures.

## 2026-11-29 - Clean-up and title screen

**Finished**
- Clean-up (user request): old screenshots/states/test files (~160 MB) and 23 Iscandar/Saraba-only tools and test
  plans removed. Found 43 GB in another Claude session's scratch folder (Destruction Derby project): not ours,
  left for the user.
- Title screen fully English (checked on screen): logo, "Eternal Jura" / "Iscandar Movie Collection",
  Movies / Library / Make Save Data / Eternal Jura buttons, "Translation by shadwolf-labs" top left.
- Save title in English (same length; not yet seen on a memory card screen).
- Gallery menu: sheet, atlas and sprite table found (NOTES.md); not redrawn yet.

**Next step**: gallery menu atlas; first battle screens; remaining DATA00 lists; Jura intro caption picture.
- Gallery menu list + "Choose a title." in English (tools/gallerymenu.py, checked on screen). Header (映像集 and
  the Iscandar subtitle line) still Japanese. Current test disc: test_t4 (review 1 uses it).
- Gallery list in full titles (user asked for half-size letters): new 6-pixel hand-drawn font, every title in its
  own space; checked on screen (scrolled the whole list, picked a title: its movie plays). Disc test_t5 (review 1
  now uses it; test_t4 to delete once the battle play-through that uses it ends).

## 2026-11-29 - Review 1 feedback
**Finished**
- Review 1 logged: title screen and gallery list approved (small letters liked).
- "Chariot to Valhalla": "Bonus" plays its scene directly (checked), so that list entry seems never shown.
- Eternal Jura title subtitle, NEW GAME notice and the Siren Planet card in English (tools/pictures3.py), all checked
  on screen in Redux. Surveyed all 109 DATA0V pictures: the planet card is the only story picture with Japanese.
- Test discs: test_t6 (review), test_t6p (NEW GAME jumps to the planet card); t4/t5 deleted.

**Learned**
- Caption sheets use their own small palettes: measure on screen before choosing colours (two wrong tries here).
- Battle play-through on t4 froze in Redux at the first battle's start (02:22) - to look at next.
- Once, the first t6 build booted to the opening movie instead of the title; a rebuild and three part-builds all
  reached the title. Not reproduced; watch for it.

**Next step**: user review 2; first battle (why the play-through stopped); remaining DATA00 lists; "make save data"
screen (ゲームタイトル header and a Japanese memory-card message seen there).
- Title: "SPACE BATTLESHIP YAMATO" line added above "The Tracks of Heroes" (user request), checked on screen. test_t7
  replaces t6 (t6 still open in DuckStation, delete when closed).
- User asked about subtitles for battle voices (V_STR): Saraba did it (tools/voicesubs.py, 562 of 584 clips) -
  proposed the same here; waiting for the go-ahead.

## 2026-11-29 - First-battle freeze found and fixed; logo fixes
- Logo: S of SPACE was cut: the logo area starts at x 68 (x 64-67 belong to another picture). Fixed (t10).
- Story's first battle froze (t4..t10) but the original disc gets in: two text passes disagreed. DATA00 piece
  $122800 holds 10 references to DATA0Y callout pieces; the DATA00 pass moved (copied) it before the DATA0Y pass
  updated those references, so the copy kept old ones. DATA0Y pass now runs first; with an original-disc state
  just before the battle, t11 gets in (Redux). Full check from boot on t11 running (also for voice subtitles).
- Learned: --start jump discs skip battles (battles follow story position, not scene blocks).
- Battle screens still show Japanese (班 names, 第一主砲 ...): next after the voice-subtitle check.
- Second cause of the battle freeze: our code block took the top 64 KB of the game heap, which the first battle
  fills completely (original-disc memory snapshot). Block moved above the program's variables ($801EEC00, unused
  in all 10 snapshots incl. movies, library, battles); heap whole again. Also a text pass order fix (above).
  test_t12 boots; full run into the battle running.

## 2026-11-29 - First battle reached (test_t13)
**Finished**
- Third cause of the first-battle freeze found and fixed: the build "repointed" coincidental words in battle piece
  $122800 (command menu messages with two candidate pointers), overwriting battle data. Found by save-state tests
  with versions of the piece on test discs (original program + our data: fine; our code: fine; size: fine; message
  pointers: frozen). New strict pointer rule (data00.resolve_all); 78 messages left Japanese until traced.
- test_t13 played from power-on into the first battle (Redux, captures/b13): MISSION map and team menu appear.
  test_t12 deleted.
- User passed on lessons from games 1-2 (saved in memory): hidden battle text missed by scans; Saraba's glyph
  log (tools glyphlog.lua / glyphcheck.py in Game 2) found ~900 extra battle/menu texts.

**Learned**
- Redux: our save state remembers file positions on the disc it was made with; test disc variants must keep the
  same layout (patch sectors in place) when testing from a state.
- Game 3 glyph routine is probably $80112728 (match of Saraba's $801121AC; to confirm).

**Not yet seen**: battle voice subtitles (no voice played in the captured battle screens).

**Next step**: port glyphlog/glyphcheck; play the first battle (commands, crew moves, enemy lists, map info),
log every drawn character, trace the Japanese ones (incl. the 78 unresolved); battle pictures (team menu 航行班
etc., あと10マス box, MISSION banner); review 2 with the user on t13.

## 2026-11-29 - Review 2 feedback (t13) -> test_t14
- Approved: Eternal Jura title subtitle, Siren Planet card (caption appears by itself).
- Title: "Eternal Jura &" over "Iscandar Movie Collection", same size; text colour white (152 -> 248 brightness).
  Checked in Redux on test_t14 (title, Jura title, notice, scene 0 text boxes).
- Mistake caught: first t14 palette patch was 2 bytes too long -> black screen after the BANDAI logo; fixed with
  a length check.
- Next: battle menus the Saraba way (tools msgtables/pairfont/menutext from Game 2), glyph log, MISSION banners.

## 2026-11-29 - Battle menus the Saraba way (test_t16)
**Finished**
- Ported Saraba's method: tools/msgtables.py (82 tables cover all 1,453 DATA00 messages - nothing hidden),
  tools/menutext.py (in-place rewrite, two letters per slot, 628 letter-pair cells), tools/pairfont.py; English
  from Saraba for the 503 shared texts, ours for the other 136. The old pointer-guessing DATA00 pass is gone, so
  the 78 messages left Japanese before are English now. MISSION banner and interface pictures (wheel B N T C O,
  Boost, Ota, title words, Save/Load) from Saraba (tools/banners.py, tools/uisheet.py).
- Glyph routine confirmed: $80112728. Glyph log ported (drive.lua `uniq`).
- Checked in Redux: test_t16 from power-on into the first battle (captures/b16), then a menu tour with the glyph
  log from the checkpoint before the battle (captures/g16b): 0 non-English characters drawn. Seen in English:
  MISSION banner, Nav/Course/Warp/Crew, Tech/Fix/Make/Crew with Yamato/Fighters, Others/Boost/Wait/Crew,
  crew panels (Shima, Ota, Tokugawa, Sado, Analyzer), "Left 10 hexes", Requirements, mission panel
  ("Title: Destroy the Enemy Fleet / Goal: ..."), Data panel (Yamato / Yamato Crew).
- Battle voice subtitles seen on screen ("Output up 20 percent", "We can warp now", "Take this!").
- test_t14, test_t15 deleted (replaced by test_t16).

**Learned**
- The interface sheet (DATA00 sector 33) is loaded at power-on and stays in video memory: checks of picture
  changes need a run from power-on (a state from an older disc shows the old pictures).

**For the user**: battle voice subtitles are at the top (as in Saraba); when the team menu is open they cross
its tab row ("It's reckless, but no choice." over Others/Boost). Options: keep, dark strip behind, or lower.

**Not yet seen**: comms orders, crew move confirmation, fighter launch, production, enemy lists, map info
panels, save/load screens, later battles.
**Next**: review with the user; then the remaining battle screens and the make-save-data screen.

## 2026-11-29 - Battle voice subtitles moved (test_t17)
- User compared mockups (top / middle / small bottom-left) and chose small bottom-left, 8 px font, outline only;
  Game 2 asked to raise it 12 px (clears its Comms bar) - user approved there.
- Built: tools/smallfont.py (+ fonts/small8.bin), new drawing code in tools/voicesubs.py (own clock, BRENDER).
- Checked in Redux: from the pre-battle checkpoint with the new code loaded, the battle voice lines show bottom-left
  (ink x 8, bottom y 181); 3-line texts checked with a test-only text swap. test_t17 runs from power-on into the
  battle (captures/b17). test_t16 deleted.
- Hand-over for Game 2: docs/handoff_game2_battle_subs.md (user passes the prompt).
- Next: the remaining battle screens, save/load screens, review 2 on test_t17.

## 2026-11-29 - Rest of the first battle's screens (test_t18)
- Toured every team from a team-menu checkpoint (tools/redux/plans/tour.lua; captures/tour/*_sheet.png) with the
  glyph log: Battle (Fire Guns list Main 1-3 / Sub 1-2 / All Guns, W-M Gun), Nav (Course, Warp, Crew -> transfer
  to Emergency Helm with its picture and "Yamato turn speed up."), Tech (Fix -> Pick Repair screen "46cm Shock
  Gun x3", Dmg/Cond; Make list Depth Charges / Multi-Warhead Torp. / Long-Range Missile / Repair Unit Alpha /
  W-M Energy Pack), Comms (Comms, Star Map), Others (Boost, Wait -> "All hands, stand by for a day."). All
  English; the only non-English glyph drawn was the game's full-width % in "Dmg: 0%" (fine).
- Found and fixed: the Star Map's place name is part of the map picture (DATA00 $87F854): サイレンの星 ->
  "Siren Planet" (tools/mapname.py), checked on screen (captures/tour/m18_z.png).
- Seen in video memory but not on screen yet (pictures, also still Japanese in Saraba): allied ship-type pieces
  (アンドロメダ, 高速輸送空母, 主力戦艦, 巡洋艦... in interface image #2), 戦績 (results sheet), パトロール, 移. Their
  screens need allies / a won battle: next.
- Comms orders did nothing here (no allies in this battle). test_t17 deleted (replaced by test_t18).

## 2026-11-29 - Save / load / option screens (test_t19)
- Toured Make Save Data, Jura LOAD GAME and OPTION (glyph log clean): load screen ("Load", memory card slots,
  messages) and option screen (OPTION, DEFAULT, VIBRATION, VOICE / SCENARIO, ANIMATION, OK) already English.
- Fixed: the save screen's picture sheet (DATA00 $B297E4; tools/savesheet.py): ゲームタイトル -> "Game Title"
  (checked on screen, captures/tour/sd19_z.png), セーブデータ -> "Save Data", フォーマット -> "Format", and the
  names of the other two games shown for their saves ("Farewell to Space Battleship Yamato / Soldiers of Love",
  "Space Battleship Yamato / The Faraway Planet Iscandar"). The last four need a memory card holding saves:
  not seen on screen yet (Redux runs have no card).
- test_t18 deleted (replaced by test_t19).

## 2026-11-29 - Leftover pictures traced (test_t20)
- Traced every leftover Japanese picture piece to the screens that use it (NOTES "Leftover Japanese pictures").
  Only 戦績 is used (battle results screen header) -> "RESULTS" (tools/resultsheet.py; preview checked, the
  screen itself needs a won battle: not seen yet). Ship types, パトロール, 読, 込: no screen uses them.
- Game 2 ported the small battle subtitles and confirmed the same measurements; its "FONT:" text-replacement
  warning does not apply here (labels FONT and BFONT assemble to different addresses).
- test_t20 runs into the battle (Redux, from the pre-battle checkpoint). test_t19 deleted.

## 2026-11-29 - Small subtitle font: round "o" (test_t21)
- Game 2 reported "o" and "a" looked alike at 8 px; "o" redrawn round (tools/smallfont.py FIX), checked on screen
  in a battle (captures/s21_zoom.png). test_t20 deleted. Game 2 copies the new small8.bin.
- Sent (via the user) a note asking Game 2 whether it has translated the shared sheet's ship-type names,
  パトロール, 読/込; Game 3 will mirror its wording (unused here).

## 2026-11-29 - Results screen: not reached by auto-play
- Tried to reach the battle results screen (RESULTS header): firing from the team menu only aims (enemies out of
  range); winning needs real play over many turns (Game 2 also found auto-play cannot win a battle). The results
  piece is DATA00 {0, 1763, 48} in a small DATA00 list at $60C (with {0,160,11} and the scene block {0,1578,24});
  the code reading that list was not found by a constant search (indexed access). Not pursued further.
- Suggestion to the user: look at the results screen when playing the first battle during review.

## 2026-11-29 - Analyzer picture; battle controls worked out (test_t22)
- User found アナライザー still Japanese in the Others crew pop-up: Saraba had fixed the same picture (commit
  3930d2f); ported (tools/uisheet.py analyzer()), checked on screen after a power-on run of test_t22
  (captures/tour/an22_crew.png). Also ported Saraba's seedless table search (msgtables.seeds): no new texts here.
- Note: the build reads Saraba's script/data00_en.json live, so its later wording changes reach Game 3 builds.
- User suspected a broken menu ("only Main 1"): checked on the ORIGINAL disc - same single 第一主砲 hint box, same
  behaviour. Battle controls seen: course mode Left/Right turns the arrow, Circle launches ("Yamato, launch!"), the
  ship sails to the blue hex in real time and the guns fire by themselves; on the battle map the cursor + Circle
  fires at an enemy in range, Circle with the cursor on the Yamato brings back the team wheel (original disc).
- test_t22 is the newest; test_t21 deleted after the user finished with it.

## 2026-11-29 - "Yamato won't move" (user, playing test_t21)
- User: after a course the Yamato turns but never moves, even after waiting a day. Suspected the menu change.
- Checked in Redux with identical presses (course, arrow right, Circle, watch 40 s): test_t22, test_t22 built
  without the DATA00 menu change (YM_SKIP=D00), and the ORIGINAL disc - all three behave the same: "launch",
  the ship turns, a blue hex appears ahead, the ship stays put. So not caused by the translation.
- My earlier claims that the ship "moved" were wrong (it only turned); how movement really works is unknown.
  Also wrong: F10 is fast-forward in this DuckStation (screenshot = F12).
- User: everything else approved; the results screen can't be reached ("the game is broken"). Logged as not
  reachable; the RESULTS picture stays as built (checked in the data only).

## 2026-11-29 - Scene caption cards (Game 2's find) - present here too
- Ported Game 2's caption scan (tools/capscan2.py, capsheet.py, capsheet2.py; one disc, all DATA files): 135
  candidates (DATA00 18, DATA05 50, DATA0Z 67); 44 rendered (captures/capr_0.png, capr_1.png).
- Jura ending (DATA0Z scene block 26, $889800): staff credit cards in an 8-bit picture strip: 声の出演 / 井上喜久子,
  原作・総設定・監修 / 松本零士, 制作 (captures/capr_kanji.png).
- Movie gallery (Iscandar scenes, DATA05): place/date captions still Japanese, seen on screen (captures/end22,
  "Play All" was entered by mistake): 西暦2199年8月21日 / 地球時間16時56分, 冥王星宙域 S-16エリア,
  地球防衛軍第32日本艦隊, 旗艦・M-21741式指揮戦艦「えいゆう」, 火星, 同・観測基地, 火星極冠付近. Wording differs from
  Iscandar's own captions (地球連合 / 司令戦艦225号), so Iscandar's English (../tools/captions.py) is the style guide,
  not a drop-in. DATA05 candidates are not located by capsheet2 (no story scene blocks there): to do.
- test_t22e (jump to Jura blocks 25-26) built for the ending; its run entered the gallery instead (menu path).
- Gallery captions done (tools/gallerycaps.py): 19 Iscandar captions found pixel-identical in DATA11 (by content)
  -> Iscandar's English pixels (hash-checked); prologue card (DATA11 sector 241, reworded) redrawn. Checked on
  screen in Play All (test_t23, captures/pa23_z.png, pa23_z2.png): prologue lines, Mars, Mars Observation Base.
  The later ones (Pluto base, Balan, Octopus...) are written the same way, not yet seen on screen.
- Jura ending credit cards and the "now on sale" advert in English (tools/endcards.py; pieces re-shared within
  their pictures). Checked on screen with jump disc test_t24e (--start 25; captures/end24_z.png).
- tools/capfind3.py: finds below-row-224 caption boxes in every picture list (gallery's DATA11 ones).
- Title-menu note for runs from captures/b17/title.sstate: menu presses need ~180 frames between them.
- test_t24 = everything (review disc); test_t24e = jump to the Jura ending; t22/t23 deleted.

## 2026-11-30 - Checks: voices, captions, memory, hardware, script
- 15 battle voice clips without subtitles: Whisper large-v2 / large-v3 (+ a pass with battle words as prompt).
  Subtitled 5: "Right behind us!", "Commence firing!", "Fire!", "Return fire!", "Ahead slow!". 8 are screams;
  V:11284, V:11062 unclear (no two passes agree) - left. Saraba has the same 13 clips empty (same recordings).
- Gallery: 3 more captions (whole-picture search). Long Play All recording on test_t25 (captures/pa25) running.
- Memory: least free heap in the three biggest translated scenes 214-371 KB (NOTES "Whole-game checks").
- Real-hardware review written up (NOTES). Script spreadsheet regenerated: 1,569 / 1,569 messages with English,
  plus Gallery, Battle voices and Pictures sheets.
- test_t26 = everything so far (replaces t24/t25 once checked).
- Scene pass: every Jura scene pair 2-25 played by jump disc in Redux (12 runs, --start 2,4,...,24, ~130
  presses each, glyph log): no hang, 0 non-English characters drawn, English on every box (captures/scenes,
  captures/scenes_overview.png). The jump discs were deleted after their runs.
- Gallery Play All recorded ~20 min of play on test_t26 (captures/pa26; the run hit its time limit): seen in English
  "7 days later", "Earth Command Medical Center", "Pluto", and the new "Earth Fleet Command" / "Officer Academy"
  (shown together; now one size, test_t27). Later captions (Balan, Octopus, Orion...) not reached: same method.
- test_t27 = everything (review disc); test_t24e = ending jump disc; t24-t26 deleted.
- User listened to the two unclear voice clips (V:11284, V:11062): a yell and a sneeze, no speech. All battle voice speech is now subtitled.
- Gallery Ending Credits subtitled in English (from the Iscandar project), checked on screen (test_t28). test_t27 deleted; test_t28 = review disc.
- Clean-up (user OK): captures 1.9 GB -> 254 MB (checkpoints kept in captures/keep); test_t6p deleted. Discs: test_t28 (review), test_r12 (scenes 12-13), test_t24e (ending).

## 2026-11-30 - Release 1.0 published (user: release as 1.0)
- Original checked against Redump disc 1911 (md5 f716bef3..., one track). tools/release.py: release build, xdelta
  3.7 MB, checked by applying; Delta Patcher 3.1.6 gives the identical disc (md5 3438376e...); the release disc
  boots to the English title and Jura story (Redux). Build made self-contained (script/en/data00_saraba.json,
  script/en/gallery_isc.json; identical output).
- https://github.com/shadwolf-labs/yamato3-psx1-en/releases/tag/v1.0 (public repo created; patch + README.txt;
  download md5 matches). README: no mention of unseen/untested parts or the unwinnable battle (user).
- work/release/check.bin/.cue = the released disc (for playing).
- Clean-up after 1.0 (user OK): test_t28, test_t24e, work/en and capture folders deleted (summary sheets and captures/keep kept). Discs: test_r12 (review), work/release/check.cue (released disc).
