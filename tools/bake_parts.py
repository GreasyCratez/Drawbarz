"""bake_parts.py - cut the plates and the moving parts out of the Blender pictures (Pillow + NumPy).

    python tools/bake_parts.py

Reads tools/chassis/states/ (render_plates.py and render_cabinet.py write it; not in git) and writes what the skin
build needs, which is checked in:

  chassis/plate_<page>.png          the page with every moving part in its first position
  chassis/parts/<page>_<id>.png     one film strip per moving part, cut from the same place of every picture, so
                                    its light and shadow match the plate: a drawbar (9 frames, pushed in first), a
                                    rocker tab (2: off, on), the rotor lever (3: slow, brake, fast), the vibrato
                                    selector (6)
  chassis/parts/horn.png, drum.png  the rotors: 16 angles, then 4 pictures of a blur, from an eighth of a turn to a
                                    whole one (and _small for UPPER's window)
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

STATES = os.path.join(HERE, "chassis", "states")
OUT = os.path.join(HERE, "chassis")
PARTS = os.path.join(OUT, "parts")
FRAMES = {"drawbar": 9, "tab": 2, "lever": 3, "selector": 6}
FEATHER = 3.0
FINE = 64                         # the angles render_cabinet.py photographs; the strip shows every fourth
BLUR = (8, 16, 32, 64)            # how many of them each of the four blurred pictures lays over one another


def patch(c):
    """The screen rectangle of a control's moving part."""
    if c["kind"] == "drawbar":
        return (c["x"], G.DB_STRIP[0], c["x"] + G.DB_W, G.DB_STRIP[1])
    if c["kind"] == "selector":
        return c["rect"]
    kx, ky = G.parts(c["rect"], c["style"])["knob"]
    x, y, w, h = G.TAB_PATCH if c["kind"] == "tab" else G.LEVER_PATCH
    return (kx + x, ky + y, kx + x + w, ky + y + h)


def feathered(shot, plate, box, edges):
    """A part cut from a picture, run into the plate over FEATHER pixels along the named edges (l, t, r, b), so a
    shadow that leaves the patch fades out instead of ending in a line."""
    new = np.asarray(shot.crop(box), np.float32)
    old = np.asarray(plate.crop(box), np.float32)
    h, w = new.shape[:2]
    x, y = np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)
    one = lambda n: np.ones(n, np.float32)
    mx = np.minimum(np.clip((x + 0.5) / FEATHER, 0, 1) if "l" in edges else one(w), np.clip((w - x - 0.5) / FEATHER, 0, 1) if "r" in edges else one(w))
    my = np.minimum(np.clip((y + 0.5) / FEATHER, 0, 1) if "t" in edges else one(h), np.clip((h - y - 0.5) / FEATHER, 0, 1) if "b" in edges else one(h))
    m = (my[:, None] * mx[None, :])[:, :, None]
    return Image.fromarray(np.clip(old + (new - old) * m + 0.5, 0, 255).astype(np.uint8))


def stack(frames):
    w, h = frames[0].size
    im = Image.new("RGB", (w, h * len(frames)))
    for i, f in enumerate(frames):
        im.paste(f, (0, i * h))
    return im


def rotor(name):
    """Sixteen angles and four blurs, at the size of ROTARY's window and of UPPER's."""
    shots = [np.asarray(Image.open(os.path.join(STATES, "%s_%d.png" % (name, n))).convert("RGB"), np.float32) for n in range(FINE)]
    lin = [(a / 255.0) ** 2.2 for a in shots]               # lay them over one another as light, not as paint
    big = shots[::FINE // 16]
    for n in BLUR:
        mean = sum(lin[(i - n // 2) % FINE] for i in range(n)) / n
        big.append(np.clip(mean ** (1 / 2.2) * 255.0, 0, 255))
    frames = [Image.fromarray(a.astype(np.uint8)) for a in big]
    for size, tag in ((G.ROTOR, ""), (G.ROTOR_SMALL, "_small")):
        stack([f.resize(size, Image.LANCZOS) for f in frames]).save(os.path.join(PARTS, "%s%s.png" % (name, tag)), optimize=True)


def main():
    os.makedirs(PARTS, exist_ok=True)
    count = 0
    for page in G.PAGES:
        n = G.states(page)
        shots = [Image.open(os.path.join(STATES, "%s_%d.png" % (page.lower(), s))).convert("RGB") for s in range(n)]
        assert all(s.size == (G.W, G.H) for s in shots)
        shots[0].save(os.path.join(OUT, "plate_%s.png" % page.lower()), optimize=True)
        for c in G.controls(page):
            if c["kind"] not in FRAMES:
                continue
            edges = "lrb" if c["kind"] == "drawbar" else "ltrb"      # a drawbar's lane starts inside the rail
            stack([feathered(shots[k], shots[0], patch(c), edges) for k in range(FRAMES[c["kind"]])]).save(
                os.path.join(PARTS, "%s_%s.png" % (page.lower(), c["id"])), optimize=True)
            count += 1
    rotor("horn")
    rotor("drum")
    print("parts: %d pages, %d moving parts, 2 rotors of %d frames" % (len(G.PAGES), count, panel.ROTOR_FRAMES))


if __name__ == "__main__":
    assert panel.ROTOR_FRAMES == 16 + len(BLUR)
    main()
