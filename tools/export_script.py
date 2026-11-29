"""Write script/Yamato3_script.xlsx (not in git: holds the game's Japanese text).
  python -X utf8 tools/export_script.py          (needs openpyxl, so no -I)

Sheets:
- Script: every message (work/script_ja.txt from tools/dumpscript.py): file, offset, Japanese, English
  (empty until translated), where the same text first appears. "/" = new line, "▼" = wait for a button.
- Movies: English subtitles reused from the Iscandar translation (script/movies_iscandar.json; 44 of the 45
  movies are identical to Iscandar's).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

OUT = os.path.join(paths.ROOT, "script", "Yamato3_script.xlsx")
NOTEXT_BANKS = ["Z", "NA", "Y"]  # voice banks whose speech has no on-screen text (see NOTES.md)


def sheet(wb, title, head, widths):
    ws = wb.create_sheet(title)
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDDDDD")
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = "A2"
    return ws


def where(f):
    return {"DATA00.DAT": "menus, battle, system, save, movie gallery", "DATA0Y.DAT": "battle/warp callouts",
            "DATA0Z.DAT": "Eternal Jura story"}.get(f, "")


def main():
    wb = Workbook()
    wb.remove(wb.active)
    ws = sheet(wb, "Script", ["#", "File", "Offset", "Used for", "Japanese", "English", "Same text first at"],
               [6, 12, 10, 22, 60, 60, 22])
    first = {}
    n = 0
    for line in open(os.path.join(paths.ROOT, "work", "script_ja.txt"), encoding="utf8"):
        f, off, t = line.rstrip("\n").split("\t", 2)
        n += 1
        ref = f"{f} {off}"
        same = first.setdefault(t, ref)
        ws.append([n, f, off, where(f), t, "", "" if same == ref else same])
        ws.cell(ws.max_row, 5).alignment = Alignment(wrap_text=True)
    ws = sheet(wb, "Movies", ["Movie", "Start", "End", "English (from Iscandar, checked by ear there)"], [10, 10, 10, 80])
    subs = json.load(open(os.path.join(paths.ROOT, "script", "movies_iscandar.json"), encoding="utf8"))
    for name, lines in subs.items():
        if isinstance(lines, list):
            for row in lines:
                if isinstance(row, list) and len(row) >= 3:
                    ws.append([name, str(row[0]), str(row[1]), str(row[2])])
    wb.save(OUT)
    print(OUT, n, "messages")


if __name__ == "__main__":
    main()
