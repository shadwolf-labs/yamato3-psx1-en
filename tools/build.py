"""Build a translated test disc from script/en/*.json.

  python -X utf8 -I tools/build.py NAME [--only scn_a01,scn_a03] [--start scn_c05] [--release]
      -> test_NAME/Yamato_NAME.cue

Test builds (not --release) contain the scene-jump hook: scene numbers are listed in docs/scenes.md; with
--start (or a cheat code writing the number to JUMP_ADDR) NEW GAME starts that scene instead of the prologue.

English files: script/en/<file>.json = {"<offset hex>": "English", ...} (ids as in work/catalog.json).
In the English: "|" starts a new page (box clears, waits for a button), "\n" forces a new line; lines are
word-wrapped to the box (28 letters, 36 in wide boxes) and a page with more lines than the Japanese page
allowed (normally 4) is split. Each message goes in place if it fits, else after the end of its file with its
pointer changed. Messages without a pointer (menus) must fit in place.
Prints a warning for anything that doesn't fit; the build still goes on with the Japanese for it.
"""
import glob
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_disc
import dat05
import entext
import exepatch
from refs import DISC, ROOT
import paths

CAT = paths.CATALOG
EN = os.path.join(ROOT, "script", "en")
MAXLINES = 4
PAIR_LIMIT = 60   # more different 2-letter codes than this -> one letter per record


def load_en(only=None):
    if paths.VER != "rev0":
        return load_en_rev1(only)
    return load_en_rev0(only)


def load_en_rev1(only=None):
    """Rev 1: each message takes the English of the same Japanese text in the original release (same file
    first); lines that exist only in Rev 1 come from script/en_rev1.json."""
    import collections
    en0 = load_en_rev0(None)
    c0 = json.load(open(os.path.join(ROOT, "work", "catalog.json"), encoding="utf-8"))
    c1 = json.load(open(CAT, encoding="utf-8"))
    by_text = collections.defaultdict(list)
    for m in c0:
        if m["id"] in en0:
            by_text[m["text"]].append(m["id"])
    extra = {k: v for k, v in json.load(open(os.path.join(EN, "..", "en_rev1.json"), encoding="utf-8")).items()
             if not k.startswith("_")}
    out = {}
    for m in c1:
        piece = m["id"].split(":")[0]
        if only and piece not in only:
            continue
        if m["id"] in extra:
            out[m["id"]] = extra[m["id"]]
            continue
        ids = by_text.get(m["text"], [])
        same = [i for i in ids if i.split(":")[0] == piece] or [i for i in ids if i.split(":")[1] == m["id"].split(":")[1]] or ids
        if same:
            out[m["id"]] = en0[same[0]]
        elif m["id"] in en0:          # text corrected in Rev 1 (typo), same message: same English
            out[m["id"]] = en0[m["id"]]
    return out


def load_en_rev0(only=None):
    out = {}
    for f in sorted(glob.glob(os.path.join(EN, "*.json"))):
        piece = os.path.basename(f)[:-5]
        if only and piece not in only:
            continue
        for k, v in json.load(open(f, encoding="utf-8")).items():
            if k.startswith("_"):
                continue
            out["%s:%s" % (piece, k.lower())] = v
    return out


