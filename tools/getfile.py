"""Copy named files off the disc (read-only).  python3 -I tools/getfile.py IMAGE OUTDIR NAME..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from disc import Disc
d = Disc(sys.argv[1]); out = sys.argv[2]
want = set(sys.argv[3:])
for e in d.walk():
    path, lba, size = e[0], e[1], e[2]
    if path.split(';')[0].lstrip('/') in want:
        o = os.path.join(out, path.split(';')[0].lstrip('/')); os.makedirs(os.path.dirname(o), exist_ok=True)
        open(o, 'wb').write(d.read(lba, size)); print(o, size)
