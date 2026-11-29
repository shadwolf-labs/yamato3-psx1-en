"""How DATA00's messages are found (menus, battle, system text).

DATA00 is a row of pieces, each located by entries {u32 file 0, u16 sector, u16 count} in DATA00 itself, other
files or the program (the piece's first word = its size). Inside a piece, scene blocks may be nested
({u32 size, u32 5, u32 header size, ...}). A message is pointed to by a u32 offset measured from the start of the
innermost block (or piece) that contains it, stored inside that block.

  python -X utf8 -I tools/data00.py        report: pieces, how many messages resolve to exactly one pointer
"""
import collections
import glob
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

D00 = os.path.join(paths.DISCDIR, "D", "DATA00.DAT")


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def piece_refs(d, sources, fidx=0, slack=0):
    """{(sector, count): [(source name, offset)]} for every (fidx, sector, count) entry whose piece size fits
    (fidx = the file's number in the program's file table: DATA00 0, DATA05 12)."""
    out = collections.defaultdict(list)
    for name, b in sources.items():
        for o in range(0, len(b) - 8, 4):
            f, sec, cnt = struct.unpack_from("<IHH", b, o)
            if f == fidx and cnt and sec * 2048 + 4 <= len(d):
                sz = u32(d, sec * 2048)
                if (cnt - 1 - slack) * 2048 < sz <= cnt * 2048:   # slack: tables may load extra sectors
                    out[(sec, cnt)].append((name, o))
    return out


def sources():
    s = {os.path.basename(f): open(f, "rb").read() for f in glob.glob(os.path.join(paths.DISCDIR, "D", "*.DAT"))}
    s["SLPS_029.52"] = open(os.path.join(paths.DISCDIR, "SLPS_029.52"), "rb").read()
    return s


def blocks_in(d, start, size):
    """Nested type-5 blocks inside [start, start+size): [(offset, size)] (4-aligned)."""
    out = []
    for p in range(start + 4, start + size - 12, 4):
        if u32(d, p + 4) == 5:
            sz, hs = u32(d, p), u32(d, p + 8)
            if 16 <= sz and p + sz <= start + size and 12 <= hs < sz:
                out.append((p, sz))
    return out


def resolve(d, refs, msgs):
    """{message offset: (piece start, piece size, base, pointer offset)} or None if not unique."""
    pieces = sorted({(s * 2048, u32(d, s * 2048)) for s, c in refs})
    nested = {}
    out = {}
    for o in msgs:
        own = [(s, z) for s, z in pieces if s <= o < s + z]
        if not own:
            out[o] = None
            continue
        found = None
        for ps, pz in sorted(own, reverse=True):   # nearest piece first (with several candidates some are false)
            if ps not in nested:
                nested[ps] = blocks_in(d, ps, pz)
            cands = [(ps, pz)] + sorted([b for b in nested[ps] if b[0] <= o < b[0] + b[1]], key=lambda b: b[1])
            for bs, bz in reversed(cands):   # innermost first
                rel = struct.pack("<I", o - bs)
                hits = [k for k in range(bs, bs + bz, 4) if d[k:k + 4] == rel]
                if len(hits) == 1:
                    found = (ps, pz, bs, hits[0])
                    break
                if len(hits) > 1:
                    break
            if found:
                break
        out[o] = found
    return out


def resolve_all(d, refs, msgs, known=None):
    """Like resolve(), but looks at every candidate pointer (all nesting levels) and does not guess.
    A word equal to (message - block start) can be a coincidence: with several candidates, the one inside a table
    (a neighbour word also points at a known message start, same block) wins; still ambiguous -> None.
    (resolve() took the innermost block's hit: in the first battle's piece $122800 that overwrote other data with
    message offsets and the battle never started.)"""
    known = set(known or msgs)
    pieces = sorted({(s * 2048, u32(d, s * 2048)) for s, c in refs})
    nested = {}
    out = {}
    for o in msgs:
        own = [(s, z) for s, z in pieces if s <= o < s + z]
        hits = []
        for ps, pz in own:
            if ps not in nested:
                nested[ps] = blocks_in(d, ps, pz)
            for bs, bz in [(ps, pz)] + [b for b in nested[ps] if b[0] <= o < b[0] + b[1]]:
                rel = struct.pack("<I", o - bs)
                hits += [(ps, pz, bs, k) for k in range(bs, bs + bz, 4) if d[k:k + 4] == rel]
        hits = sorted(set(hits))
        if len(hits) == 1:
            out[o] = hits[0]
            continue

        def score(h):
            ps, pz, bs, k = h
            n = 0
            for dk in (-8, -4, 4, 8):
                if ps <= k + dk < ps + pz - 4 and bs + u32(d, k + dk) in known and bs + u32(d, k + dk) != o:
                    n += 1
            return n
        sc = sorted(((score(h), h) for h in hits), reverse=True)
        out[o] = sc[0][1] if sc and sc[0][0] > 0 and (len(sc) == 1 or sc[1][0] < sc[0][0]) else None
    return out


def main():
    d = open(D00, "rb").read()
    refs = piece_refs(d, sources())
    msgs = [o for o, _ in json.load(open(os.path.join(paths.ROOT, "work", "messages.json")))["DATA00.DAT"]]
    r = resolve(d, refs, msgs)
    ok = [o for o in msgs if r[o]]
    print(len(refs), "pieces;", len(ok), "of", len(msgs), "messages have exactly one pointer")
    nested = sum(1 for o in ok if r[o][2] != r[o][0])
    print(nested, "of them relative to a nested block")
    J = {l.split("\t")[1]: l.split("\t")[2].strip() for l in open(os.path.join(paths.ROOT, "work", "script_ja.txt"),
                                                                  encoding="utf8") if l.startswith("DATA00")}
    bad = [o for o in msgs if not r[o]]
    for o in bad:
        print("unresolved %06x %s" % (o, J["%06x" % o][:40]))
    json.dump({"%06x" % o: r[o] for o in msgs}, open(os.path.join(paths.ROOT, "work", "data00_ptrs.json"), "w"))


if __name__ == "__main__":
    main()