def split_pages(lines, maxlines):
    """Split lines into chunks of at most maxlines (the game waits for a button between chunks).
    Uses as few chunks as possible; among those, prefers breaks after a line ending a sentence and even sizes."""
    n = len(lines)
    if n <= maxlines:
        return [lines]
    k = -(-n // maxlines)
    best = None

    def search(start, left, cuts):
        nonlocal best
        if left == 1:
            if n - start <= maxlines:
                sizes = [b - a for a, b in zip([0] + cuts, cuts + [n])]
                score = sum(0 if lines[c - 1].rstrip()[-1:] in ".!?\"" else 10 for c in cuts) + max(sizes) - min(sizes)
                if best is None or score < best[0]:
                    best = (score, list(cuts))
            return
        for c in range(start + 1, min(start + maxlines, n - 1) + 1):
            search(c, left - 1, cuts + [c])
    search(0, k, [])
    cuts = best[1]
    return [lines[a:b] for a, b in zip([0] + cuts, cuts + [n])]


def wrap(text, width, maxlines=MAXLINES, center=False):
    """English -> text with '\n' and '\f' for entext; returns (text, warnings)."""
    warn = []
    pages = []
    for page in text.split("|"):
        lines = []
        for para in page.split("\n"):
            words, cur = para.split(" "), ""
            for w in words:
                if len(w) > width:
                    warn.append("word longer than a line: " + w)
                if not cur:
                    cur = w
                elif len(cur) + 1 + len(w) <= width:
                    cur += " " + w
                else:
                    lines.append(cur)
                    cur = w
            lines.append(cur)
        if center:
            lines = [" " * ((width - len(ln)) // 2) + ln for ln in lines]
        chunks = split_pages(lines, maxlines)
        if len(chunks) > 1:
            warn.append("NOTE split into %d waits: %s" % (len(chunks), " / ".join(lines)))
        for chunk in chunks:
            pages.append("\n".join(chunk))
    return "\f".join(pages), warn


def script_end(s):
    i = len(s)
    while i and s[i - 1] == 0:
        i -= 1
    return (i + 16 + 15) & ~15


def records(m, en):
    lines = m["text"].replace("|", "/").split("/")
    center = sum(1 for ln in lines if ln.startswith("　")) > len(lines) // 2   # Japanese centred with spaces
    maxlines = MAXLINES if m["dy"] == 16 else 999     # scrolling texts (other line spacing): no waits added
    txt, warn = wrap(en, 36 if m["width"] > 14 else 28, maxlines, center)
    # the game's glyph cache holds 144 codes: long messages go one letter per record (NOTES.md)
    single = entext.unique(txt, m["dy"]) > PAIR_LIMIT
    return entext.records(txt, step=m["dy"], single=single), warn


def graphics():
    """[(archive, sector of the file, function(bytes) -> bytes)] picture replacements"""
    import captions
    import uitext
    import cards
    import titlelogo
    from refs import locate
    pics = [(0, 1782, titlelogo.patch)] + captions.patches() + uitext.patches() + cards.patches()   # logo; captions; menus; crew cards
    return [locate(a, s)[:2] + (fn,) for a, s, fn in pics]     # tables use original-release positions


def scene_list():
    """[(name, old sector, count)] of every scene script file (scn_*) in DATA05, sorted by name"""
    seen = {}
    for r in dat05.refs():
        if r["arc"] == 5 and r["name"].split("\\")[-1].lower().startswith("scn_"):
            n = r["name"].split("\\")[-1].lower().rsplit(".", 1)[0]
            seen[n] = (r["sector"], max(r["count"], seen.get(n, (0, 0))[1]))
    return sorted((n, s, c) for n, (s, c) in seen.items())


def build(name, only=None, log=print, start=None, release=False):
    cat = json.load(open(CAT, encoding="utf-8"))
    en = load_en(only)
    bypiece = {}
    for m in cat:
        if m["id"] in en and en[m["id"]].strip():
            bypiece.setdefault((m["arc"], m["sector"], m["piece"]), []).append(m)
    current, changed_by_arc = {}, {}
    nwarn = 0
    for (arc, sec, piece), ms in sorted(bypiece.items()):
        fname = "DATA%02d.DAT" % arc
        whole = current.get(fname) or open(os.path.join(DISC, fname), "rb").read()
        if sec == 0 and ms[0]["count"] == 0:  # message outside any known file: in place in the archive
            buf, base = bytearray(whole), 0
        else:
            base = sec * 2048
            buf = bytearray(whole[base:base + ms[0]["count"] * 2048])
        end = script_end(buf)
        tail = bytearray()
        # Pass 1: messages that fit stay where they are; the space they no longer use, and the old space of
        # messages that grew (each message has exactly one pointer, checked), becomes free "holes".
        holes, grown = [], []
        for m in sorted(ms, key=lambda m: m["rel"]):
            rec, warn = records(m, en[m["id"]])
            for w in warn:
                log(f"WARNING {m['id']}: {w}")
                nwarn += 1
            old = m["nrec"] * 16 + 4
            if len(rec) <= old:
                buf[m["rel"]:m["rel"] + len(rec)] = rec
                a = (m["rel"] + len(rec) + 3) & ~3
                if m["rel"] + old - a >= 36:
                    holes.append([a, m["rel"] + old])
            elif m["ptr"] is not None:
                grown.append((m, rec))
                holes.append([m["rel"], m["rel"] + old])
            else:
                log(f"WARNING {m['id']}: {len(rec) // 16} records, only {m['nrec']} fit (no pointer); kept Japanese")
                nwarn += 1
        merged = []
        for h in sorted(holes):
            if merged and h[0] <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], h[1])
            else:
                merged.append(h)
        holes = merged
        # Pass 2: grown messages, biggest first, go into the smallest hole they fit (else after the script).
        for m, rec in sorted(grown, key=lambda t: -len(t[1])):
            fit = [h for h in holes if h[1] - h[0] >= len(rec)]
            if fit:
                h = min(fit, key=lambda h: h[1] - h[0])
                at = h[0]
                buf[at:at + len(rec)] = rec
                h[0] = (at + len(rec) + 3) & ~3
            else:
                at = end + len(tail)
                tail += rec
            struct.pack_into("<I", buf, m["ptr"], at)
        if base == 0 and sec == 0 and ms[0]["count"] == 0:
            current[fname] = bytes(buf)
            continue
        newpiece = bytes(buf[:end]) + bytes(tail) if tail else bytes(buf)
        changed_by_arc.setdefault(arc, {})[sec] = newpiece
    # pictures (same size, replaced inside their file)
    for arc, sec, fn in graphics():
        old = changed_by_arc.get(arc, {}).get(sec)
        if old is None:
            cnt = max(r["count"] for r in dat05.refs() if r["arc"] == arc and r["sector"] == sec)
            whole = current.get("DATA%02d.DAT" % arc) or open(os.path.join(DISC, "DATA%02d.DAT" % arc), "rb").read()
            old = whole[sec * 2048:(sec + cnt) * 2048]
        changed_by_arc.setdefault(arc, {})[sec] = fn(old)
    newpos = {}
    for arc, changed in sorted(changed_by_arc.items()):
        files, pos = dat05.rebuild(changed, arc, current)
        current.update(files)
        fn = "DATA%02d.DAT" % arc
        if arc == 2 and fn in files and len(files[fn]) > os.path.getsize(os.path.join(DISC, fn)):
            log(f"WARNING {fn} grew: it must move to the disc's spare space, which may not fit (NOTES.md 'Disc space')")
            nwarn += 1
        if arc == 5:
            newpos = pos
    jump = None
    if not release:
        scenes = scene_list()
        table = [newpos.get(s, (s, c)) for _, s, c in scenes]
        s01 = [s for n, s, c in scenes if n == "scn_a01"][0]   # the prologue scene (NEW GAME loads it)
        a01 = newpos.get(s01, (s01, 0))[0]
        idx = [n for n, _, _ in scenes].index(start) + 1 if start else 0
        jump = (a01, table, idx)
    current["SLPS_019.00"] = exepatch.build(current.get("SLPS_019.00"), jump)
    log(f"{len(en)} English messages, {sum(len(v) for v in bypiece.values())} placed, {nwarn} warnings")
    return build_disc.build(name, current, log=lambda s: None)


def main():
    a = sys.argv[1:]
    name = a.pop(0)
    only = start = None
    if "--only" in a:
        only = set(a[a.index("--only") + 1].split(","))
    if "--start" in a:
        start = a[a.index("--start") + 1]
    print(build(name, only, start=start, release="--release" in a))


if __name__ == "__main__":
    main()
