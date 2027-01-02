#!/usr/bin/env python3
"""Street lamps, pedestrian crossing lights, bus stop signs, wells, street furniture and playgrounds, built in Blender -> game/street.bin: vertex colours, no pictures, no foreign models. Sources of the measures are in README.md.
make street, or: python3 street.py <out file> [file.blend]      needs: pip install bpy numpy scipy meshoptimizer (bpy is Blender as a Python package, 5.3 wants Python 3.13)

Built in the axes of Blender: metres, z up, front = -y. In the game: y up, front = +z, everything stands on y = 0. Names ending in _s have few triangles, for phones. Same file layout as animals.bin.
foot, pole: mast for about 4 m; footL, poleL: for about 6.5 m. The foot with the door is FOOT high and keeps its size, the pole above has height 1, the game stretches it. head, light: y = 0 is the top of the mast, the light looks to +z.
signal: cars see +x, people across the road +z, the pavement is at -z.
stop: sign of a bus stop, its front looks to +z, the board is at -x. The game puts the printed faces and sheets on it (places.js), stopGlass lies in front of the sheets.
sign..: posts with the bare plates of traffic signs. trough, well6, wellBox, the furniture and the devices of the playgrounds: the game puts them down with prop(), their colours carry the number of the material (MATNR). ..Water and booksGlass are meshes of their own."""
import math, pathlib, sys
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
TEAL, CAST, PILLAR, GOLD, CASTIRON, WALL, PATINA, RUST = "#17505a", "#303947", "#27292d", "#c39a4a", "#4b5058", "#8d897f", "#4a6671", "#8a5638"; OLDWOOD, LOG = "#6e6860", "#4a4038"
SUN, RED, DEEP, POST, BANK, BANK2, BIN, STEEL, OAK, PLANK, CLAY = "#f2c200", "#c8202c", "#a01822", "#ffcc00", "#3f5f4b", "#34503f", "#4d5a50", "#b9c0c5", "#6b4a33", "#8a6240", "#8c5648"
MATNR = {**dict.fromkeys((TEAL, CAST, PILLAR, GOLD, CASTIRON, PATINA, RUST, SUN, RED, DEEP, POST, BANK, BANK2, BIN, STEEL, ALU), 21), **dict.fromkeys((OAK, PLANK, OLDWOOD, LOG), 2), **dict.fromkeys((WALL,), 4)}  # as in MATOF of game/real.js: 21 smooth paint, 2 wood, 4 stone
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
def water(name, L, W, z, jet=None, sides=4, M=None):
    """Surface, and the jet: (mouth, how far it flies)"""
    lathe(name, "#2c4348", [(.5, 0), (0, 0)], 4, AT(0, 0, z) @ Matrix.Diagonal((L * 2 ** .5, W * 2 ** .5, 1, 1))) if sides == 4 else lathe(name, "#2c4348", [(L, z), (0, z)], sides, M)
    if jet: (x, y, h), f = jet; n = 4 if low else 8; tube(name, "#c4dbe2", [(x, y - f * t, h - (h - z) * t * t) for t in [i / n for i in range(n + 1)]], [.017 - .005 * i / n for i in range(n + 1)], 6 if low else 8, False); low or [lathe(name, "#6d8a92", [(r, z), (r + .012, z + .007), (r + .024, z)], 20, AT(x, y - f, 0)) for r in (.035, .1, .18)]
