"""Character table tools. The table (script/chars.json) maps a glyph picture key (tools/fonts.key) to its character.

  python -X utf8 tools/chartable.py auto     match every used glyph picture against JIS characters drawn with
                                             MS Gothic / Yu Gothic -> work/font/auto.json {key: [char, score, 2nd]}
  python -X utf8 tools/chartable.py sheet FONT FIRST COUNT OUT.png   check sheet (glyph | table char, red = guess)
  python -X utf8 tools/chartable.py ctx FONT FIRST COUNT             contexts of each glyph in the text
"""
import collections, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, fonts

TABLE = os.path.join(paths.ROOT, "script", "chars.json")
AUTO = os.path.join(paths.ROOT, "work", "font", "auto.json")
WIN = os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")


def load(p):
    return json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}


def used():
    """{key: (font, glyph, count)} for every glyph picture the text uses."""
    m = json.load(open(os.path.join(paths.ROOT, "work", "messages.json")))
    out = {}
    for f, v in m.items():
        k = fonts.font_of(f)
        for o, recs in v:
            for r in recs:
                kk = fonts.key(k, r[1])
                a = out.get(kk)
                out[kk] = (a[0], a[1], a[2] + 1) if a else (k, r[1], 1)
    return out


def ink(k, g):
    return (np.array(fonts.pixels(k, g)) >= 11).astype(np.float32) * (np.array(fonts.pixels(k, g)) != 12)


def candidates():
    c = []
    for hi in list(range(0x81, 0xA0)) + list(range(0xE0, 0xEB)):
        for lo in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
            try:
                ch = bytes((hi, lo)).decode("shift_jis")
            except UnicodeDecodeError:
                continue
            if len(ch) == 1:
                c.append(ch)
    return c


def auto():
    from PIL import Image, ImageDraw, ImageFont
    cands = candidates()
    fl = [ImageFont.truetype(os.path.join(WIN, n), sz) for n in ("msgothic.ttc", "YuGothM.ttc", "YuGothB.ttc")
          for sz in (10, 11, 12, 13)]

    def render(ch, f):
        im = Image.new("L", (16, 16), 0)
        ImageDraw.Draw(im).text((2, 1), ch, fill=255, font=f)
        a = (np.asarray(im) >= 110).astype(np.float32)
        ys, xs = np.nonzero(a)
        if len(xs):
            cy, cx = (ys.min() + ys.max()) // 2, (xs.min() + xs.max()) // 2
            a = np.roll(np.roll(a, 5 - cy, 0), 5 - cx, 1)
        return a[:12, :12]

    T = []
    for f in fl:
        R = np.stack([render(c, f) for c in cands]).reshape(len(cands), -1)
        T.append(R / (np.linalg.norm(R, axis=1, keepdims=True) + 1e-6))
    res = {}
    for kk, (k, g, n) in used().items():
        a = ink(k, g)
        if a.sum() == 0:
            res[kk] = ["　", 1.0, "", 0.0]
            continue
        V = []
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                v = np.roll(np.roll(a, dy, 0), dx, 1).reshape(-1)
                V.append(v / (np.linalg.norm(v) + 1e-6))
        V = np.stack(V, 1)
        best = np.max(np.stack([(R @ V).max(1) for R in T]), 0)
        i = np.argsort(-best)[:3]
        res[kk] = [cands[i[0]], float(best[i[0]]), cands[i[1]] + cands[i[2]]]
    json.dump(res, open(AUTO, "w", encoding="utf8"), ensure_ascii=False)
    print(len(res), "pictures matched")


def lookup(kk, tab, au):
    if kk in tab:
        return tab[kk], True
    if kk in au:
        return au[kk][0], False
    return "?", False


