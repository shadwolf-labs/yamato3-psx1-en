# Note for the Iscandar project: three place captions missing from tools/captions.py

Found by Game 3 (its movie gallery replays Iscandar's scenes with the same pictures). Iscandar's caption finder
(tools/capfind.py) only looks below row 224 of each 8-bit picture; these three boxes sit higher, so they were
never listed and are probably still Japanese on screen. Same style as the STRIPS captions: box index 16, letters
15 or 0 (0 if the box holds any 0), greys 4/8/12.

| Japanese | English used in Game 3 | Iscandar DATA11 picture list (sector) | image x | box rows | box cols |
|---|---|---|---|---|---|
| 士官学校 | Officer Academy | 841 | 640 (244 x 224) | 36-55 | 160-235 |
| 同・地球艦隊司令部 | Earth Fleet Command | 841 | 640 | 60-79 | 72-227 |
| 同・144日後 / 銀河系・オリオン | 144 days later / Milky Way, Orion | 4495 | 576 (248 x 248) | 200-227 | 152-247 |

- The first two are shown together (Game 3 saw them on screen in the Kodai/Shima corridor scene outside the meeting
  room): render both at one size, the smaller fit (Officer Academy's box is only 76 px wide).
- 同 ("same place / same voyage") dropped as in Iscandar's own "32 days later", "Mars Observation Base".
- Game 3 code: tools/gallerycaps.py (EXTRA, render_multi = captions.render_line for two-line strips).
- Search that found them: whole-picture scan for a box of index 16 with letters 15/0 where every pixel <= 16.
