"""Walk the game's memory heap in a RAM dump (from tools/redux.py 'dump') and show used/free blocks.

  python -I tools/heapwalk.py DUMP.ram [DUMP.ram ...]

Allocator: $80147A9C (a0 = bytes). Globals: heap start $80194868? / end $80194860, free-list head
$8019486C, biggest request so far $80194864. Block header (12 bytes): +0 next header, +4 previous header,
+8 size in 4-byte words, bit 31 set = in use. The data follows the header.
"""
import struct
import sys


def walk(path):
    r = open(path, "rb").read()
    rd = lambda a: struct.unpack_from("<I", r, a & 0x1FFFFF)[0]
    g = {k: rd(a) for k, a in (("a", 0x80194860), ("peak", 0x80194864), ("b", 0x80194868), ("head", 0x8019486C))}
    print(path, " ".join("%s=%08x" % kv for kv in g.items()))
    # find the first block: go back from the free-list head through 'previous' links
    h = g["head"]
    seen = 0
    while 0x80000000 < rd(h + 4) < 0x80200000 and rd(h + 4) < h and seen < 10000:
        h = rd(h + 4)
        seen += 1
    used = free = 0
    big = []
    rows = []
    while 0x80000000 <= h < 0x80200000 and len(rows) < 5000:
        nxt, sz = rd(h), rd(h + 8)
        words = sz & 0x7FFFFFFF
        inuse = bool(sz >> 31)
        rows.append((h, words * 4, inuse))
        if inuse:
            used += words * 4
        else:
            free += words * 4
            big.append(words * 4)
        if not (h < nxt < 0x80200000):
            break
        h = nxt
    print("  blocks %d  from %08x to %08x  used %d KB  free %d KB  largest free %d KB" % (
        len(rows), rows[0][0], rows[-1][0] + rows[-1][1] + 12, used // 1024, free // 1024,
        max(big or [0]) // 1024))
    for h, n, u in rows:
        if n >= 4096:
            print("   %08x %7d %s" % (h, n, "used" if u else "FREE"))


for p in sys.argv[1:]:
    walk(p)
