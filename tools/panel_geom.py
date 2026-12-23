"""panel_geom.py - where everything sits on Drawbarz's five pages, in final screen pixels (1280 x 628).

The print painter (panel_paint.py), the Blender bakes (render_plates.py, render_cabinet.py), the part cutter
(bake_parts.py) and the skin (make_skin.py) all read this one file, so the art, the hardware and the touch areas cannot
drift apart. It needs only panel.py (the parameter contract).

The bake's camera is orthographic and tilted TILT degrees, so a rectangle on the panel stays a rectangle on the screen
and a point of the panel's top lands exactly where it is written here. Things that stand up shift upwards by
height * sin(TILT) * PPU pixels (a knob's cap: about 9 px), and show that much of their front face.

The instrument: the top of an organ console. A matte black panel with cream print between two walnut cheeks. UPPER and
LOWER are the drawbar pages: three banks of drawbars slide out of a walnut rail towards the player (down the screen),
with the rocker tabs, the rotor lever and the keys round them. TONE, ROTARY and ROOM are columns of four cells: a knob
(or a rocker tab) on the left, its name in print, its live value in a small glass read-out.
"""
import math

import panel

W, H = 1280, 628
PPU = 100.0
TILT = 15.0
CT = math.cos(math.radians(TILT))    # a circle on the panel is this much flatter on the screen
ST = math.sin(math.radians(TILT))
PANEL_Z = 0.42                    # top of the panel over the chassis
CHEEK = 36                        # each wooden cheek, in screen pixels
KNOB = (0.33, 0.37)               # skirt radius and height, in units (1 unit = PPU pixels)
CAP = 0.56                        # the cap's radius, in skirt radii
SWEEP = 270.0                     # a knob's travel in degrees, centred on 12 o'clock

HEADER_Y = 32                     # centre line of the header print
COL_TOP, COL_BOT = 64, 620        # a column's printed frame
TAB_H = 26                        # its header tab
ROW0, PITCH, CELL_H = 98, 129, 124
WIN_H = 42                        # a read-out's glass
PAGES = [t[0] for t in panel.TABS]
ID = panel.ID

# ---- the drawbars ----------------------------------------------------------------------------------------------------
BAND_BOT = 400                    # the drawbar banks' frames end here; the lower band starts at LOW_TOP
LOW_TOP = 408
DB_W = 72                         # a drawbar's lane: a 64 px cap and 8 px of air
DB_STEP = 24                      # one step of pull
RAIL = (96, 120)                  # the rail's top face (it stands RAIL_H up, so its front face shows below)
RAIL_H = 0.40
DB_CAP0 = 132                     # top edge of a pushed-in drawbar's cap
DB_CAP = (64, 46, 54, 34)         # the cap's foot (width, depth) and its crown (width, depth), in screen pixels
DB_STRIP = (122, 398)             # the part of the lane that changes: one film-strip frame
DB_TOUCH = (96, 398)              # the lane's touch area
SHAFT_W = 28
SHAFT_PICTURE = (SHAFT_W, 8 * DB_STEP)       # the engraved numbers: 8 at the top, 1 next to the cap
# cap colours by footage, the classic way: brown for the sub and the fifth, white for the octaves, black for the rest
BROWN, WHITE, BLACK, PEDAL = "brown", "white", "black", "pedal"
CAP_KIND = [BROWN, BROWN, WHITE, WHITE, BLACK, WHITE, BLACK, BLACK, WHITE]


def cap_y(k):
    """Top edge of the cap's foot when the drawbar is pulled out k steps."""
    return DB_CAP0 + DB_STEP * k


def digit_y(n, k):
    """Centre line of the engraved number n when the drawbar is at k: number k sits just clear of the rail."""
    return DB_CAP0 + 9 + DB_STEP * (k - n)


# ---- the two kinds of page -------------------------------------------------------------------------------------------
def columns_x(page):
    """(x of the first column, column width, gap) of a page of four full columns."""
    return (44, 292, 8)


