"""Turn English text into the game's 12-byte character records (NOTES.md "Text"), one letter per record, placed
proportionally with the widths from tools/fonts/enfont.json (tools/enfont.py).

Text: "{x=N}" = put the next letter at x = N, "/" = new line, "▼" at the start of a line = wait for a button before it (as in work/script_ja.txt).
Spaces get no record (x just moves on). An empty line gets one blank record (glyph 0) so its line is kept.

  records(text) -> bytes (ends with FFFF 0000)          width(line) -> pixels
  python -X utf8 -I tools/entext.py "TEXT"              prints records and line widths
"""
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = json.load(open(os.path.join(HERE, "fonts", "enfont.json"), encoding="utf8"))
PAL = 0x3820
LINE = 12
BOX_W = 196        # usable width of the dialogue box (measured: text up to ~200 px stays inside)


TAG = re.compile(r"\{x=(\d+)\}")   # {x=N}: the next letter goes at x = N (keeps gaps the game fills with numbers)


def width(line):
    if TAG.search(line):
        return max(int(m.group(1)) for m in TAG.finditer(line)) + width(TAG.split(line)[-1])
    w = 0
    for c in line:
        w += FONT["space"] if c == " " else FONT["letters"][c]["width"]
    return w


def layout(text):
    """[(flags, glyph, x, y)]"""
    out = []
    for n, line in enumerate(text.split("/")):
        flag = 0x10 if n else 0
        if line.startswith("▼"):
            flag, line = 0x30, line[1:]
        x, y, first = 0, n * LINE, True
        parts = TAG.split(line)          # text, x, text, x, text ...
        for i, part in enumerate(parts):
          if i % 2:
            x = int(part)
            continue
          for c in part:
            if c == " ":
                x += FONT["space"]
                continue
            e = FONT["letters"][c]
            out.append((flag if first else 0, e["glyph"], x, y))
            first = False
            x += e["width"]
        if first:
            out.append((flag, 0, 0, y))
    return out


def records(text):
    b = bytearray()
    for fl, g, x, y in layout(text):
        b += struct.pack("<HHhhBBH", fl, g * 18, x, y, 0, 0, PAL)
    return bytes(b + b"\xff\xff\x00\x00")


if __name__ == "__main__":
    t = sys.argv[1]
    for line in t.split("/"):
        print(width(line.lstrip("▼")), "px", line)
    print(len(layout(t)), "records,", len(records(t)), "bytes")
