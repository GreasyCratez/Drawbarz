"""Drawbarz skin: the live parts on top of the rendered console.

    python tools/make_skin.py build/params.json skins --preview docs/skin-preview

The pages are 3D plates baked once with Blender (tools/panel_paint.py, tools/render_plates.py, tools/render_cabinet.py,
tools/bake_parts.py -> tools/chassis/, checked in). This script needs only Pillow + NumPy and writes skins/ (TUI.json,
Q-Links.json, PNGs):

  drawbars   a film strip of nine photographs of that very drawbar, pushed in to fully out. Pull DOWN (towards the
             player) for more: the drag area is a clear knob on the parameter read upside down (Invert/), the picture
             an Image on the parameter itself
  tabs       two photographs of the rocker (off, on) as a toggle button
  lever      three photographs of the rotor's half-moon lever, dragged sideways: slow, brake, fast
  selector   six photographs of the vibrato pointer knob
  knobs      the plate holds the knob; one film strip holds its engraved white pointer (handbook
             shared/knob_indent_line.py, copied into tools/)
  read-outs  the plate holds the glass; the live value is a Label on it
  cabinet    two film strips of twenty pictures each (sixteen angles, four blurs) on the display parameters Horn View
             and Drum View: on UPPER small, on ROTARY large
  split      LOWER: a marker over the key the Split Point is on

Five function keys. Every bank is "Bank Direction": "Column": on TONE, ROTARY and ROOM a bank is a column of four
cells, top knob = top control. On UPPER and LOWER a drawbar bank is four ADJACENT DRAWBARS, as on the instrument, so
its Q-Link frame is wider than tall: that is intended (top knob = left drawbar). The page lists and the parameter
order come from tools/panel.py, every position from tools/panel_geom.py.

build/params.json is what the native build reports. Without it (the engine not built yet) the same list is made
from tools/panel.py, with the value texts guessed.
"""
import argparse, json, math, os, sys
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
here = Path(__file__).resolve().parent
sdk = Path(os.getenv("MPC_SDK", here.parents[2]))
sys.path.insert(0, str(sdk / "tools"))
from gen_ui import Obj, obj, entry, component_definition as comp, action, knob_filmstrip_data, button_data, overlay_component, \
    knob_overlay_data, dump_json
import panel, gc_mark                         # gc_mark: the Greasy.wtf mark is printed by panel_paint.py
import panel_geom as G
from knob_indent_line import indent_line_strip

ap = argparse.ArgumentParser()
ap.add_argument("params", type=Path); ap.add_argument("out", type=Path); ap.add_argument("--preview", type=Path, required=True)
args = ap.parse_args()
for path in (args.out, args.preview):
    path.mkdir(parents=True, exist_ok=True)


