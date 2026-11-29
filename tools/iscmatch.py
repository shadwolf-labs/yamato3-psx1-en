"""Match the Iscandar scenes in this game (tools/sjisscan.py, DATA05) to the finished Iscandar translation
(..\work\catalog.json + ..\script\en\*.json), by the Japanese text with line breaks ignored.
  python -X utf8 -I tools/iscmatch.py     -> work/isc_en.json {"DATA05.DAT:offset": English} + report"""
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

ISC = paths.ISCANDAR


def norm(t):
    return re.sub(r"[/▼\n|\s　]", "", t)


def iscandar_map():
    cat = json.load(open(os.path.join(ISC, "work", "catalog.json"), encoding="utf8"))
    en = {}
    for e in cat:
        piece, off = e["id"].split(":")
        p = os.path.join(ISC, "script", "en", piece.rsplit(".", 1)[0] + ".json")
        if piece not in en:
            en[piece] = json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}
    out = {}
    for e in cat:
        piece, off = e["id"].split(":")
        t = en[piece].get(off)
        if t:
            out.setdefault(norm(e["text"]), (t, e["id"], e["lines"]))
    return out


def main():
    m = iscandar_map()
    res = {}
    miss = []
    for line in open(os.path.join(paths.ROOT, "work", "sjis_ja.txt"), encoding="utf8"):
        f, off, t = line.rstrip("\n").split("\t", 2)
        hit = m.get(norm(t))
        if hit:
            res["%s:%s" % (f, off)] = hit[0]
        else:
            miss.append((f, off, t))
    json.dump(res, open(os.path.join(paths.ROOT, "work", "isc_en.json"), "w", encoding="utf8"), ensure_ascii=False,
              indent=0)
    print(len(res), "matched,", len(miss), "not matched")
    for f, off, t in miss[:40]:
        print("  ", off, t[:60])


if __name__ == "__main__":
    main()
