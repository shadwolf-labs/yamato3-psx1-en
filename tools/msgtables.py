"""Message tables in DATA00: arrays of u32 offsets (from some base) followed by a 0 word and then the messages
they point to. Found by checking that every entry lands on a well-formed message (12-byte records: flags 0/$10,
code a multiple of 18, palette $3820, ending FFFF 0000) and that the entries ascend. Messages they don't cover are
listed so they can be fitted in place or traced by hand.

  python -X utf8 -I tools/msgtables.py        summary (work/msgtables.json)
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths


EMPTY = bytes([0xFF, 0xFF, 0, 0])


def is_msg(d, o, limit=200):
    if o < 0 or o + 4 > len(d):
        return False
    for _ in range(limit):
        fl, code = struct.unpack_from("<Hh", d, o)
        if fl == 0xFFFF:
            return code == 0
        if fl not in (0, 0x10) or code % 18 or struct.unpack_from("<H", d, o + 10)[0] != 0x3820:
            return False
        o += 12
    return False


def is_record(d, o):
    fl, code = struct.unpack_from("<Hh", d, o)
    return fl in (0, 0x10) and code % 18 == 0 and struct.unpack_from("<H", d, o + 10)[0] == 0x3820


def msg_end(d, o):
    while struct.unpack_from("<H", d, o)[0] != 0xFFFF:
        o += 12
    return o + 4


def find(d, msgs):
    """-> list of tables {pos, n, base, targets}; msgs = set of known message offsets"""
    out = []
    starts = set(msgs)
    for m in msgs:          # walk back over the messages just before m (empty ones too): the table is before the run
        p = m
        while p >= 4 and d[p - 4:p] == EMPTY:
            q = p - 4
            while q >= 12 and is_record(d, q - 12):
                q -= 12
            starts.add(q)
            p = q
    for m in sorted(starts):
        z = m - 4
        if z < 4 or struct.unpack_from("<I", d, z)[0] != 0:
            continue
        # the table is the k words just before the zero word; its FIRST entry points at m (the first message)
        best = None
        for k in range(1, 401):
            if z - 4 * k < 0:
                break
            ws = struct.unpack_from("<%dI" % k, d, z - 4 * k)
            if not (0 < ws[0] < 0x80000):
                continue
            base = m - ws[0]
            if all(ws[i] < ws[i + 1] for i in range(k - 1)) and all(is_msg(d, base + w) for w in ws):
                best = (z - 4 * k, k, base, [base + w for w in ws])
        if best:
            out.append(dict(pos=best[0], n=best[1], base=best[2], targets=best[3]))
    return out


if __name__ == "__main__":
    d = open(os.path.join(paths.DISCDIR, "D", "DATA00.DAT"), "rb").read()
    L = [(int(o, 16), t) for f, o, t in (l.rstrip("\n").split("\t", 2) for l in
         open(os.path.join(paths.ROOT, "work", "script_ja.txt"), encoding="utf8")) if f.startswith("DATA00")]
    msgs = {o for o, _ in L}
    T = find(d, msgs)
    cov = {}
    for t in T:
        for x in t["targets"]:
            cov.setdefault(x, []).append(t["pos"])
    unk = [(hex(o), t) for o, t in L if o not in cov]
    print(len(T), "tables;", len(cov), "messages covered;", len(unk), "not covered")
    json.dump(dict(tables=T, uncovered=unk), open(os.path.join(paths.ROOT, "work", "msgtables.json"), "w",
                                                   encoding="utf8"), ensure_ascii=False)
    for u in unk[:40]:
        print(u)


def seeds(d):
    """every position where a run of records starts (not right after another record): seeds for find() that do
    not depend on the text scan (Saraba commit 3930d2f: it missed e.g. mission briefing panels)"""
    import numpy as np
    w = np.frombuffer(d[:len(d) // 4 * 4], dtype="<u4")
    idx = np.arange(len(w) - 3)
    fl = w[idx] & 0xFFFF
    code = (w[idx] >> 16).astype(np.int32)
    code = np.where(code >= 0x8000, code - 0x10000, code)
    pal = w[idx + 2] >> 16
    rec = ((fl == 0) | (fl == 0x10)) & (code % 18 == 0) & (pal == 0x3820)
    prev = np.zeros_like(rec)
    prev[3:] = rec[:-3]
    return set(int(x) for x in np.nonzero(rec & ~prev)[0] * 4)
