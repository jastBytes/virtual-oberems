#!/usr/bin/env python3
"""Animals -> game/animals.bin: vertex colours, no pictures. Sources and licences are in README.md and CREDITS.md.
python3 animals.py <folder with fox.glb crow.glb sparrow.glb stork.glb eagle.glb chipmunk.glb> <out file>      needs: pip install numpy scipy pillow meshoptimizer

Birds have the length 1, look to +z and stand on y = 0. Tag of a vertex: 0 body, 1 wing (spread out, folded by the shader), 2 legs. For squirrel, brush (its tail) and fox: length of the fur in 0.2 mm.
Same file layout as people.bin: uint32 length of the JSON head, the head, then the arrays."""
import ctypes, json, pathlib, struct, sys
import numpy as np
import meshoptimizer as mo
from scipy.spatial import cKDTree
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from glb import Glb, look

SRC, OUT = map(pathlib.Path, sys.argv[1:3])
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, k: a + (b - a) * np.asarray(k)[..., None]
lum = lambda c: c @ [.3, .59, .11]


def rot(a):  # around x: positive = nose up
    c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])


def noise(p, f, seed=1):
    """Smooth noise 0..1"""
    q = p * f; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); o = 0
    for c in np.ndindex(2, 2, 2):
        k = i + c; h = np.sin(k @ [127.1, 311.7, 74.7] + seed * 17.3) * 43758.5453; o = o + (h - np.floor(h)) * np.prod(np.where(c, t, 1 - t), axis=1)
    return o


def weld(v, c, eps):
    """Corners (n, 3, 3) with colours -> points, colours, triangles"""
    k = np.round(v.reshape(-1, 3) / eps).astype(np.int64); _, inv, n = np.unique(k, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    P = np.stack([np.bincount(inv, v.reshape(-1, 3)[:, i]) for i in range(3)], 1) / n[:, None]; C = np.stack([np.bincount(inv, c.reshape(-1, 3)[:, i]) for i in range(3)], 1) / n[:, None]; F = inv.reshape(-1, 3)
    return P, C, F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]


def used(P, C, F):
    u, i = np.unique(F, return_inverse=True); return P[u], C[u], i.reshape(-1, 3)


def normals(P, F):
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.stack([np.bincount(F.ravel(), np.repeat(n[:, i], 3), len(P)) for i in range(3)], 1); return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def thin(P, C, F, tris, col=.4, err=1e-1, near=6):
    """Fewer triangles; every point left gets the mean colour of the points around it"""
    if len(F) <= tris: return P, C, F
    s = ctypes.c_size_t; d = np.zeros(F.size, np.uint32)  # the binding declares no C types, so they are given here
    n = mo.simplify_with_attributes(d, F.astype(np.uint32).ravel(), P.astype(np.float32), C.astype(np.float32), np.full(3, col, np.float32), index_count=s(F.size), vertex_count=s(len(P)), vertex_positions_stride=s(12), vertex_attributes_stride=s(12), attribute_count=s(3), target_index_count=s(tris * 3), target_error=ctypes.c_float(err), options=ctypes.c_uint(0))
    Q, D, G = used(P, C, d[:n].astype(int).reshape(-1, 3)); return Q, C[cKDTree(P).query(Q, near)[1]].mean(1), G


def join(*parts):
    P, C, F, T, o = [], [], [], [], 0
    for (p, c, f), t in parts: P.append(p); C.append(c); F.append(f + o); T.append(np.full(len(p), t) if np.isscalar(t) else t); o += len(p)
    return np.concatenate(P), np.concatenate(C), np.concatenate(F), np.concatenate(T)


def load(name, keep=lambda n, m: True):
    V, C = [], []
    for n, m, v, uv, im in Glb(SRC / (name + ".glb")).parts():
        if keep(n, m): V.append(v); C.append(look(im, uv)[..., :3])
    return np.concatenate(V), np.concatenate(C)


