"""English for the movie gallery's Iscandar scenes (DATA05; NOTES.md "Movie gallery scenes").

These messages are Iscandar's, in 12-byte records with Shift-JIS codes drawn by the console's kanji font
(tools/sjisscan.py). The English is Iscandar's finished translation (tools/iscmatch.py -> work/isc_en.json) and is
drawn the Iscandar way: a code below $8140 is two ASCII letters, built by the GLYPH hook in front of the
Krom2RawAdd wrapper ($801516D8, tools/progpatch.py) from the 8x15 font (tools/font8.py).

Records: u16 flags ($01, $11 new line, $31 new line after a button wait), u16 code, s16 x, s16 y, u8 u, u8 v,
u16 palette $3827. Lines 16 px apart; the box is a 4-line window that scrolls (y keeps growing), as in Iscandar.
Wrapping as in Iscandar: 28 letters per line (36 in wide boxes), a wait every 4 lines. Messages with many different
letter pairs are written one letter per record (glyph cache, Iscandar's PAIR_LIMIT).

Placement (nothing moves, no table changes): each piece keeps its size in sectors. English that fits in the old
message's place goes there; the rest goes into free room inside the piece (the spare bytes at the end of its last
sector and the unused tails of other messages), with its pointer (tools/data00.py) rewritten.
"""
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

PAL = 0x3827
LINE = 16
MAXLINES = 4
PAIR_LIMIT = int(os.environ.get('YM_PAIRS', '200'))   # Iscandar 60 (144-cell cache); here 160 checked clean (captures/c1)


def split_pages(lines, maxlines):
    """Split lines into chunks of at most maxlines, preferring even chunks (as Iscandar's build.py)."""
    if len(lines) <= maxlines:
        return [lines]
    n = (len(lines) + maxlines - 1) // maxlines
    size = (len(lines) + n - 1) // n
    return [lines[i:i + size] for i in range(0, len(lines), size)]


def wrap(text, width):
    """Iscandar English ("|" = wait, "\\n" = new line) -> list of pages, each a list of lines."""
    pages = []
    for page in text.split("|"):
        lines = []
        for para in page.split("\n"):
            cur = ""
            for w in para.split(" "):
                if not cur:
                    cur = w
                elif len(cur) + 1 + len(w) <= width:
                    cur += " " + w
                else:
                    lines.append(cur)
                    cur = w
            lines.append(cur)
        pages += split_pages(lines, MAXLINES)
    return pages


def layout(pages, single):
    out = []
    y = 0
    first = True
    for p, page in enumerate(pages):
        for n, line in enumerate(page):
            flag = 0x01 if first else (0x31 if n == 0 else 0x11)
            if single:
                cells = [(k * 8, ch + " ") for k, ch in enumerate(line)]
            else:
                seg = line + (" " if len(line) % 2 else "")
                cells = [(k * 8, seg[k:k + 2]) for k in range(0, len(seg), 2)]
            emitted = False
            for x, cell in cells:
                if cell == "  ":
                    continue
                for ch in cell:
                    if not 0x20 <= ord(ch) < 0x7F:
                        raise ValueError("not plain ASCII: %r in %r" % (ch, line))
                out.append((flag, ord(cell[0]) << 8 | ord(cell[1]), x, y))
                flag = 0x01
                first = False
                emitted = True
            if not emitted:
                out.append((flag, 0x2020, 0, y))
                first = False
            y += LINE
    return out


def encode(en, ja_recs):
    """bytes of the English message for a Japanese message (list of records)."""
    chars = max(r[2] for r in ja_recs) // 16 + 1
    pages = wrap(en, 36 if chars > 14 else 28)
    recs = layout(pages, False)
    if len({r[1] for r in recs}) > PAIR_LIMIT:
        recs = layout(pages, True)
    b = bytearray()
    for fl, code, x, y in recs:
        b += struct.pack("<HHhhBBH", fl, code, x, y, 0, 0, PAL)
    return bytes(b + b"\xff\xff\x00\x00")


