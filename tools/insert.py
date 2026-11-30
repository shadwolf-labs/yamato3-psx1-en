"""Write the English script into a test disc (NOTES.md "Jura story"; Saraba's method).

  python -X utf8 tools/insert.py [NAME]      builds test_NAME (default "en")
  python -X utf8 tools/insert.py --check     only fits the English and lists problems
  python -X utf8 tools/insert.py NAME --start N   test disc whose Jura NEW GAME plays scene blocks N and N+1 (0-26)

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
    # Texts keyed by the Japanese (every copy of the same text gets the same English): script/en/*.txt,
    # lines "JAPANESE<TAB>ENGLISH" with the Japanese exactly as in work/script_ja.txt.
    byja = {}
    for p in sorted(glob.glob(os.path.join(paths.ROOT, "script", "en", "*.txt"))):
        for n, line in enumerate(open(p, encoding="utf8"), 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            ja, en = line.split("\t", 1)
            byja[ja] = (en, "%s:%d" % (os.path.basename(p), n))
    used = set()
    for line in open(os.path.join(paths.ROOT, "work", "script_ja.txt"), encoding="utf8"):
        f, off, ja = line.rstrip("\n").split("\t", 2)
        if ja in byja and (f, int(off, 16)) not in out:
            out[(f, int(off, 16))] = byja[ja]
            used.add(ja)
    for ja in set(byja) - used:
        print("WARNING: no message has this Japanese:", byja[ja][1], ja)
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
            lines.append(1)
            if k == 0 and fl & 0x10 and not fl & 0x20:   # message starting with a new line
                lines[-1] += 1
        elif fl & 0x10:
            lines[-1] += 1
        w = max(w, x + 12)
    return lines, w


def fit(en, ja, where, problems):
    """Wrap English for a DATA00 message: box width from the Japanese; no page may have more lines than the
    Japanese page (menu boxes have fixed sizes)."""
    ja_lines, ja_w = ja_shape(ja)
    text, pages = wrap(en, WIDE_W if ja_w > WIDE_JA else None)
    if len(pages) != len(ja_lines):
        problems.append("%s: %d pages, Japanese has %d" % (where, len(pages), len(ja_lines)))
    for k, pg in enumerate(pages):
        if k < len(ja_lines) and len(pg) > ja_lines[k]:
            problems.append("%s: %d lines (Japanese %d): %s" % (where, len(pg), ja_lines[k], " / ".join(pg)))
    return text


def insert_data00(tr, d0, d3, problems, fname="DATA00.DAT", fidx=0, own=None):
    """English for DATA00 messages: appended at the end of the message's piece, its pointer (relative to the
    innermost block, tools/data00.py) rewritten; the grown piece goes to the end of DATA03 and every reference
    {0, sector, count} to it (in DATA00 and the program) becomes {3, new sector, count}.
    Returns [(program offset, new entry)]."""
    import data00
    mine = {o: v for (f, o), v in tr.items() if f == fname}
    if not mine:
        return []
    orig = open(os.path.join(paths.DISCDIR, "D", fname), "rb").read()
    src = data00.sources()
    refs = data00.piece_refs(orig, src, fidx)
    known = [o for o, _ in json.load(open(os.path.join(paths.ROOT, "work", "messages.json"))).get(fname, [])]
    res = data00.resolve_all(orig, refs, sorted(mine), known or None)   # no guessing (see data00.resolve_all)
    by_piece = {}
    for o, (en, where) in sorted(mine.items()):
        r = res[o]
        if not r:
            problems.append("%s: DATA00 %06x has no unique pointer (not inserted)" % (where, o))
            continue
        by_piece.setdefault((r[0], r[1]), []).append((o, en, where, r[2], r[3]))
    prog_refs = []
    for (ps, pz), items in sorted(by_piece.items()):
        sec0, cnt0 = ps // 2048, (pz + 2047) // 2048
        where_refs = refs[(sec0, cnt0)]
        other = sorted({n for n, _ in where_refs} - {"DATA00.DAT", "SLPS_029.52", fname})
        if other:
            problems.append("DATA00 piece %06x is also referenced from %s (not moved)" % (ps, ", ".join(other)))
            continue
        piece = bytearray((d0 if fname == "DATA00.DAT" else own if own is not None else orig)[ps:ps + pz])
        for o, en, where, bs, pp in items:
            text = fit(en, orig[o:o + 8192], where, problems)
            while len(piece) % 4:
                piece.append(0)
            struct.pack_into("<I", piece, pp - ps, len(piece) - (bs - ps))
            piece += entext.records(text)
        struct.pack_into("<I", piece, 0, len(piece))
        sec, cnt = len(d3) // 2048, (len(piece) + 2047) // 2048
        d3 += piece + bytes(cnt * 2048 - len(piece))
        for n, ro in where_refs:
            if n == "DATA00.DAT":
                struct.pack_into("<IHH", d0, ro, 3, sec, cnt)
            elif n == fname and own is not None:
                struct.pack_into("<IHH", own, ro, 3, sec, cnt)
            else:
                prog_refs.append((ro, (3, sec, cnt)))
        print(fname[:6] + " piece %06x: %d messages, %d -> %d bytes, DATA03 sector %d (%d references)"
              % (ps, len(items), pz, len(piece), sec, len(where_refs)))
    return prog_refs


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
    import title3                          # English title logo (pictures in DATA00)
    import gallerymenu                     # gallery menu list (picture atlas in DATA00)
    import pictures3                       # Jura title subtitle, NEW GAME notice, Siren Planet card
    pics = os.environ.get("YM_PICS", "00,0Z,0V,UI").split(",")     # which picture patches (testing)
    p00 = pictures3.patch_data00 if "00" in pics else (lambda b: b)
    import banners                         # MISSION banner (picture), Saraba's English
    import uisheet                         # battle interface pictures (team wheel letters, Boost, titles), as Saraba
    import mapname                         # star map title (picture)
    import savesheet                       # make-save-data / memory card screen titles and game names
    import resultsheet                     # battle results header 戦績
    pb = ((lambda b: resultsheet.build(savesheet.build(mapname.patch(uisheet.build(banners.build(b))))))
          if "UI" in pics else (lambda b: b))
    d0 = bytearray(pb(p00(gallerymenu.patch(title3.patch(open(os.path.join(dd, "D", "DATA00.DAT"), "rb").read())))))
    # memory-card save title (Shift-JIS header, 6 copies in DATA00): same length, "ＦＩＬＥ" at the same place
    ja_t = "宇宙戦艦ヤマト　〜永遠のジュラ編〜　　ＦＩＬＥ".encode("shift_jis")
    en_t = "ＹＡＭＡＴＯ　Ｊｕｒａ　Ｓｔｏｒｙ　　ＦＩＬＥ".encode("shift_jis")
    assert len(ja_t) == len(en_t)
    d0 = bytearray(bytes(d0).replace(ja_t, en_t))
    # text colour (user: light grey is hard to read, make it white): palette $3820 (grey ramp, index 14 brightest
    # = 152/255) has two copies in DATA00; indices 3-14 are stretched to reach white (1-2, the shadow, unchanged)
    ja_p = bytes.fromhex("000021844288638ca594c698e79c29a54aa98cb1adb5ceb910c231c673ce")   # indices 0-14
    en_p = bytes(ja_p[:6]) + b"".join(
        struct.pack("<H", 0x8000 | v | v << 5 | v << 10)
        for v in (round(3 + (i - 3) * 28 / 11) for i in range(3, 15)))
    assert len(en_p) == len(ja_p) and d0.count(ja_p) == 2
    d0 = bytearray(bytes(d0).replace(ja_p, en_p))
    # menus / battle / system texts (DATA00): Saraba's method - rewritten in place through the game's own message
    # tables, two letters per character slot (tools/menutext.py); DATA00 keeps its size and layout
    import menutext
    cells = {}
    if "D00" not in os.environ.get("YM_SKIP", "").split(","):
        out, cells = menutext.build_all({"DATA00": bytes(d0)}, report=True)
        d0 = bytearray(out["DATA00"])
    d3 = bytearray(menutext.patch_fonts(enfont.patch(open(os.path.join(dd, "D", "DATA03.DAT"), "rb").read()), cells))
    ja_msgs = {f: [o for o, _ in v] for f, v in json.load(open(os.path.join(paths.ROOT, "work", "messages.json"))).items()}
    problems = []
    nmsg = nblk = 0
    files = {}
    for fname in sorted({f for f, _ in tr} & {"DATA0Z.DAT"}):
        p = os.path.join(dd, "D", fname)
        d = open(p, "rb").read()
        if fname == "DATA0Z.DAT" and "UI" in pics:
            import endcards                # Jura ending credits / advert pictures (their sprites are in a block
            d = endcards.patch(d)          # main part, which is copied to DATA03 below)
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
    import gallery                         # the movie gallery's Iscandar scenes (DATA05); first, because pieces
    import data00                          # it moves are listed in DATA00 tables that insert_data00 may copy
    d05 = open(os.path.join(dd, "D", "DATA05.DAT"), "rb").read()
    gp = []
    d05, gedits = gallery.build(d05, gp, data00.piece_refs(d05, data00.sources(), 12, slack=1))
    d05 = bytearray(d05)
    for n, ro, ent in gedits:
        struct.pack_into("<IHH", d0 if n == "DATA00.DAT" else d05, ro, *ent)
    files["D/DATA05.DAT"] = bytes(d05)
    import gallerycaps                     # gallery scenes' place / date captions (pictures in DATA11)
    files["D/DATA11.DAT"] = gallerycaps.patch(open(os.path.join(dd, "D", "DATA11.DAT"), "rb").read())
    for pr in gp:
        print("GALLERY", pr)
    skip = os.environ.get("YM_SKIP", "").split(",")      # testing: leave out "D00" / "D0Y" text
    # DATA0Y: 10 of its pieces are referenced from inside DATA00 piece $122800 (stays in place now: the DATA00
    # texts are rewritten in place by menutext above), those references are updated in d0
    prog_refs = []
    d0y = bytearray(open(os.path.join(dd, "D", "DATA0Y.DAT"), "rb").read())
    if "D0Y" not in skip:
        prog_refs += insert_data00(tr, d0, d3, problems, "DATA0Y.DAT", 5, d0y)
    for pr in problems:
        print("PROBLEM", pr)
    if name == "--check":
        return
    if start is not None:
        # the game plays the table's entries in order (a counter): entries 0 and 1 become blocks N and N+1,
        # so NEW GAME plays the two scenes under review in a row
        for k in (0, 1):
            if start + k < len(entries):
                for e in entries[k][0]:
                    struct.pack_into("<IHH", d0, e, *entries[start + k][1])
        print("TEST DISC: Jura NEW GAME plays scene blocks", start, "and", start + 1)
    prog2 = bytearray(progpatch.patch(prog))
    for o, ent in prog_refs:
        struct.pack_into("<IHH", prog2, o, *ent)
    files.update({"D/DATA00.DAT": bytes(d0), "D/DATA03.DAT": bytes(d3), "SLPS_029.52": bytes(prog2)})
    nloops = 0
    if "0V" in pics:
        files["D/DATA0V.DAT"] = pictures3.patch_data0v(open(os.path.join(dd, "D", "DATA0V.DAT"), "rb").read())
    pz0 = pictures3.patch_data0z if "0Z" in pics else (lambda b: b)
    if "UI" in pics:
        import endcards
        pz = lambda b: endcards.patch(pz0(b))
    else:
        pz = pz0
    for b, data0 in (("DATA0Z.DAT", pz(open(os.path.join(dd, "D", "DATA0Z.DAT"), "rb").read())),
                     ("DATA0Y.DAT", bytes(d0y))):   # typing speed in the story/callout files
        data, n = type_speed(data0)
        if n or b == "DATA0Z.DAT":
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
