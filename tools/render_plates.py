"""Optional art bake (Blender 5.x), after python tools/panel_paint.py:

    blender -b -P tools/render_plates.py -- --all [--draft]
    blender -b -P tools/render_plates.py -- --page UPPER [--state 3] [--draft]

Writes tools/chassis/states/<page>_<n>.png: every page photographed with its moving parts in position n (drawbars
pulled out n steps, rocker tabs n mod 2, the rotor lever n mod 3, the vibrato selector n mod 6), and chassis/pointer.json
(where a knob's cap sits relative to its place on the panel). python tools/bake_parts.py then cuts the plates and the
film strips out of them; those are checked in, and the normal MPC build never runs Blender.

The instrument: the top of an organ console. A matte black panel with its cream print between two walnut cheeks;
drawbars (a nickel shaft with engraved numbers, a moulded cap in brown, ivory or black) sliding out of a walnut rail;
ivory rocker tabs on a nickel bezel; a half-moon lever for the rotor; an ivory pointer knob for the vibrato; black
fluted knobs on an ivory skirt with a nickel collar; a glass read-out beside every knob; windows onto the cabinet (what
shows in them is drawn by the skin); and on LOWER the sixty-one keys under a walnut slip.
Positions come from panel_geom.py in screen pixels; the camera is orthographic, tilted G.TILT degrees, so the skin
needs no anchors. All geometry is original (handbook references/pedal-3d-process.md, synth-panel.md).
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import panel  # noqa: E402
import panel_geom as G  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
OUT = TOOLS / "chassis"
T = math.radians(G.TILT)
ST, CT = math.sin(T), math.cos(T)
Z = G.PANEL_Z
scene = None
M = {}


def wx(px):
    return (px - G.W / 2.0) / G.PPU


def wy(py, z):
    return ((G.H / 2.0 - py) / G.PPU - z * ST) / CT


def srgb(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)


def material(name, color, metal=0.0, rough=0.4, coat=0.0, spec=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.10
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


def grain(m, scale, strength):
    nt = m.node_tree
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])
    return m


def projected(m, picture, x0, y0, w, h, z, top_only=None):
    """Project a screen-pixel picture straight down onto a top face at height z. picture covers screen x0, y0, w, h."""
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (G.PPU / w, G.PPU * CT / h, 1)
    mp.inputs["Location"].default_value = ((G.W / 2.0 - x0) / w, 1.0 - (G.H / 2.0 - y0) / h + z * ST * G.PPU / h, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / picture), check_existing=True)
    tex.extension = "EXTEND"
    tex.interpolation = "Cubic"
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    out = tex.outputs["Color"]
    if top_only is not None:                       # the walls stay the plain colour
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        top = nt.nodes.new("ShaderNodeMapRange")
        top.inputs["From Min"].default_value, top.inputs["From Max"].default_value = 0.55, 0.90
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*top_only, 1)
        nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], top.inputs["Value"])
        nt.links.new(top.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(out, mix.inputs["B"])
        out = mix.outputs["Result"]
    nt.links.new(out, bsdf.inputs["Base Color"])
    return m


def walnut(name, along_x=False):
    """Matte walnut: long figure along the piece, no clear coat."""
    m = material(name, (0.06, 0.035, 0.018), 0.0, 0.62, 0.0, 0.14)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.32, 5.0, 5.0) if along_x else (5.0, 0.32, 5.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y" if along_x else "X"
    wave.inputs["Scale"].default_value = 1.6
    wave.inputs["Distortion"].default_value = 7.0
    wave.inputs["Detail"].default_value = 4.0
    wave.inputs["Detail Scale"].default_value = 1.4
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 26.0
    fine.inputs["Detail"].default_value = 6.0
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "MULTIPLY_ADD"
    add.inputs[1].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.18, (*srgb((58, 33, 18)), 1)
    e[1].position, e[1].color = 0.95, (*srgb((150, 96, 52)), 1)
    mid = ramp.color_ramp.elements.new(0.55)
    mid.color = (*srgb((104, 62, 33)), 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], fine.inputs["Vector"])
    nt.links.new(fine.outputs["Fac"], add.inputs[0])
    nt.links.new(wave.outputs["Fac"], add.inputs[2])
    nt.links.new(add.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def finish(o, name, mat, bevel=0.0, segments=4):
    o.name = name
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Rolled edge", "BEVEL")
        mod.width, mod.segments = bevel, segments
        normal = o.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return o


def box(name, loc, dims, mat, bevel=0.03, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, bevel, segments)


def slab(name, x0, y0, x1, y1, z1, h, mat, bevel=0.03, segments=4):
    """A box whose TOP face covers the screen rectangle x0 y0 x1 y1 when its top is at height z1."""
    ya, yb = wy(y0, z1), wy(y1, z1)
    return box(name, (wx((x0 + x1) / 2.0), (ya + yb) / 2.0, z1 - h / 2.0), ((x1 - x0) / G.PPU, ya - yb, h), mat, bevel, segments)


def lathe(name, x, y, z0, profile, mat, flutes=0, depth=0.0, seg=240):
    """A turned part from (z, r, flute weight) rings; flutes > 0 cuts that many grooves where the weight is 1."""
    bm = bmesh.new()
    loops = []
    for zf, rf, kw in profile:
        loop = []
        for i in range(seg):
            a = i * math.tau / seg
            g = (0.5 - 0.5 * math.cos(flutes * a)) ** 1.6 if flutes else 0.0
            r = rf * (1.0 - depth * kw * g)
            loop.append(bm.verts.new((r * math.cos(a), r * math.sin(a), zf)))
        loops.append(loop)
    for la, lb in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((la[i], la[j], lb[j], lb[i]))
    bm.faces.new(loops[-1])
    bm.faces.new(list(reversed(loops[0])))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = len(f.vertices) == 4
    o = bpy.data.objects.new(name, me)
    o.location = (x, y, z0)
    scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def prism(name, pts, z0, z1, mat, bevel=0.0, segments=3):
    """An outline (world x, y; anticlockwise) pulled up from z0 to z1."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(hi)
    bm.faces.new(list(reversed(lo)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    return finish(o, name, mat, bevel, segments)


def turn(x, y, a):
    """Rotate (x, y) by a degrees anticlockwise."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return x * c - y * s, x * s + y * c


R, KH = G.KNOB


def knob(px, py):
    """A black fluted knob on a flared ivory skirt, a nickel collar, a matte black cap (the pointer is the skin's)."""
    x, y = wx(px), wy(py, Z)
    h = KH
    lathe("Knob skirt", x, y, Z, [(0, 0.965 * R, 0), (0.03 * h, R, 0), (0.09 * h, R, 0), (0.13 * h, 0.95 * R, 0), (0.22 * h, 0.76 * R, 0),
                                (0.24 * h, 0.70 * R, 0)], M["ivory"])
    lathe("Knob grip", x, y, Z, [(0.20 * h, 0.735 * R, 0), (0.25 * h, 0.735 * R, 1), (0.86 * h, 0.70 * R, 1), (0.90 * h, 0.695 * R, 0)],
          M["black"], flutes=40, depth=0.045, seg=480)
    lathe("Knob collar", x, y, Z, [(0.89 * h, 0.70 * R, 0), (0.95 * h, 0.70 * R, 0), (0.995 * h, 0.655 * R, 0), (1.0 * h, 0.60 * R, 0)], M["nickel"])
    lathe("Knob cap", x, y, Z, [(0.99 * h, 0.61 * R, 0), (1.012 * h, 0.585 * R, 0), (1.008 * h, 0.40 * R, 0), (1.004 * h, 0.02 * R, 0)], M["captop"])


def window(q):
    """A read-out: dark glass a little below a thin black rim with a nickel edge."""
    x0, y0, x1, y1 = q
    slab("Well", x0 - 2, y0 - 2, x1 + 2, y1 + 2, Z + 0.004, 0.02, M["slot"], 0)
    slab("Glass", x0, y0, x1, y1, Z + 0.012, 0.02, M["glass"], 0)
    w = 4
    for a in ((x0 - w, y0 - w, x1 + w, y0), (x0 - w, y1, x1 + w, y1 + w), (x0 - w, y0 - w, x0, y1 + w), (x1, y0 - w, x1 + w, y1 + w)):
        slab("Rim", *a, Z + 0.045, 0.06, M["rim"], 0.014, 3)


def picture_window(qs):
    """The window onto the cabinet: one nickel frame round both rotors' pictures; the skin draws them in it."""
    x0, y0 = min(q[0] for q in qs), min(q[1] for q in qs)
    x1, y1 = max(q[0] + q[2] for q in qs), max(q[1] + q[3] for q in qs)
    slab("Window well", x0 - 1, y0 - 1, x1 + 1, y1 + 1, Z + 0.012, 0.02, M["slot"], 0)
    w = 7
    for a in ((x0 - w, y0 - w, x1 + w, y0), (x0 - w, y1, x1 + w, y1 + w), (x0 - w, y0 - w, x0, y1 + w), (x1, y0 - w, x1 + w, y1 + w)):
        slab("Window frame", *a, Z + 0.06, 0.08, M["nickel"], 0.018, 4)


def rocker(px, py, on):
    """An ivory rocker tab on a nickel bezel. On = the far end up, the near end pressed in."""
    w, h = G.TAB_SIZE
    slab("Tab bezel", px - w / 2 - 6, py - h / 2 - 6, px + w / 2 + 6, py + h / 2 + 6, Z + 0.016, 0.03, M["nickel"], 0.01, 3)
    slab("Tab well", px - w / 2 - 2, py - h / 2 - 2, px + w / 2 + 2, py + h / 2 + 2, Z + 0.02, 0.03, M["slot"], 0)
    t = 0.15
    o = slab("Tab", px - w / 2, py - h / 2, px + w / 2, py + h / 2, Z + 0.21, t, M["ivory"], 0.04, 5)
    a = math.radians(G.TAB_TILT if on else -G.TAB_TILT)
    o.rotation_euler = (a, 0, 0)
    # a small lens let into the far end: dark at rest, lit when the tab is on
    d, up = 0.27, t / 2 + 0.002
    lens = box("Tab lens", (o.location.x, o.location.y + d * math.cos(a) - up * math.sin(a), o.location.z + d * math.sin(a) + up * math.cos(a)),
               (0.30, 0.045, 0.012), M["lens_on" if on else "lens_off"], 0.004, 2)
    lens.rotation_euler = (a, 0, 0)


def lever(px, py, pos):
    """The rotor's half-moon lever: a nickel plate, a black arm with an ivory tip. Left slow, middle brake, right fast."""
    cx, cy = wx(px), wy(py + 18, Z)
    arc = [(cx + 0.40 * math.cos(math.pi * i / 48), cy - 0.05 + 0.40 * math.sin(math.pi * i / 48)) for i in range(49)]
    prism("Half moon", arc + [(cx - 0.40, cy - 0.10), (cx + 0.40, cy - 0.10)], Z, Z + 0.035, M["satin"], 0.012, 3)
    a = (38.0, 0.0, -38.0)[pos]
    length = 0.36
    ax, ay = turn(0, length / 2, a)
    arm = box("Lever arm", (cx + ax, cy + ay, Z + 0.16), (0.075, length, 0.07), M["black"], 0.02, 3)
    arm.rotation_euler = (0, 0, math.radians(a))
    lathe("Lever hub", cx, cy, Z + 0.03, [(0, 0.105, 0), (0.15, 0.105, 0), (0.19, 0.085, 0), (0.20, 0.01, 0)], M["black"], seg=64)
    tx, ty = turn(0, length, a)
    lathe("Lever tip", cx + tx, cy + ty, Z + 0.08, [(0, 0.06, 0), (0.03, 0.10, 0), (0.10, 0.118, 0), (0.17, 0.10, 0), (0.205, 0.06, 0),
                                                 (0.215, 0.005, 0)], M["ivory"], seg=64)


def selector(px, py, pos):
    """The vibrato selector: an ivory pointer knob on a nickel washer, a dark line down its nose."""
    cx, cy = wx(px), wy(py, Z)
    a = G.SELECTOR_SWEEP / 2 - G.SELECTOR_SWEEP * pos / 5.0           # anticlockwise from straight up
    lathe("Selector washer", cx, cy, Z, [(0, 0.40, 0), (0.02, 0.40, 0), (0.03, 0.385, 0), (0.03, 0.01, 0)], M["satin"], seg=96)
    lathe("Selector base", cx, cy, Z + 0.03, [(0, 0.30, 0), (0.05, 0.30, 0), (0.09, 0.27, 0), (0.09, 0.01, 0)], M["black"], seg=96)
    back = [(0.20 * math.cos(math.radians(t)), 0.20 * math.sin(math.radians(t))) for t in range(160, 381, 10)]     # round at the back
    outline = [(0.045, 0.44), (-0.045, 0.44)] + back
    prism("Selector head", [(cx + q[0], cy + q[1]) for q in (turn(x, y, a) for x, y in outline)], Z + 0.10, Z + 0.34, M["ivory"], 0.03, 4)
    line = [(-0.016, 0.10), (0.016, 0.10), (0.016, 0.42), (-0.016, 0.42)]
    prism("Selector line", [(cx + q[0], cy + q[1]) for q in (turn(x, y, a) for x, y in line)], Z + 0.335, Z + 0.343, M["engrave"])


def drawbar(pid, x, k):
    """A drawbar pulled out k steps: the shaft with its numbers, the moulded cap with its footage."""
    cx = x + G.DB_W / 2.0
    cy = G.cap_y(k)
    fw, fd, cw, cd = G.DB_CAP
    zs = Z + 0.22
    shaft = projected(material("Shaft", srgb(G.SHAFT_RGB[0]), 1.0, 0.52), "shaft.png", cx - G.SHAFT_W / 2.0, G.digit_y(8, k) - 12,
                      G.SHAFT_PICTURE[0], G.SHAFT_PICTURE[1], zs)
    slab("Shaft", cx - G.SHAFT_W / 2.0, G.RAIL[0] + 8, cx + G.SHAFT_W / 2.0, cy + 8, zs, 0.05, shaft, 0.008, 2)
    body = srgb(G.CAP_RGB[G.cap_of(pid)][0])
    crown_y = cy + (fd - cd) / 2.0
    cap = projected(material("Cap " + pid, body, 0.0, 0.30, 0.35), G.cap_file(pid), cx - cw / 2.0, crown_y, cw, cd, Z + 0.46, top_only=body)
    slab("Cap foot", cx - fw / 2.0, cy, cx + fw / 2.0, cy + fd, Z + 0.34, 0.28, cap, 0.05, 5)
    slab("Cap crown", cx - cw / 2.0, crown_y, cx + cw / 2.0, crown_y + cd, Z + 0.46, 0.14, cap, 0.035, 5)


def rail(x0, x1, lanes):
    slab("Rail", x0 - 2, G.RAIL[0], x1 + 2, G.RAIL[1], Z + G.RAIL_H, G.RAIL_H, M["rail"], 0.035, 5)
    for x in lanes:                                # the slot each shaft comes out of
        cx = x + G.DB_W / 2.0
        y = wy(G.RAIL[1], Z + G.RAIL_H)
        box("Rail slot", (wx(cx), y, Z + 0.21), ((G.SHAFT_W + 8) / G.PPU, 0.02, 0.13), M["slot"], 0)


def keys():
    k = G.KEYS
    slab("Key slip", G.CHEEK, k["slip"][0], 976, k["slip"][1], Z + 0.46, 0.46, M["rail"], 0.03, 5)
    slab("Slip inlay", *k["inlay"], Z + 0.468, 0.02, M["inlay"], 0)
    slab("Key bed", G.CHEEK, k["slip"][1], 976, G.H + 60, Z + 0.02, 0.02, M["slot"], 0)
    slab("Felt", k["x"] - 2, k["top"] - 10, k["x"] + 36 * k["white"] + 2, k["top"] + 2, Z + 0.25, 0.08, M["felt"], 0.01, 2)
    for n in range(36):
        slab("White key", k["x"] + k["white"] * n + 1, k["top"], k["x"] + k["white"] * (n + 1) - 1, k["bottom"], Z + 0.30, 0.26, M["ivory"], 0.022, 4)
    bw, bl = k["black"]
    for note in range(k["count"]):
        if G.white_index(note)[1]:
            cx = G.key_x(note)
            slab("Black key", cx - bw / 2.0, k["top"], cx + bw / 2.0, k["top"] + bl, Z + 0.43, 0.15, M["keyblack"], 0.03, 4)


def screw(px, py, r=0.075):
    x, y = wx(px), wy(py, Z)
    lathe("Screw", x, y, Z, [(0, r, 0), (0.02, r, 0), (0.035, 0.8 * r, 0), (0.04, 0.5 * r, 0), (0.04, 0.01, 0)], M["steel"], seg=48)
    box("Screw slot", (x, y, Z + 0.04), (1.5 * r, 0.22 * r, 0.02), M["slot"], 0)


def area(name, loc, power, color, size, height, aim=(0, 0, 0.3)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy, o.data.color = power, color
    o.data.shape = "RECTANGLE"
    o.data.size, o.data.size_y = size, height


def setup():
    global scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32 if DRAFT else 256
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            if any(dev.type == backend for dev in prefs.devices):
                for dev in prefs.devices:
                    dev.use = dev.type == backend
                scene.cycles.device = "GPU"
                break
        except (TypeError, RuntimeError):
            continue
    scene.render.resolution_x, scene.render.resolution_y = G.W, G.H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.world = bpy.data.worlds.new("Dim studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.17, 0.18, 0.20, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.30
    M.clear()
    M.update(
        black=material("Knob black", (0.012, 0.012, 0.014), 0.0, 0.36, 0.25),
        captop=material("Knob cap", (0.011, 0.011, 0.013), 0.0, 0.48, 0.0, 0.35),
        nickel=material("Nickel", (0.74, 0.73, 0.70), 1.0, 0.26),
        ivory=material("Ivory", srgb((232, 222, 196)), 0.0, 0.36, 0.25),
        rim=material("Window rim", (0.006, 0.006, 0.007), 0.0, 0.28, 0.4),
        slot=material("Slot", (0.002, 0.002, 0.003), 0.0, 0.8),
        engrave=material("Engraving", (0.01, 0.009, 0.008), 0.0, 0.7),
        glass=material("Read-out glass", (0.004, 0.0035, 0.003), 0.0, 0.30, 0.0, 0.16),
        steel=material("Screw", (0.55, 0.55, 0.54), 1.0, 0.34),
        base=material("Chassis", (0.010, 0.010, 0.011), 0.0, 0.6),
        inlay=material("Inlay", (0.006, 0.006, 0.006), 0.0, 0.5, 0.0, 0.2),
        felt=material("Felt", srgb((122, 24, 26)), 0.0, 0.95, 0.0, 0.05),
        keyblack=material("Black key", (0.010, 0.010, 0.011), 0.0, 0.30, 0.3),
        rail=walnut("Rail walnut", along_x=True),
        cheek=walnut("Cheek walnut"),
        satin=material("Satin nickel", (0.42, 0.415, 0.40), 1.0, 0.50),
        lens_off=material("Lens off", (0.09, 0.03, 0.008), 0.0, 0.25, 0.4),
        lens_on=material("Lens on", (1.0, 0.50, 0.12), 0.0, 0.3),
    )
    e = M["lens_on"].node_tree.nodes["Principled BSDF"]
    e.inputs["Emission Color"].default_value = (1.0, 0.48, 0.10, 1)
    e.inputs["Emission Strength"].default_value = 5.0


def build(page, state):
    setup()
    ground = srgb(G.PANEL_RGB)
    slab("Chassis", -120, -120, G.W + 120, G.H + 160, 0.10, 0.4, M["base"], 0)
    panel_m = grain(projected(material("Panel", ground, 0.0, 0.60, 0.0, 0.22), "print_%s.png" % page.lower(), 0, 0, G.W, G.H, Z, top_only=ground),
                    300.0, 0.03)
    slab("Panel", G.CHEEK - 2, -60, G.W - G.CHEEK + 2, G.H + 90, Z, 0.30, panel_m, 0.02, 3)
    slab("Cheek L", -80, -90, G.CHEEK, G.H + 140, Z + 0.34, 0.9, M["cheek"], 0.06, 8)
    slab("Cheek R", G.W - G.CHEEK, -90, G.W + 80, G.H + 140, Z + 0.34, 0.9, M["cheek"], 0.06, 8)
    for c in G.controls(page):
        if c["kind"] == "drawbar":
            drawbar(c["id"], c["x"], state % 9)
            continue
        if c["kind"] == "selector":
            selector(*G.SELECTOR, state % 6)
            continue
        p = G.parts(c["rect"], c["style"])
        window(p["window"])
        if c["kind"] == "knob":
            knob(*p["knob"])
        elif c["kind"] == "tab":
            rocker(*p["knob"], state % 2)
        else:
            lever(*p["knob"], state % 3)
    for x0, x1 in G.RAILS.get(page, []):
        rail(x0, x1, [x for x in G.DRAWBAR_X[page].values() if x0 <= x < x1])
    if page in G.ROTOR_AT:
        picture_window(G.ROTOR_AT[page])
    if page == "LOWER":
        keys()
    screw(50, G.HEADER_Y)
    screw(G.W - 50, G.HEADER_Y)

    # The key hangs over the middle and well behind: shadows fall straight towards the player, so a drawbar's shadow
    # stays in its own lane and its film strip needs nothing from its neighbours. It must stay clear of y = z * tan(TILT),
    # where every flat top would mirror it into the camera (washed-out caps, white nickel).
    area("Key softbox", (-1.5, 12, 22), 2250, (1.0, 0.98, 0.95), 9, 5)
    area("Front fill", (2, -12, 9), 420, (1.0, 0.99, 0.97), 14, 4)
    area("Right edge", (12, 2, 7), 240, (0.80, 0.90, 1.0), 4, 8)
    area("Left edge", (-12, 2, 7), 160, (1.0, 0.93, 0.84), 4, 8)
    area("Back strip", (0, 10, 7), 340, (1.0, 0.95, 0.88), 13, 1.2)

    bpy.ops.object.camera_add(location=(0, -ST * 40, CT * 40), rotation=(T, 0, 0))
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = G.W / G.PPU
    cam.data.clip_end = 500
    scene.camera = cam
    (OUT / "states").mkdir(exist_ok=True)
    scene.render.filepath = str(OUT / "states" / ("%s_%d.png" % (page.lower(), state)))
    bpy.ops.render.render(write_still=True)


# the cap: how far its centre is above the knob's place on the panel, and its two half axes on the screen
(OUT / "pointer.json").write_text(json.dumps(dict(dy=round(-KH * 1.008 * ST * G.PPU, 2), rx=round(R * G.CAP * G.PPU, 2),
                                                  ry=round(R * G.CAP * CT * G.PPU, 2)), indent=1) + "\n")
jobs = []
for page in (G.PAGES if "--all" in ARGS else [ARGS[ARGS.index("--page") + 1]]):
    n = G.states(page)
    jobs += [(page, int(ARGS[ARGS.index("--state") + 1]))] if "--state" in ARGS else [(page, s) for s in range(n)]
for page, state in jobs:
    build(page, state)
print("plates: %d pictures" % len(jobs))
