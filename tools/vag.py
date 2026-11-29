r"""Decode the SPU-ADPCM voice banks (\V\*_STR.DAT: raw 16-byte ADPCM blocks, no header) and split them into clips
at end flags (flag bit 0). python -X utf8 -I tools/vag.py BANK.DAT [OUTDIR RATE]  -> clip list; with OUTDIR also WAVs."""
import os, struct, sys, wave
F = [(0, 0), (60, 0), (115, -52), (98, -55), (122, -60)]


def decode_block(b, s1, s2, out):
    shift, filt = b[0] & 15, min(b[0] >> 4, 4)
    f0, f1 = F[filt]
    for i in range(28):
        n = (b[2 + i // 2] >> ((i & 1) * 4)) & 15
        if n >= 8:
            n -= 16
        v = (n << 12) >> shift
        v += (s1 * f0 + s2 * f1 + 32) >> 6
        v = max(-32768, min(32767, v))
        out.append(v)
        s2, s1 = s1, v
    return s1, s2


def clips(d):
    """(start block, end block) for each clip: runs ending in a block with flag bit 0 (end)."""
    res, start = [], None
    for k in range(0, len(d) // 16):
        f = d[k * 16 + 1]
        if f == 4:                      # loop start = first block of a clip
            start = k
        elif f == 1 and start is not None:  # end
            res.append((start, k + 1))
            start = None
    return res


def main():
    d = open(sys.argv[1], "rb").read()
    cl = clips(d)
    rate = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    print(len(cl), "clips;", len(d) // 16 * 28, "samples")
    if len(sys.argv) > 2:
        os.makedirs(sys.argv[2], exist_ok=True)
        for i, (a, b) in enumerate(cl):
            out, s1, s2 = [], 0, 0
            for k in range(a, b):
                s1, s2 = decode_block(d[k * 16:k * 16 + 16], s1, s2, out)
            peak = max(abs(x) for x in out) if out else 0
            if peak < 200:
                continue  # silence / padding
            with wave.open(os.path.join(sys.argv[2], "%04d_%08x.wav" % (i, a * 16)), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
                w.writeframes(struct.pack("<%dh" % len(out), *out))


if __name__ == "__main__":
    main()
