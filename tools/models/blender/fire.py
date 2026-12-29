"""Fire engine behind the cab: crew cabin, compartments with roller shutters, roof with ladder, rear, wheel arches, chassis and all the lettering. The cab is a Body like the other vehicles (FIRE in cars.py).
Measured in photos of the LF 10 KatS on the website of the fire brigade of Oberems, scaled by the distance of the axles (taken as 3.86 m)"""
import math, pathlib
import bpy
import numpy as np
from parts import plate, TRIM
from shape import *

SLAT, ALU, STEEL, YEL, GOLD, WHT, DARK, RED = (.60, .62, .64), (.56, .58, .60), (.42, .44, .46), (.72, .76, .02), (.86, .44, .03), (.84, .85, .84), (.012, .012, .013), (.42, .008, .01)
X, Z0, Z1, Y0, Y1, RC, RT = 1.25, 1.65, -3.72, .5, 3.02, .045, .03  # half width, front of the crew cabin, rear end, lower and upper edge, radius of the corners at the rear and at the top
AX, FX, WR = -1.93, 1.93, .53  # axles, radius of the wheels
OPEN = [(-2.46, .3), (-2.45, .85), (-2.31, 1.11), (-1.48, 1.11), (-1.36, .85), (-1.36, .3)]  # opening for the rear wheel (z, y)
WING = [(1.23, .45), (1.23, 1.06), (1.32, 1.14), (1.71, 1.51), (1.80, 1.525), (2.14, 1.52), (2.30, 1.45), (2.45, 1.30), (2.56, 1.08), (2.61, .85)], [(2.53, .85), (2.47, 1.05), (2.37, 1.24), (2.26, 1.32), (2.12, 1.35), (1.78, 1.34), (1.72, 1.31), (1.50, 1.10), (1.40, 1.03), (1.31, .8), (1.28, .45)]  # white wing of the front wheel: outer and inner line
LS = Z0 - Z1 - RC; LA = RC * math.pi / 2; LEN = LS + LA + X - RC
FONT = pathlib.Path(__file__).resolve().parents[3] / "game/fonts/baloo-2-latin-800-normal.woff2"


def shell(q):
    """u = along the left side, round the corner to the middle of the rear, v = height"""
    u, v = np.clip(q[:, 0], 0, LEN), q[:, 1]; a = np.clip((u - LS) / RC, 0, math.pi / 2); n = np.stack([np.cos(a), -np.sin(a)], 1)
    x, z = X - RC + RC * np.cos(a) - np.maximum(u - LS - LA, 0), Z0 - np.minimum(u, LS) - RC * np.sin(a); t = np.clip((v - Y1 + RT) / RT, 0, 1); d = RT * (1 - np.sqrt(1 - t * t))
    return np.stack([x - n[:, 0] * d, v, z - n[:, 1] * d], 1)


def S(z, y): return [Z0 - z, y]
def R(x, y): return [LS + LA + X - RC - x, y]
def rect(f, a, b, y0, y1, **k): return Region([[f(a, y0), f(b, y0), f(b, y1), f(a, y1)]], **k)
def poly(*p, r=0, **k): return Region([rounded([S(*v) for v in p], r, 3) if r else [S(*v) for v in p]], **k)


def level(p, y0, y1):
    """Cut an outline off below y0 and above y1"""
    for s, y in ((1, y0), (-1, y1)):
        o = []
        for a, b in zip(p, p[1:] + p[:1]):
            da, db = s * (a[1] - y), s * (b[1] - y)
            if da >= 0: o.append(a)
            if da * db < 0: o.append([a[0] + (b[0] - a[0]) * da / (da - db), y])
        p = o
    return p


def ends(w, q): return [0, .05, .2, w - .2, w - .05, w] if q < 2 else [0, w]  # short pieces at both ends, or the shade of the frame would spread over the whole shutter


