"""Check sheet: game glyph (enlarged) + the character in the table next to it.
  python -X utf8 tools/fontsheet.py TABLE.json FIRST COUNT OUT.png      (TABLE: work/font/auto.json or script/chars.json)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
font = open(os.path.join(paths.discdir(1), "D", "DATA03.DAT"), "rb").read()
tab = json.load(open(sys.argv[1], encoding="utf8"))
first, count = int(sys.argv[2]), int(sys.argv[3])
jf = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "msgothic.ttc"), 26)
sf = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", "msgothic.ttc"), 11)
cols, cw, ch = 16, 84, 44
rows = (count + cols - 1) // cols
im = Image.new("RGB", (cols * cw, rows * ch), "white")
d = ImageDraw.Draw(im)
for k in range(count):
    g = first + k
    x0, y0 = (k % cols) * cw, (k // cols) * ch
    for y in range(12):
        for x in range(12):
            v = (font[g * 72 + y * 6 + x // 2] >> ((x & 1) * 4)) & 15
            c = 0 if v in (14, 11) else (170 if v else 255)
            d.rectangle([x0 + 2 + x * 3, y0 + 8 + y * 3, x0 + 4 + x * 3, y0 + 10 + y * 3], fill=(c, c, c))
    e = tab.get(str(g))
    t = e[0] if isinstance(e, list) else (e or "?")
    low = isinstance(e, list) and e[1] < 0.75
    d.text((x0 + 42, y0 + 10), t, font=jf, fill=(200, 0, 0) if low else (0, 0, 160))
    d.text((x0 + 2, y0 - 1), str(g), font=sf, fill=(0, 120, 0))
    d.line([x0 + cw - 1, y0, x0 + cw - 1, y0 + ch], fill=(200, 200, 200))
im.save(sys.argv[4])