def slab(name, colour, P, y0, y1, M=None):
    """Outline P = (x, z), between y0 (front) and y1"""
    bm = bmesh.new(); A, B = [[bm.verts.new((x, y, z)) for x, z in P] for y in (y0, y1)]; bm.faces.new(A); bm.faces.new(B[::-1])
    for i in range(len(P)): bm.faces.new((A[i - 1], B[i - 1], B[i], A[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(name, bm, colour, M)
# letters of the inscription, drawn with a broad nib like black letter: lines on a grid, height of the small letters = 1. (width, lines)
MIN = lambda x: [(x - .1, .86), (x, .97), (x, .1), (x + .12, .03)]
NIB = {"G": (1, [[(.72, 1.22), (.42, 1.42), (.06, 1.12), (.06, .3), (.38, 0), (.74, .22), (.74, .72), (.45, .74)], [(.4, 1.2), (.4, .3)]]), "O": (1.02, [[(.42, 1.42), (.06, 1.1), (.06, .3), (.42, 0), (.8, .3), (.8, 1.1), (.42, 1.42)], [(.42, 1.15), (.42, .3)]]), "E": (.95, [[(.7, 1.2), (.38, 1.42), (.06, 1.12), (.06, .3), (.38, 0), (.74, .24)], [(.38, 1.2), (.38, .3)], [(.38, .72), (.68, .8)]]),
       "e": (.6, [[(.06, .45), (.4, .78), (.22, .98), (.02, .8), (.02, .16), (.2, 0), (.42, .16)]]), "m": (1.12, [MIN(.05), MIN(.43), MIN(.81), [(.05, .8), (.33, .97)], [(.43, .8), (.71, .97)]]), "n": (.74, [MIN(.05), MIN(.43), [(.05, .8), (.33, .97)]]), "i": (.36, [MIN(.05), [(.03, 1.28), (.09, 1.34)]]),
       "d": (.62, [[(.06, 1.42), (.42, .95), (.42, .16), (.22, 0), (.02, .16), (.02, .8), (.24, .97)]]), "b": (.62, [[(.02, 1.45), (.02, .14), (.22, 0), (.42, .16), (.42, .8), (.22, .97), (.02, .8)]]), "r": (.52, [MIN(.05), [(.05, .78), (.22, .97), (.34, .84)]]), "s": (.58, [[(.4, .84), (.22, .98), (.03, .8), (.05, .6), (.4, .4), (.4, .16), (.2, 0), (.02, .14)]]), "=": (.62, [[(.05, .62), (.42, .7)], [(.05, .3), (.42, .38)]]),
       "1": (.55, [[(.02, 1.1), (.2, 1.3), (.2, 0)], [(.02, 0), (.38, 0)]]), "8": (.72, [[(.27, .7), (.06, .95), (.27, 1.3), (.48, .95), (.27, .7), (.02, .35), (.27, 0), (.52, .35), (.27, .7)]]), "7": (.68, [[(.02, 1.1), (.05, 1.28), (.5, 1.28), (.2, 0)]]), "9": (.66, [[(.5, .85), (.25, .6), (.03, .92), (.25, 1.3), (.5, 1), (.45, .3), (.2, 0), (.04, .16)]])}
def lettering(name, colour, text, u, z, h, M):
    """text around (u, z), small letters h high, in relief on y = 0"""
    x = -sum(NIB[c][0] for c in text) / 2 + .06; bm = bmesh.new(); a, b = .085, .065  # half the nib
    for c in text:
        w, L = NIB[c]
        for P in L:
            for (x0, z0), (x1, z1) in zip(P, P[1:]):  # each stroke is what the nib covers on its way
                Q = [(px + sx * a, pz + sz * b) for px, pz in ((x0, z0), (x1, z1)) for sx, sz in ((-1, -1), (1, 1), (-.6, .1), (.6, -.1))]; A = [bm.verts.new((u + (x + qx) * h, -.005, z + (qz - .7) * h)) for qx, qz in Q]
                g = bmesh.ops.convex_hull(bm, input=A); bmesh.ops.delete(bm, geom=list({v for v in g["geom_interior"] + g["geom_unused"] if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
        x += w
    for f in bm.faces:
        if f.normal.y > 0: f.normal_flip()
    add(name, bm, colour, M)
LEAF = (1, .9, .8, .9, .76, .82, .6)  # edge of a leaf from the tip to the gap between two
def rosette(name, u, z, M):
    """Gilded flower of eight acanthus leaves around a button, four long ones and four a little shorter"""
    n, rings = (32, 2) if low else (96, 4); bm = bmesh.new(); c = bm.verts.new((u, -.02, z)); rows = []
    for k in range(1, rings + 1):
        row = []
        for i in range(n):
            a = i * 2 * pi / n; t = k / rings; e = i % (n // 8) / (n // 8); e = min(e, 1 - e) * 2; q = 1 - e; R = .137 * (LEAF[round(e * 6)] if not low else 1 - .32 * e)
            y = .012 + .02 * sin(t * pi * .85) * (.55 + .45 * q) + (0 if low else .0035 * cos(24 * a) * t) - (.008 if k == rings else 0); row.append(bm.verts.new((u + R * t * sin(a), -y, z + R * t * cos(a))))
        rows.append(row)
    rows.append([bm.verts.new((v.co.x, 0, v.co.z)) for v in rows[-1]])
    for i in range(n): bm.faces.new((c, rows[0][i], rows[0][i - 1]))
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(name, bm, GOLD, M); lathe(name, GOLD, [(.026, .02), (.026, .03), (.018, .036), (.012, .036), (.01, .043), (0, .044)], seg(14), M @ AT(u, 0, z) @ FRONT)
def trough():
    """Cast-iron trough of 1879, after photos of its front and of the end with the inscription (public domain, see README.md). The back and the other end repeat them"""
    N, X, Y = "trough", 1.425, .52
    box(N, "#77746e", (2 * X + .16, 2 * Y + .16, .12), (0, 0, -.055))
    for s in (-1, 1): box(N, TEAL, (2 * X, .03, .82), (0, s * (Y - .015), .62)); box(N, TEAL, (.03, 2 * Y - .06, .82), (s * (X - .015), 0, .62)); box(N, CAST, (2 * X - .06, .015, .8), (0, s * (Y - .037), .66)); box(N, CAST, (.015, 2 * Y - .09, .8), (s * (X - .037), 0, .66))
    box(N, CAST, (2 * X - .06, 2 * Y - .06, .03), (0, 0, .25)); frame(N, TEAL, 2 * X, 2 * Y, [(-.06, .166), (.05, .166), (.05, .19), (.042, .197), (.03, .2), (.024, .215), (.012, .228), (0, .245), (-.06, .245)])
    frame(N, CAST, 2 * X, 2 * Y, [(-.045, 1.02), (0, 1.018), (.014, 1.022), (.021, 1.032), (.021, 1.044), (.014, 1.055), (0, 1.06), (-.045, 1.06)])
    n = 6 if low else 10
    def side(M, h, bays):
        """One side in the plane y = 0 of M, h = half its length, bays = (from, to)"""
        stiles = [u for b in bays for u in b]
        for z in (.884, .37): rod(N, CAST, M @ Vector((-h - .012, 0, z)), M @ Vector((h + .012, 0, z)), .014, n)
        for u in stiles: rod(N, CAST, M @ Vector((u, 0, .24)), M @ Vector((u, 0, 1.03)), .016, n)
        for a, b in bays:
            m = (a + b) / 2; rosette(N, m, .625, M)
            for sx in (-1, 1):
                for sz in (-1, 1): c, e = Vector((sx * ((b - a) / 2 - .02), 0, sz * .245)), None; e = c.normalized() * .14; rod(N, CAST, M @ (Vector((m, -.004, .625)) + c), M @ (Vector((m, -.004, .625)) + e), .013, n)
        if low: return
        for u in (stiles[0] - .06, stiles[-1] + .06, *([0] if len(bays) > 1 else [])):
            for z in (.963, .625, .262): lathe(N, TEAL, [(.011, 0), (.011, .006), (.007, .009), (0, .009)], 6, M @ AT(u, 0, z) @ FRONT)
        for a, b in bays:
            for t in (.09, .41, .82): lathe(N, TEAL, [(.011, 0), (.011, .006), (.007, .009), (0, .009)], 6, M @ AT(a + (b - a) * t, 0, .262) @ FRONT)
    for s in (-1, 1): side(AT(0, s * Y, 0) @ Matrix.Rotation(pi * (s > 0), 4, "Z"), X, ((-X + .135, -.047), (.047, X - .135))); side(AT(s * X, 0, 0) @ Matrix.Rotation(s * pi / 2, 4, "Z"), Y, ((-.4, .4),))
    W = AT(-X, 0, 0) @ Matrix.Rotation(-pi / 2, 4, "Z")
    if not low: [lettering(N, GOLD, *q, W) for q in (("Gemeinde", 0, .817, .026), ("Ober=Ems", 0, .43, .027), ("18", -.262, .625, .031), ("79", .262, .625, .031))]
    for sx in (-1, 1):  # feet: block with a lozenge, brackets both ways
        for sy in (-1, 1):
            x, y = sx * (X - .004), sy * (Y - .004); box(N, TEAL, (.108, .108, .118), (x, y, .108), .004, steps=1); box(N, TEAL, (.085, .085, .06), (x, y, .025), .003, steps=1)
            B = [(.05, .166), (.2, .166), (.21, .15), (.185, .118), (.17, .13), (.14, .115), (.1, .075), (.05, .055)]
            slab(N, TEAL, [(x - sx * u, z) for u, z in B], y - sy * .02 - .012, y - sy * .02 + .012); slab(N, TEAL, [(-(y - sy * u), z) for u, z in B], x - sx * .02 - .012, x - sx * .02 + .012, Matrix(((0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))))
            if not low: L = [(0, .15), (.036, .108), (0, .066), (-.036, .108)]; slab(N, TEAL, L, -.006, .004, AT(x, y + sy * .054, 0)); slab(N, TEAL, L, -.004, .006, AT(x + sx * .054, y, 0) @ Matrix.Rotation(pi / 2, 4, "Z"))
    for s in (-1, 1):  # foot in the middle
        y = s * (Y - .004); box(N, TEAL, (.1, .1, .118), (0, y, .108), .004, steps=1); box(N, TEAL, (.08, .08, .06), (0, y, .025), .003, steps=1)
        for t in (-1, 1): slab(N, TEAL, [(t * u, z) for u, z in B], y - s * .02 - .012, y - s * .02 + .012)
    P, z = .88, 1.385; pillar(N, 0, P); spout(N, PILLAR, P, z, .155, True); water(N + "Water", 2 * X - .09, 2 * Y - .09, .917, ((0, .152, z - .08), .015))
def spout(N, C, P, z, y, arm):
    """Flange on the pillar at P, the head of an animal with its mouth at y, between them an arm or none"""
    box(N, C, (.07, .05, .17), (0, P - .085, z), .008); box(N, C, (.15, .05, .07), (0, P - .085, z), .008); F = AT(0, P - .1, z) @ FRONT; e = P - .1 - y
    lathe(N, C, [(.04, 0), (.04, .012), (.03, .02), (.034, .03), (.034, .045), (.022, .055), *([(.022, .27), (.028, .275), (.028, .29), (.02, .295)] if arm else [(.026, e - .05)])], seg(16), F)
    if arm: lathe(N, C, [(.019, .29), (.026, e - .105), (.03, e - .1), (.03, e - .08), (.022, e - .075)], 16 if low else 24, F, 0 if low else .1)
    box(N, C, (.058, .11, .055), (0, y + .03, z + .006), .02, steps=3, shape=lambda p: setattr(p, "z", p.z - .012 * (p.y < y + .025)))
    if not low: [box(N, C, (.014, .035, .03), (s * .02, y + .06, z + .038), .005, steps=1, shape=lambda p: setattr(p, "y", p.y + .02 * (p.z > z + .04))) for s in (-1, 1)]
    tube(N, C, [(0, y + .01, z), (0, y, z - .03), (0, y - .003, z - .08)], .02, 8 if low else 12)
def pillar(N, x, y, z=0, C=None):
    """Cast pillar of 2.75 m, its foot at z: fluted foot, band, smooth shaft, capital and an acorn on top"""
    C = C or PILLAR; M = AT(x, y, z); n = seg(24); lathe(N, C, [(.081, -.3 - z), (.081, .02), (.077, .93)], 16 if low else 40, M, 0 if low else .07)
    lathe(N, C, [(.08, .92), (.098, .94), (.1, .955), (.09, .965), (.1, .98), (.098, .995), (.076, 1.01), (.073, 1.02), (.068, 2.02), (.08, 2.03), (.08, 2.05), (.071, 2.06), (.082, 2.075), (.082, 2.095), (.073, 2.105), (.075, 2.12), (.088, 2.13), (.088, 2.15), (.08, 2.165), (.084, 2.23), (.1, 2.285), (.115, 2.3), (.119, 2.31), (.119, 2.345), (.113, 2.352), (.06, 2.36), (.045, 2.385), (.05, 2.41), (.075, 2.425), (.083, 2.44), (.075, 2.455), (.05, 2.472), (.054, 2.49), (.054, 2.507), (.034, 2.52), (.028, 2.54), (.045, 2.565), (.063, 2.6), (.068, 2.612), (.068, 2.622), (.061, 2.63), (.058, 2.66), (.046, 2.71), (.024, 2.745), (0, 2.755)], n, M)
    if not low:
        for i in range(16): a = i * pi / 8; box(N, C, (.024, .012, .1), (0, 0, 0), .005, M @ Matrix.Rotation(a, 4, "Z") @ AT(0, -.088, 2.225) @ Matrix.Rotation(.17, 4, "X"), 1)  # leaves of the capital
def relief(name, colour, w, h, M):
    """Rococo ornament of the two smaller wells, w x h, on y = 0: scrolls at the corners and along the edges, ribs of a shell, a spray of leaves in the middle. Its layout follows the photos, not every curl"""
    bm = bmesh.new(); m = 10 if low else 12
    def band(P, r):  # raised line with a ridge
        P = [Vector((u * w / 2, 0, z * h / 2)) for u, z in P]; rows = []
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); o = Vector((-d.z, 0, d.x)) * r * (.35 + .65 * sin(pi * (i + .6) / (len(P) + .2))); rows.append([bm.verts.new(v) for v in (p - o, p + Vector((0, -.009, 0)), p + o)])
        for a, b in zip(rows, rows[1:]):
            for i in (0, 1): f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])); f.normal_update(); f.normal.y > 0 and f.normal_flip()
    def curl(u, z, r, a, b, k=.3):  # part of a spiral from angle a to b, radius from r to k r; r in halves of the height
        band([(u + sin(t) * r * (1 - (1 - k) * i / m) * h / w, z + cos(t) * r * (1 - (1 - k) * i / m)) for i in range(m + 1) for t in [a + (b - a) * i / m]], .0135)
    for sx in (-1, 1):
        for sz in (-1, 1):
            f = lambda u, z, r, a, b, k=.3: curl(sx * u, sz * z, r, a if sx * sz > 0 else -a, b if sx * sz > 0 else -b, k) if sz > 0 else curl(sx * u, -z, r, pi - a * sx, pi - b * sx, k)
            f(.8, .62, .36, -.6, 6.2); f(.42, .5, .34, -1.5, 2.6); f(.42, .5, .34, -1.5, -4.6, .2)
            if low: continue
            f(.9, .16, .2, -.4, 4.6); f(.62, .86, .15, -2, 3); f(.14, .56, .26, -1.6, 3.4); f(.97, .9, .12, -2.4, 2.4)
        band([(sx * u, z) for u, z in ((.02, 0), (.16, .06), (.3, .03), (.42, .06))], .024); band([(sx * u, z) for u, z in ((.03, .03), (.09, .22), (.04, .44))], .02); band([(sx * u, z) for u, z in ((.03, -.03), (.09, -.2), (.03, -.46))], .02)
        if not low: [band([(sx * u, sz * .76), (sx * u * 1.12, sz * .96)], .012) for u in (.03, .09, .15, .21) for sz in (-1, 1)]
    add(name, bm, colour, M)
def well6():
    """Six-sided basin of cast iron, a pillar like that of the trough behind it. After a photo (CC0, see README.md)"""
    N, F = "well6", Matrix.Rotation(pi / 6, 4, "Z"); lathe(N, CASTIRON, [(1.09, -.4), (1.09, .735), (1.1, .75), (1.152, .772), (1.157, .8), (1.03, .8), (1.02, .78), (1.02, .45), (0, .45)], 6, F)
    for i in range(6):
        if i != 3: relief(N, CASTIRON, .78, .45, Matrix.Rotation(i * pi / 3, 4, "Z") @ AT(0, -1.09 * cos(pi / 6) - .001, .43))
        if not low: rod(N, CASTIRON, F @ Matrix.Rotation(i * pi / 3, 4, "Z") @ Vector((0, -1.09, -.3)), F @ Matrix.Rotation(i * pi / 3, 4, "Z") @ Vector((0, -1.09, .74)), .012, 6)
    pillar(N, 0, 1.085, .39, CASTIRON); spout(N, PILLAR, 1.085, 1.7, .72, False); water(N + "Water", 1.02, 0, .71, ((0, .717, 1.62), .01), 6, F)
def wellBox():
    """Square basin of cast iron in the corner of a retaining wall, a pipe out of the wall above it. After a photo (CC0, see README.md)"""
    N, X, Y = "wellBox", .55, .51
    for s in (-1, 1): box(N, CASTIRON, (2 * X, .04, 1.15), (0, s * (Y - .02), .175)); box(N, CASTIRON, (.04, 2 * Y, 1.15), (s * (X - .02), 0, .175))
    box(N, CASTIRON, (2 * X - .04, 2 * Y - .04, .04), (0, 0, .4)); frame(N, CASTIRON, 2 * X, 2 * Y, [(-.02, -.4), (.02, -.4), (.02, .07), (.008, .1), (-.02, .1)]); frame(N, CASTIRON, 2 * X, 2 * Y, [(-.02, .735), (.005, .74), (.035, .765), (.042, .772), (.042, .8), (-.09, .8), (-.09, .75), (-.02, .75)])
    relief(N, CASTIRON, .82, .46, AT(0, -Y - .001, .42)); relief(N, CASTIRON, .76, .46, AT(X + .001, 0, .42) @ Matrix.Rotation(pi / 2, 4, "Z"))
    for a, b, c, d, h in ((-.92, -.72, -.95, 0, 1.6), (-1.04, -.84, 0, .9, 1.74), (-1.04, 2.3, .68, .88, 1.7), (-2.3, -.72, -.95, -.75, 1.6)): box(N, WALL, (b - a, d - c, h + .6), ((a + b) / 2, (c + d) / 2, h / 2 - .3), .012, steps=1)
    x, y, z = -.72, -.05, 1.27; box(N, CAST, (.012, .3, .075), (x + .006, y - .04, z)); P = [(x, y, z), (x + .12, y, z), (x + .26, y, z - .03), (x + .33, y, z - .08), (x + .34, y, z - .17)]
    lathe(N, PATINA, [(.06, 0), (.06, .02), (.046, .03)], seg(16), AT(x + .01, y, z) @ Matrix.Rotation(pi / 2, 4, "Y")); tube(N, PATINA, bend(P, .06, 2 if low else 4), .044, 10 if low else 16); lathe(N, RUST, [(.045, 0), (.049, .004), (.049, .05), (.045, .054)], seg(16), AT(x + .34, y, z - .175))
    if not low:  # wrought iron above the pipe, the tap below it
        for s in (-1, 1):
            for v, w, k in ((.1, .06, .045), (.075, .2, .04)): tube(N, CAST, [(x + .015, y + s * (v - k * sin(t) * (1 - .45 * t / 5)), z + .06 + w - k * cos(t) * (1 - .45 * t / 5)) for t in [i * 5 / 11 for i in range(12)]], .006, 6)
            tube(N, CAST, bend([(x + .015, y + s * .1, z + .075), (x + .015, y + s * .012, z + .17), (x + .015, y + s * .01, z + .29), (x + .02, y + s * .04, z + .33)], .05, 3), .007, 6)
        rod(N, GREY, (x + .06, y - .02, z - .05), (x + .05, y - .08, z - .3), .02, 10); lathe(N, GREY, [(.03, -.12), (.034, -.11), (.034, -.07), (.03, -.06)], 6, AT(x + .057, y - .03, z)); rod(N, GREY, (x + .05, y - .08, z - .29), (x + .05, y - .22, z - .29), .018, 10); rod(N, GREY, (x + .05, y - .19, z - .29), (x + .05, y - .19, z - .23), .012, 8)
    a = Matrix.Rotation(pi / 2, 4, "Z"); water(N + "Water", 2 * X - .08, 2 * Y - .08, .72); low or [lathe(N + "Water", "#8fa9b0", [(r, .72), (r + .012, .73), (r + .03, .72)], 20, AT(x + .36, y, 0)) for r in (.03, .08, .15)]
    n = 4 if low else 8; tube(N + "Water", "#c4dbe2", [(x + .34 + .02 * i / n, y, z - .17 - (z - .17 - .72) * (i / n) ** 2) for i in range(n + 1)], [.032 - .008 * i / n for i in range(n + 1)], 6 if low else 8, False)
def logBench():
    """Bench of weathered planks on two pieces of a trunk, as it stands at the trough. Sizes estimated"""
    N = "logBench"
    for s in (-1, 1): lathe(N, LOG, [(0, -.27), (.17, -.27), (.2, -.255), (.2, .255), (.17, .27), (0, .27)], seg(18), AT(s * .78, 0, .17) @ FRONT); box(N, LOG, (.09, .05, .62), (0, 0, 0), .008, AT(s * .7, .3, .66) @ Matrix.Rotation(-.2, 4, "X"), 1)
    for y in (-.19, -.01, .17): box(N, OLDWOOD, (2.2, .165, .055), (0, y, .415), .012, steps=1)
    for z, y in ((.68, .27), (.87, .31)): box(N, OLDWOOD, (2.2, .045, .15), (0, 0, 0), .012, AT(0, y, z) @ Matrix.Rotation(-.2, 4, "X"), 1)
def slatBin():
    """Basket with slats of wood around it, wider at the top"""
    N = "slatBin"; n = 12 if low else 17
    for i in range(n): box(N, LOG, (.075, .022, .76), (0, 0, 0), .004, Matrix.Rotation(i * 2 * pi / n, 4, "Z") @ AT(0, -.245, .31 + .015 * (i % 3)) @ Matrix.Rotation(.13, 4, "X"), 1)
    lathe(N, DARK, [(.19, .06), (.27, .66), (.255, .66), (.18, .1), (0, .1)], seg(18))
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
# ---- traffic signs: aluminium with a profile around the edge, two rails on the back, clamps on a steel tube of 60 mm. The game paints the faces, they lie on z = SIGNZ. Sizes from a maker's catalogue, see README.md
SIGNZ = .064
def panel(N, P, z, r, posts, back=False):
    """Plate with the corners P around (0, z), rounded by r: turned to the front, back = to the other side"""
    n = 3 if low else 7; out = []
    for i, b in enumerate(P):
        a, c, b = Vector(P[i - 1]), Vector(P[(i + 1) % len(P)]), Vector(b); u, v = (a - b).normalized(), (c - b).normalized(); h = u.angle(v) / 2; m = b + (u + v).normalized() * (r / sin(h)); A = (b + u * r / math.tan(h)) - m; B = (b + v * r / math.tan(h)) - m; t = A.angle_signed(B)
        out += [m + Matrix.Rotation(-t * k / n, 2) @ A for k in range(n + 1)]
    ring_(N, out, z, back, posts)
def ring_(N, out, z, back, posts):
    M = AT(0, 0, z) @ (Matrix.Rotation(pi, 4, "Z") if back else Matrix()); m = len(out); bm = bmesh.new()
    inner = [p - p.normalized() * .012 for p in out]; F = -SIGNZ  # rim: front edge, outside, back edge, inside, then the plate
    R = [[bm.verts.new((p.x, y, p.y)) for p in L] for L, y in ((inner, F + .001), (inner, F - .002), (out, F), (out, F + .022), (inner, F + .022), (inner, F + .004))]
    for a, b in zip(R, R[1:]):
        for i in range(m): bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(N, bm, ALU, M)
    hi = max(p.y for p in out)
    for q in (-.49, .46) if hi < .4 else (-.55, .5):
        zz = q * hi; X = [p.x + (b.x - p.x) * (zz - p.y) / (b.y - p.y) for p, b in zip(out, out[1:] + out[:1]) if (p.y - zz) * (b.y - zz) < 0]; w = max(X) - min(X) - .03
        box(N, ALU, (w, .012, .03), (0, F + .014, zz), .003, M, 1)
        for x in posts:
            lathe(N, STEEL, [(.0305, zz - .014), (.034, zz - .012), (.034, zz + .012), (.0305, zz + .014)], seg(18), M @ AT(x, 0, 0)); box(N, STEEL, (.05, .024, .026), (x, F + .03, zz), .003, M, 1)
            low or lathe(N, DARK, [(.007, 0), (.007, .006), (0, .006)], 6, M @ AT(x + .018, .033, zz) @ Matrix.Rotation(-pi / 2, 4, "X"))
def tubePost(N, x, top):
    M = AT(x, 0, 0); n = seg(18); lathe(N, ZINC, [(.03, -.3), (.03, top)], n, M); lathe(N, DARK, [(.031, top - .02), (.032, top), (.024, top + .01), (0, top + .013)], n, M); low or lathe(N, "#74716c", [(.09, -.3), (.09, .004), (.075, .014), (.03, .018)], n, M)
def signs():
    """One for each shape, z = middle of the face: the lower edge is 2 m above the ground, of the big place name sign 1.1 m (guess)"""
    S = lambda w, h: [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
    tubePost("signRound", 0, 2.62); ring_("signRound", [Vector((.3 * cos(a), .3 * sin(a))) for i in range(24 if low else 48) for a in [i * 2 * pi / (24 if low else 48)]], 2.3, False, (0,))
    tubePost("signTri", 0, 2.8); panel("signTri", [(.45, .39), (-.45, .39), (0, -.39)], 2.39, .035, (0,))
    tubePost("signOct", 0, 2.92); panel("signOct", [(.45 / cos(pi / 8) * cos(a), .45 / cos(pi / 8) * sin(a)) for i in range(8) for a in [(i + .5) * pi / 4]], 2.45, .02, (0,))
    tubePost("signDia", 0, 2.85); panel("signDia", [(0, .424), (-.424, 0), (0, -.424), (.424, 0)], 2.424, .035, (0,))
    tubePost("signZone", 0, 2.86); [panel("signZone", S(.84, .84), 2.42, .04, (0,), b) for b in (False, True)]
    for x in (-.42, .42): tubePost("signTown", x, 1.96)
    [panel("signTown", S(1.26, .84), 1.52, .04, (-.42, .42), b) for b in (False, True)]
# ---- playgrounds: devices after one photo each (website of the municipality), measured from the solved camera and checked with the orthophoto, see README.md. Sides that the photo does not show are guesses
BLU, RED2, YEL, YOLK, ORANGE, SAIL, WPIPE, DECK, RUBBER, TIMBER, TIMBER2, PINK, COLD, GREEN = "#1f55c4", "#d8301c", "#dca010", "#f2b713", "#cf4a2a", "#3140b4", "#d8cbc8", "#5a5048", "#23262a", "#7d6b58", "#574a3f", "#c9b2a8", "#3c5a72", "#1f4a3c"
MATNR.update({**dict.fromkeys((BLU, RED2, YEL, YOLK, ORANGE, SAIL, WPIPE, RUBBER, PINK, COLD, GREEN, ZINC, DARK, DECK, TIMBER, TIMBER2, "#a83a48", "#969da1", WEATHERED := "#8f877c"), 21)})  # the picture of wood shows planks, wrong for logs and narrow boards
RZ = lambda a: Matrix.Rotation(a, 4, "Z")
def prism(N, colour, P, z0, z1, M=None):
    """Outline P = (x, y) from z0 to z1"""
    bm = bmesh.new(); A, B = [[bm.verts.new((x, y, z)) for x, y in P] for z in (z0, z1)]; bm.faces.new(A[::-1]); bm.faces.new(B)
    for i in range(len(P)): bm.faces.new((A[i - 1], A[i], B[i], B[i - 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(N, bm, colour, M)
def grid(N, colour, rows, close=True, M=None):
    """Skin over rows of points, closed around and at both ends"""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in r] for r in rows]; n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n if close else n - 1): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if close: bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(N, bm, colour, M)
def mast4(N, colour, x, y, top, cap=None):
    """Square post of 95 mm with a groove along each side"""
    h, g, d = .0475, .007, .012; P = [(-h, -h), (h, -h), (h, h), (-h, h)] if low else [(c * u - s * v, s * u + c * v) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)) for u, v in ((-h, -h), (-g, -h), (-g, d - h), (g, d - h), (g, -h))]
    prism(N, colour, P, -.6, top, AT(x, y, 0))
    if cap: box(N, cap, (.106, .106, .022), (x, y, top + .008), .004, None, 1); lathe(N, cap, [(.066, .018), (.03, .036), (.024, .05), (0, .052)], 4, AT(x, y, top))
def chain(N, a, b, colour=ZINC, pitch=.05, w=.013):
    """Links by turns lengthways and across, for phones a thin rod"""
    a, b = Vector(a), Vector(b)
    if low: return rod(N, colour, a, b, .006, 3)
    L = (b - a).length; n = max(1, round(L / pitch)); M = AT(*a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(); r = .0042; bm = bmesh.new(); h = L / n / 2 + r * 1.6
    for k in range(n):
        T = AT(0, 0, (k + .5) * L / n) @ RZ(pi / 2 * (k % 2)); rows = []
        for u, v in ((-w, -h * .55), (0, -h), (w, -h * .55), (w, h * .55), (0, h), (-w, h * .55)):
            q = Vector((u, 0, v)).normalized(); rows.append([bm.verts.new(T @ Vector((u + q.x * o, y, v + q.z * o))) for o, y in ((r, 0), (-r, r), (-r, -r))])
        for i in range(6):
            for j in range(3): bm.faces.new((rows[i][j], rows[i][(j + 1) % 3], rows[i - 1][(j + 1) % 3], rows[i - 1][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(N, bm, colour, M)
def pagoda(N, colour, z):
    """Square roof of plastic, curved like a tent, with grooves that run together at the top. z = eaves"""
    W, Q = .72, [(.93, -.085), (1, -.02), (.985, .0), (.84, .035), (.7, .075), (.57, .13), (.46, .2), (.36, .285), (.275, .375), (.21, .46), (.175, .53), (.165, .55)]; n = 4 if low else 20
    if low: Q = Q[:2] + Q[3::2]
    rows = [[(c * u - s * v, s * u + c * v, z + h) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)) for i in range(n) for t in [i / n * 2 - 1] for v in [-w * W + (.011 * min(1, w * 1.6) if not low and i % 4 == 2 and k > 2 else 0)] for u in [t * w * W]] for k, (w, h) in enumerate(Q)]
    grid(N, colour, rows); lathe(N, colour, [(.045, .54), (.042, .62), (.036, .655), (.02, .675), (0, .68)], seg(14), AT(0, 0, z))
def roofed(N, colour, x, y, z):
    n = len(MODEL.get(N + ("_s" if low else ""), ())); pagoda(N, colour, z)
    for o in MODEL[N + ("_s" if low else "")][n:]: o.matrix_world = AT(x, y, 0) @ o.matrix_world
def platform(N, colour, x, y, D, g=.94):
    """Floor of one bay, around it beams between the posts"""
    box(N, DECK, (g - .02, g - .02, .03), (x, y, D - .015), .004, steps=1)
    for s in (-1, 1): box(N, colour, (g - .09, .06, .12), (x, y + s * g / 2, D - .09), .006, steps=1); box(N, colour, (.06, g - .09, .12), (x + s * g / 2, y, D - .09), .006, steps=1)
def screen(N, colour, M, frame_=None):
    """Plastic board between two posts with five slots. M: middle of the bay at the height of the floor, outside = -y"""
    w, z0, z1 = .84, .05, .7; S = [(-.3, .3, .5), (-.155, .19, .6), (0, .1, .68), (.155, .19, .6), (.3, .3, .5)]; h = .026
    if low: box(N, colour, (w, .03, z1 - z0), (0, 0, (z0 + z1) / 2), 0, M)
    else:
        x = -w / 2
        for u, a, b in [*S, (w / 2 + h, 0, 0)]:
            box(N, colour, (u - h - x, .03, z1 - z0), ((u - h + x) / 2, 0, (z0 + z1) / 2), 0, M); x = u + h
            if a: box(N, colour, (2 * h, .03, a - z0), (u, 0, (a + z0) / 2), 0, M); box(N, colour, (2 * h, .03, z1 - b), (u, 0, (b + z1) / 2), 0, M)
    if frame_:
        for z in (.05, .71):
            box(N, frame_, (.94, .03, .055), (0, -.055, z), .006, M, 1)
            if not low: [lathe(N, DARK, [(.014, 0), (.012, .006), (0, .009)], 8, M @ AT(u, -.07, z) @ FRONT) for u in (-.43, -.33, 0, .33, .43)]
def arch(N, colour, M):
    """Board with an opening at the top of the slide"""
    n = 8 if low else 20; out, inn = [], []
    for i in range(n + 1):
        t = pi * i / n; out.append((.42 * cos(t) if .25 < i / n < .75 else .42 * (1 if i < n / 2 else -1), .6 + .33 * sin(t))); k = 1 + .25 * (1 - sin(t)); inn.append((.21 * k * cos(t), .52 + .28 * sin(t)))
    out = [(.42, 0), *out, (-.42, 0)]; inn = [(.31, .0), *inn, (-.31, .0)]; bm = bmesh.new(); F, G = [[[bm.verts.new((x, y, z)) for x, z in L] for y in (-.022, .022)] for L in (out, inn)]
    for i in range(len(out) - 1):
        for q in ((F[0][i], F[0][i + 1], G[0][i + 1], G[0][i]), (F[1][i], G[1][i], G[1][i + 1], F[1][i + 1]), (F[0][i], F[1][i], F[1][i + 1], F[0][i + 1]), (G[0][i], G[0][i + 1], G[1][i + 1], G[1][i])): bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(N, bm, colour, M)
def slide(N, colour, D, M, L=2.55):
    """Plastic slide in a wave from the floor D above the ground, runs towards -y"""
    arch(N, colour, M @ AT(0, 0, D)); K = [(0, 0, .3), (.12, .01, .27), (.3, .1, .22), (.55, .3, .17), (.85, .53, .16), (1.15, .75, .16), (1.4, .93, .16), (1.6, 1.03, .16), (1.85, 1.08, .15), (2.15, 1.11, .13), (2.45, 1.13, .1), (2.55, 1.17, .07)]; k = (D - .27) / 1.11
    if low: K = K[:1] + K[2::2] + K[-1:]
    X = [(-.31, -.1), (-.31, .8), (-.295, 1), (-.27, 1), (-.24, .6), (-.2, .12), (-.1, 0), (.1, 0), (.2, .12), (.24, .6), (.27, 1), (.295, 1), (.31, .8), (.31, -.1)]
    if low: X = [X[i] for i in (0, 2, 5, 8, 11, 13)]
    grid(N, colour, [[(x, -s * L / 2.55, D - d * k + (h * w if h > 0 else -.07)) for x, h in X] for s, d, w in K], True, M)
    box(N, colour, (.5, .42, .5), (0, -L + .33, .0), .03, M, 2, lambda p: p.z > 0 and setattr(p, "y", p.y + (.1 if p.y > -L + .33 else -.04)))
def rungs(N, M, D, w=.94):
    """Three bars between two posts, held by light clamps"""
    for z in (.36, .71, 1.07):
        rod(N, STEEL, M @ Vector((-w / 2 + .05, -.055, D - z)), M @ Vector((w / 2 - .05, -.055, D - z)), .017, 6 if low else 10)
        for s in (-1, 1): box(N, PINK, (.045, .022, .15), (s * (w / 2 - .01), -.056, D - z), .01, M, 2)
def hoop(N, M, D):
    """Steel hoop as a gate between two posts, with a handrail to each"""
    T = lambda P, r=.019: tube(N, ZINC, [M @ Vector(p) for p in P], r, 6 if low else 10)
    n = 5 if low else 10; T([(-.17, 0, D - .03), *[(-.17 * cos(pi * i / n), 0, D + .74 + .17 * sin(pi * i / n)) for i in range(n + 1)], (.17, 0, D - .03)])
    for s in (-1, 1): T([(s * .26, 0, D - .03), (s * .26, 0, D + .69)], .015); T([(s * .45, 0, D + .7), (s * .16, 0, D + .7)], .015)
def hoist(N, M, D, wheel=None, rails=True):
    """Two rails above the floor, in their middle the pulley with a chain down to a wheel near the ground"""
    for z in (.62, .74): box(N, ZINC, (.86, .03, .042), (0, 0, D + z), .004, M, 1)
    if not rails: return
    box(N, ZINC, (.12, .07, .19), (-.06, -.01, D + .68), .008, M, 1); box(N, ZINC, (.86, .03, .045), (0, 0, D - .93), .004, M, 1)
    for s in (-1, 1): chain(N, M @ Vector((-.06 + s * .018, -.03, D + .6)), M @ Vector((-.06 + s * .012, -.03, D - .93)), pitch=.1)
    chain(N, M @ Vector((-.06, -.03, D - .95)), M @ Vector((-.05, -.03, .02)), pitch=.1)
    if wheel: lathe(N, wheel, [(.075, 0), (.08, .008), (.08, .02), (.07, .028), (.03, .03), (0, .03)], seg(20), M @ AT(-.1, -.012, D - .93) @ FRONT); low or lathe(N, DARK, [(.02, .03), (.018, .05), (0, .052)], 10, M @ AT(-.1, -.012, D - .93) @ FRONT)
def towerA():
    """Frankfurter Straße: nine blue posts, four bays, a roof over the one behind on the right. x = along the front, y = away from it"""
    N, g, D = "towerA", .94, 1.42; F = lambda x, y, a: AT(x, y, 0) @ RZ(a)  # side whose outside looks to -y turned by a
    for i in range(3):
        for j in range(3): roof = i and j; mast4(N, BLU, (i - 1) * g, (j - 1) * g, D + (1.5 if roof else .93), None if roof else YOLK)
    for x in (-.5, .5):
        for y in (-.5, .5): platform(N, BLU, x * g, y * g, D)
    roofed(N, BLU, .5 * g, .5 * g, D + 1.56)
    hoist(N, F(-.5 * g, -g, 0), D, RED); hoop(N, F(.5 * g, -g, 0), D); rungs(N, F(.5 * g, -g, 0), D)
    hoist(N, F(-g, -.5 * g, -pi / 2), D, RED); hoop(N, F(-g, .5 * g, -pi / 2), D); rungs(N, F(-g, .5 * g, -pi / 2), D)
    hoist(N, F(g, -.5 * g, pi / 2), D, YOLK); screen(N, RED2, F(g, .5 * g, pi / 2) @ AT(0, 0, D)); hoist(N, F(-.5 * g, g, pi), D, rails=False)
    slide(N, RED2, D, F(.5 * g, g, pi))
    a, b = Vector((-.62, -.4, D - .12)), Vector((-1.2, -.52, .36)); rod(N, WPIPE, a, b, .062, seg(18)); lathe(N, RUBBER, [(.05, 0), (0, 0)], 10, AT(*b) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4() @ AT(0, 0, .002))  # pipe for sand
    M = AT(.45, -.6, D + .16) @ Matrix.Rotation(.42, 4, "Y"); box(N, DECK, (.62, .16, .02), (0, 0, 0), 0, M); [box(N, DECK, (.62, .018, .1), (0, s * .08, .04), 0, M) for s in (-1, 1)]; box(N, TIMBER, (.2, .14, .12), (.3, -.6, D + .06), .006)  # channel for sand on a block
    lathe(N, RUBBER, [(.07, D), (.1, D + .17), (.108, D + .175), (.095, D + .175), (.07, D + .05), (0, D + .05)], seg(18), AT(-.62, .25, 0))
def towerB():
    """Am Trieb: six yellow posts, two bays one behind the other, a roof over the front one, two slides in opposite directions from the one behind. How to get up is hidden in the photo and left out"""
    N, g, D = "towerB", .94, 1.5; F = lambda x, y, a: AT(x, y, 0) @ RZ(a)
    for i in (-.5, .5):
        for j in range(3): mast4(N, YEL, i * g, (j - 1) * g, D + (1.42 if j < 2 else .92), None if j < 2 else YEL)
    for y in (-.5, .5): platform(N, YEL, 0, y * g, D)
    roofed(N, RED, 0, -.5 * g, D + 1.48)
    for x, y, a in ((0, -g, 0), (.5 * g, -.5 * g, pi / 2), (-.5 * g, -.5 * g, -pi / 2), (0, g, pi)): screen(N, "#c8323a" if y < 0 else RED, F(x, y, a) @ AT(0, 0, D), YEL)
    slide(N, RED, D, F(.5 * g, .5 * g, pi / 2), 2.4); slide(N, SAIL, D, F(-.5 * g, .5 * g, -pi / 2), 2.4)
MATNR["#c8323a"] = 21
def carousel():
    """Roundabout: floor and seat inside a ring of steel tube"""
    N = "carousel"; n = 16 if low else 40
    for r, z, q in ((1, .12, .03), (1, .73, .024)): tube_ring(N, ZINC, r, z, q, n, 5 if low else 8)
    lathe(N, DECK, [(0, .09), (.97, .09), (.97, .125), (0, .125)], n); lathe(N, "#b9a267", [(.62, .4), (.95, .4), (.95, .43), (.62, .43), (.62, .4)], n)
    lathe(N, ZINC, [(.08, -.4), (.08, .7), (.07, .715), (0, .72)], seg(20))
    for i in range(8): a = (i + .3) * pi / 4; rod(N, ZINC, (cos(a), sin(a), .12), (cos(a), sin(a), .73), .018, 6 if low else 10); rod(N, ZINC, (.6 * cos(a), .6 * sin(a), .385), (cos(a), sin(a), .385), .014, 5 if low else 8); low or rod(N, ZINC, (.62 * cos(a), .62 * sin(a), .12), (.62 * cos(a), .62 * sin(a), .4), .014, 8)
MATNR["#b9a267"] = 21
def tube_ring(N, colour, r, z, q, n, m):
    bm = bmesh.new(); R = [[bm.verts.new(((r + q * cos(b)) * cos(a), (r + q * cos(b)) * sin(a), z + q * sin(b))) for b in [k * 2 * pi / m for k in range(m)]] for a in [i * 2 * pi / n for i in range(n)]]
    for i in range(n):
        for k in range(m): bm.faces.new((R[i - 1][k], R[i][k], R[i][(k + 1) % m], R[i - 1][(k + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(N, bm, colour)
def swing(N, W, S, Z, square):
    """Two seats under a beam of the length W along x, legs S apart at the ground"""
    n = 8 if low else 14
    for x in (-W / 2, W / 2):
        for s in (-1, 1):
            a, b = Vector((x, s * S / 2, -.3)), Vector((x, s * .05, Z))
            if square: M = AT(*a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4(); prism(N, ORANGE, [(u * .045, v * .045) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0, (b - a).length, M)
            else: rod(N, ORANGE, a, b, .035, n)
        if square: box(N, ZINC, (.1, .16, .2), (x, 0, Z - .06), .008, steps=1); box(N, RUBBER, (.11, .22, .015), (x, 0, Z + .005))
        else: rod(N, ORANGE, (x, -S * .4, .42), (x, S * .4, .42), .02, n)
    rod(N, ZINC if square else ORANGE, (-W / 2 - .02, 0, Z - .05), (W / 2 + .02, 0, Z - .05), .045, n)
    for m in (-W / 4 + .03, W / 4 - .03):
        for s in (-1, 1): rod(N, DARK, (m + s * .22, 0, Z - .13), (m + s * .22, 0, Z - .08), .014, 6); chain(N, (m + s * .22, 0, Z - .13), (m + s * .2, 0, .46), pitch=.09)
        box(N, RUBBER, (.46, .17, .035), (m, 0, .44), .014)
def coil(N, colour, r, z0, z1, turns, q=.011):
    n = round(turns * (8 if low else 16)); tube(N, colour, [(r * cos(a), r * sin(a), z0 + (z1 - z0) * i / n) for i in range(n + 1) for a in [i * turns * 2 * pi / n]], q, 4 if low else 7)
def rocker4():
    """Four seats around a small table on one spring"""
    N = "rocker4"; coil(N, COLD, .09, -.03, .33, 4.5, .013); lathe(N, "#74716c", [(.16, -.2), (.16, .0), (.14, .012), (0, .012)], seg(16)); octo = lambda r, z, h, c: lathe(N, c, [(r, z), (r, z + h)], 8)
    octo(.2, .33, .025, TIMBER2); octo(.2, .375, .02, TIMBER2)
    for i in range(4):
        a = i * pi / 2 + .12; M = RZ(a); box(N, DARK, (.5, .05, .02), (.3, 0, .365), 0, M); lathe(N, TIMBER2, [(0, .385), (.13, .385), (.14, .395), (.135, .41), (0, .412)], 8 if low else 14, M @ AT(.46, 0, 0))
        rod(N, TIMBER, M @ Vector((.12, .05, .39)), M @ Vector((.12, .05, .52)), .012, 5 if low else 8); box(N, "#c9828a", (.03, .055, .075), (.12, 0, .575), .012, M)
    lathe(N, TIMBER2, [(0, .52), (.2, .52), (.205, .53), (.2, .54), (0, .54)], 8 if low else 18)
MATNR["#c9828a"] = 21
def butterfly():
    """Yellow butterfly on a spring, the rider sits between the wings and looks to +x"""
    N = "butterfly"; coil(N, YOLK, .085, -.03, .33, 5, .013); lathe(N, "#74716c", [(.15, -.2), (.15, 0), (.13, .012), (0, .012)], seg(16)); box(N, DARK, (.24, .2, .02), (0, 0, .34)); n = 12 if low else 24
    def lobe(M, a, b, t):  # half a wing: flat, thicker at the rim, with a hollow
        Q = [(0, .25), (.55, .2), (.72, .55), (.86, .95), (.96, .75), (1, 0)]; Q = [(r, h * t) for r, h in Q]; bm = bmesh.new()
        for s in (-1, 1):
            c = bm.verts.new((0, s * Q[0][1], 0)); R = [[bm.verts.new((a * r * cos(q), s * h, b * r * sin(q))) for q in [i * 2 * pi / n for i in range(n)]] for r, h in Q[1:]]
            for i in range(n): bm.faces.new((c, R[0][i], R[0][i - 1]))
            for p, q in zip(R, R[1:]):
                for i in range(n): bm.faces.new((p[i - 1], p[i], q[i], q[i - 1]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); add(N, bm, YOLK, M)
    for s in (-1, 1):
        T = AT(0, s * .15, 0) @ Matrix.Rotation(-s * .14, 4, "X")
        for u in (-1, 1): lobe(T @ AT(u * .17, 0, .64) @ Matrix.Rotation(-u * .6, 4, "Y"), .2, .125, .03); lobe(T @ AT(u * .16, 0, .38) @ Matrix.Rotation(u * .5, 4, "Y"), .135, .15, .035)
    box(N, YOLK, (.5, .2, .16), (0, 0, .43), .06, steps=3); box(N, RUBBER, (.26, .2, .03), (-.04, 0, .52), .012); lathe(N, YOLK, [(0, -.1), (.07, -.07), (.09, 0), (.07, .07), (0, .1)], seg(18), AT(.27, 0, .6)); rod(N, RED, (.16, -.24, .66), (.16, .24, .66), .015, 8)
def wobble():
    """Hanging bridge of planks between two logs, a rail of steel tube on each side. x = along the bridge"""
    N, L, W = "wobble", 2.0, .86; m = 6 if low else 9
    for s in (-1, 1):
        y = s * W / 2; tube(N, "#969da1", bend([(-L / 2, y, -.4), (-L / 2, y, .94), (L / 2, y, .94), (L / 2, y, -.4)], .2, 3 if low else 8), .029, 8 if low else 14)
        x = s * (L / 2 + .085); lathe(N, WEATHERED, [(0, -.66), (.05, -.655), (.09, -.62), (.1, -.57), (.1, .57), (.09, .62), (.05, .655), (0, .66)], seg(20), AT(x, 0, .3) @ FRONT)
        if not low: [lathe(N, "#8a7466", [(.024, 0), (.02, .008), (0, .012)], 10, AT(x + s * .098, y_, .3) @ Matrix.Rotation(s * pi / 2, 4, "Y")) for y_ in (-.48, -.38, 0, .38, .48)]
        sag = lambda u: .3 - .1 * (1 - (2 * u / L) ** 2)
        for i in range(8): u = -L / 2 + .2 + i * (L - .4) / 7; chain(N, (u, y, .91), (u, y * .93, sag(u) + .03), pitch=.075)
        P = [(-L / 2 + .05 + i * (L - .1) / 9, y * .93, sag(-L / 2 + .05 + i * (L - .1) / 9) + .02) for i in range(10)]; [chain(N, a, b, pitch=.075) for a, b in zip(P, P[1:])]
    for i in range(m if low else 11): u = -L / 2 + .16 + i * (L - .32) / ((m if low else 11) - 1); box(N, WEATHERED, (.115, W - .02, .075), (u, 0, sag(u) - .04), .008, steps=1)
MATNR["#8a7466"] = 21
def stage():
    """Low box of timber with a ramp of steps, beside it a post with a rope. x = along the box"""
    N = "stage"; box(N, TIMBER2, (.98, .5, .3), (0, 0, .0), .01, steps=1); box(N, TIMBER, (1.02, .54, .03), (0, 0, .165), .006, steps=1)
    for i in range(5): t = (i + .5) / 5; box(N, TIMBER2, (.09, .5, .05), (.5 + .4 * t, 0, .15 - .17 * t), .006, steps=1)
    for s in (-1, 1): slab(N, TIMBER2, [(.49, .15), (.93, -.05), (.93, -.2), (.49, -.2)], s * .22 - .02, s * .22 + .02)
    mast4(N, YEL, -.02, -.32, 1.05, YEL); P = [(.04, -.27, .93), (.07, -.2, .55), (.12, -.1, .19)]; tube(N, "#a83a48", P, .011, 4 if low else 8)
def beam():
    """Beam on a spring"""
    N = "beam"; coil(N, YOLK, .1, -.03, .27, 4, .014); lathe(N, "#74716c", [(.17, -.2), (.17, 0), (.15, .012), (0, .012)], seg(16)); box(N, DARK, (.3, .2, .02), (0, 0, .275)); box(N, TIMBER2, (1.5, .2, .065), (0, 0, .32), .01, steps=1); box(N, TIMBER, (1.5, .22, .06), (0, 0, .383), .012, steps=1)
def lattice():
    """Garden screen, 1.8 m wide: interwoven boards, above them a curved top. x = along, a post at its left end"""
    N = "lattice"; w = 1.76; top = lambda x: 1.42 + .13 * (1 - (2 * x / w) ** 2); box(N, TIMBER2, (.075, .075, 2.15), (-.95, 0, .85), .008, steps=1)
    for s in (-1, 1): box(N, TIMBER2, (.045, .045, 1.35), (s * (w / 2 - .02), 0, .84))
    n = 7 if low else 13
    for i in range(n):
        z = .2 + (i + .5) * 1.22 / n
        for k in range(4 if not low else 1): x0 = -w / 2 + .02 + k * (w - .04) / (4 if not low else 1); q = (w - .04) / (4 if not low else 1); box(N, TIMBER2, (q, .012, 1.22 / n - .006), (x0 + q / 2, .014 * (-1) ** (i + k), z))
    m = 6 if low else 14
    for d, h in ((0, .05), (.27, .045)): slab(N, TIMBER2, [(x, top(x) + d) for x in [-w / 2 + w * i / m for i in range(m + 1)]] + [(x, top(x) + d - h) for x in [w / 2 - w * i / m for i in range(m + 1)]], -.025, .025)
    for i in range(1, 6 if low else 12): x = -w / 2 + w * i / (6 if low else 12); box(N, TIMBER2, (.03, .025, .25), (x, 0, top(x) + .12))
def rodFence():
    """Fence of steel rods, 2.5 m wide and 0.8 m high, a post at its left end. x = along"""
    N = "rodFence"; box(N, GREEN, (.06, .04, 1.35), (-1.25, .03, .22), .004, steps=1); box(N, GREEN, (.066, .046, .02), (-1.25, .03, .9))
    for z in (.06, .26, .46, .66, .8): rod(N, GREEN, (-1.25, 0, z), (1.25, 0, z), .006 if not low else .008, 3 if low else 4)
    n = 17 if low else 50; [rod(N, GREEN, (-1.25 + (i + .5) * 2.5 / n, 0, .04), (-1.25 + (i + .5) * 2.5 / n, 0, .83), .003 if not low else .005, 3) for i in range(n)]
def playgrounds(): towerA(); towerB(); carousel(); swing("swingA", 3.2, 1.5, 2.45, False); swing("swingB", 3.5, 1.55, 2.3, True); rocker4(); butterfly(); wobble(); stage(); beam(); lattice(); rodFence()
def furniture(): signs(); trough(); well6(); wellBox(); logBench(); slatBin(); ring(); books(); post(); bank(); hydrant(); bin_(); bike(); board()

# ---- road blocks (block.js). The barrier, its foot and the lamp follow street pictures from Hamburg on Panoramax (see README.md), measured on a flattened view of one panel, scale: 2 m wide and 1 m high as in the catalogues. Cone: size from catalogues. Work light and torch: guesses
RB_RED, RB_WHITE, RB_YEL, RB_ORANGE, RUBBER2, BALLOON = "#b3130f", "#e4e6e4", "#eda800", "#d8340f", "#2a2d2f", "#f4f2ea"
def barrier():
    """Panel of plastic, x = along, the front with the film looks to +z, the back is the same. Stripes of 20 cm, at the ends 10 cm"""
    N = "barrier"; B = .003 if not low else 0; rail = lambda z0, z1, t: box(N, RB_WHITE, (1.93, t, z1 - z0), (0, 0, (z0 + z1) / 2), B and .006, steps=1)
    rail(.0, .058, .05); rail(.158, .205, .045); rail(.605, .655, .045); rail(.92, 1.0, .05)
    for z0, z1 in ((.05, .165), (.65, .925)):
        X = [-.965, -.87] + [-.87 + .1933 * i for i in range(1, 9)] + [.87, .965]
        for i, (a, b) in enumerate(zip(X, X[1:])): box(N, RB_WHITE if i % 2 else RB_RED, (b - a, .032, z1 - z0), ((a + b) / 2, 0, (z0 + z1) / 2))
    # the field with the slots: bars at 45 degrees, in the middle a handle, at the end a plain corner
    box(N, RB_WHITE, (1.93, .026, .06), (0, 0, .235)); box(N, RB_WHITE, (1.93, .026, .03), (0, 0, .595))
    for i in range(-2, 11):
        x = -.91 + .19 * i; top = .475 if i in (3, 4, 9) else .59; P = [(x + d + (z - .25) * .95, z) for d, z in ((-.095, .25), (0, .25), (0, top), (-.095, top))]; P = [(min(max(a, -.93), .93), z) for a, z in P]
        if max(a for a, z in P) - min(a for a, z in P) > .03: slab(N, RB_WHITE, P[::-1], -.013, .013)
    box(N, RB_WHITE, (.34, .026, .05), (-.02, 0, .495)); box(N, RB_WHITE, (.28, .026, .12), (.79, 0, .53))
    for s in (-1, 1): box(N, RB_WHITE, (.045, .026, .4), (s * .945, 0, .41)); lathe(N, RB_WHITE, [(.02, -.07), (.02, 1.02), (.014, 1.035), (0, 1.038)], seg(14), AT(s * .98, 0, 0))
def foot2():
    """Foot of recycled rubber, 80 x 40 x 12 cm, the long side across the barrier"""
    N = "rubberFoot"; taper = lambda p: setattr(p, "xy", (p.x * (.9 if p.z > .05 else 1), p.y * (.94 if p.z > .05 else 1)))
    box(N, RUBBER2, (.4, .8, .1), (0, 0, .05), .014, steps=1, shape=taper)
    if not low: [box(N, "#101113", (w, d, .012), (0, y, .0955)) for w, d, y in ((.16, .13, .22), (.16, .13, -.22), (.07, .06, .1), (.07, .06, -.1), (.07, .06, 0))]
def warnLamp(N, body, lens):
    """Lamp on the barrier: lens of 18 cm, beside it the case of the battery with the handle. y = 0 is the top of the barrier"""
    M = AT(0, 0, .2) @ Matrix.Rotation(pi / 2, 4, "X"); n = seg(26)
    lathe(N, body, [(.07, -.045), (.095, -.035), (.1, .03), (.1, .042), (.09, .042)], n, M); lathe(N, lens, [(.09, .036), (.085, .05), (.05, .062), (0, .066)], n, M)
    box(N, body, (.1, .085, .15), (.1, .02, .075), .012, steps=1); box(N, BLACK, (.04, .05, .07), (-.01, .01, .03), .004, steps=1)
    low or tube(N, body, bend([(.03, .045, .28), (.12, .045, .3), (.13, .035, .13)], .05, 5), .009, 6)
def cone75():
    """75 cm high"""
    N = "cone"; n = seg(24); box(N, RB_ORANGE, (.4, .4, .035), (0, 0, .0175), .01, steps=1); r = lambda z: .15 - (z - .03) * .165
    for a, b, c in ((.03, .2, RB_ORANGE), (.2, .34, RB_WHITE), (.34, .48, RB_ORANGE), (.48, .6, RB_WHITE), (.6, .75, RB_ORANGE)): bm = [(r(a), a), (r(b), b)]; lathe(N, c, bm + ([(r(b) - .008, b + .004)] if b > .7 else []), n)
def workLight():
    """Balloon that shines all around, on a tripod, with a generator. balloon = the shining part"""
    N = "workLight"; n = seg(14); lathe(N, ZINC, [(.024, .5), (.024, 2.1), (.017, 2.12), (.017, 3.55), (.06, 3.56), (.06, 3.62)], n)
    for i in range(3): a = i * 2 * pi / 3 + .5; rod(N, ZINC, (.03 * cos(a), .03 * sin(a), 1.15), (.75 * cos(a), .75 * sin(a), .02), .015, 6 if low else 8); low or rod(N, ZINC, (.03 * cos(a), .03 * sin(a), .55), (.42 * cos(a), .42 * sin(a), .53), .009, 6)
    G = AT(1.15, .1, 0); box(N, "#a8201c", (.62, .44, .34), (0, 0, .3), .03, G); box(N, BLACK, (.5, .46, .2), (.02, 0, .27), .02, G, 1)
    for x in (-.3, .3):
        for y in (-.21, .21): box(N, DARK, (.025, .025, .55), (x, y, .29), 0, G)
    for y in (-.21, .21): box(N, DARK, (.625, .025, .025), (0, y, .56), 0, G)
    m = 6 if low else 12; lathe("balloon", BALLOON, [(.55 * sin(t) if 0 < i < m else 0, 3.95 - .36 * cos(t)) for i in range(m + 1) for t in [i * pi / m]], seg(28))
def torch():
    """In the hand of the police: 26 cm long, y = 0 and z = 0 is where the hand holds it, it shines to +z"""
    M = Matrix.Rotation(pi / 2, 4, "X"); lathe("torch", BLACK, [(0, -.1), (.016, -.1), (.016, .09), (.026, .12), (.027, .158), (.022, .158)], seg(16), M); lathe("torch", "#e9ecef", [(.022, .153), (0, .155)], seg(16), M)
def roadBlocks(): barrier(); foot2(); warnLamp("lampRed", RB_YEL, "#c8140e"); warnLamp("lampYel", RB_YEL, "#f0a008"); cone75(); workLight(); torch()

def build():
    mast("", 4); mast("L", 6.5); head(); old(); signal(); stop(); furniture(); playgrounds(); roadBlocks()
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
