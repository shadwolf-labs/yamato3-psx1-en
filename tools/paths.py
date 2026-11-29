"""Where the outside programs and the disc live (installs shared with Space Griffon, not copied)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUDE = os.path.abspath(os.path.join(ROOT, "..", ".."))           # ...\Downloads\claude
EXT = os.environ.get("YM_EXT", os.path.join(CLAUDE, "Space Griffon", "tools", "ext"))
REDUX = os.path.join(EXT, "pcsx-redux", "pcsx-redux.exe")
DUCKSTATION = os.path.join(EXT, "duckstation", "duckstation-qt-x64-ReleaseLTCG.exe")
BIOS_JP = os.path.join(EXT, "duckstation", "bios", "SCPH1000.BIN")   # Japanese BIOS v1.0
BIOS_US = os.path.join(EXT, "duckstation", "bios", "SCPH1001.BIN")
FFMPEG = os.path.join(EXT, "ffmpeg", "ffmpeg.exe")
FFPROBE = os.path.join(EXT, "ffmpeg", "ffprobe.exe")
GHIDRA = os.path.join(EXT, "ghidra_12.1.4_PUBLIC")
WHISPER = os.path.join(CLAUDE, "SubtitleEdit-Windows-x64")

NAME = "Uchuu Senkan Yamato - Eiyuu no Kiseki (Japan)"
ISCANDAR = os.path.abspath(os.path.join(ROOT, ".."))             # finished Iscandar project (read only)
DISCNO = 1                                                       # one disc (kept for tools copied from Game 2)


def cue(n=None):
    return os.path.join(ROOT, NAME + ".cue")


def binfile(n=None):
    return os.path.join(ROOT, NAME + ".bin")


def discdir(n=None):
    """Every file extracted from the disc (STR files as whole 2352-byte sectors)."""
    return os.path.join(ROOT, "work", "disc")


DISC = cue()
BIN = binfile()
DISCDIR = discdir()
CATALOG = os.path.join(ROOT, "work", "catalog.json")