def load_en():
    """{offset: English} for DATA05: Iscandar's English (script/en/gallery_isc.json = tools/iscmatch.py's
    work/isc_en.json, English only, kept in the repo) plus script/en/gallery.json for the few lines that differ
    from Iscandar's Japanese."""
    en = {int(k.split(":")[1], 16): v for k, v in
          json.load(open(os.path.join(paths.ROOT, "script", "en", "gallery_isc.json"), encoding="utf8")).items()}
    p = os.path.join(paths.ROOT, "script", "en", "gallery.json")
    if os.path.exists(p):
        en.update({int(k, 16): v for k, v in json.load(open(p, encoding="utf8")).items() if not k.startswith("_")})
    return en


def place(pb, items, msgs, en, ptrs, ps):
    """Write the English of one piece into pb (the piece's bytes, possibly with extra room at the end; offsets in
    pb are relative to the piece start ps on disc). Returns (problems, placed, moved, used bytes)."""
    probs = []
    placed = moved = 0
    end = len(pb)
    tail = (len(bytes(pb).rstrip(b"\0")) + 3) & ~3
    segs, fixed, todo = [], [], []
    for o in sorted(items):
        if o not in en:
            continue
        r = o - ps
        slot = 12 * len(msgs[o]) + 4
        b = encode(en[o], msgs[o])
        pp = ptrs.get("%06x" % o)
        if pp and ps <= pp[3] < ps + end and ps <= pp[2] <= o:    # pointer must be inside this piece
            pb[r:r + slot] = bytes(slot)
            segs.append([r, r + slot])
            todo.append((o, b))
        else:
            fixed.append((r, b, slot, o))
    for r, b, slot, o in fixed:          # no pointer: must stay in its own place
        if len(b) <= slot:
            pb[r:r + slot] = b + bytes(slot - len(b))
            placed += 1
        else:
            probs.append("gallery %06x: English too long for its place and no pointer to move it" % o)
    segs.append([tail, end])
    segs.sort()
    merged = []                       # join areas that touch (or are separated only by zero padding)
    for sg in segs:
        if merged and sg[0] - merged[-1][1] <= 8 and not any(pb[merged[-1][1]:sg[0]]):
            merged[-1][1] = max(merged[-1][1], sg[1])
        else:
            merged.append(list(sg))
    segs = merged
    top = tail
    for o, b in sorted(todo, key=lambda t: -len(t[1])):   # largest first, first fit, never before its base
        p = ptrs["%06x" % o]
        base, at = p[2] - ps, p[3] - ps
        for sg in segs:
            a0 = max(sg[0], base)
            if sg[1] - a0 >= len(b):
                pb[a0:a0 + len(b)] = b
                if a0 != o - ps:
                    moved += 1
                else:
                    placed += 1
                struct.pack_into("<I", pb, at, a0 - base)      # pointer relative to its block
                if sg[1] == end:
                    top = max(top, a0 + len(b))
                if a0 == sg[0]:
                    sg[0] = a0 + len(b)
                else:                 # used the middle of a segment: keep both sides free
                    segs.append([a0 + len(b), sg[1]])
                    sg[1] = a0
                    segs.sort()
                break
        else:
            probs.append("gallery %06x: no room in its piece (%d bytes)" % (o, len(b)))
    return probs, placed, moved, top


GROW = 0x4000          # extra room given to a piece that is moved to the end of DATA05