def pieces(P, F):
    """Number of the connected piece for each triangle"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([F[:, :2], F[:, 1:]]); return connected_components(coo_matrix((np.ones(len(e)), e.T), (len(P), len(P))))[1][F[:, 0]]


# ---- wings of the stork, stretched for every bird: x 0..1 from the shoulder to the tip, z 0 = front edge at the shoulder
v, c = load("stork", lambda n, m: n == "Object_12"); v = np.stack([v[..., 0] + 1.107, v[..., 1], -v[..., 2] - .1], -1) / 2.085
WP, WC, WF = weld(v, c, 1e-4); WP[:, 1] = WP[:, 1] - np.interp(WP[:, 0], *(lambda b: (b, [np.median(WP[abs(WP[:, 0] - x) < .08, 1]) for x in b]))(np.linspace(0, 1, 14)))
if (np.cross(WP[WF[:, 1]] - WP[WF[:, 0]], WP[WF[:, 2]] - WP[WF[:, 0]])[:, 1] * (WP[WF, 1].mean(1) - np.median(WP[:, 1]))).sum() < 0: WF = WF[:, ::-1]

# skin between the feathers, so that only their ends stand apart
ang = lambda P: np.arctan2(P[:, 2] + .12, P[:, 0] - .45); rad = lambda P: np.hypot(P[:, 2] + .12, P[:, 0] - .45); TH = np.linspace(-np.pi, np.pi, 49)[:-1]; arm = step(.3, .7, lum(WC)); fp, fc = [], []; near = lambda a, th: abs((a - th + np.pi) % (2 * np.pi) - np.pi)
for th in TH:
    k = near(ang(WP), th) < .1; far = np.argmax(np.where(k, rad(WP), 0)); u = WP[far, 0]; R_ = rad(WP)[far] * (.98 if arm[far] > .5 else .92 if u < .5 else .92 - .3 * step(.5, .9, u))
    for g_ in (.25, .5, .75, 1): fp.append([.45 + np.cos(th) * R_ * g_, 0, -.12 + np.sin(th) * R_ * g_])
fp = np.array(fp); fc = WC[cKDTree(WP[:, [0, 2]]).query(fp[:, [0, 2]], 3)[1]].mean(1); ff = [q for i in range(48) for j in range(3) for a, b in [(i * 4 + j, (i + 1) % 48 * 4 + j)] for q in ([a, a + 1, b + 1], [a, b + 1, b])] + [[i * 4, (i + 1) % 48 * 4, 0] for i in range(1, 47)]; ff = np.array(ff)
if normals(fp, ff)[:, 1].sum() > 0: ff = ff[:, ::-1]
# the same wing with few triangles, for phones
lp, lf, RIM = [[.45, 0, -.12]], [], 32
for i in range(RIM):
    th = i / RIM * 2 * np.pi; k = near(ang(WP), th) < .045; R_ = max(rad(WP)[k].max(initial=0), np.interp(th, np.append(TH, np.pi) % (2 * np.pi), np.append(rad(fp[3::4]), rad(fp[3:4])), period=2 * np.pi)); a, b = 1 + i * 2, 1 + (i + 1) % RIM * 2; lf += [[0, b, a], [a, b, a + 1], [b, b + 1, a + 1]]
    lp += [[.45 + np.cos(th) * R_ * g_, 0, -.12 + np.sin(th) * R_ * g_] for g_ in (.62, 1)]
lp, lf = np.array(lp), np.array(lf); lc = WC[cKDTree(WP[:, [0, 2]]).query(lp[:, [0, 2]], 3)[1]].mean(1); lf = lf if normals(lp, lf)[:, 1].sum() > 0 else lf[:, ::-1]; LOW = np.concatenate([lp + [0, .001, 0], lp - [0, .001, 0]]), np.concatenate([lc, lc]), np.concatenate([lf, lf[:, ::-1] + len(lp)])
o = len(WP); WP = np.concatenate([WP, fp + [0, .001, 0], fp - [0, .001, 0]]); WC = np.concatenate([WC, fc, fc]); WF = np.concatenate([WF, ff[:, ::-1] + o, ff + o + len(fp)])


small = False
def wings(paint, x0, y, z, span, chord, tris, sweep=0):
    """paint(u along the wing, w 1 = small feathers near the arm, 0 = long ones, d distance from the front edge, up)"""
    if small: P, C, F = [a.copy() for a in LOW]
    else: P, C, F = WP.copy(), WC.copy(), WF
    w = step(.3, .7, lum(C)); front = np.array([WP[abs(WP[:, 0] - x) < .07, 2].max() for x in P[:, 0]]); d = front - P[:, 2]
    top = paint(P[:, 0], w, d, True, P); low = paint(P[:, 0], w, d, False, P); N = normals(P, F); C = mix(low, top, step(-.2, .2, N[:, 1])); P, C, F = thin(P, C, F, tris + 200, .25, near=2)
    Q = np.stack([x0 + P[:, 0] * (span - x0), y + P[:, 1] * .35 * span, z + P[:, 2] * span * chord - sweep * P[:, 0] ** 2], 1); M = Q * [-1, 1, 1]; return [((Q, C, F), 1), ((M, C, F[:, ::-1]), 1)]


def tail(paint, y, z, long, wide, fork=0, n=7, w=.04, up=.0):
    """A fan of n feathers; fork > 0: the outer ones are longer"""
    P, C, F = [], [], []
    for s in range(n):
        k = s / (n - 1) * 2 - 1; a = k * wide; L = long * (1 + fork * (abs(k) - .5) * 2) * (1 - .06 * (1 - fork) * k * k); h = .003 * (1 - abs(k)) + up
        for side in (1, -1):
            o = len(P)
            for t, b in ((0, .55), (.45, .9), (.8, 1.1), (.96, .75), (1, .15)):
                for e in (-1, 1): r = L * t; x = e * w * b; P.append([np.sin(a) * r + np.cos(a) * x, y + h * t + side * .0015, z - np.cos(a) * r + np.sin(a) * x]); C.append(paint(t, k, side > 0))
            for i in range(0, 8, 2): f = [[o + i, o + i + 1, o + i + 3], [o + i, o + i + 3, o + i + 2]]; F += [q[::-1] for q in f] if side < 0 else f
    return (np.array(P), np.array(C), np.array(F)), 0


A = {}
# ---- crow: the body level, the legs as they stand
v, c = load("crow"); P, C, F = weld(v, c, 1e-4); P = (P + [0, .606, 0]) * .5
Q = P[F].mean(1); leg = (Q[:, 1] < .155) & (Q[:, 2] > -.02) & (Q[:, 2] < .26) & ((abs(Q[:, 0]) > .03) | (Q[:, 1] < .1))
LEG = thin(*used(P, C, F[leg]), 420); P = np.where(np.isin(np.arange(len(P)), F[leg])[:, None] & (P[:, 1:2] < .16), P * [1, .06, 1] + [0, .15, 0], P); body = P, C, F;  # in flight the legs lie at the belly
LEVEL = .42; AXIS = np.array([0, .25, 0])
B = (body[0] - AXIS) @ rot(-LEVEL).T + AXIS; crow = thin(B, body[1] * .9, body[2], 1500)
black = lambda u, w, d, up, P: mix(rgb("#1b1b20"), rgb("#101013"), noise(P, 30)) * (1.15 if up else .85)
A["crow"] = join((crow, 0), (LEG, 2), *wings(black, .07, .3, .2, 1.05, 1.15, 420))

# ---- woodpecker: the crow painted as a great spotted woodpecker, short tail, no legs (they are behind the body on the trunk)
P, C, F = thin(B, body[1], body[2], 2200); P = P.copy(); z, y, x = P[:, 2], P[:, 1], abs(P[:, 0]); N = normals(P, F); K = rgb("#17171a"); W = rgb("#e6e0d2")
under = step(.1, -.35, N[:, 1]); C = mix(np.tile(K, (len(P), 1)), rgb("#d9cdb8"), under * step(-.2, -.1, z)); C = mix(C, rgb("#c0281f"), under * step(-.02, -.1, z) * step(-.36, -.26, z))
C = mix(C, W, step(.03, .015, abs(x - .115)) * step(.02, .05, z) * step(.26, .22, z) * step(-.1, .2, N[:, 1])); C = mix(C, W, (np.sin(z * 95) > .35) * step(.06, .09, x) * step(-.32, -.26, z) * step(.02, -.02, z) * step(-.3, 0, N[:, 1]))
head = step(.28, .31, z); C = mix(C, W, head * step(.04, .055, x) * step(.41, .39, z) * step(.385, .365, y)); C = mix(C, rgb("#c0281f"), step(.315, .33, z) * step(.375, .36, z) * step(.5, .8, N[:, 1]) * step(.34, .36, y)); C = mix(C, rgb("#3a3a3c"), step(.415, .43, z)); P[:, 2] = np.where(z < -.15, -.15 + (z + .15) * .75, z)
A["pecker"] = join(((P, C, F), 0))

# ---- sparrow: museum specimen of a white-throated sparrow, coloured as a house sparrow. It lies level; the legs are those of the crow
v, c = load("sparrow"); P, C, F = weld(v, c, 1e-5); P = np.stack([P[:, 2] - .078, P[:, 1] - .0, -(P[:, 0] - .06)], 1); k = (P[:, 1] < .262) & (P[:, 2] < -.01) & (P[:, 2] > -.32) & ((P[:, 2] < -.06) | (P[:, 1] < .2)); P[k, 1] = .262 + (P[k, 1] - .262) * .1
P, C, F = thin(*used(P, C, F), 1900, .8); N = normals(P, F); s = lum(C); C = C * 1.35 + .03; yel = step(.06, .16, np.minimum(C[:, 0], C[:, 1]) - C[:, 2]) * step(.3, .36, P[:, 2]); C = mix(C, rgb("#6f6258"), yel)
C = mix(C, rgb("#8c7f70") * (.75 + .5 * noise(P, 40))[:, None], .75 * step(-.1, -.5, N[:, 1]) * step(.36, .3, P[:, 2])); C = mix(C, rgb("#2a221d"), .85 * step(.0, -.4, N[:, 1]) * step(.24, .3, P[:, 2]) * step(.42, .4, P[:, 2])); C = mix(C, rgb("#7a4527"), .55 * step(.2, .5, N[:, 1]) * step(.3, .1, P[:, 2]) * step(-.3, -.1, P[:, 2])); C = mix(C, rgb("#4a4038"), step(.445, .46, P[:, 2])); P[:, 1] -= .1
st = noise(P * [1, .5, .16], 42, 5); C = mix(C, rgb("#2e211a"), .75 * step(.5, .68, st) * step(.0, .5, N[:, 1]) * step(.3, .22, P[:, 2])); C = mix(C, np.repeat(lum(C)[:, None], 3, 1), .3)
lp, lc, lf = LEG; lp = lp * [.75, .95, .6] + [0, 0, -.03]
brown = lambda u, w, d, up, P: mix(mix(rgb("#5c4c40"), rgb("#7a4a2c"), w), rgb("#cbbba5"), .35 * step(.62, .9, noise(P, 26)) + (0 if up else .35)) * (.85 + .3 * noise(P, 60, 3))[:, None]
A["sparrow"] = join(((P, C, F), 0), ((lp, np.tile(rgb("#9a6f58"), (len(lp), 1)), lf), 2), *wings(brown, .07, .2, .17, .78, 1.2, 260))

# ---- crane: the stork without its bundle, stretched neck, grey
v, c = load("stork", lambda n, m: "pCube1" not in n and "Object" not in n); P, C, F = weld(v, c, 1e-4); P = P * [-1, 1, -1] + [-1.258, .1, 0]
k = pieces(P, F); big = np.array([np.isin(i, [t for t in np.unique(k) if (k == t).sum() > 60 and not (P[F[k == t], 2].min() > .95 and np.ptp(P[F[k == t], 2]) < .25)]) for i in k]); P, C, F = used(P, C, F[big])
z = P[:, 2]; P[:, 1] += .62 * np.maximum(z - 1.12, 0) + .22 * np.maximum(z - .75, 0) + .3 * np.maximum(-z - .7, 0); P[:, 0] *= .82; z = z.copy(); N = normals(P, F)
C = np.tile(rgb("#8f9397"), (len(P), 1)) * (.85 + .25 * noise(P, 9))[:, None]; C = mix(C, rgb("#26282b"), step(.72, .95, z)); C = mix(C, rgb("#d5d6d4"), step(.9, 1.05, z) * step(1.3, 1.22, z) * step(-.2, .2, N[:, 1])); C = mix(C, rgb("#8c8468"), step(1.27, 1.33, z)); C = mix(C, rgb("#3b3c3c"), step(-.78, -.86, z)); L = np.ptp(z); mid = (z.max() + z.min()) / 2
P = np.stack([P[:, 0] / L, P[:, 1] / L + .25, (z - .0) / L], 1); print("crane", L, mid)
grey = lambda u, w, d, up, P: mix(rgb("#232528"), rgb("#94989c") if up else rgb("#a7abae"), w) * (.9 + .2 * noise(P, 22))[:, None]
A["crane"] = join((thin(P, C, F, 1300), 0), *wings(grey, .03, .27, .1, .75, .92, 700))

# ---- buzzard and red kite: the eagle, smaller head, own tail
v, c = load("eagle", lambda n, m: n.startswith(("Cube.001", "Cube.002", "Sphere"))); P0, C0, F0 = weld(v, c, 1e-1); P0 = P0 / 1420; z = P0[:, 2]; P0[:, 2] = np.where(z > .17, .17 + (z - .17) * .62, z); P0[:, 1] = np.where(z > .17, P0[:, 1] * (1 - .12 * step(.17, .26, z)), P0[:, 1]); z = P0[:, 2]
P0 = P0 + [0, .25, .1]; P0[:, 0] *= 1.12
def hunter(body, wing, fan, span, chord):
    P, C, F = thin(P0, C0, F0, 1300); N = normals(P, F); C = body(P, N, C); return join(((P, C, F), 0), fan, *wings(wing, .075, .275, .23, span, chord, 700, .1))
def bz(P, N, C): z = P[:, 2]; n = noise(P, 38); c = mix(rgb("#4a3524"), rgb("#6d5038"), n); c = mix(c, mix(rgb("#c9b294"), rgb("#6d5038"), step(.35, .6, n)), step(0, -.5, N[:, 1]) * step(-.35, -.2, z)); return mix(c, rgb("#c9a53a"), step(.325, .335, z)) * np.where(z > .355, .35, 1)[:, None]
def kt(P, N, C): z = P[:, 2]; n = noise(P, 38); c = mix(rgb("#8a4322"), rgb("#54301d"), n * .8); c = mix(c, mix(rgb("#b9b3a8"), rgb("#6b625a"), n * .6), step(.19, .25, z)); return mix(c, rgb("#c9a53a"), step(.325, .335, z)) * np.where(z > .355, .35, 1)[:, None]
bars = lambda P, f: .5 + .5 * np.sin(P[:, 2] * f + P[:, 0] * 14)
def bw(u, w, d, up, P):
    if up: return mix(rgb("#3c2b1e"), rgb("#6a4d35"), w * .8 + .2 * noise(P, 25))
    c = mix(mix(rgb("#cfc4b0"), rgb("#a3957f"), .6 * bars(P, 90)), mix(rgb("#5d432d"), rgb("#a58a69"), noise(P, 30)), w); return mix(c, rgb("#2a1f17"), np.maximum(step(.84, .95, u), (1 - w) * step(.38, .46, d)))
def kw(u, w, d, up, P):
    if up: return mix(rgb("#2b2019"), mix(rgb("#8a5a36"), rgb("#b88a5a"), step(.12, .25, d)), w)
    c = mix(rgb("#5a4a3e"), mix(rgb("#7c3f22"), rgb("#4a2a1a"), noise(P, 30)), w); c = mix(c, rgb("#e2dccd"), (1 - w) * step(.55, .62, u) * step(.86, .78, u)); return mix(c, rgb("#1a1512"), step(.84, .92, u))
A["buzzard"] = hunter(bz, bw, tail(lambda t, k, up: mix(rgb("#7b6047"), rgb("#c0ae94"), 0 if up else .7) * (1 - .3 * (int(t * 5) % 2)) * (.45 if .8 < t < 1 else 1), .235, -.27, .3, .5, w=.036), 1.12, 1.12)
A["kite"] = hunter(kt, kw, tail(lambda t, k, up: mix(rgb("#a34f22"), rgb("#c98a5c"), 0 if up else .5) * (.6 if t > .9 else 1), .235, -.27, .4, .42, fork=.24, w=.036), 1.3, .92)

# ---- squirrel: museum specimen of an eastern chipmunk without its branch, red coat, own tail
v, c = load("chipmunk"); q = v.mean(1); h = np.array([-.77, 0, .64]); f = q @ h; keep = (q[:, 1] > 30) & (q[:, 0] > 0) | (q[:, 1] > 8.5) & (q[:, 0] > 55.5) & (q[:, 0] < 95) & (q[:, 1] > 8.5 + np.maximum(0, 62 - q[:, 0]) * 1.2) & (q[:, 2] > 2) & (q[:, 2] < 64)
P, C, F = weld(v[keep], c[keep], .25); k = pieces(P, F); P, C, F = used(P, C, F[k == np.bincount(k).argmax()]); print("squirrel cut", P.min(0), P.max(0))
P, C, F = thin(P, C, F, 3400, .3); r = np.array([.64, 0, .77]); o = np.array([78., 8.5, 30.]); P = np.stack([(P - o) @ -r * -1, P[:, 1] - 8.5, (P - o) @ h], 1) * .00195
if np.linalg.det(np.stack([r, [0, 1, 0], h])) < 0: P[:, 0] *= -1
N = normals(P, F); s = lum(C); print("squirrel", P.min(0), P.max(0), np.percentile(s, [5, 50, 95])); red = mix(rgb("#6e3114"), rgb("#b8622f"), step(.12, .42, s)); white = np.clip(rgb("#e9dfce") * (.62 + 1.1 * s[:, None]), 0, 1); y, z = P[:, 1], P[:, 2]
EYES, EARS = [[-.0025, .1537, .138], [-.0415, .158, .1425]], [[-.0397, .1768, .1041], [-.0135, .1718, .0944]]
belly = step(.02, .055, z - np.interp(y, [0, .05, .1, .15], [-.0, .0, .02, .05])) * step(.1, .5, N[:, 2] * .8 - N[:, 1] * .7) * step(.155, .135, y); C = mix(mix(red, white, belly), rgb("#0b0908"), step(.11, .07, s) * (y > .14))
def ball(p, r, c, k=(1, 1, 1)):
    a = [(i, j) for j in range(1, 5) for i in range(8)]; Q = np.array([[np.sin(j * np.pi / 5) * np.cos(i * np.pi / 4), np.cos(j * np.pi / 5), np.sin(j * np.pi / 5) * np.sin(i * np.pi / 4)] for i, j in a] + [[0, 1, 0], [0, -1, 0]]) * k; f = [q for j in range(3) for i in range(8) for a, b in [(j * 8 + i, j * 8 + (i + 1) % 8)] for q in ([a, b, b + 8], [a, b + 8, a + 8])] + [[32, (i + 1) % 8, i] for i in range(8)] + [[33, 24 + i, 24 + (i + 1) % 8] for i in range(8)]
    return (Q * r + p, np.tile(rgb(c), (34, 1)), np.array(f)), 0
fur = np.where(P[:, 1] > .125, 14, np.where((P[:, 2] > .1) | (P[:, 1] < .02), 8, 27)); A["squirrel"] = join(((P, C, F), fur), *[ball(np.array(e), .0052, "#0b0908") for e in EYES], *[ball(np.array(e) + [0, .002, -.002], .01, "#5a2811", (.25, 1, .35)) for e in EARS])
n, r = 22, 14; T, D, G = [], [], []; K = np.array([[0, .02, -.03], [0, .03, -.075], [0, .075, -.105], [0, .135, -.1], [0, .185, -.085], [0, .215, -.105], [0, .212, -.135]]); R = [.012, .024, .036, .04, .038, .028, .004]
for i in range(n + 1):
    t = i / n * (len(K) - 1); a = min(int(t), len(K) - 2); g = t - a; m0, m1 = [(K[min(b + 1, len(K) - 1)] - K[max(b - 1, 0)]) / 2 for b in (a, a + 1)]; g2, g3 = g * g, g ** 3
    p = K[a] * (2 * g3 - 3 * g2 + 1) + m0 * (g3 - 2 * g2 + g) + K[a + 1] * (3 * g2 - 2 * g3) + m1 * (g3 - g2); e = K[a] * (6 * g2 - 6 * g) + m0 * (3 * g2 - 4 * g + 1) + K[a + 1] * (6 * g - 6 * g2) + m1 * (3 * g2 - 2 * g); e = e / np.linalg.norm(e); u = np.cross(e, [1, 0, 0]); w = np.interp(t, range(len(K)), R)
    for j in range(r): b = j / r * 2 * np.pi; T.append(p + np.array([1, 0, 0]) * np.cos(b) * w * .8 + u * np.sin(b) * w); D.append(mix(rgb("#8a431f"), rgb("#4f2410"), .5 + .5 * np.cos(b) ** 2 - .4 * (i / n)))
    if i < n: G += [q for j in range(r) for q in ([i * r + j, (i + 1) * r + j, i * r + (j + 1) % r], [i * r + (j + 1) % r, (i + 1) * r + j, (i + 1) * r + (j + 1) % r])]
T, D, G = np.array(T), np.array(D), np.array(G); T -= [0, .02, -.03]
if ((normals(T, G) * (T - np.array([T[i // r * r:i // r * r + r].mean(0) for i in range(len(T))]))).sum()) < 0: G = G[:, ::-1]
A["brush"] = (T, D, G, np.interp(np.arange(len(T)) // r, [0, 3, 8, n - 2, n], [15, 45, 85, 85, 60]))

# ---- fox: rounded (curved PN triangles), natural colours, skeleton and three movements
g = Glb(SRC / "fox.glb"); nd = next(q for q in g.j["nodes"] if "skin" in q); p = g.j["meshes"][nd["mesh"]]["primitives"][0]; at = p["attributes"]; V = g.acc(at["POSITION"]).astype(float); U = g.acc(at["TEXCOORD_0"]); J = g.acc(at["JOINTS_0"]).astype(int); W = g.acc(at["WEIGHTS_0"]); I = g.acc(p["indices"])[:, 0].astype(int) if "indices" in p else np.arange(len(V)); I = I.reshape(-1, 3); sk = g.j["skins"][nd["skin"]]; B = len(sk["joints"]); im = g.image(p["material"])
DW = np.zeros((len(V), B)); [np.add.at(DW, (np.arange(len(V)), J[:, i]), W[:, i]) for i in range(4)]
VV, _, FF = weld(V[I], np.zeros((len(I), 3, 3)), 1e-3); NN = normals(VV, FF); tree = cKDTree(VV); idx = tree.query(V)[1]; n = 4; P, C, F, X = [], [], [], []; bary = [(i / n, j / n, (n - i - j) / n) for i in range(n + 1) for j in range(n + 1 - i)]; num = {b[:2]: k for k, b in enumerate(bary)}
for t in I:
    a, b, c = V[t]; na, nb, nc = NN[idx[t]]; e = lambda p, q, n: (2 * p + q - ((q - p) @ n) * n) / 3; b210, b120, b021, b012, b102, b201 = e(a, b, na), e(b, a, nb), e(b, c, nb), e(c, b, nc), e(c, a, nc), e(a, c, na); E = (b210 + b120 + b021 + b012 + b102 + b201) / 6; m_ = E + (E - (a + b + c) / 3) / 2; o = len(P); col = look(im, U[t].mean(0))[:3]
    for u, v_, w in bary: P.append(a * u ** 3 + b * v_ ** 3 + c * w ** 3 + 3 * (b210 * u * u * v_ + b120 * u * v_ * v_ + b021 * v_ * v_ * w + b012 * v_ * w * w + b102 * u * w * w + b201 * u * u * w) + 6 * m_ * u * v_ * w); C.append(col); X.append(DW[t[0]] * u + DW[t[1]] * v_ + DW[t[2]] * w)
    for i in range(n):
        for j in range(n - i):
            k = lambda i, j: o + num[i / n, j / n]; F.append([k(i, j), k(i + 1, j), k(i, j + 1)])
            if i + j < n - 1: F.append([k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)])
P, C, F, X = map(np.array, (P, C, F, X)); key = np.round(P / 2e-2).astype(int); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); cnt = np.bincount(inv); avg = lambda a: np.stack([np.bincount(inv, a[:, i]) for i in range(a.shape[1])], 1) / cnt[:, None]; P, C, X, F = avg(P), avg(C), avg(X), inv[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
if (normals(P, F) * NN[tree.query(P)[1]]).sum() < 0: F = F[:, ::-1]
if (np.einsum("ij,ij->i", np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), P[F].mean(1) - [0, 40, 0])).sum() < 0: F = F[:, ::-1]
kd = cKDTree(P); white = step(.45, .75, C[:, 2]); dark = step(.42, .25, C[:, 0]); print("fox colours", white.mean(), dark.mean(), len(P), len(F))
for r_ in (5., 4.): q = kd.query(P, 24, distance_upper_bound=r_)[1]; q = np.where(q == len(P), np.arange(len(P))[:, None], q); white, dark = white[q].mean(1), dark[q].mean(1)
n1 = noise(P, .5); C = mix(rgb("#8f4319"), rgb("#bd6a30"), .3 + .5 * n1 + .2 * noise(P, .16)); C = mix(C, rgb("#5a3018"), .45 * step(.5, .9, normals(P, F)[:, 1]) * (P[:, 2] < 40)); C = mix(C, rgb("#ddd2c0"), step(.3, .7, white + .3 * (n1 - .5))); C = mix(C, rgb("#1d1613"), step(.3, .7, dark + .3 * (n1 - .5)))
C = mix(C, rgb("#0c0a0a"), step(62.8, 64.2, P[:, 2])); y, z = P[:, 1], P[:, 2]; fur = 5 * np.interp(z, [-88, -80, -45, -36, 22, 34, 44], [12, 34, 34, 17, 18, 13, 5]) * step(12, 34, y) + 6; fur = np.where((y > 69) | (z > 56), 5, fur)
FOX = P, F, X, fur  # dog and cat are made of this, below
EYE = [[s_ * (abs(P[(abs(y - 63) < 2.5) & (abs(z - 49.5) < 2.5), 0]).max() - .35), 63, 49.5] for s_ in (-1, 1)]; print("fox eyes", EYE); ex = [ball(np.array(e), 1.25, "#0a0705", (.7, 1, 1))[0] for e in EYE]; hb = X[kd.query(EYE[0])[1]]; X = np.concatenate([X, np.tile(hb, (68, 1))]); P, C, F, fur = join(((P, C, F), fur), *[(e, 0) for e in ex])
A["fox"] = (P, C, F, fur); order = np.argsort(-X, 1)[:, :4]; XW = np.take_along_axis(X, order, 1); XW = np.round(XW / XW.sum(1, keepdims=True) * 255); XW[:, 0] += 255 - XW.sum(1)
N_ = g.j["nodes"]; jo = sk["joints"]; par = [jo.index(g.up[k]) if g.up.get(k) in jo else -1 for k in jo]; print("above the root", g.pose()[g.up[jo[0]]].tolist() if jo[0] in g.up else None)
bones = {"parent": par, "at": [N_[k].get("translation", [0, 0, 0]) for k in jo], "ibm": g.acc(sk["inverseBindMatrices"]).round(6).tolist(), "clips": {}}
clips = {}
for ci, a in enumerate(g.j["animations"]):
    dur = max(g.acc(q["input"]).max() for q in a["samplers"]); m_ = max(12, round(dur * 14)); fr = []; mv = []
    chan = {(c["target"]["node"], c["target"]["path"]): a["samplers"][c["sampler"]] for c in a["channels"]}; print(a["name"], dur, sorted({k[1] for k in chan}), [jo.index(k[0]) for k in chan if k[1] == "translation"])
    def at_(k, path, t, d):
        if (k, path) not in chan: return np.array(d, float)
        q = chan[k, path]; T_ = g.acc(q["input"])[:, 0]; Y = g.acc(q["output"]).astype(float); i = int(np.clip(np.searchsorted(T_, t) - 1, 0, len(T_) - 2)); f_ = np.clip((t - T_[i]) / (T_[i + 1] - T_[i]), 0, 1); x, y_ = Y[i], Y[i + 1]; y_ = -y_ if path == "rotation" and x @ y_ < 0 else y_; r_ = x * (1 - f_) + y_ * f_; return r_ / np.linalg.norm(r_) if path == "rotation" else r_
    for s_ in range(m_): t = dur * s_ / m_; fr.append([at_(k, "rotation", t, N_[k].get("rotation", [0, 0, 0, 1])) for k in jo]); mv.append([at_(k, "translation", t, N_[k].get("translation", [0, 0, 0])) for k in jo])
    feet = np.array([[g.pose(ci, dur * s_ / m_)[k][:3, 3] for k in jo] for s_ in range(m_)]); low = np.argsort(feet[..., 1].mean(0))[:4]; v_ = np.diff(feet[:, low], axis=0, append=feet[:1, low]) * m_ / dur; on = feet[:, low, 1] < feet[:, low, 1].min(0) + .25 * np.ptp(feet[:, low, 1], axis=0); print("ground speed", a["name"], np.median(-v_[..., 2][on]), "units/s"); mv = np.array(mv); moving = [i for i in range(B) if np.ptp(mv[:, i], axis=0).max() > 1e-3]; print("moving", moving); clips[a["name"]] = (dur, m_, np.array(fr), moving, mv[:, moving])

# ---- dog and cat: the fox with another head, tail and legs, on the same skeleton, so that they share its movements.
# Colour of a vertex, mixed in the game with the colours of a coat: red = share of the second colour (saddle, stripes, patches), green = share of the light one (chest, paws, muzzle). Red and green full: blue 0 = eye, half = nose, full = pupil
IB = np.linalg.inv(g.acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)); JP = IB[:, :3, 3]
def flap(at, r, k, a, tilt):  # ellipsoid, turned around z by a and around x by tilt
    (p, c, f), _ = ball(np.zeros(3), r, "#000000", k); q = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); return p @ rot(tilt).T @ q.T + at, c, f
def pet(kind):
    P, F, X, _ = FOX; dog = kind == "dog"; smooth = lambda a, b, x: step(a, b, np.asarray(x))
    AX = np.array([JP[13], JP[14], JP[15], [0, 15, -88]])
    def warp(p, x):
        q = p.copy(); head, tail = x[:, 6], x[:, 13:16].sum(1)
        # tail: closer to its middle line
        d = np.full(len(q), 1e9); near = q.copy()
        for a, b in zip(AX, AX[1:]):
            t = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)[:, None]; c = a + t * (b - a); e = np.linalg.norm(q - c, axis=1); near = np.where((e < d)[:, None], c, near); d = np.minimum(d, e)
        q += (near - q) * ((.5 if dog else .66) * tail)[:, None]
        # ears: flat for the dog, whose own ears hang; shorter for the cat
        ear = head * smooth(2, 5, abs(p[:, 0])) * (p[:, 1] > 69.5); q[:, 1] -= ear * (p[:, 1] - 69.5) * (1.25 if dog else .3); q[:, 0] *= 1 - ear * np.clip((p[:, 1] - 69.5) / 9, 0, 1) * (.75 if dog else .1); q[:, 2] -= ear * (0 if dog else 1.2)
        # muzzle and skull
        m = head * smooth(51, 58, p[:, 2]); c = np.array([0, 55.5, 0])
        if dog: q[:, 0] *= 1 + .42 * m; q[:, 1] += (q[:, 1] - 56) * .42 * m; q[:, 2] -= head * np.maximum(p[:, 2] - 55, 0) * .12
        else: q[:, 0] *= 1 + .12 * m; q[:, 1] += (q[:, 1] - 56) * -.05 * m; q[:, 2] -= head * np.maximum(p[:, 2] - 50, 0) * .62
        k = .1 if dog else .16; q += (q - [0, 60, 46]) * (k * head)[:, None]
        # trunk: the dog has a deeper chest, the cat is slimmer
        body = 1 - np.maximum(head, tail); up = smooth(24, 36, p[:, 1]) * body; ch = smooth(-22, 12, p[:, 2])
        q[:, 0] *= 1 + up * ((.1 + .1 * ch) if dog else -.1); q[:, 1] -= up * smooth(48, 34, p[:, 1]) * (4 * ch if dog else 0)
        # neck
        nk = x[:, 5]; q[:, 0] *= 1 + nk * (.05 if dog else -.12)
        # legs: thickness around the bones, then the length
        for i, j in ((7, 8), (8, 9), (10, 11), (11, 12), (16, 17), (17, 18), (18, 19), (20, 21), (21, 22), (22, 23), (9, 9), (12, 12), (19, 19), (23, 23)):
            t = np.clip((p[:, 1] - JP[i, 1]) / (JP[j, 1] - JP[i, 1] or 1), 0, 1)[:, None]; mid = JP[i] + t * (JP[j] - JP[i]); w = x[:, i] * smooth(34, 24, p[:, 1]); q[:, 0] += (q[:, 0] - mid[:, 0]) * w * (.28 if dog else .1); q[:, 2] += (q[:, 2] - mid[:, 2]) * w * (.2 if dog else .02)
        if not dog: q[:, 1] -= np.where(q[:, 1] < 30, q[:, 1] * .2, 6)
        return q
    E = np.eye(B); J2 = warp(JP.copy(), E)
    for i in range(B): J2[i, 0] = JP[i, 0]
    if dog: J2[6] = JP[6]
    Q = warp(P, X); nz = noise(P, .13, 3); n2 = noise(P, .5); N = normals(Q, F); x, y, z = P.T; head, tail = X[:, 6], X[:, 13:16].sum(1)
    nose = step(64.4, 65.6, z) if dog else step(65.2, 65.9, z) * step(55, 55.6, y)
    if dog:
        light = np.maximum.reduce([step(46, 34, y + 5 * (nz - .5)) * step(5, 14, z), step(17, 11, y + 4 * (nz - .5)), head * step(59.5, 57, y) * step(47, 52, z), step(-79, -84, z)])
        mark = np.maximum(step(43, 49, y + 8 * (nz - .5)) * (1 - head), head * step(61, 65, y + 3 * (nz - .5))); fur_ = np.where(tail > .5, 60, np.interp(z, [-45, -36, 22, 34, 44], [40, 40, 50, 45, 14]) * step(12, 34, y) + 6)
    else:
        light = np.maximum.reduce([step(45, 36, y + 5 * (nz - .5)) * step(8, 16, z), step(35, 32, y) * step(20, 30, y) * (tail < .3), step(9, 6, y + 2 * (nz - .5)) * (tail < .3), head * step(58.5, 56, y) * step(48, 54, z)])
        ring = np.sin(z * .62 + 1.6 * nz + .06 * abs(x)); mark = step(-.1, .55, ring) * step(33, 42, y) * (1 - head) * (tail < .3) + step(-.2, .4, np.sin((z - y) * .33)) * (tail >= .3) + step(0, .5, np.sin(y * .75)) * step(34, 28, y) * (tail < .3) + head * step(62, 65, y) * step(.0, .5, np.cos(x * 1.5)) * .9; mark = np.maximum(np.clip(mark, 0, 1) * .85, step(58, 63, y) * step(3, 1.4, abs(x)) * (1 - head)); fur_ = np.where(tail > .5, 45, np.interp(z, [-45, -36, 22, 34, 44], [30, 36, 38, 30, 12]) * step(8, 26, y) + 6)
    fur_ = np.where((y > 69) & (head > .5) | (z > 54) | (nose > .1), 4, fur_)
    C = np.stack([np.clip(mark, 0, 1), np.clip(light, 0, 1), np.zeros(len(P))], 1); C = np.where(nose[:, None] > .5, [1, 1, .5], C)
    q, c, f = thin(Q, C, F, 4000, .3, .1, 2); i = cKDTree(Q).query(q)[1]; xx, ff = X[i], np.where(c[:, :2].sum(1) > 1.96, 0, fur_[i])
    ex = []; hb = E[6]
    def put_(m, col, t=0):
        ex.append(((m[0], np.tile(col, (len(m[0]), 1)).astype(float), m[2]), t))
    for s_ in (-1, 1):
        if dog:
            e = np.array([0, 64.6, 52.5]); k = (abs(Q[:, 1] - e[1]) < 2) & (abs(Q[:, 2] - e[2]) < 2) & (head > .5); e[0] = s_ * (abs(Q[k, 0]).max() - .75)
            put_(flap(e, 1.55, (.75, 1, 1), 0, 0), [1, 1, 0]); put_(flap(e + [s_ * .32, 0, .3], 1.25, (.75, 1, 1), 0, 0), [1, 1, 1])
            put_(flap(np.array([s_ * 11.6, 64.5, 43]), 8.2, (.2, 1, .62), s_ * .16, .12), [.85, 0, 0], 8)
        else:
            e = np.array([s_ * 5.6, 64.6 - 6, 0]); k = (abs(Q[:, 0] - e[0]) < 1.6) & (abs(Q[:, 1] - e[1]) < 1.6) & (head > .5); e[2] = Q[k, 2].max() - 1.1
            put_(flap(e, 2.7, (1, .95, .75), 0, 0), [1, 1, 0]); put_(flap(e + [s_ * .3, 0, 1.05], 1.9, (.42, 1.05, .7), 0, 0), [1, 1, 1])
    if not dog: k = (abs(Q[:, 0]) < 1.2) & (abs(Q[:, 1] - 55.5) < 1.5) & (head > .5); put_(flap(np.array([0, 55.6, Q[k, 2].max() - .5]), 1.2, (1.3, .75, .8), 0, 0), [1, 1, .5])
    n_ = sum(len(m[0][0]) for m in ex); A[kind] = join(((q, c, f), ff), *ex); xx = np.concatenate([xx, np.tile(hb, (n_, 1))])
    o = np.argsort(-xx, 1)[:, :4]; w = np.take_along_axis(xx, o, 1); w = np.round(w / w.sum(1, keepdims=True) * 255); w[:, 0] += 255 - w.sum(1)
    M = IB.copy(); M[:, :3, 3] = J2; at = [(np.linalg.inv(M[par[i]]) @ M[i])[:3, 3] if par[i] >= 0 else M[i][:3, 3] for i in range(B)]; return o, w, {"at": np.round(at, 4).tolist(), "ibm": np.linalg.inv(M).transpose(0, 2, 1).reshape(B, 16).round(6).tolist()}
PET = {k: pet(k) for k in ("dog", "cat")}

# ---- the birds once more with few triangles, for phones
small = True
for k, w in dict(crow=lambda: wings(black, .07, .3, .2, 1.05, 1.15, 0), sparrow=lambda: wings(brown, .07, .2, .17, .78, 1.2, 0), crane=lambda: wings(grey, .03, .27, .1, .75, .92, 0), buzzard=lambda: wings(bw, .075, .275, .23, 1.12, 1.12, 0, .1), kite=lambda: wings(kw, .075, .275, .23, 1.3, .92, 0, .1), pecker=lambda: []).items():
    P, C, F, T = A[k]; A[k + "_s"] = join(*[(thin(*used(P, C, F[T[F[:, 0]] == g_]), n_), g_) for g_, n_ in ((0, 440), (2, 110)) if (T == g_).any()], *w())

# ---- file
blob = b""
def put(a, T):
    global blob
    a = np.ascontiguousarray(np.asarray(a).astype(T)); blob += b"\0" * (-len(blob) % 4); r = [len(blob), a.size]; blob += a.tobytes(); return r
head = {}
for k, (P, C, F, T) in A.items():
    N = normals(P, F); q = float(np.abs(P).max() / 32767)
    head[k] = {"n": len(P), "q": q, "pos": put(np.round(P / q), "<i2"), "nrm": put(np.round(np.c_[N, np.zeros(len(N))] * 127), "i1"), "col": put(np.c_[np.round(np.clip(C, 0, 1) * 255), T], "u1"), "i": put(F.ravel(), "<u2")}; print(k, len(P), len(F), P.min(0).round(3), P.max(0).round(3))
head["fox"].update(joint=put(order, "u1"), weight=put(XW, "u1"), bones=bones)
for k, (o, w, b_) in PET.items(): head[k].update(joint=put(o, "u1"), weight=put(w, "u1"), bones=b_)
for k, (d, m_, fr, moving, mv) in clips.items(): bones["clips"][k] = {"dur": round(float(d), 4), "n": m_, "rot": put(np.round(fr * 32767).ravel(), "<i2"), "move": moving, "at": mv.round(3).ravel().tolist()}
h = json.dumps(head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); OUT.write_bytes(struct.pack("<I", len(h)) + h + blob); print(OUT, OUT.stat().st_size)
