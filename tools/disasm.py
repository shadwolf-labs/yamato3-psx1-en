"""Disassemble the original program (work/disc1/SLPS_027.61) around an address (capstone).
   python -X utf8 tools/disasm.py ADDRESS [COUNT=64] [BEFORE=0]"""
import sys as _sys, os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import paths
import struct, sys, os
import capstone
d = open(os.path.join(paths.DISCDIR, "SLPS_027.61"), "rb").read()
t_addr = struct.unpack_from("<I", d, 0x18)[0]
a = int(sys.argv[1], 16)
n = int(sys.argv[2]) if len(sys.argv) > 2 else 64
a -= 4 * (int(sys.argv[3]) if len(sys.argv) > 3 else 0)
off = a - t_addr + 0x800
md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)
for i in md.disasm(d[off:off + 4 * n], a):
    print("%08x  %-8s %s" % (i.address, i.mnemonic, i.op_str))
