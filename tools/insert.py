"""Write the English script into a test disc (NOTES.md "Jura story"; Saraba's method).

  python -X utf8 tools/insert.py [NAME]      builds test_NAME (default "en")
  python -X utf8 tools/insert.py --check     only fits the English and lists problems
  python -X utf8 tools/insert.py NAME --start N   test disc whose Jura NEW GAME opens scene block N (0-26)

Translations: script/en/*.tsv, lines "FILE<TAB>OFFSET<TAB>English" (# = comment). In the English, "▼" = page
break (wait for a button; must match the Japanese count), "/" = forced new line; lines wrap to the box width
(narrow box with a portrait, or the wide narration box - chosen from the Japanese message's widest line).

For every scene block with a translated message: the block's main part gets the English messages appended
(offset table entries repointed, size word updated), the main part is appended to DATA03 (sector aligned) and
the DATA00 scene table entries {file, sector, count} for that block now point there. DATA03 grows and moves
into the disc's padding; DATA0Z itself only gets the typing-speed change. Also: English letters in the font
(tools/enfont.py), the program change (tools/progpatch.py), typing at Iscandar's pace (2 frames per letter).
"""
import glob
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
import build_disc
import enfont
import entext
import progpatch

PAGE_LINES = 4      # lines visible in the box (Japanese pages have up to 4)
WIDE_W = 250        # narration box without portrait (Japanese lines up to 21 characters = 252 px)
WIDE_JA = 204       # a Japanese message wider than this is in the wide box
TYPE_WAIT = 1       # ticks (2 frames each) between typed letters = Iscandar's pace (user). Game: mostly 1, some 4
TYPE_LOOP = re.compile(rb"\x40\x06\xa8\x00\x0c\x04\x00\x02\x00\x00\x00\x00..\x00\x00\x00\x00[\x01-\x10]\x00", re.S)
NAME_TABLE = 0x6B490  # program offset of the file-name table (24-byte entries)


def type_speed(data):
    """The scripts' typing loop: op 40 (show next letter), ..., op 00 = wait N ticks. Set N to TYPE_WAIT."""
    d = bytearray(data)
    n = 0
    for m in TYPE_LOOP.finditer(data):
        if d[m.end() - 2] != TYPE_WAIT:
            d[m.end() - 2] = TYPE_WAIT
            n += 1
    return bytes(d), n


