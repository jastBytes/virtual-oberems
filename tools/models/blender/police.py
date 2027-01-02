"""Livery, light bar and the rest that makes a police car of Hesse out of an estate and a van (POL and POLVAN in cars.py).
Stripes and lettering were measured in two photos from Wikimedia Commons, see README.md. Left out: coat of arms, makers' names and number plates"""
import bpy
import numpy as np
from shape import *

NEON, BLUE, SQ, MIX, SILVER, DARK, LENS, GREY = (.50, .68, .012), (.004, .060, .28), (.56, .60, .64), (.20, .26, .36), (.50, .52, .54), (.012, .012, .013), (.02, .16, .55), (.62, .65, .68)
S, R = (lambda *a: ("S", *a)), (lambda *a: ("R", *a))


def zone(*p, col=BLUE, **k): return dict(at=p, r=0, col=col, kind=GLOSS, **k)


def band(z0, z1, lo, hi, col, n=10, **k):
    """Stripe along the side between two lines y(z)"""
    z = np.linspace(z0, z1, n); return zone(*[S(v, lo(v)) for v in z], *[S(v, hi(v)) for v in z[::-1]], col=col, **k)


def squares(z0, z1, y, h=.045, p=.137):
    """Row of reflecting squares: one plain strip from further away, single ones close up"""
    n = round((z0 - z1) / p); p = (z0 - z1) / n
    return [band(z0, z1, y, lambda z: y(z) + h, MIX), band(z0, z1, y, lambda z: y(z) + h, BLUE, lod=0)] + [band(z0 - i * p, z0 - i * p - p * .84, y, lambda z: y(z) + h, SQ, 2, lod=0) for i in range(n)]


def row(x0, x1, y, h=.04, n=3):
    """The same on the rear, from x0 to x1, left and right"""
    p = (x1 - x0) / n; r = lambda a, b: [R(a, y), R(b, y), R(b, y + h), R(a, y + h)]
    return [zone(*r(x0 + i * p, x0 + (i + .84) * p), col=SQ, lod=1) for i in range(n)]


def write(o, q, text, h, wide, place, col=GREY):
    """Lettering as thin faces on the paint: h = height of the capitals, wide = length. place(a, b) -> points and normals, a = to the right, b = up, from the middle"""
    c = bpy.data.curves.new("t", "FONT"); c.body, c.align_x, c.resolution_u, c.offset = text, "CENTER", 2 - q, .018
    ob = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(ob); m = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); m.calc_loop_triangles()
    v = np.array([p.co[:2] for p in m.vertices]); t = np.array([p.vertices[:] for p in m.loop_triangles]); bpy.data.objects.remove(ob); bpy.data.curves.remove(c)
    while q == 0:  # short edges, so that the letters follow the skin
        a, c_, d = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; L = np.stack([np.linalg.norm(x - y, axis=1) for x, y in ((a, c_), (c_, d), (d, a))], 1); big = L.max(1) * h / .7 > .045
        if not big.any(): break
        n = len(v); i = L[big].argmax(1); T = t[big]; r = np.arange(len(T)); p, e, w = T[r, i], T[r, (i + 1) % 3], T[r, (i + 2) % 3]
        v = np.concatenate([v, (v[p] + v[e]) / 2]); t = np.concatenate([t[~big], np.stack([p, n + r, w], 1), np.stack([n + r, e, w], 1)])
    v[:, 0] = (v[:, 0] - (v[:, 0].max() + v[:, 0].min()) / 2) * wide / np.ptp(v[:, 0]); v[:, 1] = (v[:, 1] - (v[:, 1].max() + v[:, 1].min()) / 2) * h / np.ptp(v[:, 1])
    P, N = place(v[:, 0], v[:, 1]); T, M = (P + N * .004)[t], N[t]; bad = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * M[:, 0]).sum(1) < 0; T[bad], M[bad] = T[bad][:, ::-1], M[bad][:, ::-1]; o.add(T, M, col, GLOSS)


def skinned(f, uv, flip):
    e = 1e-3; p, n = f(uv), np.cross(f(uv + [e, 0]) - f(uv - [e, 0]), f(uv + [0, e]) - f(uv - [0, e])); return p * flip, n / np.linalg.norm(n, axis=1)[:, None] * flip


