#!/usr/bin/env python3
"""Street lamps, pedestrian crossing lights, bus stop signs, wells and street furniture, built in Blender -> game/street.bin: vertex colours, no pictures, no foreign models. Sources of the measures are in README.md.
make street, or: python3 street.py <out file> [file.blend]      needs: pip install bpy numpy scipy meshoptimizer (bpy is Blender as a Python package, 5.3 wants Python 3.13)

Built in the axes of Blender: metres, z up, front = -y. In the game: y up, front = +z, everything stands on y = 0. Names ending in _s have few triangles, for phones. Same file layout as animals.bin.
foot, pole: mast for about 4 m; footL, poleL: for about 6.5 m. The foot with the door is FOOT high and keeps its size, the pole above has height 1, the game stretches it. head, light: y = 0 is the top of the mast, the light looks to +z.
signal: cars see +x, people across the road +z, the pavement is at -z.
stop: sign of a bus stop, its front looks to +z, the board is at -x. The game puts the printed faces and sheets on it (places.js), stopGlass lies in front of the sheets.
trough, well6, wellBox and the furniture: the game puts them down with prop(), their colours carry the number of the material (MATNR). ..Water and booksGlass are meshes of their own."""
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

# ---- wells and street furniture. Sizes of the wells as they were built by hand after public-domain photos, the rest are usual shapes, see README.md
TEAL, CAST, GOLD, BASIN, RIM, BOX_, BOXRIM, WALL, PATINA = "#1f6370", "#33424d", "#d1ab55", "#4c535b", "#6c757e", "#767a80", "#565b61", "#9a968b", "#4d6f6a"
SUN, RED, DEEP, POST, BANK, BANK2, BIN, STEEL, OAK, PLANK, CLAY = "#f2c200", "#c8202c", "#a01822", "#ffcc00", "#3f5f4b", "#34503f", "#4d5a50", "#b9c0c5", "#6b4a33", "#8a6240", "#8c5648"
MATNR = {**dict.fromkeys((TEAL, CAST, GOLD, PATINA, SUN, RED, DEEP, POST, BANK, BANK2, BIN, STEEL), 21), **dict.fromkeys((OAK, PLANK), 2), **dict.fromkeys((BASIN, RIM, BOX_, BOXRIM, WALL), 4)}  # as in MATOF of game/real.js: 21 smooth paint, 2 wood, 4 stone
AT = lambda x, y, z: Matrix.Translation((x, y, z))
def frame(name, colour, L, W, profile, z=0):
    """Moulding around a rectangle L x W with mitred corners: profile = (outwards, height), closed"""
    bm = bmesh.new(); R = [[bm.verts.new((sx * (L / 2 + o), sy * (W / 2 + o), z + h)) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for o, h in profile]
    for a, b in zip(R, R[1:] + R[:1]):
        for i in range(4): bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(name, bm, colour)
def tube(name, colour, pts, r, n=8, lid=True):
    """Bent pipe through the points, r = one radius or one for each point"""
    P = [Vector(p) for p in pts]; R = r if isinstance(r, (list, tuple)) else [r] * len(P); D = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    u = D[0].orthogonal().normalized(); bm = bmesh.new(); rows = []
    for p, d, q in zip(P, D, R): u = (u - d * u.dot(d)).normalized(); w = d.cross(u); rows.append([bm.verts.new(p + (u * cos(a) + w * sin(a)) * q) for i in range(n) for a in [i * 2 * pi / n]])
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if lid: bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    add(name, bm, colour)
def bend(P, r, n):
    """Corners of the line P as arcs of radius r"""
    P = [Vector(p) for p in P]; o = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]): s, e = b + (a - b).normalized() * r, b + (c - b).normalized() * r; o += [s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t for t in [i / n for i in range(n + 1)]]
    return o + [P[-1]]
