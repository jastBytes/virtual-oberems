"""One car body from a few curves: lower body, bonnet and boot, windows and roof. All detail is cut into these skins, so it stays sharp close up"""
import math
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from shape import *


class Along:
    """Edge of the windows that runs along the outline of the body, some way inside: for buses, where both are nearly the same"""

    def __init__(self, body, pts, inset):
        k = [body.u_[np.argmin(np.hypot(*(body.c_ - p[:2]).T))] for p in pts]; k[0], k[-1] = 0, body.L
        self.b, self.u, self.i = body, PchipInterpolator(range(len(k)), k, extrapolate=False), PchipInterpolator(range(len(k)), inset, extrapolate=False)

    def __call__(self, p, d=0):
        p = np.asarray(p, float); n = len(self.u.x) - 1
        if d: return (self(np.minimum(p + 1e-3, n)) - self(np.maximum(p - 1e-3, 0))) / 2e-3
        u = self.u(np.clip(p, 0, n)); return self.b.C(u) - self.b.normal(u) * self.i(np.clip(p, 0, n))[:, None]


class Body:
    """s: dict of the vehicle, see vehicles.py. q = 0 near, 1 a few houses away, 2 far"""

    def __init__(self, s, q=0):
        self.s, self.q = s, q
        self.out, self.glass = Mesh(), Mesh()  # left half, mirrored at the end
        p = np.array(s["plan"], float)
        k = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        self.C = CubicSpline(k, p, bc_type=((1, (1, 0)), (1, (-1, 0))))
        self.L = k[-1]
        u = np.linspace(0, self.L, 4000); c = self.C(u)
        self.u_, self.c_ = u, c
        self.turnf, self.turnr = u[np.argmax(np.cumsum(self.normal(u)[:, 1] < .7) > 0)], u[np.argmax(self.normal(u)[:, 1] < -.7)]
        self.yt, self.yb = table(s["top"]), table(s["bottom"])
        self.df, self.ds, self.dr = (table(s[k]) for k in ("front", "side", "rear"))
        self.rt = s.get("edge", .035)
        self.crown = table(s["crown"])
        e = self.wall(np.stack([u, np.full_like(u, s["h"])], 1))
        self.edge = e[np.concatenate([[True], np.hypot(*np.diff(e[:, [0, 2]], axis=0).T) > 1e-5])]
        self.edge_x = lambda z: np.interp(z, self.edge[::-1, 2], self.edge[::-1, 0])

    # ---- lower body: u = way round the car in metres, v = height, 0..h
    def normal(self, u):
        d = self.C(u, 1)
        n = np.stack([-d[:, 1], d[:, 0]], 1)
        return n / np.linalg.norm(n, axis=1)[:, None]

    def wall(self, q):
        s, u = self.s, np.clip(q[:, 0], 0, self.L)
        c, n = self.C(u), self.normal(u)
        yb, yt = self.yb(c[:, 1]), self.yt(c[:, 1])
        y = yb + (yt - yb) * q[:, 1] / s["h"]
        wf, wr = step(.12, .8, n[:, 1]), step(.12, .8, -n[:, 1])
        d = wf * self.df(y) + wr * self.dr(y) + (1 - wf - wr) * self.ds(y)
        for z in s["axles"]:  # the wings stand out around the wheels
            r = np.hypot(c[:, 1] - z, y - s["r"])
            d = d - s.get("flare", .018) * step(s["arch"] + .17, s["arch"] - .02, r) * (1 - wf) * (1 - wr)
        t = np.clip((self.rt - (yt - y)) / self.rt, 0, 1)
        d = d + self.rt * (1 - np.sqrt(np.maximum(1 - t * t, 0)))
        o = c - n * d[:, None]
        return np.stack([np.maximum(o[:, 0], 0), y, o[:, 1]], 1)

    def uF(self, x): i = self.u_ < self.turnf + .25; return float(np.interp(x, self.c_[i, 0], self.u_[i]))
    def uR(self, x): i = self.u_ > self.turnr - .25; return float(np.interp(-x, -self.c_[i, 0], self.u_[i]))
    def uS(self, z): return float(np.interp(-z, -self.c_[:, 1], self.u_))

    def at(self, kind, a, y):
        """A point of the body seen from the front F(x, y), rear R(x, y) or side S(z, y) -> coordinates of the skin"""
        u = {"F": self.uF, "R": self.uR, "S": self.uS}[kind](abs(a)) if kind != "S" else self.uS(a)
        if a < 0 and kind != "S": u = 2 * (0 if kind == "F" else self.L) - u
        z = float(self.C(np.clip(u, 0, self.L))[1])
        yb, yt = float(self.yb(z)), float(self.yt(z))
        return [u, (y - yb) / (yt - yb) * self.s["h"]]

    def pts(self, L):
        return np.array([self.at(*p) for p in L])

    # ---- bonnet, ledge beside the windows, boot: x and z seen from above
    def deck(self, q):
        x, z = q[:, 0], q[:, 1]
        w = np.maximum(self.edge_x(z), 1e-3)
        t = np.clip(np.abs(x) / w, 0, 1)
        e = self.edge
        k = np.clip(np.minimum(e[0, 2] - z, z - e[-1, 2]) / .22, 0, 1)
        y = np.interp(z, e[::-1, 2], e[::-1, 1]) + self.crown(z) * (1 - t ** 2.4) * np.sqrt(1 - (1 - k) ** 2)
        for x0, wd, h, z0, z1 in self.s.get("ribs", ()):  # folds in the bonnet
            xm = x0 * (.72 + .28 * step(z1, z0, z))
            y = y + h * np.exp(-((x - xm) / wd) ** 2) * step(z1, z1 - .25, z) * step(z0 - .05, z0 + .1, z)
        return np.stack([x, y, z], 1)

    # ---- windows and pillars: u = way round, v = height, 0..g
    def house(self):
        s = self.s
        a, b = np.array(s["base"], float), np.array(s["roof"], float)
        k = np.arange(len(a), dtype=float)
        m = (a[:, :2] + b[:, :2]) / 2
        bc = ((1, (.45, 0)), (1, (-.35, 0)))
        self.A, self.B = CubicSpline(k, a[:, :2], bc_type=bc), CubicSpline(k, b[:, :2], bc_type=bc)
        if "inset" in s: self.A, self.B = (Along(self, a, i) for i in s["inset"])
        self.yr = table(s["rooftop"])
        p = np.linspace(0, k[-1], 2000); c = (self.A(p) + self.B(p)) / 2
        self.p_, self.w_ = p, np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
        self.U, self.g = self.w_[-1], s.get("g", .5)

    def up(self, p): return self.U + p - self.p_[-1] if p > self.p_[-1] else float(np.interp(p, self.p_, self.w_)) if p >= 0 else -float(np.interp(-p, self.p_, self.w_)) if p > -1 else p

    def green(self, q):
        s = self.s
        p = np.interp(np.clip(q[:, 0], 0, self.U), self.w_, self.p_); t = q[:, 1] / self.g
        a, b = self.A(p), self.B(p)
        y0 = self.deck(np.stack([np.maximum(a[:, 0], 0), a[:, 1]], 1))[:, 1] - .012
        y1 = self.yr(b[:, 1])
        y = y0 + (y1 - y0) * t
        c = a + (b - a) * t[:, None]
        d = (self.A(p, 1) + self.B(p, 1)) / 2
        n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]
        r = s.get("roofedge", .05)
        k = np.clip((r - (y1 - y)) / r, 0, 1)
        off = s.get("bulge", .025) * 4 * t * (1 - t) - r * (1 - np.sqrt(np.maximum(1 - k * k, 0))) * 1.15
        c = c + n * off[:, None]
        return np.stack([np.maximum(c[:, 0], 0), y, c[:, 1]], 1)

    def roof(self, q):
        x, z = q[:, 0], q[:, 1]
        e = self.redge
        w = np.maximum(np.interp(z, e[::-1, 2], e[::-1, 0]), 1e-3)
        zf, zr = e[0, 2], e[-1, 2]
        k = np.clip(np.minimum(zf - z, z - zr) / .35, 0, 1)
        y = np.interp(z, e[::-1, 2], e[::-1, 1]) + self.s.get("dome", .035) * (1 - np.clip(np.abs(x) / w, 0, 1) ** 2.2) * np.sqrt(np.maximum(1 - (1 - k) ** 2, 0))
        return np.stack([x, y, z], 1)

    def pane(self, p0, p1, t0, t1, r=.035, lean=(0, 0), rise=0):
        """Window between two places round the cabin; lean = shift of the upper corners, rise = how much higher the lower edge ends"""
        U = self.up
        return rounded([[U(p0), t0 * self.g], [U(p1), (t0 + rise) * self.g], [U(p1 + lean[1]), t1 * self.g], [U(p0 + lean[0]), t1 * self.g]], r, 5 if self.q == 0 else 2)

    # ---- everything together
    def build(self, half=False):
        s, q = self.s, self.q
        d = (.085, .2, .5)[q]
        o = self.out
        W = [Region(self.make(r), **{k: v for k, v in r.items() if k not in ("at", "line", "w", "close", "lod", "r")}) for r in s["wall"] if q <= r.get("lod", 2)]
        for z in s["axles"]:
            n = (40, 18, 9)[q]
            a = np.linspace(0, 2 * math.pi, n, endpoint=False)
            W.append(Region([np.array([self.at("S", z + s["arch"] * math.cos(t), s["r"] + .012 + s["arch"] * math.sin(t)) for t in a])], hole=True, lip=.05 if q < 2 else 0, rim=PLASTIC, rimkind=MATTE))
        us = np.linspace(0, self.L, (64, 22, 10)[q]); vs = np.linspace(0, s["h"], (13, 6, 4)[q])
        n = max(3, round(self.L / d))
        dom = np.array([[0, 0], [self.L, 0], [self.L, s["h"]], [0, s["h"]]])
        base = dict(col=s.get("col", WHITE))
        skin(o, self.wall, dom, us, vs, W, d=d, **base)
        if q == 0:  # clear covers of the lamps
            skin(self.glass, self.wall, dom, us[::2], vs, [r for r in W if r.tag == "cover"] or [Region([np.zeros((3, 2))])], only="cover", d=d, offset=-.001, col=WHITE, kind=LAMP)
            fl = s["inside"]["floor"] if "inside" in s else .3
            v0 = lambda z: max(0, (fl - .03 - float(self.yb(z))) / float(self.yt(z) - self.yb(z)) * s["h"])
            u0 = self.uS(s["inside"]["front"] if "inside" in s else 0)
            skin(o, self.wall, np.array([[u0, v0(0)], [self.L, v0(0)], [self.L, s["h"]], [u0, s["h"]]]), np.linspace(u0, self.L, 12), [s["h"] * .5], [Region(r.polys, hole=True) for r in W if r.hole and "inset" in s], inward=True, offset=-s.get("wallthick", .035), d=.4, col=s.get("trim", (.05, .05, .054)), kind=MATTE)
        self.house()
        # bonnet and boot, open under the cabin
        pp = np.linspace(0, self.U, (44, 18, 10)[q])
        foot = self.A(np.interp(pp, self.w_, self.p_)) * [1, 1]; foot[:, 0] = np.maximum(foot[:, 0] - .012, 0)
        e = self.edge[np.linspace(0, len(self.edge) - 1, (80, 30, 14)[q]).astype(int)][:, [0, 2]]
        dom = np.concatenate([e, [[0, foot[-1, 1]]], foot[::-1][1:], [[0, foot[0, 1]]]])
        dom = dom[np.concatenate([[True], np.hypot(*np.diff(dom, axis=0).T) > 1e-6])]
        D = [Region(self.make2(r), **{k: v for k, v in r.items() if k not in ("at", "line", "w", "close", "lod")}) for r in s["deck"] if q <= r.get("lod", 2)]
        skin(o, self.deck, dom, np.linspace(0, s["w"], (11, 5, 3)[q]), np.linspace(e[:, 1].min(), e[:, 1].max(), (36, 12, 7)[q]), D, d=d * 1.4, side=-1, **base)
        # cabin
        dom = np.array([[0, 0], [self.U, 0], [self.U, self.g], [0, self.g]])
        us, vs = np.linspace(0, self.U, (48, 18, 10)[q]), np.concatenate([np.linspace(0, self.g * .88, (6, 4, 2)[q]), self.g * np.array([.92, .95, .975, .99, 1] if q == 0 else [.95, 1])])
        G = []
        for r in s["cabin"]:
            if q > r.get("lod", 2): continue
            k = {a: b for a, b in r.items() if a not in ("pane", "line", "w", "lod", "lean", "rise", "r", "span")}
            if "span" in r:  # window between two places along the side instead of round the cabin
                z = self.A(self.p_)[:, 1]; r = {**r, "pane": tuple(float(np.interp(-v, -z, self.p_)) for v in r["span"][:2]) + tuple(r["span"][2:])}
            if "pane" in r:
                P = [self.pane(*r["pane"], r.get("r", .035), r.get("lean", (0, 0)), r.get("rise", 0))]
                if k.get("tag") == "glass":
                    k.update(dict(hole=True, lip=.035, rim=BLACK, rimkind=MATTE) if q == 0 else dict(hole=False, col=(.02, .024, .028), kind=GLASS))
            else:
                P = stroke(dense([[self.up(a), b * self.g] for a, b in r["line"]], .12, False), r.get("w", .006))
            G.append(Region(P, **k))
        self.G = G
        skin(o, self.green, dom, us, vs, G, d=d, **base)
        r_ = self.green(np.stack([np.linspace(0, self.U, 1500), np.full(1500, self.g)], 1))
        self.redge = r_
        if q == 0:
            H = [r for r in G if r.hole]
            skin(self.glass, self.green, dom, us, vs, H, only="glass", offset=-.004, d=d, col=(.02, .024, .028), kind=GLASS)
            for r in H: r.lip = 0
            skin(o, self.green, dom, us[::3], vs[::2], H, inward=True, offset=-.036, d=d, col=s.get("lining", (.185, .185, .205)), kind=MATTE)
        e = r_[np.linspace(0, len(r_) - 1, (56, 24, 12)[q]).astype(int)][:, [0, 2]]
        dom = np.concatenate([e, [[0, 0]]])
        dom = e
        R = [Region(self.make2(r), **{k: v for k, v in r.items() if k not in ("at", "line", "w", "close", "lod")}) for r in s.get("top_", ()) if q <= r.get("lod", 2)]
        gx, gz = np.linspace(0, s["w"], (8, 4, 2)[q]), np.linspace(e[:, 1].min(), e[:, 1].max(), (20, 8, 4)[q])
        skin(o, self.roof, dom, gx, gz, R, d=d * 1.4, side=-1, **base)
        if q == 0:
            m = dom.mean(0); wide = m + (dom - m) * 1.05; wide[:, 0] = np.where(dom[:, 0] < 1e-3, 0, wide[:, 0])
            skin(o, self.roof, wide, gx[::2], gz[::2], inward=True, offset=-.036, d=d * 3, col=s.get("lining", (.185, .185, .205)), kind=MATTE, side=-1)
        if q == 0 and s.get("inside", {}).get("dash"):  # shelf between dashboard and windscreen
            i = s["inside"]; pp = np.linspace(0, 3.2, 16); a = self.A(pp); a = a[a[:, 1] > i["dash"][0]]; y = i["dash"][1] + .003
            z1 = i["screen"] - .12; T = []
            for p_, r_2 in zip(a[:-1], a[1:]):
                x0, x1 = max(p_[0] - .02, 0), max(r_2[0] - .02, 0); za, zb = p_[1] - .02, r_2[1] - .02
                if zb > z1: T += [[[x0, y, za], [x1, y, zb], [x1, y, z1]], [[x0, y, za], [x1, y, z1], [x0, y, z1]]]
            if T:
                T = np.array(T); fw = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 1] < 0; T[fw] = T[fw][:, ::-1]; o.add(T, np.tile([0., 1, 0], (len(T), 3, 1)), (.075, .075, .08), MATTE)
        self.floor()
        if half: return self
        other = Body({**s, **s["right"]}, q).build(True) if "right" in s else self
        o = Mesh().join(o).join(other.out, flip=True)
        self.glass = Mesh().join(self.glass).join(other.glass, flip=True)
        self.out = o
        return self

    def make(self, r):
        if "at" in r:
            p = self.pts(r["at"])
            return [rounded(p, r.get("r", .02), 3 if self.q == 0 else 1)] if r.get("r", .02) else [p]
        return stroke(dense(thin(curve(self.pts(r["line"]))), .12, False), r.get("w", .006))

    def make2(self, r):
        return [rounded(r["at"], .03, 3)] if "at" in r else stroke(dense(thin(curve(r["line"])), .12, False), r.get("w", .006))

    def floor(self):
        """Dark floor and the inside of the wheel arches"""
        s, q, o = self.s, self.q, self.out
        z0, z1 = s["plan"][0][1] - .1, s["plan"][-1][1] + .1
        y = max(float(self.yb(0)), .16) + .03
        cut = [a + k * (s["arch"] + .03) for a in s["axles"] for k in (-1, 1)]
        zs = sorted(set([z0, z1] + cut + [z0 - .12, z0 - .3, z1 + .12, z1 + .3]) - set() if q < 2 else [z0, z1] + cut)
        ww = s["w"] / 2 - .34
        lim = lambda z: float(np.interp(z, self.c_[::-1, 1], self.c_[::-1, 0])) - .09
        for a, b in zip(zs[:-1], zs[1:]):
            c = (a + b) / 2; near = any(abs(c - k) < s["arch"] for k in s["axles"])
            xa, xb = (min(ww, lim(z)) if near else lim(z) for z in (a, b))
            o.add([[[0, y, a], [xa, y, a], [xb, y, b]], [[0, y, a], [xb, y, b], [0, y, b]]], [[[0, -1, 0]] * 3] * 2, BLACK, MATTE)
        n = (18, 8, 5)[q]
        for z in s["axles"]:
            a = np.linspace(-.35, math.pi + .35, n)
            R = s["arch"] + .012
            P = lambda x, t: [x, s["r"] + .012 + R * math.sin(t), z + R * math.cos(t)]
            x1 = s["w"] / 2 - .05
            for t, u in zip(a[:-1], a[1:]):
                m = [0, -math.sin(t), -math.cos(t)], [0, -math.sin(u), -math.cos(u)]
                o.add([[P(ww, t), P(x1, u), P(x1, t)], [P(ww, t), P(ww, u), P(x1, u)]], [[m[0], m[1], m[0]], [m[0], m[1], m[1]]], BLACK, MATTE)
                o.add([[[ww, s["r"], z], P(ww, t), P(ww, u)]], [[[1, 0, 0]] * 3], BLACK, MATTE)
                if q == 0:  # the same from the cabin, or one sees the tyre when looking back
                    p, k = [-v for v in m[0]], [-v for v in m[1]]; T = (.03, .03, .033)
                    o.add([[P(ww, t), P(x1, t), P(x1, u)], [P(ww, t), P(x1, u), P(ww, u)]], [[p, p, k], [p, k, k]], T, MATTE)
                    o.add([[[ww, s["r"], z], P(ww, u), P(ww, t)]], [[[-1, 0, 0]] * 3], T, MATTE)