# Frames: (title, rectangle). Each is one Q-Link bank; its controls are listed in CONTROLS in the bank's order.
FRAMES = {
    "UPPER": [("UPPER 1 - 4", (44, 64, 340, BAND_BOT)), ("UPPER 5 - 8", (348, 64, 644, BAND_BOT)),
              ("1' + ROTOR", (652, 64, 966, BAND_BOT)), ("PERCUSSION", (974, 64, 1236, COL_BOT))],
    "LOWER": [("LOWER 1 - 4", (44, 64, 336, BAND_BOT)), ("LOWER 5 - 8", (344, 64, 636, BAND_BOT)),
              ("1' + PEDALS", (644, 64, 972, BAND_BOT)), ("KEYS", (980, 64, 1236, COL_BOT))],
}
DRAWBAR_X = {     # left edge of each drawbar's lane
    "UPPER": dict([("u%d" % (n + 1), 48 + DB_W * n) for n in range(4)] + [("u%d" % (n + 5), 352 + DB_W * n) for n in range(4)] +
                  [("u9", 656)]),
    "LOWER": dict([("l%d" % (n + 1), 46 + DB_W * n) for n in range(4)] + [("l%d" % (n + 5), 346 + DB_W * n) for n in range(4)] +
                  [("l9", 648), ("p1", 730), ("p2", 802)]),
}
RAILS = {         # the walnut rails the drawbars slide out of: x0, x1
    "UPPER": [(48, 336), (352, 640), (656, 728)],
    "LOWER": [(46, 334), (346, 634), (648, 720), (730, 874)],
}
# Cells that are not in a full column: parameter id -> (rectangle, style)
CELLS = {
    "UPPER": {"speed": ((734, 96, 960, 192), "compact"), "drive": ((734, 196, 960, 292), "compact"),
              "swell": ((734, 296, 960, 392), "compact"), "vibup": ((296, 466, 496, 590), "std")},
    "LOWER": {"pedsus": ((878, 96, 968, 392), "mini")},
}
# UPPER's lower band: the vibrato selector and the window onto the cabinet; LOWER's: the keys
SELECTOR = (172, 548)             # the pointer knob's place on the panel
SELECTOR_R = 92                   # its legends' radius
SELECTOR_SWEEP = 170.0
SELECTOR_PATCH = (-50, -60, 100, 108)
CAPTIONS = {"UPPER": [("VIBRATO + CHORUS", 54, 424, 496), ("CABINET", 518, 424, 956)], "LOWER": []}
ROTOR = (264, 206)                # one rotor picture as rendered; the small windows show it at ROTOR_SMALL
ROTOR_SMALL = (210, 164)
ROTOR_AT = {"UPPER": ((522, 444) + ROTOR_SMALL, (744, 444) + ROTOR_SMALL),          # horn, drum: x, y, w, h
            "ROTARY": ((958, 104) + ROTOR, (958, 320) + ROTOR)}
KEYS = dict(x=58, white=25, top=458, bottom=608, black=(15, 96), slip=(414, 450), inlay=(56, 422, 960, 444), count=61, low=36)
SPLIT_STRIP = (58, 422, 900, 22)  # the split marker's film strip: one frame per split point, 36..84


def white_index(note):
    """How many white keys lie below this note of the keyboard (note 0 = the lowest C), and whether it is black."""
    o, s = divmod(note, 12)
    whites = (0, 0, 1, 1, 2, 3, 3, 4, 4, 5, 5, 6)[s]
    return o * 7 + whites, s in (1, 3, 6, 8, 10)


def key_x(note):
    """Centre x of a key of the picture (note 0 = MIDI 36)."""
    n, black = white_index(note)
    return KEYS["x"] + KEYS["white"] * (n + 1) if black else KEYS["x"] + KEYS["white"] * (n + 0.5)


