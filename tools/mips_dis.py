"""Shows the machine instructions of a function of the game program (MIPS R3000), to check
details Ghidra's C-like output can hide (byte vs word accesses, signedness, delay slots).
Analysis aid only: reads the program from extracted/ (never committed).

  python -I tools/mips_dis.py ADDRESS [COUNT] [PROGRAM]   (default count: the function's size from
                                                          Ghidra; default program: SLPS_019.00)
Borrowed from the Road Rash port.
"""
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROG = sys.argv[3] if len(sys.argv) > 3 else os.path.join(ROOT, "work", "disc1", "SLPS_027.61")
BASE = struct.unpack_from("<I", open(PROG, "rb").read(), 0x18)[0]
R = ["zero", "at", "v0", "v1", "a0", "a1", "a2", "a3", "t0", "t1", "t2", "t3", "t4", "t5", "t6", "t7",
     "s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "t8", "t9", "k0", "k1", "gp", "sp", "fp", "ra"]


def find_gp():
    """the program's gp register (small-data area), set by its start code: lui gp; addiu gp"""
    d = open(PROG, "rb").read()
    pc = struct.unpack_from("<I", d, 0x10)[0]
    hi = None
    for i in range(64):
        w = struct.unpack_from("<I", d, 0x800 + pc - BASE + i * 4)[0]
        if w >> 16 == 0x3C1C:            # lui gp, hi
            hi = (w & 0xFFFF) << 16
        elif hi is not None and w >> 16 == 0x279C:  # addiu gp, gp, lo (signed)
            lo = w & 0xFFFF
            return (hi + (lo - 0x10000 if lo & 0x8000 else lo)) & 0xFFFFFFFF
    return 0


GP = find_gp()


def sizes():
    out = {}
    p = os.path.join(ROOT, "out", "ghidra", os.path.basename(PROG).split(".")[0], "functions.tsv")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8").read().splitlines()[1:]:
            f = line.split("\t")
            out[int(f[0], 16)] = int(f[1])
    return out


def names():
    out = {}
    p = os.path.join(ROOT, "out", "ghidra", os.path.basename(PROG).split(".")[0], "functions.tsv")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8").read().splitlines()[1:]:
            f = line.split("\t")
            out[int(f[0], 16)] = f[2]
    return out


def dis(a, w, nm):
    op, rs, rt, rd, sa, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
    imm = w & 0xFFFF
    simm = imm - 0x10000 if imm & 0x8000 else imm
    tgt = (a + 4 + (simm << 2)) & 0xFFFFFFFF
    if w == 0:
        return "nop"
    if op == 0:
        f = {0: "sll", 2: "srl", 3: "sra"}
        if fn in f:
            return f"{f[fn]} {R[rd]}, {R[rt]}, {sa}"
        f = {4: "sllv", 6: "srlv", 7: "srav"}
        if fn in f:
            return f"{f[fn]} {R[rd]}, {R[rt]}, {R[rs]}"
        if fn == 8:
            return f"jr {R[rs]}"
        if fn == 9:
            return f"jalr {R[rd]}, {R[rs]}"
        if fn in (12, 13):
            return ["syscall", "break"][fn - 12]
        f = {16: "mfhi", 18: "mflo"}
        if fn in f:
            return f"{f[fn]} {R[rd]}"
        f = {17: "mthi", 19: "mtlo"}
        if fn in f:
            return f"{f[fn]} {R[rs]}"
        f = {24: "mult", 25: "multu", 26: "div", 27: "divu"}
        if fn in f:
            return f"{f[fn]} {R[rs]}, {R[rt]}"
        f = {32: "add", 33: "addu", 34: "sub", 35: "subu", 36: "and", 37: "or", 38: "xor", 39: "nor", 42: "slt", 43: "sltu"}
        if fn in f:
            return f"{f[fn]} {R[rd]}, {R[rs]}, {R[rt]}"
        return f"?special {w:08x}"
    if op == 1:
        n = {0: "bltz", 1: "bgez", 16: "bltzal", 17: "bgezal"}.get(rt, "b?")
        return f"{n} {R[rs]}, {tgt:08x}"
    if op in (2, 3):
        t = (a & 0xF0000000) | ((w & 0x3FFFFFF) << 2)
        return f"{'j' if op == 2 else 'jal'} {t:08x} {nm.get(t, '')}"
    b = {4: "beq", 5: "bne"}
    if op in b:
        return f"{b[op]} {R[rs]}, {R[rt]}, {tgt:08x}"
    b = {6: "blez", 7: "bgtz"}
    if op in b:
        return f"{b[op]} {R[rs]}, {tgt:08x}"
    i = {8: "addi", 9: "addiu", 10: "slti", 11: "sltiu"}
    if op in i:
        return f"{i[op]} {R[rt]}, {R[rs]}, {simm}"
    i = {12: "andi", 13: "ori", 14: "xori"}
    if op in i:
        return f"{i[op]} {R[rt]}, {R[rs]}, 0x{imm:x}"
    if op == 15:
        return f"lui {R[rt]}, 0x{imm:04x}"
    m = {32: "lb", 33: "lh", 34: "lwl", 35: "lw", 36: "lbu", 37: "lhu", 38: "lwr", 40: "sb", 41: "sh", 42: "swl",
         43: "sw", 46: "swr", 50: "lwc2", 58: "swc2"}
    if op in m:
        return f"{m[op]} {R[rt] if op < 50 else 'gte' + str(rt)}, {simm}({R[rs]})"
    if op == 16:
        return f"cop0 {w:08x}"
    if op == 18:
        if w & 0x2000000:
            return f"gte cmd {w & 0x1FFFFFF:07x}"
        return {0: "mfc2", 2: "cfc2", 4: "mtc2", 6: "ctc2"}.get(rs, "cop2?") + f" {R[rt]}, gte{rd}"
    return f"?{w:08x}"


def main():
    d = open(PROG, "rb").read()[0x800:]
    a = int(sys.argv[1], 16)
    count = int(sys.argv[2]) if len(sys.argv) > 2 else sizes().get(a, 0) // 4
    nm = names()
    hi = {}   # lui values per register, to show full addresses
    n, end = 0, None
    while True:
        w = struct.unpack_from("<I", d, a - BASE)[0]
        text = dis(a, w, nm)
        op, rs, rt = w >> 26, (w >> 21) & 31, (w >> 16) & 31
        note = ""
        if op == 15:
            hi[rt] = (w & 0xFFFF) << 16
        elif rs == 28 and op in (8, 9, 32, 33, 35, 36, 37, 40, 41, 43):
            imm = w & 0xFFFF
            note = f"   ; {(GP + (imm - 0x10000 if imm & 0x8000 else imm)) & 0xFFFFFFFF:08x}"
        elif rs in hi and op in (8, 9, 32, 33, 35, 36, 37, 40, 41, 43):
            imm = w & 0xFFFF
            note = f"   ; {(hi[rs] + (imm - 0x10000 if imm & 0x8000 else imm)) & 0xFFFFFFFF:08x}"
        print(f"{a:08x}  {w:08x}  {text}{note}")
        n += 1
        a += 4
        if end is not None and a > end:
            break
        if count and n >= count:
            break
        if not count and w == 0x03E00008:
            end = a
        if n > 4000:
            break


if __name__ == "__main__":
    main()