def shutter(o, at, along, out, w, h, q):
    """Roller shutter with its slats. at = lower corner, along and out = directions"""
    at, along, out = (np.array(v, float) for v in (at, along, out)); up = np.array([0, 1., 0]); n = round(h / .048) if q == 0 else 1; p = h / n
    prof = [(0, 0, -.8), (.14, .006, -.2), (.86, .006, .2), (1, 0, .8)] if q == 0 else [(v / h, 0, 0) for v in ends(h, q)]
    T, N, cut = [], [], ends(w, q)
    for i in range(n):
        for (a, da, na), (b, db, nb) in zip(prof[:-1], prof[1:]):
            A, B = at + up * (i + a) * p + out * da, at + up * (i + b) * p + out * db; n0, n1 = (v / np.linalg.norm(v) for v in (out + up * na * .6, out + up * nb * .6))
            for k, l in zip(cut[:-1], cut[1:]): T += [[A + along * k, A + along * l, B + along * l], [A + along * k, B + along * l, B + along * k]]; N += [[n0, n0, n1], [n0, n1, n1]]
    T, N = np.array(T), np.array(N); bad = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * out).sum(1) < 0; T[bad], N[bad] = T[bad][:, ::-1], N[bad][:, ::-1]
    o.add(T, N, SLAT, MATTE)  # matt: mirrored sky and ground would turn into zebra stripes
    if q < 2:  # bar to pull it down
        c = at + along * w / 2 + up * .05 + out * .012; size = np.abs(along) * (w - .01) + up * .07 + np.abs(out) * .02
        box(o, c, size, STEEL, METAL, .006 if q == 0 else 0, 1); box(o, c + out * .014, np.abs(along) * .30 + up * .03 + np.abs(out) * .016, DARK, MATTE, .005 if q == 0 else 0, 1)


def letters(o, text, size, place, col, q, wide=0):
    """Lettering as thin faces that lie on the paint, wide = length in metres. place(a, b) -> points and normals; a = to the right, b = up, from the middle of the text"""
    f = next((f for f in bpy.data.fonts if f.filepath == str(FONT)), None) or bpy.data.fonts.load(str(FONT))
    c = bpy.data.curves.new("t", "FONT"); c.body, c.font, c.size, c.align_x, c.resolution_u, c.space_character = text, f, size, "CENTER", (3, 1, 1)[q], 1.04
    ob = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(ob); m = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); m.calc_loop_triangles()
    v = np.array([p.co[:2] for p in m.vertices]); t = np.array([p.vertices[:] for p in m.loop_triangles]); bpy.data.objects.remove(ob); bpy.data.curves.remove(c)
    v[:, 0] *= wide / np.ptp(v[:, 0]) if wide else 1; v[:, 1] -= (v[:, 1].max() + v[:, 1].min()) / 2; P, N = place(v[:, 0], v[:, 1]); T, M = (P + N * .003)[t], N[t]
    bad = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * M[:, 0]).sum(1) < 0; T[bad], M[bad] = T[bad][:, ::-1], M[bad][:, ::-1]; o.add(T, M, col, GLOSS)


def on(f, k, u, y, grow):
    """Place for letters on a skin f(u, v): the left side of the vehicle (k = 1) or the right one, which mirrors it. grow = metres of v in a metre of height"""
    def place(a, b):
        # seen from outside, the front is on the left on the left side and on the right on the other one
        q = np.stack([u + a * k, y + b * grow], 1); e = 1e-3; p = f(q); n = np.cross(f(q + [e, 0]) - f(q - [e, 0]), f(q + [0, e]) - f(q - [0, e])); n /= np.linalg.norm(n, axis=1)[:, None]
        return p * [k, 1, 1], n * [k, 1, 1]
    return place


def arch(m, line, x0, x1):
    """Dark inside of a wheel arch along a line (z, y)"""
    c = np.mean(line, 0)
    for (a, b), (d, e) in zip(line[:-1], line[1:]):
        n = np.array([0, d - a, b - e]); n = n / np.linalg.norm(n); n = n if n @ [0, c[1] - .3 - b, c[0] - a] > 0 else -n; T = np.array([[[x0, b, a], [x1, b, a], [x1, e, d]], [[x0, b, a], [x1, e, d], [x0, e, d]]]); T = T if np.cross(T[0, 1] - T[0, 0], T[0, 2] - T[0, 0]) @ n > 0 else T[:, ::-1]; m.add(T, np.tile(n, (2, 3, 1)), BLACK, MATTE)
    z = [p[0] for p in line]; m.add([[[x0, .3, max(z)], [x0, 1.4, max(z)], [x0, 1.4, min(z)]], [[x0, .3, max(z)], [x0, 1.4, min(z)], [x0, .3, min(z)]]], [[[1, 0, 0]] * 3] * 2, BLACK, MATTE)