def sheet(k, first, cnt, out):
    from PIL import Image, ImageDraw, ImageFont
    tab, au, u = load(TABLE), load(AUTO), used()
    jf = ImageFont.truetype(os.path.join(WIN, "msgothic.ttc"), 26)
    sf = ImageFont.truetype(os.path.join(WIN, "msgothic.ttc"), 11)
    cols, cw, ch = 16, 84, 44
    rows = (cnt + cols - 1) // cols
    im = Image.new("RGB", (cols * cw, rows * ch), "white")
    d = ImageDraw.Draw(im)
    for i in range(cnt):
        g = first + i
        if g >= fonts.count(k):
            break
        x0, y0 = (i % cols) * cw, (i // cols) * ch
        px = fonts.pixels(k, g)
        for y in range(12):
            for x in range(12):
                v = px[y][x]
                c = 0 if v in (14, 11) else (170 if v else 255)
                d.rectangle([x0 + 2 + x * 3, y0 + 8 + y * 3, x0 + 4 + x * 3, y0 + 10 + y * 3], fill=(c, c, c))
        kk = fonts.key(k, g)
        t, sure = lookup(kk, tab, au)
        n = u.get(kk, (0, 0, 0))[2]
        d.text((x0 + 42, y0 + 10), t, font=jf, fill=(0, 0, 160) if sure else (200, 0, 0))
        d.text((x0 + 2, y0 - 1), "%d%s" % (g, "" if n else " -"), font=sf, fill=(0, 120, 0) if n else (150, 150, 150))
        d.line([x0 + cw - 1, y0, x0 + cw - 1, y0 + ch], fill=(200, 200, 200))
    im.save(out)


def text_of(recs, k, tab, au, mark=None):
    s = ""
    for r in recs:
        if r[0] == 0x10:
            s += "/"
        elif r[0] == 0x30:
            s += "▼"
        c = lookup(fonts.key(k, r[1]), tab, au)[0]
        s += ("[" + c + "]") if r[1] == mark else c
    return s


def ctx(k, first, cnt, per=3):
    tab, au = load(TABLE), load(AUTO)
    m = json.load(open(os.path.join(paths.ROOT, "work", "messages.json")))
    hits = collections.defaultdict(list)
    for f, v in m.items():
        if fonts.font_of(f) != k and not (first + cnt <= fonts.COMMON):
            continue
        kf = fonts.font_of(f)
        for o, recs in v:
            for j, r in enumerate(recs):
                if first <= r[1] < first + cnt and len(hits[r[1]]) < per:
                    a = text_of(recs[max(0, j - 6):j], kf, tab, au)
                    b = text_of(recs[j + 1:j + 7], kf, tab, au)
                    c = lookup(fonts.key(kf, r[1]), tab, au)[0]
                    seg = a + "[" + c + "]" + b
                    if seg not in hits[r[1]]:
                        hits[r[1]].append(seg)
    for g in sorted(hits):
        print(g, " | ".join(hits[g]))


def pending():
    """Used glyph pictures not yet in the table: [(font, glyph)] sorted."""
    tab = load(TABLE)
    return sorted((k, g) for kk, (k, g, n) in used().items() if kk not in tab)


def pending_sheet(first, cnt, out):
    from PIL import Image, ImageDraw, ImageFont
    au = load(AUTO)
    items = pending()[first:first + cnt]
    jf = ImageFont.truetype(os.path.join(WIN, "msgothic.ttc"), 26)
    sf = ImageFont.truetype(os.path.join(WIN, "msgothic.ttc"), 11)
    cols, cw, ch = 16, 84, 44
    im = Image.new("RGB", (cols * cw, ((len(items) + cols - 1) // cols) * ch), "white")
    d = ImageDraw.Draw(im)
    for i, (k, g) in enumerate(items):
        x0, y0 = (i % cols) * cw, (i // cols) * ch
        px = fonts.pixels(k, g)
        for y in range(12):
            for x in range(12):
                v = px[y][x]
                c = 0 if v in (14, 11) else (170 if v else 255)
                d.rectangle([x0 + 2 + x * 3, y0 + 8 + y * 3, x0 + 4 + x * 3, y0 + 10 + y * 3], fill=(c, c, c))
        d.text((x0 + 42, y0 + 10), au.get(fonts.key(k, g), ["?"])[0], font=jf, fill=(200, 0, 0))
        d.text((x0 + 2, y0 - 1), "%d:%d #%d" % (k, g, first + i), font=sf, fill=(0, 120, 0))
        d.line([x0 + cw - 1, y0, x0 + cw - 1, y0 + ch], fill=(200, 200, 200))
    im.save(out)


def pending_ctx(first, cnt, per=2):
    tab, au = load(TABLE), load(AUTO)
    items = pending()[first:first + cnt]
    want = {fonts.key(k, g): i + first for i, (k, g) in enumerate(items)}
    m = json.load(open(os.path.join(paths.ROOT, "work", "messages.json")))
    hits = collections.defaultdict(list)
    for f, v in m.items():
        kf = fonts.font_of(f)
        for o, recs in v:
            for j, r in enumerate(recs):
                kk = fonts.key(kf, r[1])
                if kk in want and len(hits[kk]) < per:
                    a = text_of(recs[max(0, j - 7):j], kf, tab, au)
                    b = text_of(recs[j + 1:j + 7], kf, tab, au)
                    hits[kk].append(a + "[" + lookup(kk, tab, au)[0] + "]" + b)
    for kk, i in sorted(want.items(), key=lambda t: t[1]):
        k, g = items[i - first]
        print("#%d %d:%d %s" % (i, k, g, " | ".join(hits[kk])))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "auto":
        auto()
    elif cmd == "sheet":
        sheet(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    elif cmd == "psheet":
        pending_sheet(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    elif cmd == "pctx":
        pending_ctx(int(sys.argv[2]), int(sys.argv[3]))
    elif cmd == "ctx":
        ctx(int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))