def load_tsv():
    out = {}
    for p in sorted(glob.glob(os.path.join(paths.ROOT, "script", "en", "*.tsv"))):
        for n, line in enumerate(open(p, encoding="utf8"), 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            f, off, en = line.split("\t", 2)
            out[(f, int(off, 16))] = (en, "%s:%d" % (os.path.basename(p), n))
    return out


def wrap(text, box_w=None):
    """English -> the dump's form: pages joined by "▼" at the start of a line, lines by "/"."""
    box_w = box_w or entext.BOX_W
    pages = []
    for page in text.split("▼"):
        lines = []
        for forced in page.split("/"):
            cur = ""
            for w in forced.split():
                t = (cur + " " + w) if cur else w
                if entext.width(t) <= box_w or not cur:
                    cur = t
                else:
                    lines.append(cur)
                    cur = w
            lines.append(cur)
        pages.append(lines)
    return "/".join(("▼" if i else "") + "/".join(ls) for i, ls in enumerate(pages)), pages


def name_table(prog):
    o = NAME_TABLE
    names = []
    while struct.unpack_from("<I", prog, o)[0] in (1, 2):
        names.append(prog[o + 4:o + 24].split(b"\0")[0].decode().split("\\")[-1])
        o += 24
    return names


def blocks(d):
    """[(offset, main size)] of the scene blocks in a story file."""
    out = []
    for s in range(len(d) // 2048):
        a, b, c = struct.unpack_from("<III", d, s * 2048)
        if b == 5 and 0 < a < 0x100000 and 12 <= c < 0x400 and (c - 12) % 8 == 0:
            out.append((s * 2048, a))
    return out


def table_entries(d0, fidx, sector, count):
    pat = struct.pack("<IHH", fidx, sector, count)
    hits, i = [], d0.find(pat)
    while i >= 0:
        if i % 4 == 0:
            hits.append(i)
        i = d0.find(pat, i + 1)
    return hits


def ja_shape(ja):
    """(lines per page, widest line in pixels) of a Japanese message."""
    end = ja.find(b"\xff\xff\x00\x00")
    lines, w = [], 0
    for k in range(0, end, 12):
        fl, _, x = struct.unpack_from("<HHh", ja, k)
        if k == 0 or fl & 0x20:
            lines.append(0)
        if k == 0 or fl & 0x10:
            lines[-1] += 1
        w = max(w, x + 12)
    return lines, w


def main():
    args = sys.argv[1:]
    start = None
    if "--start" in args:     # test discs only: Jura NEW GAME opens scene block N instead of block 0
        i = args.index("--start")
        start = int(args[i + 1])
        del args[i:i + 2]
    name = args[0] if args else "en"
    entries = []              # per scene block of DATA0Z: (table entry offsets, (file, sector, count))
    dd = paths.DISCDIR
    prog = open(os.path.join(dd, "SLPS_029.52"), "rb").read()
    names = name_table(prog)
    tr = load_tsv()
    d0 = bytearray(open(os.path.join(dd, "D", "DATA00.DAT"), "rb").read())
    d3 = bytearray(enfont.patch(open(os.path.join(dd, "D", "DATA03.DAT"), "rb").read()))
    ja_msgs = {f: [o for o, _ in v] for f, v in json.load(open(os.path.join(paths.ROOT, "work", "messages.json"))).items()}
    problems = []
    nmsg = nblk = 0
    files = {}
    for fname in sorted({f for f, _ in tr}):
        p = os.path.join(dd, "D", fname)
        d = open(p, "rb").read()
        fidx = names.index(fname)
        for bo, size in blocks(d):
            mine = sorted((o, v) for (f, o), v in tr.items() if f == fname and bo <= o < bo + size)
            if not mine:
                if fname == "DATA0Z.DAT":
                    cnt0 = (size + 2047) // 2048
                    entries.append((table_entries(d0, fidx, bo // 2048, cnt0), (fidx, bo // 2048, cnt0)))
                continue
            main_ = bytearray(d[bo:bo + size])
            ja_rel = {o - bo for o in ja_msgs.get(fname, ()) if bo <= o < bo + size}
            for o, (en, where) in mine:
                rel = o - bo
                ja_lines, ja_w = ja_shape(d[o:o + 8192])
                text, pages = wrap(en, WIDE_W if ja_w > WIDE_JA else None)
                if len(pages) != len(ja_lines):
                    problems.append("%s %s: %d pages, Japanese has %d" % (where, fname, len(pages), len(ja_lines)))
                for k, pg in enumerate(pages):
                    if len(pg) > PAGE_LINES and len(pg) > (ja_lines[k] if k < len(ja_lines) else 0):
                        problems.append("%s: a page has %d lines: %s" % (where, len(pg), " / ".join(pg)))
                ptr = [k for k in range(0, len(main_), 4) if struct.unpack_from("<I", main_, k)[0] == rel]
                if len(ptr) > 1:   # keep the one inside the message offset table (a neighbour is another message)
                    near = lambda k: any(0 <= j < len(main_) and struct.unpack_from("<I", main_, j)[0] in ja_rel
                                         for j in (k - 4, k + 4))
                    ptr = [k for k in ptr if near(k)]
                if len(ptr) != 1:
                    problems.append("%s: %d pointers to %06x" % (where, len(ptr), o))
                    continue
                struct.pack_into("<I", main_, ptr[0], len(main_))
                main_ += entext.records(text)
                nmsg += 1
            main_ = bytearray(type_speed(bytes(main_))[0])
            struct.pack_into("<I", main_, 0, len(main_))
            old_cnt = (size + 2047) // 2048
            ents = table_entries(d0, fidx, bo // 2048, old_cnt)
            if not ents:
                problems.append("%s block %x: no scene table entry" % (fname, bo))
                continue
            sec, cnt = len(d3) // 2048, (len(main_) + 2047) // 2048
            d3 += main_ + bytes(cnt * 2048 - len(main_))
            for e in ents:
                struct.pack_into("<IHH", d0, e, 3, sec, cnt)
            if fname == "DATA0Z.DAT":
                entries.append((ents, (3, sec, cnt)))
            nblk += 1
            print("%s block %06x: %d messages, main %d -> %d bytes, DATA03 sector %d (%d table entries)"
                  % (fname, bo, len(mine), size, len(main_), sec, len(ents)))
    for pr in problems:
        print("PROBLEM", pr)
    if name == "--check":
        return
    if start is not None:
        for e in entries[0][0]:
            struct.pack_into("<IHH", d0, e, *entries[start][1])
        print("TEST DISC: Jura NEW GAME starts at scene block", start)
    files.update({"D/DATA00.DAT": bytes(d0), "D/DATA03.DAT": bytes(d3), "SLPS_029.52": progpatch.patch(prog)})
    nloops = 0
    for b in ("DATA0Z.DAT", "DATA0Y.DAT"):   # typing speed in the story/callout files (Japanese text left)
        data, n = type_speed(open(os.path.join(dd, "D", b), "rb").read())
        if n:
            files["D/" + b] = data
            nloops += n
    print("typing speed: %d loops changed to %d" % (nloops, TYPE_WAIT))
    out = os.path.join(paths.ROOT, "work", "en")
    os.makedirs(out, exist_ok=True)
    for k, v in files.items():
        open(os.path.join(out, os.path.basename(k)), "wb").write(v)
    print(nmsg, "messages in", nblk, "blocks")
    print(build_disc.build(name, files))


if __name__ == "__main__":
    main()
