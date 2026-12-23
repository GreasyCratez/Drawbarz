"""One ordered contract for Drawbarz: the parameter list (order and ids are permanent once released), which page and
Q-Link bank each parameter is on, and src/dz_params.h for the engine. tools/make_skin.py imports it to draw the skin.

    python tools/panel.py        writes src/dz_params.h and refreshes plugin.json
"""
import json
import pathlib

VERSION = "0.1.0"
UID = "Drbz"
DESCRIPTION = (
    "Tonewheel drawbar organ. 91 free-running tonewheels, two manuals of nine drawbars and two bass pedal drawbars, "
    "key click, wheel leakage, single-trigger percussion, a scanner vibrato and chorus, a valve preamp that growls "
    "when you push the swell, and a two-rotor spinning speaker cabinet with slow, fast and brake. Split the keys into "
    "lower manual and bass pedals, or play the three parts on three MIDI channels."
)
root = pathlib.Path(__file__).resolve().parents[1]

FEET = ["16'", "5 1/3'", "8'", "4'", "2 2/3'", "2'", "1 3/5'", "1 1/3'", "1'"]
VIBS = ["V-1", "C-1", "V-2", "C-2", "V-3", "C-3"]
SPEEDS = ["Slow", "Brake", "Fast"]
PVOL = ["Normal", "Soft"]
PDEC = ["Slow", "Fast"]
PHARM = ["Second", "Third"]
MANUALS = ["Upper Only", "Split", "Split + Bass", "3 Channels"]
DRUM = ["Spins", "Stays Slow"]
WHEEL = ["Speed", "Swell", "Off"]
PEDAL = ["Speed", "Sustain", "Off"]
ROTOR_FRAMES = 20      # 16 angles, then 4 pictures of a blur

pages = {}      # page -> list of banks, each (caption, [parameter indices])
params = []     # (id, name, default, lo, hi, unit, kind, choices, dec)
refs = []


def page(label):
    global cols
    cols = pages.setdefault(label, [])


def col(caption):
    global slots
    slots = []
    cols.append((caption, slots))


def ref(id):
    """The same parameter shown on another page."""
    refs.append((slots, len(slots), id))
    slots.append(None)


def add(id, name, val, lo=0, hi=100, unit="%", kind="float", choices=None, dec=0):
    slots.append(len(params))
    params.append((id, name, val, lo, hi, unit, kind, choices, dec))


def choice(id, name, opts, index=0):
    add(id, name, index, 0, len(opts) - 1, "", "choice", opts, 0)


def switch(id, name, on=False):
    add(id, name, 1 if on else 0, 0, 1, "", "bool")


def bars(pre, name, reg):
    for n, d in enumerate(reg):
        if n % 4 == 0:
            col(name + (" %d-%d" % (n + 1, min(n + 4, 9)) if n < 8 else " 9"))
        add("%s%d" % (pre, n + 1), "%s %s" % (name, FEET[n]), int(d), 0, 8, "", "int")


# ---- UPPER: the upper manual, what you play with the right hand -------------------------------------------------------
page("OUT")
col("OUT")
add("volume", "Volume", -8.0, -40.0, 6.0, "dB", dec=1)      # parameter 0: the MPC nudges it on every load

page("UPPER")
bars("u", "Upper", "888000000")
# the ninth drawbar's bank: 1', then what the left hand reaches for while playing
choice("speed", "Rotor Speed", SPEEDS, 0)
add("drive", "Drive", 25)
add("swell", "Swell", 100)
col("PERCUSSION")
switch("perc", "Percussion", True)
choice("percvol", "Perc Volume", PVOL, 0)
choice("percdec", "Perc Decay", PDEC, 1)
choice("percharm", "Perc Harmonic", PHARM, 1)

# ---- LOWER: lower manual, bass pedals, and how the keys are shared ----------------------------------------------------
page("LOWER")
bars("l", "Lower", "006600000")
add("p1", "Pedal 16'", 7, 0, 8, "", "int")
add("p2", "Pedal 8'", 4, 0, 8, "", "int")
add("pedsus", "Pedal Sustain", 20)
col("KEYS")
choice("manuals", "Manuals", MANUALS, 0)
add("splitpt", "Split Point", 60, 36, 84, "", "int")        # the first key of the upper manual
add("upperoct", "Upper Octave", 0, -2, 2, "", "int")
add("loweroct", "Lower Octave", 1, -2, 2, "", "int")

# ---- TONE: inside the console ----------------------------------------------------------------------------------------
page("TONE")
col("WHEELS")
add("click", "Key Click", 45)
add("leak", "Leakage", 25)
add("wheeltone", "Wheel Tone", 0, -100, 100, "")
add("perclevel", "Perc Level", 100, 0, 200)
col("SCANNER")
choice("vib", "Vibrato", VIBS, 5)
switch("vibup", "Vibrato Upper", True)
switch("viblo", "Vibrato Lower", False)
add("vibdepth", "Scanner Depth", 100, 0, 200)
col("PREAMP")
ref("swell")
ref("drive")
add("bass", "Bass", 0.0, -12.0, 12.0, "dB", dec=1)
add("treble", "Treble", 0.0, -12.0, 12.0, "dB", dec=1)