# ---- what is on each page -------------------------------------------------------------------------------------------
SUBTITLE = {
    "UPPER": "upper manual, percussion and the rotor",
    "LOWER": "lower manual, bass pedals and the keys",
    "TONE": "tonewheels, scanner and preamp",
    "ROTARY": "the spinning cabinet",
    "ROOM": "reverb, tuning and playing",
}
# Notes: (column, lines). A column the page does not have becomes a NOTES frame of its own (first line = its title).
NOTES = {
    "TONE": [(3, ["NOTES", "Key Click is the spark of", "the contacts. Leakage is", "the hiss of the wheels", "next door.", "",
                  "The scanner makes the", "vibrato (V) and, mixed", "with the dry organ, the", "chorus (C).", "",
                  "Swell is the foot pedal:", "push it and the preamp", "growls as much as Drive", "lets it."])],
    "ROOM": [(3, ["NOTES", "Velocity 0 % is a true", "organ: every key plays", "at full level.", "",
                  "The mod wheel and the", "sustain pedal can switch", "the rotor between slow", "and fast.", "",
                  "Hum is the motor and", "the mains, for those", "who miss it."])],
    "ROTARY": [(3, ["INSIDE"])],
}
ROTARY_LINES = (958, 556, ["Horn above, drum below.", "Brake stops them both."])
NAMES = {"perc": "ON", "percvol": "VOLUME", "percdec": "DECAY", "percharm": "HARMONIC", "speed": "ROTOR", "pedsus": "SUSTAIN",
         "splitpt": "SPLIT POINT", "upperoct": "UPPER OCT", "loweroct": "LOWER OCT", "vib": "TYPE", "vibup": "UPPER",
         "viblo": "LOWER", "vibdepth": "DEPTH", "micwidth": "WIDTH", "micdist": "DISTANCE", "rmix": "MIX", "rsize": "SIZE",
         "rdamp": "DAMP"}


def short(i):
    """A cell's printed name; the column's tab already says the rest."""
    pid, name = panel.params[i][0], panel.params[i][1]
    return NAMES.get(pid, name.upper())


def kind(i, page=None):
    """How a parameter is drawn: drawbar, tab (a rocker: on / off or a choice of two), lever (the rotor's), or knob."""
    pid, _, _, lo, hi, _, k, choices, _ = panel.params[i]
    if k == "int" and (lo, hi) == (0, 8) and pid[0] in "ulp" and pid[1:].isdigit():
        return "drawbar"
    if pid == "speed":
        return "lever"
    if k == "bool" or (k == "choice" and len(choices) == 2):
        return "tab"
    return "knob"


# Colours the painter and the bake share (sRGB): the panel's ground, each cap's body and engraving, the shaft and its numbers
PANEL_RGB = (13, 12, 12)
CAP_RGB = {BROWN: ((92, 52, 31), (240, 230, 206)), WHITE: ((232, 224, 200), (34, 30, 28)),
           BLACK: ((27, 26, 26), (236, 228, 208)), PEDAL: ((50, 30, 21), (236, 178, 96))}
SHAFT_RGB = ((176, 174, 168), (26, 24, 22))


def cap_file(pid):
    return "cap_%s_%s.png" % (cap_of(pid), "".join(ch for ch in foot_of(pid) if ch.isdigit()))


def cap_of(pid):
    return PEDAL if pid[0] == "p" else CAP_KIND[int(pid[1:]) - 1]


def foot_of(pid):
    return ("16'", "8'")[int(pid[1:]) - 1] if pid[0] == "p" else panel.FEET[int(pid[1:]) - 1]


def parts(cell, style="std"):
    """Where a cell's parts are: the control's centre on the panel, the name (x, y, anchor), the read-out's glass."""
    x0, y0, x1, y1 = cell
    if style == "compact":
        return dict(knob=(x0 + 50, y0 + 50), name=(x0 + 104, y0 + 19, "lm"), window=(x0 + 100, y0 + 38, x1 - 5, y0 + 38 + WIN_H))
    if style == "mini":           # a narrow cell: name, knob and read-out under one another
        cx = (x0 + x1) // 2
        return dict(knob=(cx, y0 + 116), name=(cx, y0 + 42, "mm"), window=(x0 + 5, y0 + 180, x1 - 5, y0 + 180 + WIN_H))
    return dict(knob=(x0 + 50, y0 + 66), name=(x0 + 104, y0 + 36, "lm"), window=(x0 + 100, y0 + 56, x1 - 5, y0 + 56 + WIN_H))