def from_panel():
    """The parameter list as the build would report it, from panel.py alone."""
    notes = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    out = []
    for n, (pid, name, v, lo, hi, unit, kind, choices, dec) in enumerate(panel.params):
        norm = math.log(v / lo) / math.log(hi / lo) if kind == "log" else (v - lo) / float(hi - lo)
        if kind == "choice":
            text = choices[int(v)]
        elif kind == "bool":
            text = "On" if v else "Off"
        elif pid == "splitpt":
            text = "%s%d" % (notes[int(v) % 12], int(v) // 12 - 2)
        elif kind == "int":
            text = ("%d %s" % (v, unit)).strip()
        else:
            text = ("%.*f %s" % (dec, v, unit)).strip()
        out.append(dict(index=n, name=name, display=text, default=norm, kind=kind, choices=choices or []))
    return out


P = json.loads(args.params.read_text())["params"] if args.params.exists() else from_panel()
if not args.params.exists():
    print("skin: %s is not there yet, using the parameter list of tools/panel.py" % args.params)
assert len(P) == len(panel.params) and all(p["name"] == q[1] for p, q in zip(P, panel.params)), "panel.py and the build disagree"
ID = panel.ID
CHASSIS = here / "chassis"
PARTS = CHASSIS / "parts"
PTR = json.loads((CHASSIS / "pointer.json").read_text())
LAMP = (250, 226, 180)            # live values: a warm lamp behind the glass
FOCUS = (232, 164, 72)            # the accent: a selected cell's outline
KNOB_BOX = 72                     # the pointer strip's frame: the whole knob is the drag area
POINTER_FRAMES = 101
SHOW = {}


def handle(i): return "Parameter %d" % i
def rect(*v): return " ".join(str(int(round(x))) for x in v)
def argb(c): return "ff%02x%02x%02x" % tuple(c[:3])
def norm(i): return SHOW.get(i, P[i]["default"])


@lru_cache(None)
def font(size):
    return ImageFont.truetype(str(here / "fonts" / "TitilliumWeb-Bold.ttf"), size)


assets = {}
defs = {"knob overlay": overlay_component("KnobOverlay", knob_overlay_data(False), "ff191614")}
tabs, links, touch = [], [], []
OVERLAY = [action("Double Click", "Show Overlay", "Data", "knob overlay"), action("Enter Pressed", "Show Overlay", "Data", "knob overlay")]
ACTS = [action("Mouse Down", "Q-Link", "Data", "")] + OVERLAY


def asset(name, make):
    if name not in assets:
        assets[name] = make()
    return name


def part(page, pid):
    """A moving part's film strip, as bake_parts.py cut it."""
    name = "%s_%s.png" % (page.lower(), pid)
    return asset(name, lambda: Image.open(PARTS / name).convert("RGB"))


def frame_of(name, frames, v):
    im = assets[name]
    h = im.height // frames
    f = min(frames - 1, max(0, int(round(v * (frames - 1)))))
    return im.crop((0, f * h, im.width, (f + 1) * h)).convert("RGBA")


def value_label(col, size, just="left"):
    return obj(("version", 1), ("textStyle", obj(("version", 1), ("font", obj(("version", 1), ("name", "Titillium Web"),
               ("style", "SemiBold"), ("height", float(size)))), ("colour", argb(col)),
               ("justification", just + " verticallyCentred"), ("case", "Original"))), ("type", "Value"), ("handleName", "Data"))


def focus(w, h, col):
    return entry("focus", "Focus", obj(("version", 1), ("backgroundColour", "10ffffff"), ("outlineColour", argb(col)),
                 ("backgroundInset", 1.), ("outlineThickness", 2.)), rect(0, 0, w, h), "No", "Show", "WhenFocussed")


def film(file, frames):
    return obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", file), ("numFrames", frames), ("handleName", "Data"))


def picture(name, file, frames, i, x, y):
    """A film strip that shows a parameter (no touch)."""
    im = assets[file]
    w, h = im.width, im.height // frames
    kids.append(entry(name, "Image", film(file, frames), rect(x, y, w, h), "No", "Show", "Always", remap=[("Data", handle(i))]))
    fg.alpha_composite(frame_of(file, frames, norm(i)), (int(x), int(y)))


def window(which, tag, x, y):
    """A cabinet window: a still photograph of the rotor, and the whole window is its off switch (no Q-Link)."""
    name = "%s%s" % (which, tag)
    strip = Image.open(PARTS / (name + ".png")).convert("RGB")
    w, h = strip.width, strip.height // panel.ROTOR_FRAMES
    f = 3 if which == "horn" else 13
    on = asset(name + "_on.png", lambda: strip.crop((0, f * h, w, (f + 1) * h)))

    def dark():
        im = Image.blend(assets[on].convert("L").convert("RGB"), Image.new("RGB", (w, h), (0, 0, 0)), 0.62)
        d = ImageDraw.Draw(im)
        d.text((w / 2, h / 2), "OFF", font=font(34), fill=LAMP, anchor="mm")
        return im
    off = asset(name + "_off.png", dark)
    i = ID[which + "on"]
    key = "window %s%s" % (which, tag)
    defs[key] = comp([], [entry("tab", "Button", button_data(on, off, 1, 1), rect(0, 0, w, h), "No", "Show", "Always")], "00000000")
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")), rect(x, y, w, h), "Yes", "Hide", "Always",
                      remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x, y, w, h))
    fg.alpha_composite(assets[on if norm(i) > .5 else off].convert("RGBA"), (x, y))


def pointer_strip():
    """The cap's white line, turning in the plate's own tilt. One strip serves every knob: the camera is orthographic."""
    c = KNOB_BOX / 2.0
    return indent_line_strip(KNOB_BOX, POINTER_FRAMES, (c, c + PTR["dy"]), (PTR["rx"], 0), (0, -PTR["ry"]), sweep=G.SWEEP,
                             rho=(0.16, 0.95), width=0.19, depth=1.0, paint=(250, 250, 246))


def clear(w, h):
    """A drag area with nothing to see: two empty frames."""
    return asset("clear_%d_%d.png" % (w, h), lambda: Image.new("RGBA", (w, h * 2)))