# ---- ROTARY: the spinning cabinet ------------------------------------------------------------------------------------
page("ROTARY")
col("SPEED")
ref("speed")
add("slowrate", "Slow Rate", 0.80, 0.20, 2.50, "Hz", "log", dec=2)
add("fastrate", "Fast Rate", 6.70, 3.00, 10.00, "Hz", "log", dec=2)
add("inertia", "Inertia", 100, 10, 300)
col("CABINET")
switch("rotary", "Rotary", True)
add("balance", "Horn / Drum", 0, -100, 100, "")
add("horntone", "Horn Tone", 50)
choice("drum", "Drum", DRUM, 0)
col("MICS")
add("micwidth", "Mic Width", 75)
add("micdist", "Mic Distance", 35)
add("doppler", "Doppler", 100, 0, 200)
add("cabdrive", "Cab Drive", 0)

# ---- ROOM and PLAY ---------------------------------------------------------------------------------------------------
page("ROOM")
col("REVERB")
add("rmix", "Reverb", 12)
add("rsize", "Reverb Size", 50)
add("rdamp", "Reverb Damp", 45)
ref("volume")
col("TUNING")
add("tune", "Fine Tune", 0.0, -100.0, 100.0, "ct", dec=1)
add("transpose", "Transpose", 0, -12, 12, "st", "int")
add("bend", "Bend Range", 2, 0, 12, "st", "int")
add("width", "Width", 100, 0, 150)
col("HANDS + FEET")
choice("wheel", "Mod Wheel", WHEEL, 0)
choice("pedal", "Sustain Pedal", PEDAL, 0)
add("velo", "Velocity", 0)
add("hum", "Hum", 5)

# ---- displays the plugin writes: not on the Q-Links, not automatable --------------------------------------------------
page("LIVE")
col("LIVE")
add("hornview", "Horn View", 0, 0, ROTOR_FRAMES - 1, "", "int")
add("drumview", "Drum View", 0, 0, ROTOR_FRAMES - 1, "", "int")

# ---- the two cabinet windows: tap a picture to shut that rotor off. Appended last; touch only, no Q-Link -----------------
page("TAPS")
col("TAPS")
switch("hornon", "Horn On", True)
switch("drumon", "Drum On", True)

ID = {p[0]: i for i, p in enumerate(params)}
assert len(ID) == len(params), "duplicate id"
assert len({p[1] for p in params}) == len(params), "duplicate name"
for lst, pos, pid in refs:
    lst[pos] = ID[pid]
SOUND = ID["hornview"]       # below this: sound parameters, all on the pages
assert params[0][0] == "volume"
# (page, function key, sub page)
TABS = [("UPPER", 0, 0), ("LOWER", 1, 0), ("TONE", 2, 0), ("ROTARY", 3, 0), ("ROOM", 4, 0)]


def generate():
    p = json.loads((root / "plugin.json").read_text(encoding="utf-8"))
    p.update(kind="instrument", version=VERSION, uid=UID, category="Synth",
             file32="VST/drawbarz-arm32.so", file64="VST/drawbarz-arm64.so",
             url="https://greasy.wtf/cratez", description=DESCRIPTION)
    (root / "plugin.json").write_text(json.dumps(p, indent=2) + "\n", encoding="utf-8")
    consts = dict(kSound="k" + params[SOUND][0], kRotorFrames=ROTOR_FRAMES)
    src = ["// Written by tools/panel.py: do not edit. The order and the ids are permanent.", "#pragma once",
           '#include "mpc_plugin.h"', "namespace dz {",
           "enum Param { " + ", ".join("k" + a[0] for a in params) + ", Count };",
           "constexpr int " + ", ".join("%s = %s" % kv for kv in consts.items()) + ";",
           "inline mpc::Param descriptor(int i) {", "    switch (i) {"]
    for i, (pid, name, v, lo, hi, u, k, c, dec) in enumerate(params):
        if k == "choice":
            src.append('    case %d: return mpc::choiceParam("%s","%s",{%s},%d);' % (i, pid, name, ",".join(json.dumps(t) for t in c), v))
        elif k == "bool":
            src.append('    case %d: return mpc::boolParam("%s","%s",%s);' % (i, pid, name, "true" if v else "false"))
        elif k == "int":
            src.append('    case %d: return mpc::intParam("%s","%s",%d,%d,%d,"%s");' % (i, pid, name, lo, hi, v, u))
        else:
            src.append('    case %d: return mpc::%sParam("%s","%s",%.6ff,%.6ff,%.6ff,"%s",%d);' % (i, k, pid, name, lo, hi, v, u, dec))
    src += ["    default: return {};", "    }", "}", "}"]
    (root / "src/dz_params.h").write_text("\n".join(src) + "\n", encoding="utf-8")
    print("panel: %d parameters (%d sound, %d display), %d tabs" % (len(params), SOUND, len(params) - SOUND, len(TABS)))


if __name__ == "__main__":
    generate()
