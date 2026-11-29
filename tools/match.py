"""Find code of another program (Saraba's by default) in ours by instruction patterns: jumps/calls and immediates
masked. python -X utf8 -I tools/match.py ADDR [ADDR...] [--n 12] [--src PROGRAM --base HEX]
Prints, for each address, where the same instruction window (centred on it) is in SLPS_029.52."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

SRC = os.path.join(paths.ROOT, "..", "Game 2", "work", "disc1", "SLPS_027.61")


def words(b):
    return [struct.unpack_from("<I", b, o)[0] for o in range(0x800, len(b) - 3, 4)]


def mask(w):
    op = w >> 26
    if op in (2, 3):
        return op << 26
    if op == 0:
        return w
    if op in (4, 5, 6, 7, 1):      # branches: offset may differ
        return w & 0xFFFF0000
    return w & 0xFFFF0000          # immediates (lui/addiu/lw/sw offsets) may differ


def find(src, dst, addr, n=12, sbase=0x80100000, dbase=0x80100000):
    s, d = words(src), words(dst)
    i = (addr - sbase) // 4
    pat = [mask(w) for w in s[i - n // 2:i + n // 2]]
    md = [mask(w) for w in d]
    return [dbase + 4 * (j + n // 2) for j in range(len(md) - n) if md[j:j + n] == pat]


if __name__ == "__main__":
    a = sys.argv[1:]
    n = 12
    if "--n" in a:
        k = a.index("--n"); n = int(a[k + 1]); del a[k:k + 2]
    src = SRC
    sbase = 0x80100000
    if "--src" in a:
        k = a.index("--src"); src = a[k + 1]; del a[k:k + 2]
    if "--base" in a:
        k = a.index("--base"); sbase = int(a[k + 1], 16); del a[k:k + 2]
    S = open(src, "rb").read()
    D = open(os.path.join(paths.DISCDIR, "SLPS_029.52"), "rb").read()
    for x in a:
        addr = int(x, 16)
        print("%08x ->" % addr, " ".join("%08x" % h for h in find(S, D, addr, n, sbase)))