def glow_window(q):
    """The read-out's glass with its lamp on: a faint warm wash, darker at the top where the rim shades it."""
    x0, y0, x1, y1 = q
    w, h = x1 - x0, y1 - y0
    wash = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(wash)
    for y in range(h):
        t = y / (h - 1.0)
        d.line([0, y, w, y], fill=(96, 62, 24, int(14 + 30 * t)))
    d.line([0, 0, w, 0], fill=(0, 0, 0, 120))
    d.line([0, 1, w, 1], fill=(0, 0, 0, 60))
    bg.alpha_composite(wash, (x0, y0))


def live_text(x, y, w, h, s, size, col, just="left"):
    """Preview only: roughly what the MPC's own value label will show. The text must fit its glass."""
    f = font(int(round(size * .72)))
    assert f.getlength(s) <= w, "%r is %d px wide, its read-out has %d" % (s, f.getlength(s), w)
    ImageDraw.Draw(fg).text((x + (w / 2 if just != "left" else 0), y + h / 2), s, font=f, fill=col, anchor=("l" if just == "left" else "m") + "m")


def longest(i):
    """The widest text this parameter can show, for the fit check."""
    par = panel.params[i]
    return max(par[7], key=len) if par[6] == "choice" else P[i]["display"]


def cell(page, c):
    """A control with its live value: the whole cell selects its Q-Link bank, the control's own box works it."""
    i = c["i"]
    x0, y0, x1, y1 = c["rect"]
    w, h = x1 - x0, y1 - y0
    p = G.parts(c["rect"], c["style"])
    kx, ky = p["knob"]
    wx0, wy0, wx1, wy1 = p["window"]
    mini = c["style"] == "mini"
    just = "horizontallyCentred" if mini else "left"
    size = 24 if wx1 - wx0 < 150 else 28
    tx, tw = (wx0 + 4, wx1 - wx0 - 8) if mini else (wx0 + 9, wx1 - wx0 - 14)
    if c["kind"] == "knob":
        file = asset("pointer.png", pointer_strip)
        box = (kx - KNOB_BOX / 2, ky - KNOB_BOX / 2, KNOB_BOX, KNOB_BOX)
        control = entry("knob", "Knob", knob_filmstrip_data(file, POINTER_FRAMES), rect(box[0] - x0, box[1] - y0, box[2], box[3]), "No", "Show", "Always")
        shown = frame_of(file, POINTER_FRAMES, norm(i))
    elif c["kind"] == "tab":                               # a rocker: tap to tip it over
        px, py, pw, ph = G.TAB_PATCH
        strip = part(page, c["id"])
        box = (kx + px, ky + py, pw, ph)
        off = asset("%s_%s_off.png" % (page.lower(), c["id"]), lambda: assets[strip].crop((0, 0, pw, ph)))
        on = asset("%s_%s_on.png" % (page.lower(), c["id"]), lambda: assets[strip].crop((0, ph, pw, 2 * ph)))
        control = entry("tab", "Button", button_data(on, off, 1, 1), rect(box[0] - x0, box[1] - y0, pw, ph), "No", "Show", "Always")
        shown = assets[on if norm(i) > .5 else off].convert("RGBA")
    else:                                                  # the rotor lever: drag it sideways
        px, py, pw, ph = G.LEVER_PATCH
        file = part(page, c["id"])
        box = (kx + px, ky + py, pw, ph)
        control = entry("lever", "Knob", knob_filmstrip_data(file, 3, "Horizontal"), rect(box[0] - x0, box[1] - y0, pw, ph), "No", "Show", "Always")
        shown = frame_of(file, 3, norm(i))
    key = "cell %s %s" % (page, c["id"])
    defs[key] = comp(ACTS if c["bank"] is not None else OVERLAY,
                     [focus(w, h, FOCUS), control,
                      entry("value", "Label", value_label(LAMP, size, just), rect(tx - x0, wy0 - y0, tw, wy1 - wy0), "No", "Show", "Always")],
                     "00000000")
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")), rect(x0, y0, w, h), "Yes", "Hide", "Always",
                      remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, w, h))
    glow_window(p["window"])
    live_text(tx, wy0, tw, wy1 - wy0, longest(i), size, (0, 0, 0, 0), just)          # the fit check, drawn clear
    live_text(tx, wy0, tw, wy1 - wy0, P[i]["display"], size, LAMP, just)
    fg.alpha_composite(shown, (int(box[0]), int(box[1])))


