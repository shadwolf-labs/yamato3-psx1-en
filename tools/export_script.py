"""Write script/Yamato3_script.xlsx (not in git: holds the game's Japanese text).
  python -X utf8 tools/export_script.py          (needs openpyxl, so no -I)

Sheets:
- Script: every message (work/script_ja.txt from tools/dumpscript.py): file, offset, Japanese, English
  (empty until translated), where the same text first appears. "/" = new line, "▼" = wait for a button.
- Movies: English subtitles reused from the Iscandar translation (script/movies.json; 44 of the 45
  movies are identical to Iscandar's).
- Gallery: the movie gallery's Iscandar scenes (DATA05, Shift-JIS text) with the English used (tools/gallery.py).
- Battle voices: subtitles of the battle voice clips (script/voices_v.json, times in seconds).
- Pictures: text redrawn in pictures (title, menus, battle interface, captions, credits), from the tools' tables.
English sources: DATA0Z / DATA0Y = script/en (tools/insert.py load_tsv); DATA00 = tools/menutext.english()
(Saraba's wording for shared texts, script/en/DATA00.txt for the rest; "|" = part break in a label).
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
    import insert
    import menutext
    tr = insert.load_tsv()
    en00 = menutext.english()
    first = {}
    n = done = 0
    for line in open(os.path.join(paths.ROOT, "work", "script_ja.txt"), encoding="utf8"):
        f, off, t = line.rstrip("\n").split("\t", 2)
        n += 1
        ref = f"{f} {off}"
        same = first.setdefault(t, ref)
        en = en00.get(t, "") if f == "DATA00.DAT" else tr.get((f, int(off, 16)), ("",))[0]
        done += bool(en)
        ws.append([n, f, off, where(f), t, en, "" if same == ref else same])
        for c in (5, 6):
            ws.cell(ws.max_row, c).alignment = Alignment(wrap_text=True)
    ws = sheet(wb, "Movies", ["Movie", "Start", "End", "English (from Iscandar, checked by ear there)"], [10, 10, 10, 80])
    subs = json.load(open(os.path.join(paths.ROOT, "script", "movies.json"), encoding="utf8"))
    for name, lines in subs.items():
        if isinstance(lines, list):
            for row in lines:
                if isinstance(row, list) and len(row) >= 3:
                    ws.append([name, str(row[0]), str(row[1]), str(row[2])])
    import gallery
    gen = gallery.load_en()
    ws = sheet(wb, "Gallery", ["#", "Offset", "Japanese (DATA05)", "English (Iscandar's translation)"], [6, 10, 60, 60])
    for k, line in enumerate(open(os.path.join(paths.ROOT, "work", "sjis_ja.txt"), encoding="utf8"), 1):
        f, off, t = line.rstrip("\n").split("\t", 2)
        ws.append([k, off, t, gen.get(int(off, 16), "")])
        for c in (3, 4):
            ws.cell(ws.max_row, c).alignment = Alignment(wrap_text=True)
    ws = sheet(wb, "Battle voices", ["Clip", "Start", "End", "English subtitle"], [10, 8, 8, 80])
    vs = json.load(open(os.path.join(paths.ROOT, "script", "voices_v.json"), encoding="utf8"))
    for clip in sorted((k for k in vs if not k.startswith("_")), key=lambda k: int(k.split(":")[1])):
        for row in vs[clip] or [["", "", "(no speech)"]]:
            ws.append([clip, str(row[0]), str(row[1]), row[2]])
    ws = sheet(wb, "Pictures", ["Where", "English"], [40, 80])
    for where_, text in pictures():
        ws.append([where_, text])
    wb.save(OUT)
    print(OUT, n, "messages,", done, "with English")


def pictures():
    """(where, English) of every picture text we redraw, read from the tools' own tables"""
    import title3, pictures3, gallerymenu, banners, uisheet, mapname, savesheet, resultsheet, gallerycaps, endcards
    out = [("Title logo", "SPACE BATTLESHIP YAMATO / " + title3.TEXT)]
    out += [("Title subtitle", t[0]) for t in title3.SUBTITLES]
    out += [("Title menu", m if isinstance(m, str) else m[0]) for m in getattr(title3, "MENU", [])]
    out += [("Jura title", pictures3.JURA_TITLE[3]), ("NEW GAME notice", " / ".join(pictures3.NOTICE[1])),
            ("Siren Planet card", pictures3.PLANET[1] + " / " + pictures3.PLANET[2])]
    out += [("Gallery menu", t) for t in gallerymenu.TITLES]
    out += [("MISSION banner", t) for t in banners.TEXT]
    out += [("Battle team wheel", " ".join(c for _, c in uisheet.WHEEL)), ("Battle button", uisheet.BUTTON),
            ("Crew pop-up", "Analyzer")] + [("Battle interface", t) for _, t in uisheet.WORDS]
    out += [("Star map title", mapname.TEXT), ("Results screen", resultsheet.TEXT),
            ("Save screen", "Game Title / Save Data / Format")]
    out += [("Save screen game names", " / ".join(n[3])) for n in savesheet.NAMES]
    out += [("Gallery prologue card", ln[4]) for ln in gallerycaps.PRO_LINES]
    out += [("Gallery caption (Iscandar's)", e["text"].replace("\n", " / ")) for e in
            json.load(open(gallerycaps.TABLE)) if not e["text"].startswith("=")]
    out += [("Jura ending", " / ".join(c[6])) for c in endcards.CARDS] + [("Jura ending", " / ".join(endcards.PROD_TEXT))]
    return out


if __name__ == "__main__":
    main()