def body(q, glass):
    """Left half of crew cabin and compartments"""
    m = Mesh(); d = (.12, .3, .8)[q]; dark = dict(col=DARK, kind=MATTE); pane = dict(col=DARK, kind=GLOSS); yel = dict(col=YEL, kind=GLOSS); wht = dict(col=WHT, kind=GLOSS); alu = dict(col=ALU, kind=METAL)
    doors = [(-1.22, -.03, 1.12), (-2.53, -1.28, 1.35), (-3.62, -2.60, 1.12)]; top = 2.79
    # crew cabin: door with a tall dark pane, a narrow one in front of it, tread over the lower flap
    W = [rect(S, 1.62, .08, 1.38, 1.45, **yel), rect(S, 1.32, .05, 1.03, 1.13, depth=.05 if q < 2 else 0, rim=DARK, **alu), rect(S, 1.22, .07, .59, .66, **yel), poly((1.23, 1.72), (.35, 1.72), (.35, 2.90), (1.23, 2.90), r=.02, **pane), poly((1.44, 1.72), (1.29, 1.72), (1.29, 2.90), (1.62, 2.90), (1.62, 2.0), r=.02, **pane)]
    see = [poly((1.185, 1.82), (.395, 1.82), (.395, 2.82), (1.185, 2.82), r=.03, **(dict(hole=True, lip=.03, rim=BLACK, rimkind=MATTE, tag="glass") if q == 0 else dict(col=(.02, .024, .028), kind=GLASS))), poly((1.415, 1.80), (1.33, 1.80), (1.33, 2.80), (1.585, 2.80), (1.585, 2.04), r=.03, **(dict(hole=True, lip=.03, rim=BLACK, rimkind=MATTE, tag="glass") if q == 0 else dict(col=(.02, .024, .028), kind=GLASS)))]
    W += see + [rect(S, .06, .01, .4, 2.95, **alu), rect(S, .04, -3.74, 2.97, 3.2, **alu), rect(R, 1.21, -.1, 2.97, 3.2, **alu), rect(S, 1.24, .33, 2.95, 3.2, **alu), rect(S, -3.42, -2.80, 2.85, 2.91, **yel), rect(S, -.98, -.02, 2.85, 2.91, **yel), rect(S, -3.65, -3.70, 1.0, 2.0, **yel), rect(S, -3.65, -3.70, 2.45, 2.93, **yel),
         rect(S, -1.265, -2.56, .4, 1.315, **wht), rect(S, -1.285, -2.54, 1.24, 1.30, **yel), rect(S, 0, -1.24, .56, .63, **yel), rect(S, -2.59, -3.63, .56, .63, **yel)]
    for a, b, y in doors: W += [rect(S, b + .03, a - .03, y - .03, top + .03, **alu), rect(S, b, a, y, top, depth=.03 if q < 2 else 0, rim=STEEL, rimkind=METAL, **dark)]
    if q == 0:
        line = lambda *p: Region(stroke(dense([S(*v) for v in p], .3, False), .008), **dark)
        W += [line((0, 1.065), (-1.25, 1.065)), line((-2.575, 1.065), (-3.68, 1.065)), line((-1.255, .5), (-1.255, 1.3)), line((-2.57, .5), (-2.57, 1.3)), line((.31, 1.14), (.31, 2.93)), line((1.26, 1.14), (1.26, 2.93)), line((.31, 2.93), (1.63, 2.93))]
    W += [rect(R, 1.21, -.1, .4, 1.04, **dark)]
    # rear: shutter between two fields of slanting stripes
    W += [rect(R, 1.20, -.1, 2.865, 2.92, **yel), rect(R, 1.20, 1.14, 1.10, 2.865, **yel), rect(R, 1.14, .80, 1.10, 2.865, **yel)]
    W += [Region([p], col=WHITE, kind=PAINT) for i in range(-3, 9) for p in [level([R(.80, 1.10 + i * .32 + .30), R(1.14, 1.10 + i * .32), R(1.14, 1.10 + i * .32 + .16), R(.80, 1.10 + i * .32 + .46)], 1.10, 2.865)] if len(p) > 2]
    W += [rect(R, .74, -.1, 1.06, 2.76, **alu), rect(R, .64, -.1, 1.14, 2.73, depth=.03 if q < 2 else 0, rim=STEEL, rimkind=METAL, **dark)]
    W += [Region([[S(*v) for v in OPEN]], hole=True, lip=.05 if q < 2 else 0, rim=PLASTIC, rimkind=MATTE), Region([[S(*v) for v in ((1.26, .3), (1.29, .8), (1.38, 1.04), (1.48, 1.11), (1.7, 1.32), (1.9, 1.33), (1.9, .3))]], hole=True)]
    us = np.concatenate([np.linspace(0, LS, (16, 6, 4)[q]), LS + LA * np.linspace(0, 1, (5, 3, 2)[q])[1:], np.linspace(LS + LA, LEN, (5, 3, 2)[q])[1:]]); vs = np.concatenate([np.linspace(Y0, Y1 - RT, (22, 9, 3)[q]), Y1 - RT + RT * np.linspace(0, 1, (4, 2, 2)[q])[1:]])
    skin(m, shell, np.array([[0, Y0], [LEN, Y0], [LEN, Y1], [0, Y1]]), us, vs, W, d=d)
    for a, b, y in doors: shutter(m, (X - (.02 if q < 2 else -.002), y, a), (0, 0, 1), (1, 0, 0), b - a, top - y, q)
    m.add([[[0, 1.32, Z0], [X, 1.32, Z0], [X - RT, Y1, Z0]], [[0, 1.32, Z0], [X - RT, Y1, Z0], [0, Y1, Z0]]], [[[0, 0, 1]] * 3] * 2, WHITE, PAINT)
    x = X - RT; m.add([[[0, Y1, Z0], [x, Y1, Z0], [x, Y1, Z1 + RT]], [[0, Y1, Z0], [x, Y1, Z1 + RT], [0, Y1, Z1 + RT]]], [[[0, 1, 0]] * 3] * 2, STEEL, METAL)
    if q == 0:  # panes and the inside of the crew cabin, its seats are in cars.py
        dom = np.array([S(1.63, 1.1), S(.08, 1.1), S(.08, 2.96), S(1.63, 2.96)]); skin(glass, shell, dom, [1.], [2.], see, only="glass", offset=-.004, d=d, col=(.02, .024, .028), kind=GLASS)
        skin(m, shell, dom, [1.], [2.], [Region(v.polys, hole=True) for v in see], inward=True, offset=-.036, d=d, col=TRIM, kind=MATTE); w = X - .035
        for c, a, e, n, t in (((0, 1.12, .08), (w, 0, 0), (0, 0, 1.55), (0, 1, 0), TRIM), ((0, 2.96, .08), (w, 0, 0), (0, 0, 1.55), (0, -1, 0), (.2, .2, .2)), ((0, 1.12, .08), (w, 0, 0), (0, 1.84, 0), (0, 0, 1), (.2, .2, .2)), ((0, 1.12, 1.63), (w, 0, 0), (0, 1.84, 0), (0, 0, -1), (.2, .2, .2))):
            c, a, e = (np.array(v, float) for v in (c, a, e)); T = np.array([[c, c + a, c + a + e], [c, c + a + e, c + e]]); T = T if np.cross(a, e) @ n > 0 else T[:, ::-1]; m.add(T, np.tile(np.array(n, float), (2, 3, 1)), t, MATTE)
        for z in (.29, 1.26): tube(m, [(1.17, 1.3, z), (1.13, 1.36, z), (1.13, 2.6, z), (1.17, 2.66, z)], .016, YEL, GLOSS, 8)
    # below: floor and wheel arches
    low = lambda a, b, x: m.add([[[0, Y0, a], [x, Y0, b], [x, Y0, a]], [[0, Y0, a], [0, Y0, b], [x, Y0, b]]], [[[0, -1, 0]] * 3] * 2, BLACK, MATTE)
    low(1.28, OPEN[-1][0], X - .02); low(OPEN[-1][0], OPEN[0][0], .6); low(OPEN[0][0], Z1, X - .02); arch(m, OPEN, .6, X - .03); arch(m, WING[1], .6, 1.14)
    prism(m, WING[0] + WING[1], 1.10, 1.262, WHT, GLOSS, bevel=.012 if q == 0 else 0)
    return m


