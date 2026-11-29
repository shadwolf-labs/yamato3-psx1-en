"""Match voice clip transcripts (work/audio/tr/BANK/*.srt, Whisper) to on-screen messages (work/script_ja.txt).
  python -X utf8 -I tools/voicematch.py BANK [FILE ...]   e.g. A DATA0A.DAT   (default: all messages)
Prints each clip with its best message and a similarity score; clips scoring low probably have no text box."""
import difflib, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

bank = sys.argv[1]
want = set(sys.argv[2:])
msgs = []
for line in open(os.path.join(paths.ROOT, "work", "script_ja.txt"), encoding="utf8"):
    f, off, t = line.rstrip("\n").split("\t", 2)
    if not want or f in want:
        msgs.append((f, off, t))
norm = lambda s: re.sub(r"[\s/▼、。…！？!?‼⁉・「」─―ー〜～.,-]", "", s)
M = [(f, o, t, norm(t)) for f, o, t in msgs]
rows = []
for srt in sorted(glob.glob(os.path.join(paths.ROOT, "work", "audio", "tr", bank, "*.srt"))):
    tx = " ".join(l for l in open(srt, encoding="utf8").read().splitlines()
                  if l and not l.isdigit() and "-->" not in l)
    n = norm(tx)
    if not n:
        continue
    best = max(M, key=lambda m: difflib.SequenceMatcher(None, n, m[3], autojunk=False).ratio())
    sc = difflib.SequenceMatcher(None, n, best[3], autojunk=False).ratio()
    rows.append((sc, os.path.basename(srt)[:-4], tx, best))
for sc, clip, tx, b in rows:
    print(f"{sc:.2f} {clip} | {tx[:50]} | {b[0]} {b[1]} {b[2][:50]}")
good = sum(1 for r in rows if r[0] >= 0.5)
print(f"{len(rows)} clips with speech; {good} match a message (score >= 0.5); {len(rows) - good} don't")
