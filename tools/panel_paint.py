"""panel_paint.py - the silk-screen print on Drawbarz's panel, one picture per page, drawn from code.

    python tools/panel_paint.py          writes tools/chassis/print_<page>.png (3 x screen pixels), the engraving of
                                         every drawbar cap (cap_<kind>_<n>.png) and of the shaft (shaft.png)

Cream ink on matte black: the Greasy.wtf mark and the DRAWBARZ wordmark in the header, a thin frame with a cream header
tab round every Q-Link bank, a ring of scale marks round every knob, the names, the vibrato selector's six legends, the
notes. One accent, amber, for the page marker and the bipolar zeros. Original lettering; no maker's marks but our own.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gc_mark  # noqa: E402
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

S = 3
PANEL = G.PANEL_RGB
CREAM = (234, 224, 198)       # the ink
SOFT = (168, 158, 138)
RULE = (104, 97, 86)
AMBER = (232, 164, 72)        # the accent
OUT = os.path.join(HERE, "chassis")
CAPS = G.CAP_RGB
SHAFT = G.SHAFT_RGB


def font(size, kind="semi"):
    name = {"semi": "BarlowSemiCondensed-SemiBold.ttf", "medium": "BarlowSemiCondensed-Medium.ttf",
            "black": "TitilliumWeb-Black.ttf", "bold": "TitilliumWeb-Bold.ttf"}[kind]
    return ImageFont.truetype(os.path.join(HERE, "fonts", name), int(round(size * S)))


def text(d, x, y, s, size, fill=CREAM, anchor="lm", track=0.0, kind="semi"):
    """Text at screen pixel x, y. Returns its width in screen pixels."""
    f = font(size, kind)
    if not track:
        d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor)
        return f.getlength(s) / S
    w = sum(f.getlength(c) for c in s) / S + track * (len(s) - 1)
    cx = x - w / 2.0 if anchor[0] == "m" else x - w if anchor[0] == "r" else x
    for c in s:
        d.text((cx * S, y * S), c, font=f, fill=fill, anchor="l" + anchor[1])
        cx += f.getlength(c) / S + track
    return w


def frame(d, box, title):
    """A thin rounded frame; its title sits in a cream tab at the top left, dark letters on light."""
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=9 * S, outline=RULE, width=int(1.4 * S))
    f = font(19)
    w = sum(f.getlength(c) for c in title) / S + 1.8 * (len(title) - 1)
    d.rounded_rectangle([x0 * S, y0 * S, (x0 + w + 30) * S, (y0 + G.TAB_H) * S], radius=9 * S, fill=CREAM)
    d.rectangle([x0 * S, (y0 + 12) * S, (x0 + 12) * S, (y0 + G.TAB_H) * S], fill=CREAM)          # square where it meets the frame
    d.rectangle([(x0 + w + 18) * S, y0 * S, (x0 + w + 30) * S, (y0 + 12) * S], fill=CREAM)
    text(d, x0 + 15, y0 + G.TAB_H / 2.0 - 0.5, title, 19, PANEL, "lm", 1.8)


def scale(d, x, y, bipolar, steps=0):
    """Scale marks round a knob: eleven (the ends and the middle longer), or one per choice of a short list."""
    r = G.KNOB[0] * G.PPU
    n = steps if 2 <= steps <= 9 else 11
    for i in range(n):
        a = math.radians(-G.SWEEP / 2 + G.SWEEP * i / (n - 1))
        major = i in (0, n - 1) or (n % 2 == 1 and i == n // 2) or steps
        r0, r1 = r + 5, r + (12 if major else 9.5)
        p = [(x + q * math.sin(a), y - q * math.cos(a)) for q in (r0, r1)]
        col = AMBER if bipolar and n % 2 == 1 and i == n // 2 else CREAM if major else SOFT
        d.line([(p[0][0] * S, p[0][1] * S), (p[1][0] * S, p[1][1] * S)], fill=col, width=int((2.2 if major else 1.5) * S))


def header(im, d, page):
    gc_mark.stamp(im, 64 * S, int((G.HEADER_Y - 100 / gc_mark.ASPECT / 2) * S), 100 * S, CREAM)
    x = 182 + text(d, 182, G.HEADER_Y - 1, "DRAWBARZ", 31, CREAM, "lm", 5.0, "black") + 22
    d.line([x * S, (G.HEADER_Y - 14) * S, x * S, (G.HEADER_Y + 14) * S], fill=RULE, width=int(1.4 * S))
    text(d, x + 20, G.HEADER_Y, G.SUBTITLE[page], 22, SOFT, "lm", 0.4, "medium")
    w = text(d, G.W - 74, G.HEADER_Y, page, 22, CREAM, "rm", 3.2)
    d.rounded_rectangle([(G.W - 74 - w - 30) * S, (G.HEADER_Y - 5) * S, (G.W - 74 - w - 14) * S, (G.HEADER_Y + 5) * S], radius=5 * S, fill=AMBER)
    d.line([44 * S, 57 * S, (G.W - 44) * S, 57 * S], fill=RULE, width=int(1.2 * S))


def paint(page):
    im = Image.new("RGB", (G.W * S, G.H * S), PANEL)
    d = ImageDraw.Draw(im)
    header(im, d, page)
    for title, box in G.frames(page):
        frame(d, box, title)
    for c in G.controls(page):
        if c["kind"] in ("drawbar", "selector"):
            continue
        p = G.parts(c["rect"], c["style"])
        par = panel.params[c["i"]]
        kx, ky = p["knob"]
        if c["kind"] == "knob":
            scale(d, kx, ky, par[3] == -par[4], len(par[7]) if par[6] == "choice" else 0)       # an amber zero only when it is in the middle
        elif c["kind"] == "lever":                 # three marks over the half-moon: slow, brake, fast
            for a in (-38, 0, 38):
                r0, r1 = 45, 51
                q = [(kx + r * math.sin(math.radians(a)), ky + 18 - r * math.cos(math.radians(a)) * G.CT) for r in (r0, r1)]
                d.line([(q[0][0] * S, q[0][1] * S), (q[1][0] * S, q[1][1] * S)], fill=AMBER if a == 0 else CREAM, width=int(2.2 * S))
        nx, ny, anchor = p["name"]
        text(d, nx, ny, G.short(c["i"]), 22, CREAM, anchor, 0.5 if c["style"] == "mini" else 1.5)
    for label, x0, y, x1 in G.CAPTIONS.get(page, []):          # not a Q-Link bank: a caption and a hairline, no frame
        w = text(d, x0, y, label, 19, CREAM, "lm", 1.8)
        d.line([(x0 + w + 12) * S, y * S, x1 * S, y * S], fill=RULE, width=int(1.4 * S))
    if page == "UPPER":
        sx, sy = G.SELECTOR
        for n, s in enumerate(panel.VIBS):
            a = math.radians(-G.SELECTOR_SWEEP / 2 + G.SELECTOR_SWEEP * n / (len(panel.VIBS) - 1))
            text(d, sx + G.SELECTOR_R * math.sin(a), sy - G.SELECTOR_R * math.cos(a) * G.CT, s, 22, CREAM, "mm", 0.6)
            q = [(sx + r * math.sin(a), sy - r * math.cos(a) * G.CT) for r in (52, 62)]
            d.line([(q[0][0] * S, q[0][1] * S), (q[1][0] * S, q[1][1] * S)], fill=SOFT, width=int(2.0 * S))
    if page == "ROTARY":
        x, y, lines = G.ROTARY_LINES
        for line in lines:
            text(d, x, y, line, 22, SOFT, "lm", 0.2, "medium")
            y += 29
    for box, title, x, y, lines in G.notes(page):
        if box:
            frame(d, box, title)
        for line in lines:
            text(d, x, y, line, 22, SOFT, "lm", 0.2, "medium")
            y += 29
    im.save(os.path.join(OUT, "print_%s.png" % page.lower()))


def footage(d, cx, cy, s, col):
    """A footage the engraver's way: 5 1/3' as a figure, a small fraction and the foot mark."""
    s = s.rstrip("'")
    whole, _, frac = s.partition(" ")
    big, small = font(25, "bold"), font(13.5, "bold")
    w = big.getlength(whole)
    fw = 0
    if frac:
        num, den = frac.split("/")
        fw = max(small.getlength(num), small.getlength(den)) + 2 * S
    tick = 4 * S
    x = cx * S - (w + fw + tick) / 2.0
    d.text((x, cy * S), whole, font=big, fill=col, anchor="lm")
    x += w + S
    if frac:
        d.text((x + fw / 2.0, (cy - 6.6) * S), num, font=small, fill=col, anchor="mm")
        d.text((x + fw / 2.0, (cy + 7.2) * S), den, font=small, fill=col, anchor="mm")
        d.line([x + S * 0.5, (cy + 0.2) * S, x + fw - S * 0.5, (cy + 0.2) * S], fill=col, width=int(1.5 * S))
        x += fw
    d.line([x + S * 1.6, (cy - 10) * S, x + S * 0.8, (cy - 4) * S], fill=col, width=int(1.8 * S))      # the foot mark


def caps():
    """The top of every drawbar cap: its colour and its footage, engraved."""
    w, h = G.DB_CAP[2], G.DB_CAP[3]
    seen = set()
    for page in ("UPPER", "LOWER"):
        for pid in G.DRAWBAR_X[page]:
            kind, foot = G.cap_of(pid), G.foot_of(pid)
            name = G.cap_file(pid)
            if name in seen:
                continue
            seen.add(name)
            body, ink = CAPS[kind]
            im = Image.new("RGB", (w * S, h * S), body)
            footage(ImageDraw.Draw(im), w / 2.0, h / 2.0 - 0.5, foot, ink)
            im.save(os.path.join(OUT, name))
    # the shaft: its numbers, 8 at the top (the last to come out), 1 next to the cap
    w, h = G.SHAFT_PICTURE
    im = Image.new("RGB", (w * S, h * S), SHAFT[0])
    d = ImageDraw.Draw(im)
    for n in range(1, 9):
        d.text((w * S / 2.0, (12 + G.DB_STEP * (8 - n)) * S), str(n), font=font(21, "bold"), fill=SHAFT[1], anchor="mm")
    im.save(os.path.join(OUT, "shaft.png"))
    return len(seen)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for page in G.PAGES:
        paint(page)
    print("print: %d pages, %d caps" % (len(G.PAGES), caps()))
