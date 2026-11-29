# Decisions taken without the user

Decisions made while working unattended, each with how to reverse it. Decisions the user made are in docs/PLAN.md.

| Date | Decision | Why | How to reverse |
|---|---|---|---|
| 2026-11-28 | Tools copied from Saraba (Game 2), not Iscandar, as the base | same engine (file table, 12-byte text records, font, scene blocks, voice banks) | copy from ..\tools instead |
| 2026-11-28 | Own git repo in Game 3 (branch main), like Game 2 | separate project and release repo | delete Game 3\.git |
| 2026-11-28 | Emulators, BIOS, ffmpeg, Ghidra, Whisper used from the shared installs (tools/paths.py) | same as Iscandar/Saraba | set YM_EXT |
| 2026-11-28 | PCSX-Redux runs use the US BIOS (SCPH1001) | Redux hangs with SCPH1000 | --bios option of tools/redux.py |
| 2026-11-28 | Dummy directory entries (LBA 0) are not extracted | they point at the start of the disc, not at real files | tools/disc.py extract (lba == 0 check) |
