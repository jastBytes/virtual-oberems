"""Building blocks for vehicles.py: smooth skins, cut along outlines, and simple solids.

Axes as in the game: x = left, y = up, z = forward, metres. Everything ends as triangles with a colour and a kind for each corner.
Kinds (alpha of the vertex colour, read by carMat in game/cars.js): what a spot is made of."""
import math
import bmesh, bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from scipy.interpolate import CubicSpline, PchipInterpolator

PAINT, METAL, GLOSS, GLASS, LAMP, TAIL, MATTE = 1., .85, .7, .55, .4, .25, 0.
BLACK, RUBBER, PLASTIC, CHROME = (.012, .012, .014), (.02, .02, .021), (.03, .031, .033), (.78, .79, .8)
WHITE = (1., 1., 1.)


def table(rows):
    """[[x, y], ...] -> smooth curve through the points that does not overshoot"""
    r = np.array(sorted(rows), float)
    f = PchipInterpolator(r[:, 0], r[:, 1])
    return lambda x: f(np.clip(x, r[0, 0], r[-1, 0]))


def rows(points):
    """Outline seen from above, from the middle of the front along the left side to the middle of the rear"""
    p = np.array(points, float)
    return p


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rounded(pts, r, n=4):
    """Round the corners of an outline"""
    pts, o = [np.array(p, float) for p in pts], []
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % len(pts)]
        ka, kb = (min(.5, r / max(np.linalg.norm(q - p), 1e-9)) for q in (a, b))
        a, b = p + (a - p) * ka, p + (b - p) * kb
        o += [(1 - t) ** 2 * a + 2 * t * (1 - t) * p + t * t * b for t in np.linspace(0, 1, n + 1)]
    return np.array(o)


def dense(pts, d, closed=True):
    """No edge longer than d"""
    o, m = [], len(pts)
    for i in range(m if closed else m - 1):
        a, b = np.array(pts[i], float), np.array(pts[(i + 1) % m], float)
        n = max(1, math.ceil(np.linalg.norm(b - a) / d))
        o += [a + (b - a) * k / n for k in range(n)]
    if not closed:
        o.append(np.array(pts[-1], float))
    return np.array(o)


def inside(p, poly):
    x, y = p[:, 0], p[:, 1]
    a, b = poly, np.roll(poly, -1, 0)
    c = np.zeros(len(p), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 != y1:
            c ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return c


def curve(pts, n=6):
    """Smooth line through the points (centripetal Catmull-Rom, does not overshoot)"""
    p = np.array(pts, float)
    if len(p) < 3 or np.allclose(p[0], p[-1]): return p
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); o = []
    for i in range(1, len(p) - 2):
        P = p[i - 1:i + 3]; t = np.concatenate([[0], np.cumsum(np.sqrt(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-6)))])
        for u in np.linspace(t[1], t[2], n, endpoint=False):
            L = lambda a, b, A, B: (A * (t[b] - u) + B * (u - t[a])) / (t[b] - t[a])
            a, b, c = L(0, 1, P[0], P[1]), L(1, 2, P[1], P[2]), L(2, 3, P[2], P[3])
            o.append(L(1, 2, L(0, 2, a, b), L(1, 3, b, c)))
    return np.array(o + [p[-2]])


def thin(pts, tol=.0012):
    """Leave out points that lie on a straight line"""
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; d = b - a; L = np.linalg.norm(d)
    h = np.abs(d[0] * (pts[:, 1] - a[1]) - d[1] * (pts[:, 0] - a[0])) / L if L > 1e-9 else np.linalg.norm(pts - a, axis=1)
    i = int(np.argmax(h))
    return np.array([a, b]) if h[i] < tol else np.concatenate([thin(pts[:i + 1], tol)[:-1], thin(pts[i:], tol)])


def stroke(pts, w, closed=False):
    """A line as a thin outline: joints, seams"""
    p = np.array(pts, float)
    t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    n = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2
    return [p + n, p - n] if closed else [np.concatenate([p + n, (p - n)[::-1]])]


