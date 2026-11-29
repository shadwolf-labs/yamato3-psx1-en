"""Write the English script into one disc (NOTES.md "Chapter archives and insertion").

  python -X utf8 tools/insert.py DISCNO [NAME]      (needs Pillow, so no -I)     builds test_NAME (default "en") for that disc

Translations: script/en/*.tsv, lines "FILE<TAB>OFFSET<TAB>English" (# = comment). In the English, "▼" = page
break (wait for a button; must match the Japanese count), "/" = forced new line; lines wrap to the box width.

For every scene block with a translated message: the block's main part gets the English messages appended
(offset table entries repointed, size word updated), the main part is appended to DATA03 (sector aligned) and
the DATA00 scene table entries {file, sector, count} for that block now point there. DATA03 grows and moves
into the disc's padding; the chapter files themselves are not changed. Also: English letters in the font
(tools/enfont.py) and the program changes (tools/progpatch.py).
"""
import glob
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
import titlelogo

PAGE_LINES = 3      # lines visible in the box (a 4th line scrolls the box)
TYPE_WAIT = 1       # ticks (2 frames each) between typed letters; game: 4. User chose Iscandar's pace (review 1)
TYPE_LOOP = re.compile(rb"\x40\x06\xa8\x00\x0c\x04\x00\x02\x00\x00\x00\x00..\x00\x00\x00\x00\x04\x00", re.S)


def type_speed(data):
    """The scripts' typing loop: op 40 (show next letter), ..., op 00 = wait N ticks. Set N to TYPE_WAIT."""
    d = bytearray(data)
    n = 0
    for m in TYPE_LOOP.finditer(data):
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


def wrap(text):
    """English -> the dump's form: pages joined by "▼" at the start of a line, lines by "/"."""
    pages = []
    for page in text.split("▼"):
        lines = []
        for forced in page.split("/"):
            cur = ""
            for w in forced.split():
                t = (cur + " " + w) if cur else w
                if entext.width(t) <= entext.BOX_W or not cur:
                    cur = t
                else:
                    lines.append(cur)
                    cur = w
            lines.append(cur)
        pages.append(lines)
    return "/".join(("▼" if i else "") + "/".join(ls) for i, ls in enumerate(pages)), pages


def name_table(prog, disc):
    o = {1: 0x81D50, 2: 0x82230, 3: 0x82710}[disc]
    names = []
    while struct.unpack_from("<I", prog, o)[0] in (1, 2):
        names.append(prog[o + 4:o + 24].split(b"\0")[0].decode().split("\\")[-1])
        o += 24
    return names


def blocks(d):
    """[(offset, main size)] of the scene blocks in a chapter file."""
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


def main():
    disc = int(sys.argv[1])
    name = sys.argv[2] if len(sys.argv) > 2 else "en"
    dd = paths.discdir(disc)
    prog = open(os.path.join(dd, "SLPS_027.6%d" % disc), "rb").read()
    names = name_table(prog, disc)
    tr = load_tsv()
    d0 = bytearray(type_speed(titlelogo.build(open(os.path.join(dd, "D", "DATA00.DAT"), "rb").read()))[0])
    d3 = bytearray(enfont.patch(open(os.path.join(dd, "D", "DATA03.DAT"), "rb").read()))
    problems = []
    nmsg = nblk = 0
    for fname in sorted({f for f, _ in tr}):
        p = os.path.join(dd, "D", fname)
        if not os.path.exists(p):
            continue
        d = type_speed(open(p, "rb").read())[0]
        fidx = names.index(fname)
        for bo, size in blocks(d):
            mine = sorted((o, v) for (f, o), v in tr.items() if f == fname and bo <= o < bo + size)
            if not mine:
                continue
            main_ = bytearray(d[bo:bo + size])
            for o, (en, where) in mine:
                rel = o - bo
                ja = d[o:o + 4096]
                ja_lines = []    # lines per Japanese page
                for k in range(0, ja.find(b"\xff\xff\x00\x00"), 12):
                    fl = struct.unpack_from("<H", ja, k)[0]
                    if k == 0 or fl & 0x20:
                        ja_lines.append(0)
                    if k == 0 or fl & 0x10:
                        ja_lines[-1] += 1
                ja_pages = len(ja_lines)
                text, pages = wrap(en)
                if len(pages) != ja_pages:
                    problems.append("%s %s: %d pages, Japanese has %d" % (where, fname, len(pages), ja_pages))
                for k, pg in enumerate(pages):
                    if len(pg) > PAGE_LINES and len(pg) > (ja_lines[k] if k < len(ja_lines) else 0):
                        problems.append("%s: a page has %d lines: %s" % (where, len(pg), " / ".join(pg)))
                ptr = [k for k in range(0, len(main_), 4) if struct.unpack_from("<I", main_, k)[0] == rel]
                if len(ptr) != 1:
                    problems.append("%s: %d pointers to %06x" % (where, len(ptr), o))
                    continue
                struct.pack_into("<I", main_, ptr[0], len(main_))
                main_ += entext.records(text)
                nmsg += 1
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
            nblk += 1
            print("%s block %06x: %d messages, main %d -> %d bytes, DATA03 sector %d (%d table entries)"
                  % (fname, bo, len(mine), size, len(main_), sec, len(ents)))
    for pr in problems:
        print("PROBLEM", pr)
    out = os.path.join(paths.ROOT, "work", "en", "disc%d" % disc)
    os.makedirs(out, exist_ok=True)
    files = {"D/DATA00.DAT": bytes(d0), "D/DATA03.DAT": bytes(d3),
             "SLPS_027.6%d" % disc: progpatch.patch(prog)}
    nloops = 0
    for p in sorted(glob.glob(os.path.join(dd, "D", "DATA0*.DAT"))):   # typing speed in every script file
        b = os.path.basename(p)
        if "D/" + b in files:
            continue
        data, n = type_speed(open(p, "rb").read())
        if n:
            files["D/" + b] = data
            nloops += n
    print("typing speed: %d loops in other files" % nloops)
    for k, v in files.items():
        open(os.path.join(out, os.path.basename(k)), "wb").write(v)
    print(nmsg, "messages in", nblk, "blocks")
    print(build_disc.build(name, disc, files))


if __name__ == "__main__":
    main()