def drawbar(page, c):
    """A drawbar: its nine photographs follow the parameter; a clear knob over the lane reads the parameter upside
    down, so pulling the finger DOWN the screen (towards the player) pulls the drawbar out."""
    i = c["i"]
    x0, y0, x1, y1 = c["rect"]
    w, h = x1 - x0, y1 - y0
    file = part(page, c["id"])
    sy = G.DB_STRIP[0] - y0
    key = "drawbar %s" % c["id"]
    defs[key] = comp(ACTS, [focus(w, h, FOCUS),
                            entry("bar", "Image", film(file, 9), rect(0, sy, w, G.DB_STRIP[1] - G.DB_STRIP[0]), "No", "Show", "Always"),
                            entry("pull", "Knob", knob_filmstrip_data(clear(w, h), 2, "Vertical"), rect(0, 0, w, h), "No", "Show", "Always",
                                  remap=[("Data", "Invert/" + handle(i))])], "00000000")
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")), rect(x0, y0, w, h), "Yes", "Hide", "Always",
                      remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, w, h))
    fg.alpha_composite(frame_of(file, 9, norm(i)), (x0, G.DB_STRIP[0]))


def selector(page, c):
    """The vibrato pointer knob: six photographs, drag up or down."""
    i = c["i"]
    x0, y0, x1, y1 = c["rect"]
    w, h = x1 - x0, y1 - y0
    file = part(page, c["id"])
    key = "selector"
    defs[key] = comp(OVERLAY, [focus(w, h, FOCUS),
                               entry("knob", "Knob", knob_filmstrip_data(file, 6), rect(0, 0, w, h), "No", "Show", "Always")], "00000000")
    kids.append(entry(P[i]["name"], key, obj(("version", 1), ("handleName", "Data")), rect(x0, y0, w, h), "Yes", "Hide", "Always",
                      remap=[("Data", handle(i))]))
    touch.append((len(tabs), P[i]["name"], x0, y0, w, h))
    fg.alpha_composite(frame_of(file, 6, norm(i)), (x0, y0))


def split_strip():
    """LOWER's key slip: a marker over the first key of the upper manual, the lower manual's keys underlined in amber."""
    x, y, w, h = G.SPLIT_STRIP
    ground = Image.open(CHASSIS / "plate_lower.png").convert("RGB").crop((x, y, x + w, y + h))
    lo, hi = panel.params[ID["splitpt"]][3:5]
    frames = []
    for note in range(lo, hi + 1):
        im = ground.copy()
        d = ImageDraw.Draw(im)
        k = note - G.KEYS["low"]
        n, black = G.white_index(k)
        edge = G.key_x(k) - (G.KEYS["black"][0] if black else G.KEYS["white"]) / 2.0 - x      # the key's left edge
        cx = G.key_x(k) - x
        d.rectangle([2, h - 6, max(2, edge - 3), h - 4], fill=(178, 122, 50))
        d.rectangle([edge + 3, h - 6, w - 2, h - 4], fill=(150, 142, 124))
        d.polygon([(cx - 7, 3), (cx + 7, 3), (cx, 13)], fill=(240, 230, 204))
        frames.append(im)
    out = Image.new("RGB", (w, h * len(frames)))
    for n, f in enumerate(frames):
        out.paste(f, (0, n * h))
    return out


# ---- page plumbing -------------------------------------------------------------------------------------------
def begin(name):
    global bg, fg, kids
    bg = Image.open(CHASSIS / ("plate_%s.png" % name.lower())).convert("RGBA")
    assert bg.size == (G.W, G.H)
    fg = Image.new("RGBA", bg.size)
    kids = []


def qmap(groups):
    q = {13 + c - 4 * r: v for c, col in enumerate(groups) for r, v in enumerate(col)}
    return Obj(("Q-Link %d" % n, q.get(n, -1)) for n in range(1, 17))