# Patches: the screen rectangle (relative to the control's place) that a moving part and its shadow can change.
TAB_PATCH = (-42, -52, 84, 104)
LEVER_PATCH = (-46, -46, 92, 90)
TAB_SIZE = (56, 78)               # the rocker's paddle
TAB_TILT = 18.0


def controls(page):
    """Everything on a page that belongs to a parameter:
    dict(i, id, kind, bank (or None: touch only), rect (touch area), style, and for a drawbar x)."""
    out = []
    if page in FRAMES:
        boxes = [f[1] for f in FRAMES[page]]
        for b, (caption, ids) in enumerate(panel.pages[page]):
            fx0, fy0, fx1, fy1 = boxes[b]
            row = 0
            for i in ids:
                pid = panel.params[i][0]
                k = kind(i)
                if k == "drawbar":
                    x = DRAWBAR_X[page][pid]
                    out.append(dict(i=i, id=pid, kind=k, bank=b, rect=(x, DB_TOUCH[0], x + DB_W, DB_TOUCH[1]), x=x, style=None))
                elif pid in CELLS[page]:
                    rect, style = CELLS[page][pid]
                    out.append(dict(i=i, id=pid, kind=k, bank=b, rect=rect, style=style))
                else:             # a full column of standard cells
                    out.append(dict(i=i, id=pid, kind=k, bank=b, style="std",
                                    rect=(fx0 + 5, ROW0 + PITCH * row, fx1 - 5, ROW0 + PITCH * row + CELL_H)))
                    row += 1
        if page == "UPPER":       # on the Q-Links of TONE; here for the finger
            sx, sy = SELECTOR
            px, py, pw, ph = SELECTOR_PATCH
            out.append(dict(i=ID["vib"], id="vib", kind="selector", bank=None, style=None, rect=(sx + px, sy + py, sx + px + pw, sy + py + ph)))
            rect, style = CELLS[page]["vibup"]
            out.append(dict(i=ID["vibup"], id="vibup", kind="tab", bank=None, rect=rect, style=style))
        return out
    x0, w, gap = columns_x(page)
    for b, (caption, ids) in enumerate(panel.pages[page]):
        x = x0 + (w + gap) * b
        for r, i in enumerate(ids):
            out.append(dict(i=i, id=panel.params[i][0], kind=kind(i), bank=b, style="std",
                            rect=(x + 5, ROW0 + PITCH * r, x + w - 5, ROW0 + PITCH * r + CELL_H)))
    return out


def frames(page):
    """[(title, rectangle)] of a page's printed Q-Link frames."""
    if page in FRAMES:
        return FRAMES[page]
    x0, w, gap = columns_x(page)
    return [(caption.upper(), (x0 + (w + gap) * b, COL_TOP, x0 + (w + gap) * b + w, COL_BOT)) for b, (caption, _) in enumerate(panel.pages[page])]


def qlink_box(page, bank):
    """A bank's Q-Link rectangle (x, y, w, h): fitted round its controls with the same gap on every side."""
    r = [c["rect"] for c in controls(page) if c["bank"] == bank]
    x0, y0, x1, y1 = min(q[0] for q in r), min(q[1] for q in r), max(q[2] for q in r), max(q[3] for q in r)
    return (x0 - 2, y0 - 2, x1 - x0 + 4, y1 - y0 + 4)


def notes(page):
    """(frame rectangle or None, title or None, x, first baseline y, lines) for each block of notes."""
    x0, w, gap = columns_x(page)
    out = []
    for c, lines in NOTES.get(page, []):
        x = x0 + (w + gap) * c
        out.append(((x, COL_TOP, x + w, COL_BOT), lines[0], x + 16, COL_TOP + 58, lines[1:]))
    return out


def states(page):
    """How many pictures of a page the bake makes: enough to show every moving part in every position
    (drawbars 9, the vibrato selector 6, the rotor lever 3, rocker tabs 2)."""
    need = {"drawbar": 9, "selector": 6, "lever": 3, "tab": 2, "knob": 1}
    return max(need[c["kind"]] for c in controls(page))