def water(name, L, W, z, jet=None, sides=4):
    """Surface, and the jet: (mouth, how far it flies)"""
    lathe(name, "#2c4348", [(.5, 0), (0, 0)], 4, AT(0, 0, z) @ Matrix.Diagonal((L * 2 ** .5, W * 2 ** .5, 1, 1))) if sides == 4 else lathe(name, "#2c4348", [(L, z), (0, z)], sides)
    if jet: (x, y, h), f = jet; n = 4 if low else 8; tube(name, "#c4dbe2", [(x, y - f * t, h - (h - z) * t * t) for t in [i / n for i in range(n + 1)]], [.017 - .005 * i / n for i in range(n + 1)], 6 if low else 8, False); low or [lathe(name, "#6d8a92", [(r, z), (r + .012, z + .007), (r + .024, z)], 20, AT(x, y - f, 0)) for r in (.035, .1, .18)]
ROUND = lambda w, h, o=0: [(o, 0), (o + w * .7, h * .1), (o + w, h * .35), (o + w, h * .65), (o + w * .7, h * .9), (o, h)]  # moulding with a round edge
def trough():
    """Cast-iron trough 3.1 m long with two fields in front, a gilded star in each, and the pillar behind. The back looks like the front (guess)"""
    N = "trough"
    for s in (-1, 1): box(N, TEAL, (3.1, .07, .86), (0, s * .5, .61)); box(N, TEAL, (.07, .95, .86), (s * 1.515, 0, .61))
    box(N, CAST, (3, .95, .04), (0, 0, .22))
    frame(N, TEAL, 3.1, 1.07, [(-.05, .1), (.07, .1), (.075, .12), (.075, .17), (.06, .185), (.035, .19), (.025, .215), (0, .235), (-.05, .235)])
    frame(N, CAST, 3.1, 1.07, [(-.12, 1.0), (.01, .985), (.03, 1.0), (.04, 1.025), (.085, 1.035), (.1, 1.05), (.1, 1.08), (.085, 1.1), (.05, 1.108), (-.1, 1.108), (-.12, 1.095)])
    for x in (-1.45, 0, 1.45):
        for s in (-1, 1): box(N, TEAL, (.26, .13, .13), (x, s * .51, .055), .02, shape=lambda p: setattr(p, "x", x + (p.x - x) * (1.15 if p.z < .05 else .85)))
    for s in (-1, 1):
        y = lambda d: s * (.535 + d)
        for x in (-1.5, 0, 1.5): box(N, CAST, (.07, .035, .76), (x, y(.012), .61), .008); low or box(N, CAST, (.1, .045, .05), (x, y(.015), .265), .01); low or box(N, CAST, (.1, .045, .05), (x, y(.015), .955), .01)
        for x in (-.75, .75):
            for z in (.29, .93): box(N, CAST, (1.44, .025, .035), (x, y(.008), z), .006)
            for k in (-1, 1): rod(N, CAST, (x - .7, y(.006), .61 - k * .3), (x + .7, y(.006), .61 + k * .3), .014, 6 if low else 8)
            bm = bmesh.new(); c = bm.verts.new((x, y(.055), .61)); V = [bm.verts.new((x + q * cos(a), y(.018), .61 + q * sin(a))) for i in range(24) for a, q in [(i * pi / 12, (.2, .085, .15, .085)[i % 4])]]
            for i in range(24): bm.faces.new((c, V[i], V[(i + 1) % 24])[::s])
            add(N, bm, GOLD); lathe(N, GOLD, [(.05, 0), (.048, .014), (.03, .028), (0, .034)], seg(16), AT(x, y(.032), .61) @ Matrix.Rotation(-s * pi / 2, 4, "X"))
        for z in (.29, .93): box(N, CAST, (.025, .9, .035), (s * 1.555, 0, z), .006)
        for q in (-1, 1): box(N, CAST, (.035, .07, .76), (s * 1.56, q * .48, .61), .008)
    pillar(N, -.15, .3, 2.52, .1, (1.3, 1.72)); y0 = .3
    tube(N, CAST, bend([(-.15, y0, 1.5), (-.15, y0 - .27, 1.52), (-.15, y0 - .33, 1.42)], .05, 2 if low else 5), .019, 8 if low else 12); lathe(N, GOLD, [(.05, .085), (.048, .1), (.026, .115)], seg(16), AT(-.15, y0, 1.5) @ FRONT)
    water(N + "Water", 3, .98, .86, ((-.15, y0 - .335, 1.42), .07))
