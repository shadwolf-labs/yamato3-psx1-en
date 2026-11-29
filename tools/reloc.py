"""Original-release program addresses -> the same place in the program of the version being built (paths.VER).

The Rev 1 program is the original with code moved around (98% of it is the same instructions); an address is
found by matching 16 instructions around it with their address/immediate fields masked out.

  R(addr)       code address (rev0) -> current version (unchanged for rev0)
  word_at(addr) the 32-bit word at an address of the current version's program
  python -X utf8 -I tools/reloc.py      print the table for the addresses the patch uses
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

W = 16
_cache = {}


def _load(path):
    if path not in _cache:
        d = open(path, "rb").read()
        t = struct.unpack_from("<I", d, 0x18)[0]
        sk = []
        for i in range(0x800, len(d) - 3, 4):
            w = struct.unpack_from("<I", d, i)[0]
            op = w >> 26
            if op in (2, 3):
                w &= 0xFC000000
            elif op in (0x0F, 0x09, 0x0D, 0x23, 0x2B, 0x21, 0x25, 0x29, 0x24, 0x20, 0x28, 0x0A, 0x0B, 0x08, 0x0C,
                        0x04, 0x05, 0x06, 0x07, 0x01):
                w &= 0xFFFF0000
            sk.append(w)
        idx = {}
        for i in range(len(sk) - W):
            idx.setdefault(tuple(sk[i:i + W]), []).append(i)
        _cache[path] = (d, t, sk, idx)
    return _cache[path]


def _p(ver):
    return os.path.join(paths.ROOT, "work", "disc" if ver == "rev0" else "disc_rev1", "SLPS_019.00")


def R(addr):
    if paths.VER == "rev0":
        return addr
    d0, t0, s0, _ = _load(_p("rev0"))
    d1, t1, s1, idx1 = _load(_p(paths.VER))
    i = (addr - t0) // 4
    for k in range(W):
        h = idx1.get(tuple(s0[i - k:i - k + W]), [])
        if len(h) == 1:
            return t1 + (h[0] + k) * 4
    raise ValueError("cannot relocate %08x" % addr)


def word_at(addr):
    d, t, _, _ = _load(_p(paths.VER))
    return struct.unpack_from("<I", d, addr - t + 0x800)[0]


def load_addr():
    d, t, _, _ = _load(_p(paths.VER))
    return t


def find_word(value):
    """addresses in the current program whose 32-bit word equals value"""
    d, t, _, _ = _load(_p(paths.VER))
    b = struct.pack("<I", value)
    out, i = [], d.find(b, 0x800)
    while i >= 0:
        if i % 4 == 0:
            out.append(t + i - 0x800)
        i = d.find(b, i + 1)
    return out


def data_addr(code_addr, rev0_value):
    """a data address the original loads with lui/addiu (or lw/sw) around code_addr: same instruction pair
    in the current version gives the current address"""
    if paths.VER == "rev0":
        return rev0_value
    a = R(code_addr)
    hi = lo = None
    for k in range(-6, 7):
        w = word_at(a + 4 * k)
        if w >> 26 == 0x0F and (w & 0xFFFF) == ((rev0_value + 0x8000) >> 16 & 0xFFFF):
            hi = w & 0xFFFF
    raise NotImplementedError


if __name__ == "__main__":
    for name, a in [("font hook", 0x80168A8C), ("font return", 0x80168A94), ("heap size", 0x8011C4F8),
                    ("title credit", 0x80157C08), ("AddPrim", 0x8016924C), ("LoadImage", 0x80166094),
                    ("scene loader malloc", 0x8011B480), ("jump return", 0x80147A9C),
                    ("movie start", 0x801465F4), ("$8014C4BC", 0x8014C4BC), ("movie frame", 0x8014685C),
                    ("$8014A61C", 0x8014A61C), ("movie strip", 0x80146C98), ("XA handler", 0x8014C0E4),
                    ("gp setup", 0x8017C788)]:
        try:
            r = R(a)
            print("%-20s %08x -> %08x  %08x" % (name, a, r, word_at(r)))
        except ValueError as e:
            print("%-20s %s" % (name, e))
    print("load address %08x" % load_addr())
