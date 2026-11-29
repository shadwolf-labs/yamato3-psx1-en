"""The game's font: DATA03.DAT = 12x12-pixel 4-bit glyphs, 72 bytes each (ink 14/11, shadow 2), the same glyphs in
the same order as Saraba's chapter fonts (one font here, 995 glyphs). Text codes are glyph number x 18 (pixels at
font + code*4). The character table script/chars.json (from Saraba) is keyed by glyph content (key())."""
import hashlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

_data = None
COMMON = 995      # glyphs in the one font (Saraba: 769 shared by its 22 chapter fonts)


def data():
    global _data
    if _data is None:
        _data = open(os.path.join(paths.DISCDIR, "D", "DATA03.DAT"), "rb").read()
    return _data


def font_of(filename):
    return 0


def count(k=0):
    return len(data()) // 72


def glyph(k, g):
    o = g * 72
    return data()[o:o + 72] if o + 72 <= len(data()) else None


def key(k, g):
    """Content key of a glyph (the character table is keyed by this, so equal pictures share one entry)."""
    b = glyph(k, g)
    return hashlib.sha1(b).hexdigest()[:12] if b else None


def pixels(k, g):
    b = glyph(k, g)
    return [[(b[y * 6 + x // 2] >> ((x & 1) * 4)) & 15 for x in range(12)] for y in range(12)]