class Mesh:
    """Triangles: corners (n, 3, 3), normals, colours with kind (n, 3, 4)"""

    def __init__(self):
        self.p, self.n, self.c = [], [], []

    def add(self, p, n, col, kind):
        p, n = np.asarray(p, float), np.asarray(n, float)
        if not len(p):
            return self
        c = np.empty((len(p), 3, 4))
        c[..., :3] = np.asarray(col, float).reshape((1, 1, 3) if np.ndim(col) == 1 else (len(p), 1, 3) if np.ndim(col) == 2 else (len(p), 3, 3))
        c[..., 3] = np.asarray(kind).reshape(-1, 1) if np.ndim(kind) else kind
        self.p.append(p); self.n.append(n); self.c.append(c)
        return self

    def join(self, o, move=(0, 0, 0), flip=False, turn=None):
        for p, n, c in zip(o.p, o.n, o.c):
            p, n, c = p.copy(), n.copy(), c.copy()
            if turn is not None:
                p, n = p @ turn.T, n @ turn.T
            p += np.array(move)
            if flip:
                p[..., 0] *= -1; n[..., 0] *= -1
                p, n, c = p[:, ::-1], n[:, ::-1], c[:, ::-1]
            self.p.append(p); self.n.append(n); self.c.append(c)
        return self

    def mirrored(self):
        return Mesh().join(self).join(self, flip=True)

    def arrays(self):
        return (np.concatenate(self.p), np.concatenate(self.n), np.concatenate(self.c)) if self.p else (np.zeros((0, 3, 3)), np.zeros((0, 3, 3)), np.zeros((0, 3, 4)))

    @property
    def count(self):
        return sum(len(p) for p in self.p)


class Region:
    """Part of a skin: outline(s) in the coordinates of the skin. depth = how far it lies under the skin, hole = left out, lip = depth of the rim of a hole"""

    def __init__(self, polys, col=WHITE, kind=PAINT, depth=0., hole=False, lip=0., rim=None, rimkind=GLOSS, tag=None):
        self.polys = [np.asarray(p, float) for p in polys]
        self.col, self.kind, self.depth, self.hole, self.lip, self.rim, self.rimkind, self.tag = col, kind, depth, hole, lip, rim or BLACK, rimkind, tag

    def has(self, q):
        c = np.zeros(len(q), bool)
        for p in self.polys:
            c ^= inside(q, p)
        return c


def skin(out, f, domain, us, vs, regions=(), col=WHITE, kind=PAINT, inward=False, offset=0., d=.05, only=None, side=1):
    """Lay triangles over the surface f(uv) -> xyz. domain = outline in uv, us and vs = grid lines, regions = cuts; the last one that covers a spot wins.
    inward = the back is wanted (lining of the cabin), offset = moved along the normal, only = tag of the region to draw (glass), side = turns the normal"""
    domain = dense(domain, d)
    V, E, start = [], [], 0
    for poly in [domain] + [dense(p, d) for r in regions for p in r.polys]:
        V += [Vector(q) for q in poly]
        E += [(start + i, start + (i + 1) % len(poly)) for i in range(len(poly))]
        start += len(poly)
    grid = np.array([(u, v) for u in us for v in vs])
    grid = grid[inside(grid, domain)]
    lines = np.concatenate([np.array(V)[:, :2]]) if V else np.zeros((0, 2))
    near = np.array([np.min(np.hypot(*(lines - g).T)) for g in grid]) if len(grid) else np.zeros(0)
    V += [Vector(g) for g in grid[near > .006]]
    v2, _, tri, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-5, False)
    uv = np.array([tuple(v) for v in v2])[:, :2]
    tri = np.array(tri)
    mid = uv[tri].mean(1)
    tri = tri[inside(mid, domain)]
    mid = uv[tri].mean(1)
    P = f(uv)
    e = 1e-3
    du, dv = f(uv + [e, 0]) - f(uv - [e, 0]), f(uv + [0, e]) - f(uv - [0, e])
    N = np.cross(du, dv) * side
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    which = np.full(len(tri), -1)
    for i, r in enumerate(regions):
        which[r.has(mid)] = i
    R = list(regions)
    dep = np.array([0. if w < 0 else R[w].depth for w in which])
    gone = np.array([w >= 0 and R[w].hole for w in which])
    show = ~gone if only is None else np.array([w >= 0 and R[w].tag == only for w in which])
    fw = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    turn = (fw * N[tri[:, 0]]).sum(1) < 0
    tri[turn] = tri[turn][:, ::-1]
    s = -1 if inward else 1
    pos = P[tri] + N[tri] * (offset - (0 if only else dep[:, None, None]))
    cols = np.array([col if w < 0 else R[w].col for w in which])
    kinds = np.array([kind if w < 0 else R[w].kind for w in which])
    T, M = pos[show], N[tri][show] * s
    if inward:
        T, M = T[:, ::-1], M[:, ::-1]
    out.add(T, M, cols[show], kinds[show])
    if only is not None:
        return out
    # walls where the depth changes and rims of holes
    edge = {}
    for i, t in enumerate(tri):
        for k in range(3):
            edge.setdefault(frozenset((int(t[k]), int(t[(k + 1) % 3]))), []).append((i, int(t[k]), int(t[(k + 1) % 3])))
    W, WN, WC, WK = [], [], [], []
    for L in edge.values():
        if len(L) != 2:
            continue
        (i, a, b), (j, *_) = L
        if gone[i] == gone[j] and dep[i] == dep[j]:
            continue
        if gone[i] or (not gone[j] and dep[i] > dep[j]):
            i, a, b, j = j, b, a, i
        # i = the higher side, a -> b runs round it
        r = R[which[j]]
        if gone[j] and not r.lip:
            continue
        lo = r.lip if gone[j] else dep[j]
        A, B = (P[k] + N[k] * (offset - dep[i]) for k in (a, b))
        C, D = (P[k] + N[k] * (offset - s * lo) for k in (b, a))
        n = np.cross(B - A, (N[a] + N[b]) / 2)
        n /= max(np.linalg.norm(n), 1e-9)
        q = [[A, D, C], [A, C, B]] if s > 0 else [[A, C, D], [A, B, C]]
        g = np.cross(np.array(q[0][1]) - q[0][0], np.array(q[0][2]) - q[0][0])
        if g @ n < 0:
            q = [t[::-1] for t in q]
        W += q; WN += [[n] * 3] * 2; WC += [r.rim] * 2; WK += [r.rimkind] * 2
    if W:
        out.add(np.array(W), np.array(WN), np.array(WC), np.array(WK))
    return out


