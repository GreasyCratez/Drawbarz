"""Optional art bake (Blender 5.x): the two rotors of the spinning cabinet, each in sixty-four angles.

    blender -b -P tools/render_cabinet.py -- [--draft] [--only horn|drum] [--angle 3]

Writes tools/chassis/states/horn_<n>.png and drum_<n>.png (n = 0..63, twice the size of panel_geom.ROTOR).
python tools/bake_parts.py turns them into the film strips the display parameters Horn View and Drum View play:
frames 0-15 are every fourth angle, 16-19 are four pictures of a blur (an eighth of a turn to a whole turn of angles
laid over one another, which is why there are four times as many as the strip shows).

What you see is our own drawing of a rotary speaker's inside: a walnut compartment with two louvres, and in it
  horn   two flared bells on a spindle (the sounding one has an ivory mouth ring, the other is its counterweight)
  drum   a staved wooden drum with a scoop cut into its side, turning over the bass speaker
The camera looks straight in with a shifted lens, so the compartment's opening is exactly the picture's rectangle.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import panel_geom as G  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
OUT = TOOLS / "chassis" / "states"
ANGLES = 64
BW = 3.0                                   # the opening's width; its height follows the picture's shape
BH = BW * G.ROTOR[1] / G.ROTOR[0]
DEPTH = 2.3
scene = None
M = {}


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
        p.inputs["Coat Roughness"].default_value = 0.12
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


def wood(name, dark, light, scale=(0.5, 6.0, 6.0), own=False):
    """Wood with its figure along x; own = the figure turns with the object (and runs up it)."""
    m = material(name, (0.06, 0.035, 0.018), 0.0, 0.6, 0.0, 0.16)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X" if own else "Y"
    wave.inputs["Scale"].default_value = 1.4
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.2, (*srgb(dark), 1)
    e[1].position, e[1].color = 0.95, (*srgb(light), 1)
    if own:
        geo = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(geo.outputs["Object" if own else "Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def box(name, loc, dims, mat, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Rolled edge", "BEVEL")
        mod.width, mod.segments = bevel, 3
    return o


def mesh(name, verts, faces, mat, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for f in me.polygons:
        f.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    me.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def rings(name, profile, mat, axis="z", seg=96, cap=True, parent=None):
    """A turned part from (distance along the axis, radius) rings, about the z axis or lying along x."""
    verts, faces = [], []
    for d, r in profile:
        for i in range(seg):
            a = i * math.tau / seg
            verts.append((r * math.cos(a), r * math.sin(a), d) if axis == "z" else (d, r * math.cos(a), r * math.sin(a)))
    for k in range(len(profile) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i))
    o = mesh(name, verts, faces, mat, parent=parent)
    if cap:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.verts.ensure_lookup_table()
        bm.faces.new([bm.verts[i] for i in range(seg)][::-1])
        bm.faces.new([bm.verts[(len(profile) - 1) * seg + i] for i in range(seg)])
        bm.to_mesh(o.data)
        bm.free()
    return o


def area(name, loc, power, color, size, height, aim):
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
    scene.cycles.samples = 24 if DRAFT else 128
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
    scene.render.resolution_x, scene.render.resolution_y = G.ROTOR[0] * 2, G.ROTOR[1] * 2
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGB"
    scene.world = bpy.data.worlds.new("Dark")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.02, 0.02, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.4
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    M.clear()
    M.update(
        walnut=wood("Walnut", (60, 34, 18), (150, 96, 52)),
        ply=wood("Plywood", (164, 122, 74), (204, 164, 110), (5.0, 5.0, 0.22), own=True),
        inside=material("Inside", srgb((30, 24, 20)), 0.0, 0.9, 0.0, 0.05),
        cloth=material("Cloth", (0.004, 0.004, 0.004), 0.0, 0.95, 0.0, 0.02),
        bakelite=material("Bakelite", (0.012, 0.011, 0.011), 0.0, 0.32, 0.3),
        ivory=material("Ivory", srgb((232, 222, 196)), 0.0, 0.4, 0.2),
        nickel=material("Nickel", (0.74, 0.73, 0.70), 1.0, 0.3),
        stave=material("Stave", srgb((70, 44, 26)), 0.0, 0.7),
        scoop=material("Scoop", srgb((34, 26, 20)), 0.0, 0.85, 0.0, 0.05),
    )


def compartment():
    """The compartment: its opening is x -BW/2..BW/2, z 0..BH at y = 0; everything else is behind it."""
    t = 0.5
    box("Floor", (0, DEPTH / 2, -t / 2), (BW + 2 * t, DEPTH + 0.4, t), M["walnut"])
    box("Ceiling", (0, DEPTH / 2, BH + t / 2), (BW + 2 * t, DEPTH + 0.4, t), M["walnut"])
    box("Left", (-BW / 2 - t / 2, DEPTH / 2, BH / 2), (t, DEPTH + 0.4, BH + 2 * t), M["walnut"])
    box("Right", (BW / 2 + t / 2, DEPTH / 2, BH / 2), (t, DEPTH + 0.4, BH + 2 * t), M["walnut"])
    box("Back", (0, DEPTH + 0.05, BH / 2), (BW + 2 * t, 0.1, BH + 2 * t), M["cloth"])
    for z in (BH - 0.13, BH - 0.36):          # two louvres under the top edge
        box("Louvre", (0, 0.10, z), (BW, 0.20, 0.04), M["walnut"], 0.01, rot=(math.radians(-32), 0, 0))


def horn(angle):
    pivot = bpy.data.objects.new("Horn", None)
    scene.collection.objects.link(pivot)
    zc = 1.0
    pivot.location = (0, DEPTH * 0.5, 0)
    rings("Spindle", [(0, 0.07), (zc + 0.18, 0.07)], M["nickel"], seg=32, parent=pivot)
    rings("Pulley", [(0.10, 0.34), (0.16, 0.36), (0.22, 0.34)], M["bakelite"], seg=64, parent=pivot)
    hub = box("Hub", (0, 0, zc), (0.36, 0.30, 0.30), M["bakelite"], 0.04)
    hub.parent = pivot
    flare = [(0.10, 0.09), (0.32, 0.11), (0.56, 0.16), (0.76, 0.25), (0.92, 0.36), (1.03, 0.48), (1.08, 0.56)]
    for sign, live in ((1, True), (-1, False)):
        o = rings("Bell", [(sign * d, r) for d, r in flare], M["bakelite"], axis="x", cap=False, parent=pivot)
        o.location = (0, 0, zc)
        o.modifiers.new("Wall", "SOLIDIFY").thickness = 0.03
        if live:                               # the sounding bell: an ivory ring round its mouth
            ring = rings("Mouth ring", [(1.06, 0.54), (1.095, 0.585), (1.12, 0.59), (1.12, 0.54)], M["ivory"], axis="x", cap=False, parent=pivot)
            ring.location = (0, 0, zc)
    pivot.rotation_euler = (0, 0, angle)


def drum(angle):
    pivot = bpy.data.objects.new("Drum", None)
    scene.collection.objects.link(pivot)
    pivot.location = (0, DEPTH * 0.5, 0)
    r, z0, z1 = 1.02, 0.26, 1.62
    a0, a1 = math.radians(55), math.radians(305)          # the wall; the rest is the scoop's mouth
    seg = 80
    verts, faces = [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        verts += [(r * math.cos(a), r * math.sin(a), z0), (r * math.cos(a), r * math.sin(a), z1)]
    faces = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(seg)]
    wall = mesh("Drum wall", verts, faces, M["ply"], parent=pivot)
    wall.modifiers.new("Wall", "SOLIDIFY").thickness = 0.05
    for zz, name in ((z0, "Drum bottom"), (z1, "Drum top")):
        rings(name, [(zz - 0.03, r + 0.015), (zz + 0.03, r + 0.015)], M["stave"], seg=96, parent=pivot)
    p0, p1 = (r * math.cos(a0), r * math.sin(a0)), (r * math.cos(a1), r * math.sin(a1))
    back = -0.55 * r                                       # the scoop: a board leaning from the mouth's foot to the top at the back
    mesh("Scoop", [(p0[0], p0[1], z0), (p1[0], p1[1], z0), (back, -0.82 * r, z1), (back, 0.82 * r, z1)], [(0, 1, 2, 3)], M["scoop"],
         smooth=False, parent=pivot)
    for k in range(9):                                     # the staves' joints
        a = a0 + (a1 - a0) * (k + 0.5) / 9
        s = box("Joint", ((r + 0.004) * math.cos(a), (r + 0.004) * math.sin(a), (z0 + z1) / 2), (0.012, 0.03, z1 - z0), M["stave"])
        s.rotation_euler = (0, 0, a)
        s.parent = pivot
    rings("Axle", [(0, 0.06), (z0, 0.06)], M["nickel"], seg=32, parent=pivot)
    rings("Cone", [(0.02, 0.80), (0.06, 0.78), (0.10, 0.30)], M["inside"], seg=64)        # the bass speaker under the drum
    bpy.context.view_layer.update()
    pivot.rotation_euler = (0, 0, angle)


def build(which, n):
    setup()
    compartment()
    angle = n * math.tau / ANGLES
    (horn if which == "horn" else drum)(angle)
    if which == "drum":
        bpy.data.objects["Cone"].location = (0, DEPTH * 0.5, 0)
    area("Front", (-1.6, -5.0, BH + 2.2), 420, (1.0, 0.93, 0.82), 4, 3, (0, DEPTH * 0.4, BH * 0.5))
    area("Inside top", (0.5, DEPTH * 0.45, BH - 0.06), 26, (1.0, 0.84, 0.62), 1.6, 1.0, (0, DEPTH * 0.5, 0))
    area("Rim", (2.6, -3.0, 0.8), 120, (0.80, 0.88, 1.0), 2, 2, (0, DEPTH * 0.5, BH * 0.5))
    lift, dist = 0.5, 11.0
    bpy.ops.object.camera_add(location=(0, -dist, BH / 2 + lift), rotation=(math.radians(90), 0, 0))
    cam = bpy.context.object
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36.0
    cam.data.lens = 36.0 * dist / BW                       # the opening fills the picture's width
    cam.data.shift_y = -lift / BW
    scene.camera = cam
    OUT.mkdir(exist_ok=True, parents=True)
    scene.render.filepath = str(OUT / ("%s_%d.png" % (which, n)))
    bpy.ops.render.render(write_still=True)


jobs = [(w, n) for w in ("horn", "drum") for n in range(ANGLES)]
if "--only" in ARGS:
    jobs = [j for j in jobs if j[0] == ARGS[ARGS.index("--only") + 1]]
if "--angle" in ARGS:
    jobs = [j for j in jobs if j[1] == int(ARGS[ARGS.index("--angle") + 1])]
for which, n in jobs:
    build(which, n)
print("cabinet: %d pictures" % len(jobs))
