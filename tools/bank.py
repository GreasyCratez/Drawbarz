"""Drawbarz factory programs: the source of truth. Writes src/dz_bank.h.

    python tools/bank.py            write the header (uses tools/bank_levels.json when it is there)
    python tools/bank.py --level    read build/levels.txt (written by the probe) and store a Volume for every program
                                    so they all play at about the same loudness, then write the header

A program is a name plus the parameters that differ from the defaults (ids from tools/panel.py; a choice may be given
by its name). up / lo / ped take a registration the way organists write it: "888000000". Names are moods and places,
never brands or artists.
"""
import json, sys, pathlib
import panel

root = pathlib.Path(__file__).resolve().parents[1]
TARGET_DB = -19.0       # RMS of the probe's chord over three seconds
PEAK_MAX = 0.62         # ... but never a peak above this


def prog(name, up=None, lo=None, ped=None, **kw):
    v = {}
    for pre, reg, n in (("u", up, 9), ("l", lo, 9), ("p", ped, 2)):
        if reg is not None:
            reg = reg.replace(" ", "")
            assert len(reg) == n and reg.isdigit() and "9" not in reg, (name, reg)
            for i, d in enumerate(reg):
                v["%s%d" % (pre, i + 1)] = int(d)
    for k, x in kw.items():
        assert k in panel.ID, (name, k)
        p = panel.params[panel.ID[k]]
        if isinstance(x, str):
            assert p[6] == "choice" and x in p[7], (name, k, x)
            x = p[7].index(x)
        if isinstance(x, bool):
            x = int(x)
        v[k] = x
    return name, v


NOPERC = dict(perc=False)
FAST = dict(speed="Fast")

PROGRAMS = [
    # ---- the registrations everybody reaches for ----
    prog("First Three Out", "88 8000 000"),
    prog("Blue Hour", "83 8000 000", percharm="Second", percvol="Soft", drive=18, rmix=16),
    prog("Full Tilt", "88 8888 888", **NOPERC, **FAST, drive=58, click=60, leak=35),
    prog("Gospel Shout", "88 8808 008", **NOPERC, **FAST, drive=42, vib="C-3", rmix=18),
    prog("Sunday Morning", "80 8808 008", **NOPERC, drive=12, vib="C-2", rmix=22, click=30),
    prog("Night Train", "80 0000 888", **NOPERC, drive=20, click=55),
    prog("Whistle Stop", "80 0000 008", **NOPERC, vibup=False, drive=10, click=50, rmix=15),
    prog("Single Eight", "00 8000 000", **NOPERC, vibup=False, click=20, leak=8, drive=0, hum=0),
    # ---- pushed ----
    prog("Slow Burn", "88 8630 000", **NOPERC, drive=72, cabdrive=30, click=65, leak=40, vib="C-1"),
    prog("Dirt Road", "88 8800 000", **NOPERC, drive=88, cabdrive=55, bass=2.0, treble=-2.0, horntone=38, click=70, leak=45),
    prog("Parked Rotor", "88 8000 000", **NOPERC, speed="Brake", drive=62, vibup=False, click=60, micwidth=40),
    prog("Stack Heat", "88 8888 000", **NOPERC, **FAST, drive=75, cabdrive=40, fastrate=7.4, micdist=20),
    # ---- soft ----
    prog("Theatre Hush", "00 8504 000", **NOPERC, vib="V-3", drive=0, click=15, rmix=34, rsize=65, swell=80),
    prog("Soap Opera", "00 4800 000", **NOPERC, vib="V-3", vibdepth=130, rotary=False, drive=0, click=10, rmix=26),
    prog("Low Lights", "88 0000 000", **NOPERC, vib="C-2", drive=8, click=20, rmix=28, horntone=35),
    prog("Far Mics", "68 8600 000", **NOPERC, micdist=90, micwidth=100, rmix=32, rsize=70, drive=15),
    # ---- percussion ----
    prog("Just The Ping", "00 0000 000", percharm="Second", percdec="Slow", perclevel=160, vibup=False, drive=0, rmix=24),
    prog("Chime Tabs", "00 0008 080", percharm="Third", percdec="Slow", vib="C-1", drive=5, rmix=30, wheeltone=20),
    prog("Hard Bop", "88 8400 000", percharm="Third", percdec="Fast", percvol="Normal", click=65, drive=30, vib="C-3"),
    # ---- off-beat ----
    prog("Bubble Shuffle", "00 6600 000", **NOPERC, vibup=False, click=75, drive=10, rmix=12, upperoct=0, speed="Slow",
         slowrate=1.1),
    prog("Skank Stab", "80 8000 008", **NOPERC, **FAST, click=80, drive=25, rmix=20, wheeltone=15),
    # ---- two hands and feet ----
    prog("Left Hand Bass", "88 8000 000", "84 8000 000", "84", manuals="Split + Bass", pedsus=30, drive=28),
    prog("Walking Feet", "80 8000 008", "00 6505 000", "86", manuals="Split + Bass", pedsus=55, **NOPERC, drive=20,
         viblo=True),
    prog("Chorale Split", "00 8600 400", "00 6400 000", "73", manuals="Split", **NOPERC, vib="C-2", viblo=True,
         rotary=False, rmix=40, rsize=75, drive=0, click=15),
    prog("Three Decks", "88 8000 000", "00 7500 000", "84", manuals="3 Channels", drive=25),
    # ---- the motor ----
    prog("Motor Dive", "88 8800 000", **NOPERC, bend=12, drive=45, click=50),
    prog("Swell Wheel", "88 6600 440", **NOPERC, wheel="Swell", pedal="Sustain", drive=35, rmix=25, vib="C-3"),
]


def main():
    levels_file = root / "tools/bank_levels.json"
    levels = json.loads(levels_file.read_text()) if levels_file.exists() else {}
    if "--level" in sys.argv:
        import math
        for line in (root / "build/levels.txt").read_text().splitlines():
            parts = line.split("\t")
            if len(parts) < 4 or parts[0] != "LEVEL":
                continue
            name, rms, peak = parts[1], float(parts[2]), float(parts[3])
            now = levels.get(name, panel.params[0][2])
            step = min(TARGET_DB - rms, 20 * math.log10(PEAK_MAX / max(peak, 1e-6)))
            levels[name] = round(max(-30.0, min(3.0, now + step)), 1)
        levels_file.write_text(json.dumps(levels, indent=1) + "\n")
    names = [n for n, _ in PROGRAMS]
    assert len(set(names)) == len(names)
    out = ["// Written by tools/bank.py: do not edit.", "#pragma once", '#include "dz_params.h"', "namespace dz {",
           "struct BankValue { int id; float value; };", "struct BankProgram { const char* name; int count; BankValue values[48]; };",
           "static const BankProgram factoryBank[] = {"]
    for name, v in PROGRAMS:
        v = dict(v)
        if name in levels:
            v["volume"] = levels[name]
        for k, x in v.items():
            _, _, _, lo, hi, _, _, _, _ = panel.params[panel.ID[k]]
            assert lo <= x <= hi, (name, k, x)
        assert len(v) <= 48 and len(name) <= 24, name
        items = ", ".join("{k%s, %gf}" % (k, x) if isinstance(x, float) and x != int(x) else "{k%s, %d}" % (k, x)
                          for k, x in v.items())
        out.append('    {"%s", %d, {%s}},' % (name, len(v), items))
    out += ["};", "}"]
    (root / "src/dz_bank.h").write_text("\n".join(out) + "\n")
    print("bank: %d programs%s" % (len(PROGRAMS), "" if levels else " (not levelled yet)"))


if __name__ == "__main__":
    main()