# ---- solids, made with Blender's mesh tools ---------------------------------------
def from_bmesh(out, bm, col, kind, sharp=40, pick=None):
    """Take over a Blender mesh. sharp = edges that turn further stay hard; pick(face) -> (colour, kind) for single faces"""
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.normal_update()
    c = math.cos(math.radians(sharp))
    P, N, C, K = [], [], [], []
    for f in bm.faces:
        t, m = [], []
        for v in f.verts:
            n = Vector()
            for g in v.link_faces:
                if g.normal @ f.normal > c:
                    n += g.normal * g.calc_area()
            t.append(v.co[:]); m.append((n.normalized() if n.length > 1e-12 else f.normal)[:])
        q = pick(f) if pick else None
        P.append(t); N.append(m); C.append(q[0] if q else col); K.append(q[1] if q else kind)
    out.add(np.array(P), np.array(N), np.array(C), np.array(K))
    bm.free()
    return out


def matrix(rot):
    a, b, c = rot  # about x, y, z
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Y @ X @ Z


def box(out, at, size, col, kind=MATTE, bevel=.01, seg=2, rot=(0, 0, 0), taper=None):
    """Box with rounded edges. taper(x, y, z in -1..1) -> xyz changes the shape before the edges are rounded"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    for v in bm.verts:
        q = np.array(taper(*v.co)) if taper else np.array(v.co)
        v.co = Vector(q * np.array(size) / 2)
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * .49), segments=seg, affect="EDGES", profile=.5)
    R = matrix(rot)
    for v in bm.verts:
        v.co = Vector(R @ np.array(v.co) + np.array(at))
    return from_bmesh(out, bm, col, kind)


def cushion(out, at, size, col, rot=(0, 0, 0), kind=MATTE, soft=.5, levels=1, shape=None):
    """Upholstery: a cube with creases, smoothed by the subdivision modifier"""
    me = bpy.data.meshes.new("c"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for v in bm.verts:
        q = np.array(v.co)
        q = np.sign(q) * np.where(np.abs(q) > .3, .5, np.abs(q) * (1 + soft))
        if shape:
            q = np.array(shape(*q))
        v.co = Vector(q * size)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("c", me); bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("s", "SUBSURF"); m.levels = levels
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new(); bm.from_mesh(ev.to_mesh())
    R = matrix(rot)
    for v in bm.verts:
        v.co = Vector(R @ np.array(v.co) + np.array(at))
    from_bmesh(out, bm, col, kind, 80)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    return out


def lathe(out, prof, n, at=(0, 0, 0), rot=(0, 0, 0), sharp=35):
    """Turned part about the x axis. prof = [(x, r, colour, kind), ...]: colour and kind hold up to the next row"""
    a = np.linspace(0, 2 * math.pi, n + 1)
    R = matrix(rot)
    pr = np.array([(p[0], p[1]) for p in prof], float)
    dn = np.diff(pr, axis=0); dn = np.stack([-dn[:, 1], dn[:, 0]], 1)
    ln = np.maximum(np.linalg.norm(dn, axis=1), 1e-9)[:, None]
    dn /= ln
    c = math.cos(math.radians(sharp))
    for i in range(len(pr) - 1):
        na, nb = dn[i].copy(), dn[i].copy()
        if i and dn[i - 1] @ dn[i] > c: na = na + dn[i - 1]
        if i < len(dn) - 1 and dn[i + 1] @ dn[i] > c: nb = nb + dn[i + 1]
        na, nb = na / np.linalg.norm(na), nb / np.linalg.norm(nb)
        pt = lambda q, t: np.stack([np.full_like(t, q[0]), q[1] * np.sin(t), q[1] * np.cos(t)], -1)
        A, B, C, D = pt(pr[i], a[:-1]), pt(pr[i], a[1:]), pt(pr[i + 1], a[1:]), pt(pr[i + 1], a[:-1])
        nA, nB, nC, nD = pt(na, a[:-1]), pt(na, a[1:]), pt(nb, a[1:]), pt(nb, a[:-1])
        T = np.concatenate([np.stack([A, B, C], 1), np.stack([A, C, D], 1)]); M = np.concatenate([np.stack([nA, nB, nC], 1), np.stack([nA, nC, nD], 1)])
        ar = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
        T, M = T[ar > 1e-10], M[ar > 1e-10]
        if ((np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * M.sum(1)).sum(1) < 0).mean() > .5:
            T, M = T[:, ::-1], M[:, ::-1]
        out.add(T @ R.T + np.array(at), M @ R.T, prof[i][2], prof[i][3])
    return out


def tube(out, pts, r, col, kind=MATTE, n=8, closed=False):
    """Round bar along a line"""
    p = np.array(pts, float); m = len(p)
    t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    u = np.cross(t, [0, 1, 0]); bad = np.linalg.norm(u, axis=1) < .2; u[bad] = np.cross(t[bad], [1, 0, 0])
    u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(u, t)
    a = np.linspace(0, 2 * math.pi, n + 1)
    rr = np.full(m, r) if np.isscalar(r) else np.array(r, float)
    N = u[:, None] * np.cos(a)[None, :, None] + w[:, None] * np.sin(a)[None, :, None]
    Q = p[:, None] + N * rr[:, None, None]
    T, M = [], []
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        for k in range(n):
            T += [[Q[i, k], Q[j, k + 1], Q[j, k]], [Q[i, k], Q[i, k + 1], Q[j, k + 1]]]; M += [[N[i, k], N[j, k + 1], N[j, k]], [N[i, k], N[i, k + 1], N[j, k + 1]]]
    if not closed:
        for i, s in ((0, -1), (m - 1, 1)):
            for k in range(n):
                q = [p[i], Q[i, k], Q[i, k + 1]]; T.append(q); M.append([t[i] * s] * 3)
    T, M = np.array(T), np.array(M)
    bad = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * M.sum(1)).sum(1) < 0
    T[bad], M[bad] = T[bad][:, ::-1], M[bad][:, ::-1]
    return out.add(T, M, col, kind)


def prism(out, poly, x0, x1, col, kind=MATTE, axis="x", bevel=0.):
    """Outline (z, y) drawn out along x, or (x, y) along z"""
    bm = bmesh.new()
    place = (lambda a, b, h: (h, b, a)) if axis == "x" else (lambda a, b, h: (a, b, h)) if axis == "z" else (lambda a, b, h: (a, h, b))
    vs = [[bm.verts.new(place(a, b, h)) for a, b in poly] for h in (x0, x1)]
    m = len(poly)
    bm.faces.new(vs[0]); bm.faces.new(vs[1][::-1])
    for i in range(m):
        bm.faces.new([vs[0][i], vs[1][i], vs[1][(i + 1) % m], vs[0][(i + 1) % m]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", profile=.5)
    return from_bmesh(out, bm, col, kind, 35)
