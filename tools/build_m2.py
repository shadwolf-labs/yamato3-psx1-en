"""Milestone 2 test disc: the first two messages of the first bridge scene (scn_a01) in English.

Message 1 (5 lines, longer than the Japanese) is appended after the end of the script's data and its entry in
the script's offset table is changed; the script grows, so DATA05 is rebuilt and every reference updated.
Message 2 is replaced in place (fits in the Japanese space).

  python -I tools/build_m2.py NAME
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_disc
import dat05
import entext
import exepatch
from refs import DISC

SCN_A01 = 18          # DATA05 sector of scn_a01.dat
MSG1, MSG2 = 0xA0BC, 0xA410   # offsets in the script
EN1 = ("Enemy fleet confirmed!\f"
       "Port 15, range 25,000!\n"
       "Target: 1 super-dreadnought!\n"
       "8 cruisers, 18 destroyers!\n"
       "Closing in battle formation!")
EN2 = "Their strength...\n3 times ours or more..."


def script_end(s):
    """first byte after the script's data (the zero fill of the last sector), 16-aligned"""
    i = len(s)
    while s[i - 1] == 0:
        i -= 1
    return (i + 16 + 15) & ~15


def main():
    name = sys.argv[1]
    d5 = open(os.path.join(DISC, "DATA05.DAT"), "rb").read()
    pieces = {r["sector"]: r["count"] for r in dat05.refs() if r["arc"] == 5}
    s = bytearray(d5[SCN_A01 * 2048:(SCN_A01 + pieces[SCN_A01]) * 2048])
    # message 2 in place
    old2 = s.index(b"\xff\xff\x00\x00", MSG2) + 4 - MSG2
    new2 = entext.records(EN2)
    assert len(new2) <= old2, (len(new2), old2)
    s[MSG2:MSG2 + len(new2)] = new2
    # message 1 appended, pointer changed
    at = script_end(s)
    new1 = entext.records(EN1)
    hits = [i for i in range(0, len(s), 4) if struct.unpack_from("<I", s, i)[0] == MSG1]
    assert len(hits) == 1, hits
    struct.pack_into("<I", s, hits[0], at)
    s = s[:at] + new1
    print(f"scn_a01: message 1 pointer at +{hits[0]:x} -> {at:x}, script now {len(s)} bytes "
          f"({(len(s) + 2047) // 2048} sectors, was {pieces[SCN_A01]})")
    files, pos = dat05.rebuild({SCN_A01: bytes(s)})
    prog = files.pop("SLPS_019.00", None)
    files["SLPS_019.00"] = exepatch.build(prog)
    for k, v in files.items():
        print(f"  {k}: {len(v)} bytes")
    print(build_disc.build(name, files))


if __name__ == "__main__":
    main()