def build(d05, problems, refs=None):
    """Return (DATA05 with the gallery English written in, [(file, offset, (12, sector, count))] reference
    changes for pieces that had to move to the end of DATA05). refs: tools/data00.piece_refs(DATA05, ..., 12)."""
    import data00
    d = bytearray(d05)
    msgs = {o: recs for o, recs in json.load(open(os.path.join(paths.ROOT, "work", "sjis_messages.json")))["DATA05.DAT"]}
    ptrs = json.load(open(os.path.join(paths.ROOT, "work", "data05_ptrs.json")))
    en = load_en()
    # group messages by the piece the game loads: the largest referenced piece that contains the message
    # (work/data05_outer.json), else the piece its pointer was found in (work/data05_ptrs.json)
    outer = json.load(open(os.path.join(paths.ROOT, "work", "data05_outer.json")))
    pieces = {}
    for o in msgs:
        k = "%06x" % o
        if outer.get(k):
            pieces.setdefault(tuple(outer[k]), []).append(o)
        elif ptrs.get(k):
            pieces.setdefault((ptrs[k][0], ptrs[k][1]), []).append(o)
        else:
            pieces.setdefault(("loose", o), []).append(o)
    placed = moved = grown = 0
    edits = []
    for key, items in sorted(pieces.items(), key=lambda kv: str(kv[0])):
        if key[0] == "loose":
            o = items[0]
            if o in en:
                b = encode(en[o], msgs[o])
                if len(b) <= 12 * len(msgs[o]) + 4:
                    d[o:o + 12 * len(msgs[o]) + 4] = b + bytes(12 * len(msgs[o]) + 4 - len(b))
                    placed += 1
                else:
                    problems.append("gallery %06x: no piece found and English too long for its place" % o)
            continue
        ps, pz = key
        nsec = (pz + 2047) // 2048
        size0 = data00.u32(d, ps)        # the size word (may be less than what the tables load)
        pb = bytearray(d[ps:ps + nsec * 2048])
        probs, a, b, top = place(pb, items, msgs, en, ptrs, ps)
        ent = (ps // 2048, nsec)
        movable = refs is not None and ent in refs and             all(n in ("DATA00.DAT", "DATA05.DAT") for n, _ in refs[ent]) and len(refs[ent]) >= 2
        if probs and movable:            # retry with room to spare, the piece moved to the end of DATA05
            pb = bytearray(d[ps:ps + nsec * 2048]) + bytes(GROW)
            probs, a, b, top = place(pb, items, msgs, en, ptrs, ps)
            if not probs:
                new = (top + 2047) // 2048
                struct.pack_into("<I", pb, 0, max(size0, (top + 3) & ~3))
                while len(d) % 2048:
                    d.append(0)
                sec = len(d) // 2048
                d += pb[:new * 2048]
                edits += [(n, ro, (12, sec, new)) for n, ro in refs[ent]]
                grown += 1
                placed += a
                moved += b
                continue
        problems += probs
        placed += a
        moved += b
        if top > size0:                  # size word covers what we used (same sectors)
            struct.pack_into("<I", pb, 0, (top + 3) & ~3)
        d[ps:ps + nsec * 2048] = pb[:nsec * 2048]
    print("gallery: %d messages in place, %d moved inside their piece, %d pieces moved to the end" %
          (placed, moved, grown))
    return bytes(d), edits


def prepare():
    """work/data05_ptrs.json + work/data05_outer.json: for each gallery message the piece the game loads (the
    largest referenced piece {12, sector, count} that contains it) and its unique pointer inside that piece or a
    block nested in it. Messages outside every referenced piece: nearest sector-aligned piece (max 256 KB)."""
    import data00
    d = open(os.path.join(paths.DISCDIR, "D", "DATA05.DAT"), "rb").read()
    msgs = [o for o, _ in json.load(open(os.path.join(paths.ROOT, "work", "sjis_messages.json")))["DATA05.DAT"]]
    refs = data00.piece_refs(d, data00.sources(), 12, slack=1)
    real = sorted({(s * 2048, c * 2048) for s, c in refs})      # what the game loads: count sectors
    scan = {}
    for s in range(len(d) // 2048):
        sz = data00.u32(d, s * 2048)
        if 16 <= sz <= 0x40000 and s * 2048 + sz <= len(d):
            scan[(s, (sz + 2047) // 2048)] = [("scan", 0)]
    outer, ptrs = {}, {}
    for o in msgs:
        own = [p for p in real if p[0] <= o < p[0] + p[1]]
        k = "%06x" % o
        if own:
            ps, pz = max(own, key=lambda p: p[1])
            outer[k] = (ps, pz)
            r = data00.resolve(d, {(ps // 2048, (pz + 2047) // 2048): [("real", 0)]}, [o])[o]
        else:
            outer[k] = None
            r = data00.resolve(d, scan, [o])[o]
        ptrs[k] = r
    json.dump(ptrs, open(os.path.join(paths.ROOT, "work", "data05_ptrs.json"), "w"))
    json.dump(outer, open(os.path.join(paths.ROOT, "work", "data05_outer.json"), "w"))
    print(sum(1 for v in ptrs.values() if v), "of", len(msgs), "gallery messages have a pointer;",
          sum(1 for v in outer.values() if v), "are in a referenced piece")


if __name__ == "__main__":
    prepare()
