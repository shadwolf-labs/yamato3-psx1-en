"""Rebuild an archive (DATA05 by default) with some pieces replaced (bigger or smaller), and fix every
(archive, sector, count) reference to it in all disc files (tools/refs.py).

  rebuild(changed={old_sector: new_bytes}, arc=5) -> {disc file name: new bytes}  (only files that changed)

Pieces keep their order; each piece takes ceil(len/2048) sectors (unchanged pieces keep their old count,
unreferenced sectors are kept where they were relative to their neighbours). References inside the pieces
themselves are fixed too. The program's references are fixed in the returned SLPS_019.00 (unpatched form:
apply exepatch.build() to it afterwards).
"""
import collections
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refs import DISC, refs, scan


def rebuild(changed, arc=5, current=None):
    """current: {disc file name: bytes} to use instead of the original files (earlier changes)."""
    current = current or {}
    load = lambda f: current[f] if f in current else open(os.path.join(DISC, f), "rb").read()
    name = "DATA%02d.DAT" % arc
    old = load(name)
    total = len(old) // 2048
    all_refs = refs()
    pieces = {}
    for r in all_refs:
        if r["arc"] == arc:
            pieces[r["sector"]] = max(pieces.get(r["sector"], 0), r["count"])
    # split the archive into runs: referenced pieces and the leftover gaps
    runs, k = [], 0
    starts = sorted(pieces)
    while k < total:
        if k in pieces:
            runs.append((k, pieces[k], True))
            k += pieces[k]
        else:
            j = k + 1
            while j < total and j not in pieces:
                j += 1
            runs.append((k, j - k, False))
            k = j
    newpos, out = {}, bytearray()
    for s, n, is_piece in runs:
        data = changed.get(s) if is_piece else None
        if data is None:
            data = old[s * 2048:(s + n) * 2048]
            cnt = n
        else:
            cnt = (len(data) + 2047) // 2048
            data = data + bytes(cnt * 2048 - len(data))
        newpos[s] = (len(out) // 2048, cnt)
        out += data
    assert len(out) // 2048 < 0x10000

    def fix(buf, fname):
        b = bytearray(buf)
        for r in scan(fname, bytes(buf)):
            if r["arc"] == arc and r["sector"] in newpos:
                s, c = newpos[r["sector"]]
                # keep a reference that read fewer sectors than the piece reading fewer, unless it changed size
                if r["count"] == pieces[r["sector"]] or r["sector"] in changed:
                    c2 = c
                else:
                    c2 = r["count"]
                struct.pack_into("<HH", b, r["off"] + 4, s, c2)
        return bytes(b)

    result = {}
    files = collections.OrderedDict()
    for r in all_refs:
        if r["arc"] == arc:
            files[r["file"]] = True
    for fname in files:
        data = out if fname == name else load(fname)
        new = fix(data, fname)
        if fname == name or new != load(fname):
            result[fname] = new
    result.setdefault(name, bytes(out))
    return result, newpos
