"""Dump the Japanese script: work/script_ja.txt, one message per line:  FILE<TAB>OFFSET<TAB>TEXT
(/ = new line, ▼ = wait for a button, then new line). Uses work/messages.json (tools/msgscan.py) and the
character table script/chars.json (keyed by glyph content, tools/fonts.py). Prints counts per file.
  python -X utf8 -I tools/dumpscript.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, fonts


def text(recs, tab):
    s = ""
    for r in recs:
        if r[0] == 0x10:
            s += "/"
        elif r[0] == 0x30:
            s += "▼"
        s += tab.get(fonts.key(0, r[1]), "〓")
    return s


def main():
    tab = json.load(open(os.path.join(paths.ROOT, "script", "chars.json"), encoding="utf8"))
    m = json.load(open(os.path.join(paths.ROOT, "work", "messages.json")))
    out = open(os.path.join(paths.ROOT, "work", "script_ja.txt"), "w", encoding="utf8")
    seen = set()
    tot = [0, 0, 0, 0]
    unknown = 0
    for f in sorted(m):
        n = c = un = uc = 0
        for o, recs in m[f]:
            t = text(recs, tab)
            unknown += t.count("〓")
            out.write("%s\t%06x\t%s\n" % (f, o, t))
            n += 1; c += len(recs)
            if t not in seen:
                seen.add(t); un += 1; uc += len(recs)
        for i, v in enumerate((n, c, un, uc)):
            tot[i] += v
        print("%-11s %5d messages %6d chars | different texts: %5d messages %6d chars" % (f, n, c, un, uc))
    print("total       %5d messages %6d chars | different texts: %5d messages %6d chars" % tuple(tot))
    print("unknown characters (〓):", unknown)


if __name__ == "__main__":
    main()