def finish(name, groups, boxes):
    num = len(tabs)
    _, key, sub = panel.TABS[num]
    assert panel.TABS[num][0] == name
    file = "page_%d.png" % num
    assets[file] = bg.convert("RGB")
    tabs.append(obj(("version", 1), ("tabName", name), ("fnKeyIndex", key), ("fnKeySubIndex", sub),
                    ("componentDefinition", comp([], kids, "ff19191c", bg_image=file)), ("qlinkBoundsData", boxes)))
    links.append(obj(("Tab", key + 1), ("SubTab", sub + 1), ("Bank Direction", "Column"), ("Q-Links", qmap(groups))))
    im = bg.copy(); im.alpha_composite(fg)
    im.convert("RGB").save(args.preview / ("%d-%s.png" % (num + 1, name)))
    shots[name] = im.convert("RGB")
    d = ImageDraw.Draw(im)
    for b in boxes:
        x, y, w, h = map(int, b.split())
        d.rounded_rectangle((x, y, x + w, y + h), 6, outline=(60, 200, 110), width=2)
    im.convert("RGB").save(args.preview / ("%d-%s (Q-Link frames).png" % (num + 1, name)))


shots = {}


def page(name):
    begin(name)
    if name in G.ROTOR_AT:                                  # the window onto the cabinet
        tag = "_small" if G.ROTOR_AT[name][0][2:] == G.ROTOR_SMALL else ""
        for which, (x, y, w, h) in zip(("horn", "drum"), G.ROTOR_AT[name]):
            window(which, tag, x, y)
    if name == "LOWER":
        lo, hi = panel.params[ID["splitpt"]][3:5]
        picture("split", asset("split.png", split_strip), hi - lo + 1, ID["splitpt"], G.SPLIT_STRIP[0], G.SPLIT_STRIP[1])
    groups = [[] for _ in panel.pages[name]]
    for c in G.controls(name):
        {"drawbar": drawbar, "selector": selector}.get(c["kind"], cell)(name, c)
        if c["bank"] is not None:
            groups[c["bank"]].append(c["i"])
    assert groups == [list(ids) for _, ids in panel.pages[name]], "the page's banks are not panel.py's"
    finish(name, groups, [rect(*G.qlink_box(name, b)) for b in range(len(groups))])


for name in G.PAGES:
    page(name)

# The Sounds mode tile's background: the upper manual's first eight drawbars, pulled out to a registration that
# shows every cap.
tile = Image.open(CHASSIS / "plate_upper.png").convert("RGB")
for (pid, x), k in zip(G.DRAWBAR_X["UPPER"].items(), "66453212"):
    tile.paste(frame_of(part("UPPER", pid), 9, int(k) / 8.0).convert("RGB"), (x, G.DB_STRIP[0]))
args.params.parent.mkdir(parents=True, exist_ok=True)
tile.crop((40, 94, 652, 343)).resize((810, 330), Image.LANCZOS).save(args.params.parent / "tile_art.png")

# The 16 knobs in the MPC's Program mode: the upper manual, the rotor and the percussion, as on the first page.
PROGRAM_MODE = [[i for i in ids] for _, ids in panel.pages["UPPER"]]

# ---- checks ---------------------------------------------------------------------------------------------------
for a in range(len(touch)):
    for b in range(a + 1, len(touch)):
        ta, na, ax, ay, aw, ah = touch[a]; tb, nb, bx, by, bw, bh = touch[b]
        if ta == tb and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
            sys.exit("touch areas overlap on page %d: %s / %s" % (ta + 1, na, nb))
placed = {n for _, n, *_ in touch}
missing = [p[1] for p in panel.params[:panel.SOUND] if p[1] not in placed]
assert not missing, "not on any page: %s" % missing
assert len(tabs) == len(panel.TABS)

total = 0
for name, im in assets.items():
    im.save(args.out / name, optimize=True)
    if not name.startswith("page_"):
        total += im.width * im.height * 4
print("skin: %d images, film strips and pictures unpack to %.1f MB (pages %.1f MB)" %
      (len(assets), total / 1e6, len(tabs) * 1280 * 628 * 4 / 1e6))
strings = [obj(("key", handle(p["index"])), ("value", p["choices"])) for p in P if p["choices"] and panel.params[p["index"]][6] == "choice"]
info = obj(("version", 1), ("type", "CompleteDescription"))
tui = obj(("version", 1), ("componentDefinitions", obj(("version", 2), ("importFiles", []), ("localComponentDefinitions",
          [obj(("key", k), ("value", v)) for k, v in defs.items()]))), ("replacementStrings", strings), ("info", info), ("tabs", tabs))
q = obj(("version", 4), ("info", info), ("Screen Mode Q-Links", obj(("version", 4), ("map", links))),
        ("Program Mode Q-Links", qmap(PROGRAM_MODE)))
for fn, data in (("TUI", obj(("pageData", tui))), ("Q-Links", q)):
    (args.out / (fn + ".json")).write_text(dump_json(data) + "\n", encoding="utf8")
