# Eiyuu no Kiseki (Yamato fan disc) PSX translation - project guide

English fan translation of the Japanese PlayStation game *Uchuu Senkan Yamato - Eiyuu no Kiseki* (SLPS-02952,
Bandai 2000), English title **Space Battleship Yamato: The Tracks of Heroes**. Translation only, not a port: it
stays a PlayStation game, released as an xdelta patch. Done the same way as the finished Iscandar translation in
the parent folder (`..\CLAUDE.md`, `..\NOTES.md`, `..\docs\`) and the Saraba translation in `..\Game 2` (same
engine as this game: its tools are the base here). Do NOT modify either project; copy what we need.

## The user
- Not a programmer. Plain English, no jargon unless explained. Short reports; say clearly what you need from them.
- Decisions: give the options, what each means for the game, and a recommendation with reasons.
- Never claim something works without proof: check in the emulator (screenshots, recordings, memory checks),
  say how it was checked, and what is confirmed vs assumed.
- Ask before deleting or discarding anything, except: once a new test disc is confirmed good, delete the older
  test discs (test_*/) it replaces.

## Ground rules
- Never modify the original .bin/.cue (in this folder). Every test disc is a new copy.
- Only translation-related changes to the game.
- Must work on a real PlayStation and at different CD speeds: no emulator-only tricks; respect timing and memory
  limits.
- Wording: follow the Star Blazers dub where a scene matches it. Dessler stays Dessler; "Cosmo DNA"; countdown
  captions "Only N days remain"; Japanese names; the Iscandar glossary (..\docs\PLAN.md, ..\docs\DECISIONS.md)
  and Saraba's (..\Game 2\docs\PLAN.md) for everything shared. Ask about other recurring names. Decisions:
  docs/PLAN.md.
- Text typing speed: Iscandar's pace (2 frames per letter), as Saraba was set to.
- Title: "The Tracks of Heroes" in the title graphic; "Translation by shadwolf-labs" on the title screen.
- Subtitle all voiced speech (movies and in-game voice), not song lyrics, no title card for theme songs. If our
  text overlaps the game's own captions, put a black box behind ours rather than moving it.
- Whole script in script/Yamato3_script.xlsx (Japanese, English, where it's used) - not in git (holds game text).
- Git: user shadwolf-labs, email 344594856+shadwolf-labs@users.noreply.github.com. Commit after each working step.
  Disc files and anything extracted from them (work/, captures/, test discs, states) stay out of git.
- Release: xdelta patch against the Redump .bin, public repo github.com/shadwolf-labs/yamato3-psx1-en, README with
  title-screen screenshots, v1.0 - only when the user says the game is done.
- Reviews: at most two scenes at a time; a whole group's pending changes reviewed together; scene jumps or save
  states (test builds only) for each scene; cutscenes first, then gameplay dialogue; log feedback in REVIEW_LOG.md.

## Every task
- At the end of every task, update docs/progress.md (finished, learned, didn't work, next step) without being asked.
- Working unattended: don't stop to ask. Take the option most consistent with docs/PLAN.md and the user's
  decisions, log it in docs/DECISIONS.md with how to reverse it, note anything only the user can decide in
  docs/progress.md, and move on.

## Folder layout
- `NOTES.md` - technical findings (formats, addresses, how things work). Read first.
- `docs/PLAN.md` phases and open decisions; `docs/progress.md`; `docs/DECISIONS.md`; `REVIEW_LOG.md`.
- `tools/` - our tools (Python 3 + Lua), copied from Saraba (Game 2) and adapted. `tools/paths.py`: emulators etc.
  (shared from ..\..\Space Griffon\tools\ext) and the disc. `tools/redux.py` + `tools/redux/` scripted
  PCSX-Redux runs; `tools/ds_run.ps1` DuckStation runs. Many copied tools still hold Saraba addresses/formats:
  check before use. Adapted/new here: paths, disc, build_disc, msgscan, sjisscan, fonts, dumpscript, export_script,
  insert (main build), data00, gallery, iscmatch, enfont, entext, progpatch, moviesubs, title3, match, vrmfind.
  Saraba/Iscandar-only tools were removed (they stay in those projects).
- `script/` - character table (chars.json), Iscandar movie subtitles (movies_iscandar.json), translation.
- Not in git: `work/disc` (all disc files), `work/audio`, `captures/` (screenshots, dumps, save states), test discs.
- Run Python as `python -X utf8 -I tools/X.py` (Japanese output); tools that use Pillow/openpyxl run without -I.
  Redux needs `--bios us` (JP BIOS hangs in Redux).
