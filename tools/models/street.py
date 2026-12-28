#!/usr/bin/env python3
"""Street lamps, pedestrian crossing lights and bus stop signs, built in Blender -> game/street.bin: vertex colours, no pictures, no foreign models. Sources of the measures are in README.md.
make street, or: python3 street.py <out file> [file.blend]      needs: pip install bpy numpy scipy meshoptimizer (bpy is Blender as a Python package, 5.3 wants Python 3.13)

Built in the axes of Blender: metres, z up, front = -y. In the game: y up, front = +z, everything stands on y = 0. Names ending in _s have few triangles, for phones. Same file layout as animals.bin.
foot, pole: mast for about 4 m; footL, poleL: for about 6.5 m. The foot with the door is FOOT high and keeps its size, the pole above has height 1, the game stretches it. head, light: y = 0 is the top of the mast, the light looks to +z.
signal: cars see +x, people across the road +z, the pavement is at -z.
stop: sign of a bus stop, its front looks to +z, the board is at -x. The game puts the printed faces and sheets on it (places.js), stopGlass lies in front of the sheets."""
import pathlib, sys
from math import cos, pi, radians, sin
import bpy, bmesh  # bpy first, it brings the others
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from mesh import rgb, save, write

ZINC, DOOR, GREY, DARK, BLACK, WHITE, IRON, YELLOW = "#8d9598", "#7f878a", "#6d7478", "#1d2022", "#0b0c0d", "#e8e8e4", "#23282a", "#e3a800"
FOOT = 1.2
bpy.ops.wm.read_factory_settings(use_empty=True)
MODEL = {}  # name -> objects
low = False  # building the shapes for phones?
seg = lambda n: max(10, n // 2) if low else n  # less than 10 sides would get hard edges, see shade()


def add(name, bm, colour, M=None, mods=()):
    """One part: becomes an object in Blender, with its colour and modifiers"""
    name += "_s" if low else ""; me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.matrix_world = M or Matrix()
    o["colour"] = colour; mat = bpy.data.materials.get(colour) or bpy.data.materials.new(colour); mat.diffuse_color = (*[(c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4) for c in rgb(colour)], 1); me.materials.append(mat)
    for kind, opts in mods:
        m = o.modifiers.new(kind, kind)
        for k, v in opts.items(): setattr(m, k, v)
    MODEL.setdefault(name, []).append(o)

def lathe(name, colour, profile, n, M=None, flute=0):
    """Turned part: profile = (radius, height) from bottom to top, closed by radius 0 at the ends or a lid. flute: every second line lies deeper by this share"""
    bm = bmesh.new(); rows = [[bm.verts.new((r * cos(a) * f, r * sin(a) * f, z)) for i in range(n) for a, f in [((i + .5) * 2 * pi / n, 1 - flute * (i % 2))]] for r, z in profile]
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if profile[0][0]: bm.faces.new(rows[0][::-1])
    if profile[-1][0]: bm.faces.new(rows[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); add(name, bm, colour, M)

def box(name, colour, size, at, bevel=0, M=None, steps=2, shape=None):
    """Box with rounded edges, shape moves its corners before that"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector(c * s + a for c, s, a in zip(v.co, size, at)); shape and shape(v.co)
    add(name, bm, colour, M, [("BEVEL", dict(width=bevel, segments=1 if low else steps, limit_method="ANGLE"))] if bevel else ())

def plate(name, colour, w, h, r, y, thick, M, bevel=0, n=0):
    """Upright plate with round corners, its front at y"""
    n = n or (3 if low else 8); P = [(sx * (w / 2 - r) + r * cos(a), sz * (h / 2 - r) + r * sin(a)) for q, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for i in range(n + 1) for a in [(q + i / n) * pi / 2]]
    bm = bmesh.new(); A, B = [[bm.verts.new((x, y + d, z)) for x, z in P] for d in (0, thick)]; m = len(P); bm.faces.new(A); bm.faces.new(B[::-1])
    for i in range(m): bm.faces.new((A[i], B[i], B[(i + 1) % m], A[(i + 1) % m]))
    add(name, bm, colour, M, [("BEVEL", dict(width=bevel, segments=2, limit_method="ANGLE", angle_limit=radians(60)))] if bevel and not low else ())

def rod(name, colour, a, b, r, n=6):
    a, b = Vector(a), Vector(b); lathe(name, colour, [(r, 0), (r, (b - a).length)], n, Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4())

def shell(name, colour, r, z0, z1, a0, a1, n, thick, M=None):
    """Piece of a tube around z from angle a0 to a1. r and z1 may depend on the angle / the height"""
    R = r if callable(r) else lambda z: r; Z = z1 if callable(z1) else lambda a: z1; bm = bmesh.new(); W = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    lo, hi = [[bm.verts.new((R(z) * cos(a), R(z) * sin(a), z)) for a in W for z in [f(a)]] for f in (lambda a: z0, Z)]
    for i in range(n): bm.faces.new((lo[i], lo[i + 1], hi[i + 1], hi[i]))
    add(name, bm, colour, M, [("SOLIDIFY", dict(thickness=thick, offset=1))])


# ---- lamp on a mast: conical round steel mast, galvanised (DIN EN 40-5), 76 mm at the top, 11 mm thicker per metre downwards, door 85 x 400 mm from 0.6 m, away from the road
def mast(L, h):
    r = lambda z: .038 + .0055 * (h - z); n = seg(20)
    lathe("foot" + L, ZINC, [(r(0), -.3), (r(0), 0), (r(FOOT), FOOT)], n)
    lathe("foot" + L, DARK, [(r(0) + .004, -.3), (r(0) + .004, .08), (r(0), .085)], n)  # sleeve against rust where it leaves the ground
    for c, w, z0, z1, t in ((DARK, .097, .594, 1.006, .001), (DOOR, .085, .6, 1., .0025)):
        a = w / 2 / r(.8); shell("foot" + L, c, r, z0, z1, pi / 2 - a, pi / 2 + a, 3 if low else 6, t)
    if not low: lathe("foot" + L, DARK, [(.009, 0), (.009, .004)], 10, Matrix.Translation((0, r(.95) + .001, .95)) @ Matrix.Rotation(-pi / 2, 4, "X"))  # lock
    lathe("pole" + L, ZINC, [(r(FOOT), 0), (.038, 1)], n)

# LED luminaire put on the top of the mast, level, so that no light goes above the horizon (invented shape)
LIGHT = .33  # middle of the light in front of the mast
def head():
    def taper(p):  # flat and narrow towards the front
        t = (.07 - p.y) / .6; p.x *= 1 - .18 * t; p.z = .02 + (p.z - .02) * (1 - .45 * t)
    lathe("head", GREY, [(.047, -.1), (.047, .04)], seg(20)); box("head", GREY, (.25, .6, .095), (0, -.23, .0675), .022, steps=3, shape=taper)
    box("head", BLACK, (.19, .31, .012), (0, -LIGHT, .02), .004)
    if not low:
        for i in range(5): box("head", GREY, (.007, .2, .02), ((i - 2) * .032, -.1, .112), .002, steps=1, shape=lambda p: setattr(p, "z", p.z + (p.y + .1) * .07))  # cooling fins
        for s in (-1, 1): lathe("head", DARK, [(.007, 0), (.007, .01)], 10, Matrix.Translation((s * .045, 0, -.06)) @ Matrix.Rotation(s * pi / 2, 4, "Y"))
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y - LIGHT, .013)) for x, y in ((-.08, -.14), (-.08, .14), (.08, .14), (.08, -.14))]); low or add("light", bm, WHITE)

# ---- lantern of the old village: cast mast with flutes, six-sided lantern with glass, the light 3.5 m above the ground (invented shape)
def old():
    n = 24 if not low else 12
    lathe("old", IRON, [(.15, -.3), (.15, .05), (.135, .08), (.13, .55), (.145, .58), (.145, .62), (.1, .7), (.075, .8), (.075, .83)], 8)
    lathe("old", IRON, [(.066, .8), (.043, 2.86)], n, flute=0 if low else .09)
    lathe("old", IRON, [(.043, 2.84), (.062, 2.87), (.062, 2.9), (.04, 2.94), (.034, 3.06), (.055, 3.1), (.08, 3.17), (.08, 3.19)], seg(20))
    if not low: lathe("old", IRON, [(.066, .82), (.082, .85), (.082, .88), (.064, .92)], 20); box("old", DARK, (.085, .012, .3), (0, .122, .32), .004)
    b, t, zb, zt = .125, .215, 3.2, 3.72; at = lambda r, z, i: (r * cos((i + .5) * pi / 3), r * sin((i + .5) * pi / 3), z)
    lathe("old", IRON, [(b + .012, 3.175), (b + .012, 3.205), (b - .02, 3.21)], 6); lathe("old", IRON, [(t - .02, zt - .012), (t + .016, zt - .01), (t + .016, zt + .015), (t + .03, zt + .02), (.13, 3.83), (.075, 3.9), (.07, 3.95), (.085, 3.955), (.03, 4.0)], 6)
    lathe("old", IRON, [(.02, 3.99), (.012, 4.02), (.024, 4.045), (.012, 4.07), (0, 4.12)], seg(12))
    for i in range(6): rod("old", IRON, at(b, zb, i), at(t, zt, i), .009, 4)
    if low: return
    bm = bmesh.new()
    for i in range(6): bm.faces.new([bm.verts.new(at(r - .004, z, j)) for r, z, j in ((b, zb, i), (b, zb, i + 1), (t, zt, i + 1), (t, zt, i))])
    add("oldGlass", bm, WHITE); lathe("oldBulb", WHITE, [(.022, 3.36), (.045, 3.42), (.05, 3.5), (.036, 3.57), (0, 3.6)], 10)

# ---- crossing light: fields of 200 mm in chambers of 240 mm, lower edge at 2.25 m (at least 2.10 m above a pavement), contrast screen of 986 x 450 mm with a white rim of 15 mm and corners of 90 mm for the cars, push button with its lower edge at 0.85 m, away from the road
# men of our own drawing, in front view and from the side. Unit: radius of the field
def drop(a, b, r, s=None):  # two circles and what lies between them
    a, b = np.array(a, float), np.array(b, float); s = r if s is None else s; d = b - a; t = np.arctan2(d[1], d[0]) if d @ d else 0; w = np.linspace(np.pi / 2, 3 * np.pi / 2, 9) + t; return np.concatenate([a + r * np.c_[np.cos(w), np.sin(w)], b + s * np.c_[np.cos(w + np.pi), np.sin(w + np.pi)]])
STAND = [drop((0, .6), (0, .6), .145), drop((0, .28), (0, -.02), .19, .15), *[q for s in (-1, 1) for q in (drop((s * .2, .32), (s * .28, -.08), .065), drop((s * .085, -.05), (s * .1, -.72), .085))]]
WALK = [drop((-.05, .6), (-.05, .6), .145), drop((0, .3), (.02, 0), .16, .13), drop((-.06, .33), (-.24, .1), .06), drop((-.24, .1), (-.42, .08), .055), drop((.06, .33), (.26, .04), .06), drop((0, -.05), (-.2, -.36), .09), drop((-.2, -.36), (-.34, -.72), .075), drop((.03, -.05), (.14, -.4), .09), drop((.14, -.4), (.44, -.64), .075)]
WALK = [(q * [-1, 1])[::-1] for q in WALK]  # the green man walks to the left
def man(name, colour, F, M):
    bm = bmesh.new(); [bm.faces.new([bm.verts.new((x * .095, -.017, y * .095)) for x, y in q]) for q in F]; bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); add(name, bm, colour, M)

FRONT = Matrix.Rotation(pi / 2, 4, "X")  # turned parts: their axis looks to the front
def signal():
    n = seg(28); lathe("signal", ZINC, [(.057, -.3), (.057, 3.36)], n); lathe("signal", BLACK, [(.061, 3.33), (.061, 3.375), (.045, 3.395)], n); lathe("signal", ZINC, [(.085, -.3), (.085, .012), (.06, .02)], n)
    def heads(M, fields, side, lens):
        h = .24 * fields; top = h / 2
        box("signal", BLACK, (.24, .12, h), (0, .06, 0), .018, M, 3)
        for k in range(fields):
            z = top - .12 - k * .24; F = M @ Matrix.Translation((0, 0, z)) @ FRONT
            if k and not low: box("signal", DARK, (.243, .123, .004), (0, .06, z + .12), 0, M)  # gap between the chambers
            lathe("signal", BLACK, [(.113, -.01), (.113, .008), (.101, .008), (.1, .002)], n, F)
            on = lens[k]; lathe(on[0], on[1], [(.1, 0), (.1, .004), (.07, .01), (.035, .0135), (0, .015)], n, F)
            # visor: longest above, open below; angle 90 degrees = up
            shell("signal", BLACK, .104, 0, lambda a: .03 + .17 * max(0, sin((a + radians(40)) / radians(260) * pi)) ** .6, radians(-40), radians(220), 10 if low else 22, .003, F)
        for z in (top - .06, .06 - top):  # brackets with straps around the mast
            box("signal", DARK, *side(z), .006, M, 1)
    car, zc = .057 + .055 + .12, 2.25 + .986 / 2
    M = Matrix.Translation((car, 0, zc)) @ Matrix.Rotation(pi / 2, 4, "Z")
    heads(M, 3, lambda z: ((.05, .07, .03), (0, .15, z)), (("signal", "#4a1414"), ("signal", "#4a3a10"), ("signalOn", "#2fd68a")))
    for c, d, y in ((WHITE, 0, .064), (BLACK, .015, .062), (BLACK, 0, .066)): plate("signal", c, .45 - 2 * d, .986 - 2 * d, .09 - d, y, .002, M)  # rim, front, back
    ped, zp = -(.057 + .05 + .12), 2.25 + .24; M = Matrix.Translation((ped, -.06, zp))
    heads(M, 2, lambda z: ((.07, .05, .03), (.15, .06, z)), (("signal", BLACK), ("signal", BLACK)))
    man("signalOn", "#ff3524", STAND, M @ Matrix.Translation((0, 0, .12))); man("signal", "#11301f", WALK, M @ Matrix.Translation((0, 0, -.12)))
    for z in {zc + .3, zc - .3, zp + .18, zp - .18}: lathe("signal", DARK, [(.0595, z - .02), (.0625, z - .018), (.0625, z + .018), (.0595, z + .02)], n)
    # push button 196 x 84 x 62 mm, yellow, with a round key and a field that tells that the signal comes
    y = .057; box("signal", YELLOW, (.084, .066, .196), (0, y + .029, .85 + .098), .014, None, 3); B = Matrix.Translation((0, y + .062, .905)) @ Matrix.Rotation(-pi / 2, 4, "X")
    lathe("signal", BLACK, [(.031, -.004), (.031, .002), (.028, .004)], seg(24), B); lathe("signal", "#c9ccca", [(.022, 0), (.022, .006), (.017, .009), (0, .01)], seg(24), B)
    box("signal", BLACK, (.05, .004, .034), (0, y + .062, 1.0), .0015, None, 1); low or box("signal", "#4a1414", (.04, .004, .012), (0, y + .0635, 1.0), 0)

# ---- sign of a bus stop, after a photo from Oberems: blue mast, white board with round ends held at one edge, two upright cases for timetables and one lying below. Proportions measured, the scale is guessed (sheets taken as A3)
BLUE, ALU, CASE = "#33498f", "#c9cdd0", "#2f4488"
def stop():
    n = seg(24); top = 3.17; T = lambda x, y, z: Matrix.Translation((x, y, z))
    lathe("stop", BLUE, [(.038, -.3), (.038, top - .006), (.034, top)], n); lathe("stop", DARK, [(.0385, top - .004), (.0395, top), (.036, top + .008), (.02, top + .013), (0, top + .014)], n)  # cap
    lathe("stop", "#74716c", [(.1, -.3), (.1, .008), (.092, .016), (.04, .02)], n)  # concrete around the foot
    plate("stop", ALU, .47, 1.29, .235, -.011, .022, T(-.311, 0, 2.845), .004, 7 if low else 16)
    # holder: a rail that grips the edge of the board, on two straps around the mast
    for s in (-1, 1): box("stop", ALU, (.05, .006, .64), (-.068, s * .0155, 2.845), .0015)
    box("stop", ALU, (.012, .036, .64), (-.043, 0, 2.845), .001)
    for z in (2.62, 3.07): lathe("stop", BLUE, [(.0385, z - .02), (.041, z - .018), (.041, z + .018), (.0385, z + .02)], n)
    if not low:
        for z in (2.56, 2.845, 3.13):
            for s in (-1, 1): lathe("stop", DARK, [(.006, 0), (.006, .002), (.003, .004), (0, .004)], 8, T(-.078, s * .0185, z) @ Matrix.Rotation(-s * pi / 2, 4, "X"))
    # cases: back, raised frame with mitred look, lock in the lower bar, clamps on the mast
    for x, z, w, h in ((-.1655, 1.545, .33, .47), (.1655, 1.545, .33, .47), (0, 1.083, .46, .365)):
        b = .03; box("stop", CASE, (w - .004, .02, h - .004), (x, -.052, z), .003)
        for s in (-1, 1): box("stop", BLUE, (b, .036, h), (x + s * (w - b) / 2, -.062, z), .005); box("stop", BLUE, (w - 2 * b + .004, .034, b), (x, -.062, z + s * (h - b) / 2), .005)
        if low: continue
        lathe("stop", ALU, [(.008, 0), (.008, .003), (.006, .004), (0, .004)], 12, T(x, -.079, z - (h - b) / 2) @ FRONT); box("stop", DARK, (.0015, .002, .007), (x, -.0835, z - (h - b) / 2))
        for s in (-1, 1): box("stop", DARK, (.012, .004, .02), (x + s * w * .3, -.079, z + (h - .004) / 2), .0015, None, 1)  # hinges
        bm = bmesh.new(); bm.faces.new([bm.verts.new((x + u * (w / 2 - b + .003), -.072, z + v * (h / 2 - b + .003))) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); add("stopGlass", bm, WHITE)
    for z in (1.7, 1.39, 1.19, .97):
        box("stop", CASE, (.12, .012, .03), (0, -.04, z), .002); lathe("stop", CASE, [(.0385, z - .015), (.042, z - .013), (.042, z + .013), (.0385, z + .015)], n)

def build():
    mast("", 4); mast("L", 6.5); head(); old(); signal(); stop()
build(); low = True; build(); MODEL.pop("signalOn_s")  # the lit fields are the same everywhere

bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def corners(o):
    """Triangles of the finished object, in the axes of the game"""
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); P = np.array([o.matrix_world @ v.co for v in me.vertices]); v = P[np.array([t.vertices[:] for t in me.loop_triangles])]; e.to_mesh_clear(); return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)
for name, parts in MODEL.items(): save(name, *[(corners(o), rgb(o["colour"])) for o in parts])
write(pathlib.Path(sys.argv[1]))
if len(sys.argv) > 2:  # to look at in Blender: the models side by side
    for i, parts in enumerate(MODEL.values()):
        for o in parts: o.matrix_world = Matrix.Translation((i * 1.5, 0, 0)) @ o.matrix_world
    bpy.ops.wm.save_as_mainfile(filepath=str(pathlib.Path(sys.argv[2]).resolve()))
