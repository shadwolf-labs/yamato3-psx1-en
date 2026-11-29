"""Build a test disc: a NEW copy of the original image with some files replaced. The original is only read.

  python -I tools/build_disc.py NAME [--put DISC_PATH=LOCAL_FILE ...] [--move DISC_PATH ...] [--all]
      (DISC_PATH like D/DATA0Z.DAT)  -> test_NAME/Yamato3_NAME.bin + .cue
      --all rewrites every data file unchanged (a check: the result must equal the original)

As a library: build(name, files={"/D/DATA0Z.DAT": bytes, ...}, move=set()) -> path of the .cue

- A replaced file that fits in its original sectors is written in place (rest of its last sector zeroed).
- A file that grows (or is listed in move) goes to the start of the padding file ZZZZ3MIN.BIN at the end of
  the disc; ZZZZ3MIN.BIN starts later and gets smaller. The disc keeps its exact size.
- The directory records (start sector, size) are updated. The game opens files by name, so it finds them.
- Only Form 1 data files can be replaced (not the XA movies). Every written sector gets correct
  header, subheader (data; last sector = end of file) and EDC/ECC (tools/cdsector.py).
"""
import os
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from cdsector import fix_form1

SECTOR = 2352
PAD = "/ZZZZ3MIN.BIN"


def msf(lba):
    a = lba + 150
    bcd = lambda v: (v // 10) << 4 | v % 10
    return bytes((bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75), 2))


def make_sector(lba, data, last):
    s = bytearray(SECTOR)
    s[0:12] = b"\x00" + b"\xff" * 10 + b"\x00"
    s[12:16] = msf(lba)
    sub = bytes((0, 0, 0x89 if last else 0x08, 0))
    s[16:24] = sub + sub
    s[24:24 + len(data)] = data
    return fix_form1(s)


class Image:
    def __init__(self, path):
        self.f = open(path, "r+b")

    def raw(self, lba):
        self.f.seek(lba * SECTOR)
        return bytearray(self.f.read(SECTOR))

    def put(self, lba, sector):
        self.f.seek(lba * SECTOR)
        self.f.write(sector)

    def user(self, lba):
        return self.raw(lba)[24:24 + 2048]

    def records(self):
        """{path: (dir_sector, offset_in_sector, lba, size)} for every file."""
        out = {}
        pvd = self.user(16)
        root = pvd[156:156 + 34]

        def walk(rec, path):
            lba, size = struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
            for k in range((size + 2047) // 2048):
                sec = self.user(lba + k)
                pos = 0
                while pos < 2048 and sec[pos]:
                    n = sec[pos]
                    r = sec[pos:pos + n]
                    name = r[33:33 + r[32]]
                    if name not in (b"\x00", b"\x01"):
                        full = path + "/" + name.decode("ascii").split(";")[0]
                        if r[25] & 2:
                            walk(r, full)
                        else:
                            out[full] = (lba + k, pos, struct.unpack_from("<I", r, 2)[0],
                                         struct.unpack_from("<I", r, 10)[0])
                    pos += n
        walk(root, "")
        return out

    def set_record(self, rec, lba, size):
        dsec, pos = rec[0], rec[1]
        s = self.raw(dsec)
        o = 24 + pos
        struct.pack_into("<I", s, o + 2, lba)
        struct.pack_into(">I", s, o + 6, lba)
        struct.pack_into("<I", s, o + 10, size)
        struct.pack_into(">I", s, o + 14, size)
        self.put(dsec, fix_form1(s))

    def write_file(self, lba, data):
        n = max(1, (len(data) + 2047) // 2048)
        for k in range(n):
            self.put(lba + k, make_sector(lba + k, data[k * 2048:(k + 1) * 2048], k == n - 1))


def build(name, files=None, move=(), log=print):
    norm = lambda p: "/" + p.replace("\\", "/").lstrip("/")
    files = {norm(k): v for k, v in (files or {}).items()}
    move = {norm(m) for m in move}
    out_dir = os.path.join(paths.ROOT, "test_" + name)
    os.makedirs(out_dir, exist_ok=True)
    out_bin = os.path.join(out_dir, f"Yamato3_{name}.bin")
    shutil.copyfile(paths.BIN, out_bin)
    os.chmod(out_bin, 0o644)
    img = Image(out_bin)
    recs = img.records()
    pad = recs[PAD]
    free = pad[2]
    pad_end = pad[2] + (pad[3] + 2047) // 2048
    for path in sorted(set(files) | set(move)):
        rec = recs[path]
        data = files[path] if path in files else img_read(img, rec)
        old_n = (rec[3] + 2047) // 2048
        n = (len(data) + 2047) // 2048
        if n <= old_n and path not in move:
            img.write_file(rec[2], data)
            for k in range(n, old_n):  # sectors no longer used: keep them as zeroed data sectors
                img.put(rec[2] + k, make_sector(rec[2] + k, b"", False))
            img.set_record(rec, rec[2], len(data))
            log(f"{path}: {len(data)} bytes in place at {rec[2]}")
        else:
            if free + n > pad_end - 1:
                raise SystemExit(f"no room for {path} ({n} sectors)")
            img.write_file(free, data)
            img.set_record(rec, free, len(data))
            for k in range(old_n):  # blank the old copy, so nothing can still read it by a fixed position
                img.put(rec[2] + k, make_sector(rec[2] + k, b"", k == old_n - 1))
            log(f"{path}: {len(data)} bytes moved {rec[2]} -> {free}")
            free += n
    if free != pad[2]:
        img.set_record(pad, free, (pad_end - free) * 2048)
        log(f"{PAD}: now {free}..{pad_end - 1}")
    img.f.close()
    cue = out_bin[:-4] + ".cue"
    with open(cue, "w") as c:
        c.write(f'FILE "{os.path.basename(out_bin)}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    return cue


def img_read(img, rec):
    lba, size = rec[2], rec[3]
    return b"".join(bytes(img.user(lba + k)) for k in range((size + 2047) // 2048))[:size]


def main():
    a = sys.argv[1:]
    name = a.pop(0)
    files, move = {}, set()
    while a:
        k = a.pop(0)
        if k == "--put":
            p, local = a.pop(0).split("=", 1)
            files[p] = open(local, "rb").read()
        elif k == "--move":
            move.add(a.pop(0))
        elif k == "--all":
            for root, _, names in os.walk(paths.DISCDIR):
                for n in names:
                    if not n.upper().endswith(".STR"):
                        rel = os.path.relpath(os.path.join(root, n), paths.DISCDIR).replace(os.sep, "/")
                        files[rel] = open(os.path.join(root, n), "rb").read()
    print(build(name, files, move))


if __name__ == "__main__":
    main()