def more(b, o, g, q):
    """Everything that is not the cab, left and right"""
    fine = q == 0; bev = lambda r: r if fine else 0; gl = Mesh(); h = Mesh().join(body(q, gl)); g.join(gl.mirrored()); n = (10, 6, 4)[q]
    # half that is mirrored: chassis, lamps, steps, mirrors
    box(h, (.42, .62, -.2), (.10, .26, 5.9), DARK, MATTE, bev(.01), 1); box(h, (.60, .44, Z1 + .06), (1.10, .20, .16), DARK, MATTE, bev(.02), 1); box(h, (.62, .93, Z1 - .008), (1.22, .20, .03), DARK, MATTE, bev(.01), 1)
    box(h, (1.11, .60, Z1 - .05), (.17, .20, .10), DARK, MATTE, bev(.02), 1); box(h, (1.11, .60, Z1 - .104), (.14, .16, .02), RED, TAIL, bev(.006), 1)
    if q < 2: box(h, (.99, .74, Z1 - .02), (.09, .09, .05), RED, TAIL, bev(.02), 1); box(h, (1.11, .54, Z1 - .110), (.13, .04, .02), (.8, .3, .03), TAIL, bev(.005), 1)
    box(h, (1.205, 3.02, -1.84), (.115, .11, 3.74), ALU, METAL, bev(.03), 2); box(h, (1.19, 3.01, .79), (.15, .12, .92), ALU, METAL, bev(.02), 1)
    if q < 2:
        for y, k in ((2.46, .42), (2.11, .19)): box(h, (1.40, y, 3.08), (.21, k, .12), DARK, GLOSS, bev(.045), 3); box(h, (1.40, y, 3.018), (.17, k - .06, .012), (.6, .63, .66), METAL, bev(.004), 1)
        tube(h, [(1.06, 1.97, 3.03), (1.22, 1.93, 3.08), (1.27, 2.0, 3.09), (1.27, 2.60, 3.09), (1.20, 2.70, 3.04), (.98, 2.70, 2.90)], .017, DARK, GLOSS, n)
        for y in (2.46, 2.11): tube(h, [(1.27, y, 3.09), (1.36, y, 3.09)], .014, DARK, GLOSS, n)
        for z, y in ((1.17, .86), (-1.31, .92), (-2.51, .92), (-3.5, .84)): box(h, (X + .004, y, z), (.012, .08, .03), (.8, .3, .02), TAIL, bev(.004), 1)
        box(h, (1.264, 1.42, 2.22), (.012, .05, .07), (.8, .3, .02), TAIL, bev(.004), 1)
        # two steps to the cab, between wing and bumper
        for y, x in ((.94, 1.09), (.55, 1.12)): box(h, (x, y, 2.79), (.24, .03, .36), STEEL, METAL, bev(.006), 1)
        for z in (2.65, 2.93): box(h, (1.10, .74, z), (.12, .38, .025), DARK, MATTE, 0)
        for z in (-2.52, 1.20): box(h, (.95, .42, z), (.5, .44, .02), RUBBER, MATTE, 0)
    if fine:
        box(h, (1.158, 1.715, 2.10), (.02, .035, .17), DARK, GLOSS, .008); box(h, (1.172, 1.718, 2.10), (.02, .022, .15), PLASTIC, GLOSS, .006)
        box(h, (1.258, 1.58, .43), (.03, .16, .07), DARK, GLOSS, .014)
        for z, y in ((-.55, 1.09), (-1.05, 1.09)): lathe(h, [(0, .012, ALU, METAL), (.006, .012, ALU, METAL), (.006, .001, ALU, METAL)], 10, (X, .98, z))
    o.join(h.mirrored())
    for z in (FX, AX): tube(o, [(-.95, WR, z), (.95, WR, z)], .07, DARK, MATTE, n)
    if q < 2: lathe(o, [(-.2, .001, DARK, MATTE), (-.16, .16, DARK, MATTE), (.16, .16, DARK, MATTE), (.2, .001, DARK, MATTE)], 14, (0, WR, AX)); box(o, (-.78, .42, -.35), (.5, .28, .9), DARK, MATTE, bev(.05), 1); tube(o, [(.78, .42, .3), (.78, .42, -.6)], .14, STEEL, METAL, n * 2)
    # front: wipers, eyes for towing, mirror over the windscreen
    if q < 2:
        for x in (-.75, .05): tube(o, [(x + .70, 1.945, 3.235), (x + .42, 1.965, 3.235), (x + .15, 2.025, 3.225)], .010, DARK, MATTE, 6); tube(o, [(x - .10, 2.06, 3.215), (x + .55, 1.98, 3.23)], .008, DARK, MATTE, 6)
        for x in (-.52, .52): tube(o, [(x, .72, 3.20), (x, .60, 3.22), (x, .60, 3.27), (x, .67, 3.27)], .014, STEEL, METAL, n)
        tube(o, [(-.80, 2.80, 2.85), (-.88, 2.86, 3.02), (-.88, 2.80, 3.20)], .018, DARK, GLOSS, n); cushion(o, (-.86, 2.72, 3.22), (.24, .20, .13), DARK, (.5, 0, 0), GLOSS)
    # roof of the cab: board with two pairs of lamps (the blue lights on it are made in fire.js), wind deflector up to the crew cabin
    box(o, (0, 2.925, 2.71), (1.70, .035, .26), DARK, GLOSS, bev(.015), 2); [box(o, (x, 2.87, 2.69), (.06, .12, .10), DARK, MATTE, 0) for x in (-.7, .7)]
    for k in (-1, 1): lathe(o, [(0, .001, DARK, GLOSS), (0, .085, DARK, GLOSS), (.03, .08, DARK, GLOSS), (.03, .001, DARK, GLOSS)], (20, 10, 6)[q], (k * .72, 2.94, 2.71), (0, 0, math.pi / 2))
    if q < 2:
        for x in (-.40, -.29, .29, .40): lathe(o, [(-.05, .001, DARK, GLOSS), (-.04, .035, DARK, GLOSS), (0, .05, DARK, GLOSS), (0, .042, (.85, .87, .9), METAL), (.004, .001, (.85, .87, .9), METAL)], (16, 8, 6)[q], (x, 3.01, 2.79), (0, -math.pi / 2, 0)); box(o, (x, 2.96, 2.76), (.02, .06, .02), DARK, MATTE, 0)
    box(o, (0, 2.91, 1.95), (2.06, .26, .62), WHITE, PAINT, bev(.035), 3, taper=lambda x, y, z: (x * (1 - .07 * (y + 1) / 2 * (z + 1) / 2 - .03 * (y + 1) / 2), y - (.40 * (z + 1) / 2 if y > 0 else 0), z * (1 - .22 * (y + 1) / 2) if z > 0 else z))
    # roof: chest on the left, long ladder in two parts on the right
    box(o, (.63, 3.21, -2.25), (.70, .36, 2.4), ALU, METAL, bev(.02), 2)
    if fine:
        for z in (-3.1, -2.25, -1.4): box(o, (.272, 3.28, z), (.02, .07, .06), DARK, GLOSS, .005, 1)
        box(o, (.63, 3.34, -2.25), (.72, .012, 2.42), STEEL, METAL, .004, 1)
    for y, z, w in ((3.17, -.98, .42), (3.26, -.88, .34)):
        for k in (-1, 1): box(o, (-.72 + k * w / 2, y, z), (.032, .07, 5.0), ALU, METAL, bev(.008), 1)
        if q < 2:
            for i in range(17 if fine else 9): t = z - 2.3 + i * (.28 if fine else .56); tube(o, [(-.72 - w / 2, y, t), (-.72 + w / 2, y, t)], .014, STEEL, METAL, n)
    if q < 2:
        for z in (1.0, -1.2, -3.2): box(o, (-.72, 3.08, z), (.62, .10, .06), DARK, MATTE, bev(.01), 1)
    box(o, (.33, 3.04, Z1 - .04), (.15, .26, .08), DARK, GLOSS, bev(.02), 2)  # foot of the rear blue light
    # rear: ladder to the roof, number plate on it, coupling
    for x in (-1.13, -.83): tube(o, [(x, .62, Z1 - .10), (x, 3.06, Z1 - .10), (x, 3.26, Z1 - .04), (x, 3.26, Z1 + .20), (x, 3.03, Z1 + .28)] if q < 2 else [(x, .62, Z1 - .10), (x, 3.3, Z1 - .10)], .02, ALU, METAL, n)
    if q < 2:
        for i in range(9): box(o, (-.98, .70 + i * .29, Z1 - .10), (.29, .03, .05), ALU, METAL, bev(.006), 1)
        for y in (1.45, 2.42): box(o, (-.98, y, Z1 - .05), (.42, .06, .09), DARK, MATTE, bev(.01), 1)
        box(o, (0, .52, Z1 - .06), (.16, .14, .12), DARK, MATTE, bev(.02), 1); lathe(o, [(-.09, .022, STEEL, METAL), (.09, .022, STEEL, METAL)], 10, (0, .52, Z1 - .15), (0, 0, math.pi / 2))
        for x in (-.42, .42): tube(o, [(x - .04, .84, Z1 - .03), (x - .04, .76, Z1 - .07), (x + .04, .76, Z1 - .07), (x + .04, .84, Z1 - .03)], .014, STEEL, METAL, n)
    plate(o, (-.96, 1.47, Z1 - .135), -1, q)
    shutter(o, (-.64, 1.14, Z1 + (.02 if q < 2 else -.002)), (1, 0, 0), (0, 0, -1), 1.28, 1.59, q)
    # lettering
    cab = lambda q_: b.wall(q_)
    def side(k, z, y):
        def place(a, c):
            uv = np.array([b.at("S", z - i * k, y + j) for i, j in zip(a, c)]); e = 1e-3; p, n = cab(uv), np.cross(cab(uv + [e, 0]) - cab(uv - [e, 0]), cab(uv + [0, e]) - cab(uv - [0, e])); return p * [k, 1, 1], n / np.linalg.norm(n, axis=1)[:, None] * [k, 1, 1]
        return place
    for k in (1, -1):
        letters(o, "FEUERWEHR  112", .185, on(shell, k, Z0 + 1.89, 2.88, 1), GOLD, q, 1.70)
        if q == 2: continue
        for t, s, z, y, w in (("Katastrophenschutz", .10, .84, 1.64, .70), ("Land Hessen", .10, .84, 1.535, 0)): letters(o, t, s, on(shell, k, Z0 - z, y, 1), WHT, q, w)
        if fine:
            for t, s, z, y in (("Freiwillige Feuerwehr", .062, 2.60, 1.80), ("Glashütten", .062, 2.60, 1.735), ("Ortsteil Oberems", .062, 2.60, 1.535)): letters(o, t, s, side(k, z, y), WHT, q)
    v = b.at("F", 0, 1.712)[1]
    def front(a, c):
        s = np.where(a < 0, -1, 1)[:, None]; w = np.stack([np.array([b.uF(abs(x)) for x in a]), v + c * b.s["h"] / float(b.yt(3.) - b.yb(3.))], 1); e = 1e-3
        n_ = np.cross(cab(w + [e, 0]) - cab(w), cab(w + [0, e]) - cab(w - [0, e])); n_ /= np.linalg.norm(n_, axis=1)[:, None]; m = np.concatenate([s, s * 0 + 1, s * 0 + 1], 1); return cab(w) * m, n_ * m
    letters(o, "FEUERWEHR", .24, front, (.80, .66, .03), q, 1.34)