def pillar(N, x, y, top, r, bands):
    """Cast pillar: foot, fluted shaft, bands and a tip like an acorn; top = whole height"""
    M = AT(x, y, 0); h = top - .42; n = seg(20)
    lathe(N, CAST, [(r * 1.5, .2), (r * 1.5, .3), (r * 1.25, .34), (r * 1.1, .4), (r * 1.1, .44)], n, M); lathe(N, CAST, [(r, .4), (r * .82, h)], 32 if not low else 12, M, 0 if low else .06)
    for z in bands: lathe(N, CAST, [(r * .9, z - .03), (r * 1.18, z - .015), (r * 1.18, z + .015), (r * .9, z + .03)], n, M)
    lathe(N, CAST, [(r * .8, h - .1), (r * 1.1, h - .06), (r * 1.1, h - .03), (r * .85, h), (r * 1.3, h + .04), (r * 1.5, h + .07), (r * 1.5, h + .1), (r * .95, h + .13), (r * 1.05, h + .19), (r * .9, h + .27), (r * .5, h + .35), (r * .22, h + .385), (r * .28, h + .4), (0, h + .42)], n, M)
def well6():
    """Six-sided basin, pillar behind it"""
    N = "well6"; lathe(N, BASIN, [(1.17, -.4), (1.17, .1), (1.14, .13), (1.19, .93), (1.0, .93), (.98, .6), (0, .6)], 6)
    lathe(N, RIM, [(1.03, .9), (1.24, .9), (1.32, .94), (1.32, 1.0), (1.3, 1.02), (1.05, 1.02), (1.03, 1.0), (1.03, .9)], 6)
    for i in range(6):  # raised field on each side
        M = Matrix.Rotation((i + .5) * pi / 3, 4, "Z") @ AT(0, -1.009, .54) @ Matrix.Rotation(.054, 4, "X"); plate(N, BASIN, .84, .56, .05, -.022, .04, M, .012, 3)
    pillar(N, 0, 1.0, 3.2, .11, (1.5, 2.5))
    tube(N, CAST, bend([(0, .95, 1.95), (0, .66, 1.97), (0, .6, 1.87)], .05, 2 if low else 5), .024, 8 if low else 12); water(N + "Water", 1.02, 0, .93, sides=6)
def wellBox():
    """Stone trough in front of a wall, with a tap"""
    N = "wellBox"
    for s in (-1, 1): box(N, BOX_, (1.7, .17, 1.2), (0, s * .54, .2), .012); box(N, BOX_, (.17, .92, 1.2), (s * .765, 0, .2), .012)
    box(N, BOX_, (1.4, .95, .1), (0, 0, .4)); frame(N, BOXRIM, 1.7, 1.25, [(-.2, .79), (.07, .79), (.1, .81), (.1, .86), (.085, .88), (-.18, .88), (-.2, .86)])
    plate(N, BOXRIM, 1.2, .52, .04, -.638, .03, AT(0, 0, .42), .01, 3); plate(N, BOX_, 1.08, .4, .03, -.652, .03, AT(0, 0, .42), .012, 3)
    box(N, WALL, (4.4, .3, 2.24), (.4, .95, .52)); box(N, BOXRIM, (4.5, .4, .08), (.4, .95, 1.68), .02)
    lathe(N, PATINA, [(.06, 0), (.06, .02), (.035, .035), (.032, .3)], seg(18), AT(-.2, .8, 1.42) @ FRONT)
    tube(N, PATINA, bend([(-.2, .52, 1.42), (-.2, .4, 1.42), (-.2, .38, 1.3)], .06, 2 if low else 5), .028, 8 if low else 12); lathe(N, PATINA, [(.04, 1.4), (.042, 1.46), (.03, 1.49), (.014, 1.5), (.014, 1.56), (0, 1.565)], seg(14), AT(-.2, .58, 0))
    for a in (0, pi / 2): rod(N, CAST, (-.2 - .09 * cos(a), .58 - .09 * sin(a), 1.545), (-.2 + .09 * cos(a), .58 + .09 * sin(a), 1.545), .011, 8)
    water(N + "Water", 1.4, .95, .84, ((-.2, .378, 1.3), .02))
