"""Which .vrm images on the disc are in a video-memory dump (exact byte match of the first rows).
  python -X utf8 -I tools/vrmfind.py DUMP.vram [X0 Y0 X1 Y1]     (region in 16-bit units; default all)"""
import glob
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths


def images():
    for f in sorted(glob.glob(os.path.join(paths.DISCDIR, "D", "*.DAT"))):
        d = open(f, "rb").read()
        for s in range(len(d) // 2048):
            o = s * 2048
            sz, t = struct.unpack_from("<II", d, o)
            if t not in (0x1b, 0x1c) or not 0 < sz < 0x200000:
                continue
            i = 4
            while i < sz and o + i + 16 <= len(d):
                tt = struct.unpack_from("<I", d, o + i)[0]
                if tt == 0x1b:
                    x, y, w, h, off = struct.unpack_from("<HHHHI", d, o + i + 4)
                    yield os.path.basename(f), s, x, y, w, h, d, o + off
                    i += 16
                elif tt == 0x1c:
                    i += 12
                elif tt == 0x16:
                    i += 4
                else:
                    break


def main():
    v = open(sys.argv[1], "rb").read()
    reg = [int(a) for a in sys.argv[2:6]] if len(sys.argv) > 5 else [0, 0, 1024, 512]
    for name, s, x, y, w, h, d, off in images():
        if x + w <= reg[0] or x >= reg[2] or y + h <= reg[1] or y >= reg[3] or w == 0 or h == 0:
            continue
        rows = min(h, 8)
        ok = all(d[off + r * w * 2: off + (r + 1) * w * 2] == v[((y + r) * 1024 + x) * 2:((y + r) * 1024 + x + w) * 2]
                 for r in range(rows)) and off + rows * w * 2 <= len(d)
        if ok:
            print("%s sector %d: image at (%d,%d) %dx%d" % (name, s, x, y, w, h))


if __name__ == "__main__":
    main()
