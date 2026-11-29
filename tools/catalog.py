"""Catalogue of every text message on the disc -> work/catalog.json (game text: not in git).

  python -X utf8 -I tools/catalog.py

Each message: id ("scn_a01:a0bc" = file name : offset inside that file), arc (DATAxx number), piece (file
name), sector/count (where the file sits in its archive), rel (offset in the file), ptr (offset of the one
pointer to it in the file, or null when it is reached another way - menus), nrec (records), text (Japanese,
"/" = new line, "|" = new page), lines (characters per line), dy (line spacing), width (14 = may have a portrait,
18 = a Japanese line is longer than 14, so the box is wide).
"""
import bisect
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from msgscan import messages
from refs import DISC, ROOT, refs

import paths as _paths
OUT = _paths.CATALOG


def jtext(recs):
    s = ""
    for r in recs:
        if s and r[0] & 0x30:
            s += "|" if r[0] & 0x20 else "/"
        s += struct.pack(">H", r[1]).decode("cp932", "replace") if r[1] else "_"
    return s


def build():
    R = refs()
    out = []
    for arc in (0, 2, 3, 5, 12) + ((13,) if _paths.VER == "rev1" else ()):   # Rev 1 adds hbc_warn.dat to DATA13
        name = "DATA%02d.DAT" % arc
        d = open(os.path.join(DISC, name), "rb").read()
        pcs = {}
        for r in R:
            if r["arc"] == arc:
                key = r["sector"]
                fname = r["name"].split("\\")[-1].lower()
                cnt, old = pcs.get(key, (0, None))
                # one file can be referenced under several names: prefer a scene name (scn_*)
                if old is None or (fname.startswith("scn_") and not old.startswith("scn_")):
                    old = fname
                pcs[key] = (max(cnt, r["count"]), old)
        starts = sorted(pcs)
        for off, recs, end in messages(d):
            i = bisect.bisect_right(starts, off // 2048) - 1
            if i < 0 or off >= (starts[i] + pcs[starts[i]][0]) * 2048:
                piece, sec, cnt, rel = name.lower(), 0, 0, off
                ptr = None
            else:
                sec = starts[i]
                cnt, piece = pcs[sec]
                base = sec * 2048
                rel = off - base
                p = d[base:base + cnt * 2048]
                hits = [k for k in range(0, len(p), 4) if struct.unpack_from("<I", p, k)[0] == rel]
                ptr = hits[0] if len(hits) == 1 else None
            lines, ys = [], []
            for r in recs:
                if not lines or r[0] & 0x30:
                    lines.append(0)
                    ys.append(r[3])
                lines[-1] = max(lines[-1], r[2] // 16 + 1)
            dy = min((b - a for a, b in zip(ys, ys[1:]) if b > a), default=16)
            out.append(dict(id="%s:%x" % (piece.rsplit(".", 1)[0], rel), arc=arc, piece=piece, sector=sec,
                            count=cnt, rel=rel, ptr=ptr, nrec=len(recs), text=jtext(recs), lines=lines, dy=dy,
                            width=18 if max(lines) > 14 else 14))
    return out


if __name__ == "__main__":
    c = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(c, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    ids = [m["id"] for m in c]
    print(len(c), "messages,", len(set(ids)), "ids,", len({m["text"] for m in c}), "different texts,",
          sum(1 for m in c if m["ptr"] is None), "without pointer")
