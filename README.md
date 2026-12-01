# Space Battleship Yamato: The Tracks of Heroes (PlayStation) — English Translation

An English fan translation of *Uchuu Senkan Yamato - Eiyuu no Kiseki* (宇宙戦艦ヤマト 英雄の軌跡, Bandai, 2000,
SLPS-02952) for the Sony PlayStation, by **shadwolf-labs**.

**Current version: 1.0** (30 November 2026). Download it from [Releases](../../releases/latest).

This fan disc holds two things: **Eternal Jura**, a new story chapter about Dessler's daughter Jura, played
with the battle system of *Farewell to Space Battleship Yamato: Soldiers of Love*; and the **Iscandar Movie
Collection**, which replays the story scenes and movies of *Space Battleship Yamato: The Faraway Planet
Iscandar*. It also has a reference library of production sketches and can make ready-made save data for
the two earlier games.

## Screenshots

![Title screen](screenshots/title.png)
![Eternal Jura](screenshots/jura_dialogue.png)

![Battle: weapon menu](screenshots/battle_menu.png)
![Battle voice subtitle](screenshots/battle_voice.png)

![Repair screen](screenshots/repair.png)
![Movie collection: scene caption](screenshots/gallery_caption.png)

![Ending staff credits in English](screenshots/staff_credits.png)

## Translated

- Title screen: "Space Battleship Yamato: The Tracks of Heroes", the menu, and "Translation by shadwolf-labs"
- **Eternal Jura**: all story dialogue, the title, the opening notice, the planet card, the warp and battle
  callouts, the ending credits and the closing "Now on Sale!!" screen
- Battle screens: the team wheel, every command menu, weapon lists, repairs, production, crew moves,
  star map, mission banner and panels, results header and every battle message
- Subtitles for the battle voices, drawn small in the lower left so they stay clear of the menus
- **Iscandar Movie Collection**: every story scene in English, the scene list, the place and date captions,
  English subtitles for the voiced movies, and the ending's staff credits (on a black box over the Japanese)
- Save, load and option screens, memory-card messages, and the "make save data" screen

The wording follows the English translations of the two earlier games, so names and terms match across all
three (Kodai, Okita, Gamilas, Dessler, Cosmo DNA ...). The production sketches in the reference library keep
their handwritten Japanese notes.

## Patching

Apply the patch to the Redump dump of the game:

| Your copy (Redump) | Patch |
|---|---|
| `Uchuu Senkan Yamato - Eiyuu no Kiseki (Japan).bin` | `Uchuu Senkan Yamato - Eiyuu no Kiseki (Japan) [English 1.0].xdelta` |

Apply it to the `.bin` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta
patcher, and keep your `.cue` next to the patched `.bin`. The patch refuses a file that is not the right dump.

| | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Before patching (Redump) | 739,878,048 | D2A476AC | f716bef3c3ff2dbf722d9a62bf2930ba | ca13a6c0cfda16405b5ae5c285d7d16fe724d04a |
| After patching | 739,878,048 | 7A09DEE2 | 3438376e1fa0cd823fcfdbdff3461997 | 3d9b520a98e0e11634bd8b6263cbd5a6ea1af258 |

The patch was tested with Delta Patcher 3.1.6. The patched game is meant to run on a real PlayStation; it
was tested in PCSX-Redux and DuckStation.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow,
NumPy). No game data is included in this repository. Put the Redump `.bin`/`.cue` in the project folder,
extract the disc files to `work/disc/` (`tools/disc.py`), run the text scans (`tools/msgscan.py`,
`tools/sjisscan.py`), then `python -X utf8 tools/insert.py NAME` writes `test_NAME/` and
`python -X utf8 -I tools/release.py VERSION` makes the patch. [`NOTES.md`](NOTES.md) describes the game's
formats and the techniques used.

## Credits

Translation and hacking: shadwolf-labs.
Fonts: DejaVu (see `tools/fonts/LICENSE_DEJAVU`) and Cabin Condensed (SIL Open Font License, `tools/fonts/LICENSE_CABIN_OFL.txt`).
*Uchuu Senkan Yamato* © Leiji Matsumoto / Tohokushinsha / Bandai Visual / Bandai 2000. This is an unofficial
fan project, not affiliated with the rights holders. Please own the original game.

## Version history

- **1.0** (2026-11-30): first release.