def side(b, k, z, y, drop=.035):
    """On the left (k = 1) or the right side; the front is on the left of the left side. Like the stripes it drops towards the front"""
    return lambda a, c: skinned(b.wall, np.array([b.at("S", z - i * k, y + j + drop * i * k) for i, j in zip(a, c)]), np.array([[k, 1, 1]]))


def rear(b, x, y):
    """On the rear, x = middle of the text, seen from behind the left side of the car is on the left"""
    k = 1 if x > 0 else -1; return lambda a, c: skinned(b.wall, np.array([b.at("R", abs(x - i), y + j) for i, j in zip(a, c)]), np.array([[k, 1, 1]]))


def bonnet(b, z, slope=.35):
    """On the bonnet, upright for somebody in front of the car"""
    def place(a, c):
        f = lambda q: b.deck(q); q = np.stack([a, z - c], 1); e = 1e-3; n = np.cross(f(q + [0, e]) - f(q - [0, e]), f(q + [e, 0]) - f(q - [e, 0])); return f(q), n / np.linalg.norm(n, axis=1)[:, None]
    return place


def bar(o, w, y, z, q):
    """Light bar across the roof: feet, silver middle with a display at the rear, blue ends. What flashes and what the display says is made in the game (block.js)"""
    r = .02 if q == 0 else 0; m = w * .29
    for k in (-1, 1): box(o, (k * w * .36, y - .035, z), (.10, .07, .14), DARK, MATTE, r / 2, 1)
    box(o, (0, y + .012, z), (w * .97, .024, .26), DARK, MATTE, r / 2, 1)
    box(o, (0, y + .062, z), (2 * m, .085, .27), SILVER, GLOSS, r, 2); box(o, (0, y + .062, z - .134), (2 * m - .03, .072, .012), DARK, GLOSS, 0)
    for k in (-1, 1): box(o, (k * (m + w / 2) / 2, y + .060, z), (w / 2 - m, .08, .27), LENS, GLOSS, r, 2, taper=lambda x, v, d, k=k: (x, v, d * (1 - .30 * max(0, x * k))))


def pol_more(b, o, g, q):
    s = b.s["bar"]; bar(o, *s, q)
    if q == 2: return
    for k in (-1, 1):  # rails on the roof, as on most estates
        tube(o, [(k * .56, 1.44, .02), (k * .575, 1.50, -.18), (k * .575, 1.505, -1.3), (k * .54, 1.44, -1.72)], .013, DARK, GLOSS, 8 if q == 0 else 4)
        write(o, q, "POLIZEI", .135, .69, side(b, k, .335, .655)); write(o, q, "Notruf 110", .075, .48, side(b, k, -2.0, .80))
    write(o, q, "POLIZEI", .042, .19, rear(b, .44, .735)); write(o, q, "Notruf 110", .042, .23, rear(b, -.43, .735)); write(o, q, "POLIZEI", .12, .62, bonnet(b, 1.62))
    box(o, (0, 1.535, -1.55), (.05, .07, .14), DARK, GLOSS, .015, 1)  # aerial


def polvan_more(b, o, g, q):
    s = b.s["bar"]; bar(o, *s, q)
    if q == 0: box(o, (0, 1.10, .16), (1.50, 1.36, .04), (.30, .31, .32), MATTE, .01)  # wall behind the seats
    if q == 2: return
    for k in (-1, 1): write(o, q, "POLIZEI", .14, .69, side(b, k, -.40, .955)); write(o, q, "Notruf 110", .08, .43, side(b, k, -1.64, .985))
    write(o, q, "POLIZEI", .05, .25, rear(b, .24, 1.10)); write(o, q, "Notruf 110", .05, .25, rear(b, -.24, 1.10)); write(o, q, "POLIZEI", .12, .66, bonnet(b, 2.14))
    box(o, (0, 1.868, -2.47), (.36, .03, .03), (.42, .008, .01), TAIL, .005, 1, rot=(.3, 0, 0))  # third brake light