def ring():  # round planter of concrete, red like clay
    lathe("ring", CLAY, [(.27, -.4), (.27, .76), (.26, .8), (.225, .8), (.215, .78), (.21, .7), (0, .72)], seg(20))
def books():
    """Open bookcase in the shape of an old telephone box, front with a door"""
    N = "books"
    for x in (-.45, .45):
        for y in (-.45, .45): box(N, SUN, (.09, .09, 2.2), (x, y, 1.1), .02)
    box(N, SUN, (.98, .98, .14), (0, 0, .05), .015); box(N, SUN, (1.02, 1.02, .22), (0, 0, 2.27), .035, steps=3); box(N, SUN, (.9, .9, .07), (0, 0, 2.41), .03, shape=lambda p: p.z > 2.41 and p.__setitem__(slice(0, 2), [p.x * .9, p.y * .9]))
    for s in (-1, 1): box(N, BLACK, (.7, .004, .1), (0, s * .511, 2.27)); box(N, SUN, (.05, .82, .1), (s * .46, 0, 1.15), .012)
    box(N, SUN, (.82, .05, .1), (0, .46, 1.15), .012)
    for x in (-.375, .375): box(N, SUN, (.06, .04, 2.02), (x, -.465, 1.14), .01)  # door
    for z, h in ((.18, .12), (1.15, .07), (2.1, .08)): box(N, SUN, (.7, .04, h), (0, -.465, z), .01)
    if not low: tube(N, STEEL, bend([(.375, -.485, 1.0), (.375, -.53, 1.0), (.375, -.53, 1.32), (.375, -.485, 1.32)], .02, 3), .009, 8); [lathe(N, DARK, [(.012, z), (.012, z + .09)], 10, AT(-.41, -.49, 0)) for z in (.4, 1.1, 1.85)]
    cover = ["#a33a2e", "#2f5377", "#d9c9a0", "#3f6b45", "#7a4a86", "#c9822e", "#4a4d52", "#b9b4a6"]
    for i in range(5):
        z = .3 + i * .38; box(N, PLANK, (.8, .3, .025), (0, .25, z), 0 if low else .004); x, j = -.375, 0
        while x < .33:
            q = (j * 7 + i * 5) % 11; w, h = .024 + q % 5 * .008, .2 + (j * 5 + i) % 4 * .026
            if (j + i * 4) % 13 == 12: x += .07; j += 1; continue  # a gap where somebody took one
            box(N, cover[(j * 3 + i * 5 + j // 4) % 8], (w * .94, .15 + q % 3 * .012, h), (x + w / 2, .2 + q % 4 * .006, z + .013 + h / 2)); low or box(N, "#e9e3d2", (w * .5, .012, h * .12), (x + w / 2, .121 + q % 4 * .006 - q % 3 * .006, z + h * .75)); x += w + (.003 if not low else .004); j += 1
    if low: return
    bm = bmesh.new(); [bm.faces.new([bm.verts.new(p) for p in P]) for P in ([(-.35, -.465, .2), (.35, -.465, .2), (.35, -.465, 2.08), (-.35, -.465, 2.08)], [(-.41, .46, .12), (.41, .46, .12), (.41, .46, 2.17), (-.41, .46, 2.17)], *[[(s * .46, -.41, .12), (s * .46, .41, .12), (s * .46, .41, 2.17), (s * .46, -.41, 2.17)] for s in (-1, 1)])]; add("booksGlass", bm, WHITE)
def post():
    """Letter box on a post, without name and emblem"""
    N = "post"; box(N, GREY, (.08, .06, 1.1), (0, .02, .25), .01); box(N, GREY, (.26, .2, .02), (0, .02, .79), .005)
    box(N, POST, (.48, .32, .56), (0, 0, 1.08), .025, steps=3); box(N, POST, (.5, .36, .07), (0, -.005, 1.385), .025, steps=3)
    box(N, BLACK, (.35, .012, .035), (0, -.157, 1.285)); box(N, POST, (.38, .05, .016), (0, -.175, 1.312), .005, shape=lambda p: p.y < -.18 and setattr(p, "z", p.z - .02))  # slot under its hood
    if low: box(N, WHITE, (.2, .004, .14), (0, -.161, 1.12)); return
    for x, z, w, h in ((0, 1.225, .42, .004), (0, .835, .42, .004), (-.21, 1.03, .004, .39), (.21, 1.03, .004, .39)): box(N, DARK, (w, .003, h), (x, -.1605, z))  # gap around the door
    box(N, STEEL, (.23, .008, .15), (0, -.162, 1.12), .002, steps=1); box(N, WHITE, (.21, .004, .13), (0, -.166, 1.12)); [box(N, "#5a5d60", (w, .002, .007), (-.005 - (.17 - w) / 2, -.1685, 1.165 - i * .018)) for i, w in enumerate((.17, .15, .12, .16, .1, .14))]
    lathe(N, STEEL, [(.014, 0), (.014, .005), (.01, .007), (0, .007)], 12, AT(.16, -.16, .93) @ FRONT)
def bank():
    """Container for used glass; the game adds the field that names the colour"""
    N = "bank"
    for x in (-.4, .4): box(N, BANK2, (.16, .95, .12), (x, 0, .02), .015)
    box(N, BANK, (1.18, 1.12, 1.3), (0, 0, .73), .06, steps=3, shape=lambda p: p.z < .5 and p.__setitem__(slice(0, 2), [p.x * .94, p.y * .94]))
    frame(N, BANK2, 1.18, 1.12, [(-.06, 1.3), (.01, 1.3), (.025, 1.315), (.025, 1.355), (.01, 1.37), (-.06, 1.37)])
    box(N, BANK, (1.16, 1.1, .24), (0, 0, 1.47), .07, steps=3, shape=lambda p: p.z > 1.5 and p.__setitem__(slice(0, 2), [p.x * .72, p.y * .7]))
    for s in (-1, 1):
        for x in (-.27, .27):  # throw-in holes with a rubber collar
            M = AT(x, s * .555, 1.12) @ Matrix.Rotation(-s * pi / 2, 4, "X"); lathe(N, BLACK, [(.13, -.03), (.13, .015), (.12, .024), (.095, .024), (.085, .008), (0, .006)], seg(24), M); low or lathe(N, DARK, [(.02, .008), (.02, .011), (0, .011)], 8, M)
        low or [box(N, BANK2, (.05, .03, .72), (x, s * .545, .55), .012, steps=1) for x in (-.45, 0, .45)]
    low or [box(N, BANK2, (.03, .05, .8), (s * .575, y, .62), .012, steps=1) for s in (-1, 1) for y in (-.3, 0, .3)]
    tube(N, STEEL, bend([(-.12, 0, 1.57), (-.12, 0, 1.76), (.12, 0, 1.76), (.12, 0, 1.57)], .07, 2 if low else 4), .014, 6 if low else 8)  # eye for the crane
def hydrant():
    """Pillar hydrant with two outlets"""
    N = "hydrant"; n = seg(24)
    lathe(N, DARK, [(.16, -.3), (.16, .02), (.15, .03), (.1, .035)], n); lathe(N, RED, [(.085, 0), (.085, .52), (.1, .55), (.115, .57), (.115, .76), (.1, .79)], n); lathe(N, DEEP, [(.135, .775), (.135, .805), (.12, .82), (.11, .87), (.075, .92), (.035, .94), (.028, .94), (.028, .985), (0, .985)], n)
    for s in (-1, 1): M = AT(0, 0, .665) @ Matrix.Rotation(s * pi / 2, 4, "Y"); lathe(N, RED, [(.055, .08), (.055, .15), (.065, .155)], seg(18), M); lathe(N, STEEL, [(.066, .15), (.066, .19), (.056, .2), (.02, .202), (.02, .222), (0, .222)], seg(18), M)
    if low: return
    for i in range(8): a = i * pi / 4 + .39; lathe(N, STEEL, [(.011, 0), (.011, .012), (0, .012)], 6, AT(.125 * cos(a), .125 * sin(a), .803))
    lathe(N, DEEP, [(.088, .2), (.094, .205), (.094, .235), (.088, .24)], n)
def bin_():
    """Litter bin on a post, the opening below a small roof"""
    N = "bin"; n = seg(24); M = AT(.23, 0, 0)
    lathe(N, GREY, [(.03, -.3), (.03, .99), (.024, 1.0), (0, 1.003)], seg(14)); lathe(N, BIN, [(0, .35), (.165, .35), (.175, .36), (.19, .8), (.198, .805), (.198, .83), (.18, .835), (.17, .8), (.16, .5), (0, .5)], n, M)
    for i in range(3 if low else 6): a = i * 2 * pi / (3 if low else 6) + .52; rod(N, BIN, (.23 + .18 * cos(a), .18 * sin(a), .8), (.23 + .18 * cos(a), .18 * sin(a), .94), .008, 6)
    lathe(N, BIN, [(.205, .93), (.21, .94), (.205, .955), (.12, .995), (0, 1.01)], n, M)
    for z in (.45, .74): box(N, GREY, (.09, .05, .03), (.045, 0, z), .006)
    if not low: [lathe(N, BIN, [(.176 + z * .02, z - .012), (.184 + z * .02, z - .006), (.184 + z * .02, z + .006), (.176 + z * .02, z + .012)], n, M) for z in (.44, .7)]
def bike():
    """Five hoops of steel tube"""
    for i in range(-2, 3):
        tube("bike", STEEL, bend([(i * .6, -.35, -.2), (i * .6, -.35, .81), (i * .6, .35, .81), (i * .6, .35, -.2)], .14, 3 if low else 7), .024, 8 if low else 12)
        for y in (-.35, .35): low or lathe("bike", STEEL, [(.055, 0), (.055, .008), (.028, .012)], 14, AT(i * .6, y, 0))
        low or rod("bike", STEEL, (i * .6, -.35, .45), (i * .6, .35, .45), .012, 8)
def board():
    """Frame and roof of the hiking map; the game paints the map"""
    N = "board"
    for s in (-1, 1): box(N, OAK, (.11, .11, 2.3), (s * .75, 0, .85), .012); rod(N, OAK, (s * .75, -.02, 1.72), (s * .75, -.3, 2.0), .028, 6)
    box(N, OAK, (1.4, .035, 1.05), (0, .012, 1.325))
    for z in (.83, 1.82): box(N, OAK, (1.39, .1, .07), (0, 0, z), .01)
    for k in range(2 if low else 5):  # boards of the roof, each over the next
        n = 2 if low else 5; w = .62 / n; t = (k + .5) / n; box(N, OAK, (1.92, w + .03, .022), (0, 0, 0), .004, AT(0, -.36 + .56 * t, 1.985 + .24 * t) @ Matrix.Rotation(.405 - .06, 4, "X"))
def furniture(): trough(); well6(); wellBox(); ring(); books(); post(); bank(); hydrant(); bin_(); bike(); board()

def build():
    mast("", 4); mast("L", 6.5); head(); old(); signal(); stop(); furniture()
build(); low = True; build(); MODEL.pop("signalOn_s")  # the lit fields are the same everywhere

bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def corners(o):
    """Triangles of the finished object, in the axes of the game"""
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); P = np.array([o.matrix_world @ v.co for v in me.vertices]); v = P[np.array([t.vertices[:] for t in me.loop_triangles])]; e.to_mesh_clear(); return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)
for name, parts in MODEL.items(): save(name, *[(corners(o), rgb(o["colour"]), MATNR.get(o["colour"], 0)) for o in parts])
write(pathlib.Path(sys.argv[1]))
if len(sys.argv) > 2:  # to look at in Blender: the models side by side
    for i, parts in enumerate(MODEL.values()):
        for o in parts: o.matrix_world = Matrix.Translation((i * 1.5, 0, 0)) @ o.matrix_world
    bpy.ops.wm.save_as_mainfile(filepath=str(pathlib.Path(sys.argv[2]).resolve()))
