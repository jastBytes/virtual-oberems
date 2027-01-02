"""Single-seat glider of 15 m with its cockpit, not after a certain type: hull, wings, tail with movable surfaces, canopy, wheel with doors, panel, levers, seat.
Shape and colours are invented, the sizes are usual for the class. Axes as in shape.py, the ground lies at y = -.15 when it stands on its wheel"""
import math
import numpy as np
from scipy.interpolate import CubicSpline
from fire import letters
from parts import SILVER, TRIM
from shape import *

RED, NAVY, GREY, SHELL, SEATC, DARK = (.56, .02, .018), (.018, .045, .12), (.30, .31, .32), (.34, .35, .36), (.055, .075, .115), (.014, .014, .016)
WHT, SEAL, BELT = (.84, .85, .84), (.02, .02, .022), (.03, .05, .16)
TAU = 2 * math.pi

# ---- hull: z, top, bottom, half width. Towards the tip the grid counts an angle, so that the nose is round
ROWS = [(-3.95, .722, .690, .008), (-3.5, .765, .590, .052), (-2.5, .782, .520, .084), (-1.6, .806, .445, .112), (-.9, .846, .340, .158), (-.3, .922, .215, .222), (.2, 1.010, .135, .268), (.65, 1.092, .092, .296), (1.05, 1.128, .072, .308), (1.45, 1.108, .068, .307), (1.85, 1.022, .082, .292), (2.25, .890, .122, .258), (2.60, .748, .186, .205)]
ZN, NL = 2.60, .56  # start and length of the round nose
UN = ZN + NL * math.pi / 2
u2z = lambda u: np.where(u < ZN, u, ZN + NL * np.sin(np.clip(u - ZN, 0, NL * math.pi / 2) / NL))
z2u = lambda z: z if z < ZN else ZN + NL * math.asin(min(1, (z - ZN) / NL))
TIP = .455
_r = ROWS + [(ZN + NL * math.sin(a), TIP + (.748 - TIP) * k, TIP - (TIP - .186) * k, .205 * k) for a, k in ((.45, .855), (.9, .575), (1.3, .252), (math.pi / 2, .002))]
PROF = CubicSpline([z2u(r[0]) for r in _r], [r[1:] for r in _r])
U0, U1 = -3.95, UN - .004


def hull(q, grow=0.):
    """u = along the hull, a = angle from the top, positive on the left"""
    t, b, x = PROF(np.clip(q[:, 0], U0, UN)).T; a = q[:, 1]; e = lambda v: np.sign(v) * np.abs(v) ** .93
    return np.stack([e(np.sin(a)) * (x + grow), (t + b) / 2 + e(np.cos(a)) * ((t - b) / 2 + grow), u2z(q[:, 0])], 1)


def angle(z, y):
    """Angle at which the hull reaches the height y"""
    a = np.linspace(0, math.pi, 400); return float(np.interp(-y, -hull(np.stack([np.full(400, z2u(z)), a], 1))[:, 1], a))


C0, C1 = .66, 2.66  # rear and front end of the canopy at the middle
def sill(z):
    """Edge of the canopy as an angle: a nearly straight line seen from the side, round at both ends"""
    a = angle(min(max(z, .9), 2.5), .775 - .115 * (z - .8) / 1.8)
    r = lambda d, n: (1 - np.clip(1 - d, 0, 1) ** n) ** (1 / n)
    return a * r((z - C0) / .34, 2.) * r((C1 - z) / .62, 2.1)


def canopy(grow=0., n=34):
    z = C0 + (C1 - C0) * (.5 - .5 * np.cos(np.linspace(0, math.pi, n))); L = np.array([[z2u(v), sill(v)] for v in z]); p = np.concatenate([L, (L * [1, -1])[::-1][1:-1]])
    if grow:
        m = p * [1, .32]; t = np.roll(m, -1, 0) - np.roll(m, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; s = np.stack([t[:, 1], -t[:, 0]], 1); s *= np.sign((s * (m - m.mean(0))).sum(1))[:, None]; p = (m + s * grow) / [1, .32]
    return p


def lay(out, f, domain, us, vs, regions=(), away=(0, 1, 0), at=None, **k):
    """skin() that finds out by itself on which side outside is: away = direction outwards at the spot at"""
    q = np.array([at if at is not None else np.mean(domain, 0)], float); e = 1e-3; n = np.cross(f(q + [e, 0]) - f(q - [e, 0]), f(q + [0, e]) - f(q - [0, e]))[0]
    return skin(out, f, domain, us, vs, regions, side=1 if n @ np.array(away) > 0 else -1, **k)


rect = lambda a, b, c, d: [[a, c], [b, c], [b, d], [a, d]]
WELL = (.02, .56, 2.72)  # opening for the wheel: z0, z1, angle from which it counts


def stripes(q):
    """Two bands that grow thin towards the tail"""
    o = []
    for lo, hi, col in ((.0, .050, RED), (-.034, -.014, NAVY)):
        z = np.linspace(2.42, -2.9, 30 if q < 2 else 10); base = np.interp(z, [-2.9, -1.2, .4, 1.6, 2.42], [.655, .60, .50, .445, .425]); w = np.interp(z, [-2.9, .6, 2.1, 2.42], [.05, 1, .9, .1])
        for s in (1, -1): o.append(Region([[[z2u(a), s * angle(a, b + lo * k)] for a, b, k in zip(z, base, w)] + [[z2u(a), s * angle(a, b + hi * k)] for a, b, k in list(zip(z, base, w))[::-1]]], col=col))
    return o


def text(k, z, y):
    """Place for letters on the hull: k = left or right side, z, y = their middle"""
    def place(a, b):
        u = z - a * k; w = np.array([angle(v, y + h) for v, h in zip(u, b)]); q = np.stack([[z2u(v) for v in u], w], 1); e = 1e-3; p = hull(q); n = np.cross(hull(q + [e, 0]) - hull(q - [e, 0]), hull(q + [0, e]) - hull(q - [0, e])); n /= np.linalg.norm(n, axis=1)[:, None]; n *= np.sign(n[:, :1]); return p * [k, 1, 1], n * [k, 1, 1]
    return place


def fuselage(o, g, q, moving):
    us = np.unique(np.concatenate([np.linspace(U0, .5, (26, 14, 7)[q]), np.linspace(.5, ZN, (24, 12, 6)[q]), np.linspace(ZN, U1, (16, 8, 4)[q])])); vs = np.linspace(-math.pi, math.pi, (41, 25, 11)[q]); dom = rect(U0, U1, -math.pi, math.pi)
    R = stripes(q)
    if q < 2: R.append(Region([rounded(rect(UN - .05, UN + .02, -4, 4), .001)], col=WHT))
    pane = Region([canopy(-.028)], tag="glass", **(dict(hole=True, lip=.02, rim=SEAL, rimkind=MATTE) if q == 0 else dict(col=(.02, .026, .032), kind=GLASS)))
    R += [Region([canopy(.006, 34 if q < 2 else 12)], col=SEAL, kind=MATTE), Region([canopy(-.003, 34 if q < 2 else 12)], col=(.035, .036, .04), kind=GLOSS), pane]
    if q == 0:
        a, b, c = WELL
        R += [Region([rect(a, b, s * c, s * 4)], hole=True, lip=.03, rim=GREY, rimkind=MATTE, tag="door" + str(s)) for s in (1, -1)]
        R += [Region([rect(1.30, 1.312, s * 1.80, s * 1.84)], col=SEAL, kind=MATTE) for s in (1, -1)]  # static ports
        R.append(Region(stroke([[z2u(2.9), v] for v in np.linspace(-4, 4, 60)], .004), col=(.45, .45, .45)))
    lay(o, hull, dom, us, vs, R, (0, 1, 0), (-1, 0), d=(.09, .16, .5)[q])
    if q: return
    lay(g, hull, dom, us, vs, [pane], (0, 1, 0), (-1, 0), d=.09, only="glass")
    a, b, c = WELL
    for s, n in ((1, "door"), (-1, "door2")):
        m = Mesh(); reg = [Region([rect(a + .004, b - .004, s * (c + .012), s * 3.137)], tag="d")]
        lay(m, hull, dom, us, vs, reg, (0, 1, 0), (-1, 0), d=.09, only="d"); lay(m, lambda p: hull(p, -.006), dom, us, vs, [Region(reg[0].polys, col=GREY, kind=MATTE, tag="d")], (0, 1, 0), (-1, 0), d=.09, only="d", inward=True)
        e = [hull(np.array([[z, s * (c + .012)]]))[0] for z in (a, b)]; moving[n] = (m, e[0], e[1] - e[0])
    # inside of the well
    box(o, (0, .46, (a + b) / 2), (.30, .02, b - a + .02), GREY, MATTE, 0)
    for z in (a - .01, b + .01): box(o, (0, .29, z), (.30, .36, .02), GREY, MATTE, 0)
    for s in (1, -1): box(o, (s * .15, .30, (a + b) / 2), (.02, .34, b - a), GREY, MATTE, 0)
    # hook for the cable, air inlet in the nose, aerial, wool thread
    box(o, (0, .075, .70), (.022, .035, .05), SILVER, METAL, .006); lathe(o, [(-.004, .026, GREY, GLOSS), (.004, .026, GREY, GLOSS), (.004, .018, DARK, MATTE), (-.02, .001, DARK, MATTE)], 20, (0, TIP, ZN + NL - .004), (0, -math.pi / 2, 0))
    box(o, (0, .845, -.95), (.012, .09, .10), WHT, GLOSS, .005, 2, taper=lambda x, y, z: (x, y, z * (1 - .25 * (y + 1)) - .25 * (y + 1)))
    m = Mesh(); z = 2.30; p = hull(np.array([[z, 0.]]), .004)[0]; t = hull(np.array([[z - .16, 0.]]), .012)[0]
    tube(m, curve([p, p + (t - p) * .35 + [0, .004, 0], p + (t - p) * .7 + [0, .002, 0], t], 4), .0017, (.75, .03, .02), MATTE, 6); moving["string"] = (m, p, (0, 1, 0)); box(o, p - [0, .002, 0], (.014, .003, .018), (.8, .8, .78), GLOSS, 0)
    # sliding window on the left: rails on the pane, they follow the glass
    for s in (1,):
        rail = lambda aa, zz: curve([hull(np.array([[z2u(k), s * a_]]), .003)[0] for k, a_ in zip(zz, aa)], 5); z = np.linspace(1.30, 1.86, 7); lo = [sill(v) - .17 for v in z]
        for d in (.0, .42): tube(o, rail([v - d for v in lo], z), .0016, (.30, .32, .33), GLOSS, 6)
        for k in (0, -1): tube(o, rail(np.linspace(lo[k], lo[k] - .42, 5), np.full(5, z[k])), .0016, (.30, .32, .33), GLOSS, 6)
    for k in (1, -1): letters(o, "OBEREMS", .085, text(k, 1.06, .62), NAVY, q)


# ---- wings and tail: sections with a depth t from the front edge, upper side first (s < 0), then the lower one
def foil(s, th, cam):
    t = s * s; y = 5 * th * (.2969 * np.abs(s) - .126 * t - .3516 * t * t + .2843 * t ** 3 - .1036 * t ** 4); return t, np.where(s < 0, y, -y) + cam * 4 * t * (1 - t)


end = lambda l, L, r: np.sqrt(np.clip(1 - np.clip((l - L + r) / r, 0, 1) ** 2, 1e-4, 1))  # rounds off the thickness at a tip
# way along the wing: x, height, front edge, chord, thickness, direction across (x, y). Towards the hull it grows into a fillet
WING = [(0, 0, .800, .76, 1.14, .200, 0, 1), (.24, .24, .806, .755, 1.10, .188, 0, 1), (.33, .33, .812, .735, 1.01, .162, 0, 1), (.48, .48, .822, .720, .955, .150, 0, 1), (2.4, 2.4, .893, .705, .865, .148, 0, 1), (4.4, 4.4, .990, .68, .755, .145, 0, 1), (6.3, 6.3, 1.098, .585, .530, .137, 0, 1), (7.0, 7.0, 1.145, .485, .390, .128, -.03, 1), (7.2, 7.196, 1.168, .435, .330, .122, -.22, .97), (7.32, 7.30, 1.205, .395, .285, .118, -.58, .81), (7.42, 7.365, 1.28, .350, .250, .112, -.90, .42), (7.56, 7.40, 1.415, .275, .205, .105, -.98, .16), (7.80, 7.425, 1.655, .150, .135, .10, -1, .10)]
_w = [table([(r[0], r[i]) for r in WING]) for i in range(1, 8)]
KW, LW, HA = .15, 7.80, .80  # scale of the grid along the wing, its length, depth of the hinge of the ailerons


def wing(q):
    l, s = np.clip(q[:, 0] / KW, 0, LW), q[:, 1]; x, y, z, ch, th, nx, ny = (w(l) for w in _w); t, d = foil(s, th * end(l, LW, .05), .025); return np.stack([x + nx * d * ch, y + ny * d * ch, z - t * ch], 1)


def fin(q):
    y, s = q[:, 0], q[:, 1]; f = np.clip((y - .60) / 1.24, 0, 1); ch = .98 - .36 * f; t, d = foil(s, (.108 + .07 * np.clip((.90 - y) / .22, 0, 1) ** 2), 0); return np.stack([-d * ch, y, -2.94 - .40 * f - t * ch], 1)


KT, LT = .5, 1.32
def tail(q):
    x, s = q[:, 0] / KT, q[:, 1]; a = np.abs(x) / LT; ch = .53 - .20 * a ** 1.8; t, d = foil(s, .105 * end(np.abs(x), LT, .03), 0); return np.stack([x, 1.845 + d * ch, -3.315 - .11 * a ** 1.6 - t * ch], 1)


def surface(o, f, a, b, s0, name, q, moving, dom, us, vs, regs, away, at, kw):
    """A movable part behind the hinge at depth s0 squared, from a to b. Close up it is a part of its own with a round nose"""
    cut = [rect(a, b, k * s0, k * 1.02) for k in (1, -1)]
    if q: return [Region([stroke([[v, k * s0] for v in np.linspace(a, b, 8)], .012 if q == 1 else .02)[0]], col=(.45, .45, .46)) for k in (1, -1)] if q == 1 else []
    m = Mesh(); gap = .004; here = [Region([rect(a + gap, b - gap, k * (s0 + .006), k * 1.02)], tag="f", col=c, kind=PAINT) for k in (1, -1) for c in [WHITE]]
    bands = [Region([rect(max(a + gap, r.polys[0][:, 0].min()), min(b - gap, r.polys[0][:, 0].max()), k * (s0 + .006), k * 1.02)], tag="f", col=r.col) for r in regs for k in (1, -1) if r.tag == "band" and r.polys[0][:, 0].min() < b - gap and r.polys[0][:, 0].max() > a + gap]
    lay(m, f, dom, us, vs, here + bands, away, at, only="f", **kw)
    v = np.linspace(a + gap, b - gap, 9); up, lo = f(np.stack([v, -np.full(9, s0 + .006)], 1)), f(np.stack([v, np.full(9, s0 + .006)], 1)); tube(m, (up + lo) / 2, np.linalg.norm(up - lo, axis=1) / 2 * .985, WHT, GLOSS, 12)
    c = (up + lo) / 2; moving[name] = (m, c[0], c[-1] - c[0]); return [Region([c_], hole=True, lip=.012, rim=(.10, .10, .11), rimkind=MATTE) for c_ in cut]


def wings(o, q, moving):
    kw = dict(d=(.07, .16, .5)[q]); us = np.array((0, .24, .28, .33, .4, .48, .8, 1.2, 1.7, 2.2, 2.7, 3.2, 3.7, 4.2, 4.7, 5.2, 5.7, 6.2, 6.6, 7.0, 7.1, 7.2, 7.26, 7.32, 7.37, 7.42, 7.49, 7.56, 7.68, 7.75, 7.765, 7.78, 7.79, 7.8) if q == 0 else (0, .24, .33, .48, 1.5, 3, 4.5, 6, 7, 7.2, 7.32, 7.42, 7.56, 7.74, 7.78, 7.8) if q == 1 else (0, .33, 2.4, 4.5, 6.4, 7.1, 7.32, 7.45, 7.8)) * KW
    vs = np.sign(v := np.linspace(-1, 1, (33, 21, 11)[q])) * np.abs(v) ** 1.0; dom = rect(0, LW * KW, -1, 1); at = (3 * KW, -.5); up = (0, 1, 0)
    R = [Region([rect(a * KW, b * KW, -1.02, 1.02)], col=RED, tag="band") for a, b in ((6.55, 6.95), (7.50, 7.9))]
    hi = lambda l, s, w=.003: Region(stroke(dense([[a * KW, b] for a, b in zip(l, s)], .05, False), w), col=(.40, .40, .41))
    left, right = {}, {}
    R1 = R + surface(o, wing, 4.05 * KW, 6.98 * KW, math.sqrt(HA), "ail", q, left, dom, us, vs, R, up, at, kw)
    if q == 0:
        # air brake: lid on the upper side with its seam; seam between wing and hull; turbulator on the lower side
        R1 += [hi((2.55, 3.95, 3.95, 2.55, 2.55), (-.665, -.665, -.705, -.705, -.665)), hi((.47, .47), (-1, 1), .002), Region([rect(.6 * KW, 6.9 * KW, .818, .824)], col=(.62, .62, .6))]
    elif q == 1: R1.append(Region([rect(2.55 * KW, 3.95 * KW, -.705, -.69)], col=(.45, .45, .46)))
    m = Mesh(); lay(m, wing, dom, us, vs, R1, up, at, **kw)
    if q == 0:  # lever of the aileron below the wing, skid at the tip
        box(m, (4.9, .955, .17), (.018, .03, .16), WHITE, PAINT, .008); box(m, (7.06, 1.118, .30), (.02, .035, .12), DARK, MATTE, .01)
    o.join(m).join(m, flip=True)
    if q == 0:
        m, p, d = left["ail"]; moving["ail"] = (m, p, d); moving["ail2"] = (Mesh().join(m, flip=True), p * [-1, 1, 1], d * [-1, 1, 1])


def tailplane(o, q, moving):
    kw = dict(d=(.07, .16, .6)[q]); vs = np.linspace(-1, 1, (25, 17, 9)[q])
    # fin with rudder, the mark is invented
    dom = rect(.60, 1.84, -1, 1); us = np.linspace(.60, 1.84, (12, 7, 3)[q]); R = [Region([rect(1.60, 1.9, -1.02, 1.02)], col=RED, tag="band"), Region([rect(1.565, 1.585, -1.02, 1.02)], col=NAVY, tag="band")]
    R1 = R + surface(o, fin, .80, 1.79, .80, "rud", q, moving, dom, us, vs, R, (-1, 0, 0), (1.2, -.5), kw); lay(o, fin, dom, us, vs, R1, (-1, 0, 0), (1.2, -.5), **kw)
    if q < 2:
        for k in (1, -1):
            def place(a, b, k=k): z = -3.40 - a * k; y = 1.20 + b; f = np.clip((y - .60) / 1.24, 0, 1); t = np.clip((-2.94 - .40 * f - z) / (.98 - .36 * f), .01, 1); p = fin(np.stack([y, -k * np.sqrt(t) * -1], 1)); return p, np.tile([k * 1., 0, 0], (len(a), 1))
            letters(o, "OE", .34, place, NAVY, q)
    # tailplane with elevator, round fairing where they meet
    dom = rect(-LT * KT, LT * KT, -1, 1); x = np.array((0, .04, .3, .6, .9, 1.1, 1.22, 1.29, 1.30, 1.31, 1.315, 1.32) if q == 0 else (0, .5, .95, 1.2, 1.29, 1.31, 1.32) if q == 1 else (0, .9, 1.32)); us = np.unique(np.concatenate([-x, x])) * KT
    R = [Region([rect(s * 1.16 * KT, s * 1.4 * KT, -1.02, 1.02)], col=RED, tag="band") for s in (1, -1)]; up = (0, 1, 0); at = (.2, -.5)
    R = [Region([np.sort(r.polys[0][:, 0])[[0, 3, 3, 0]].reshape(-1, 1) * [1, 0] + r.polys[0][[0, 0, 2, 2]] * [0, 1]], col=r.col, tag=r.tag) for r in R]
    R1 = R + surface(o, tail, -1.14 * KT, 1.14 * KT, .84, "elev", q, moving, dom, us, vs, R, up, at, kw); lay(o, tail, dom, us, vs, R1, up, at, **kw)
    if q < 2: cushion(o, (0, 1.825, -3.44), (.085, .075, .34), WHITE, kind=PAINT, soft=.5, levels=2 if q == 0 else 1)
    if q == 0:  # probe for the variometer, tail wheel in its fairing
        tube(o, [(0, 1.50, -3.17), (0, 1.505, -2.88), (0, 1.505, -2.76)], [.006, .0045, .004], SILVER, METAL, 8); tube(o, [(0, 1.505, -2.765), (0, 1.53, -2.745)], .004, SILVER, METAL, 8)
    if q < 2: cushion(o, (0, .590, -3.45), (.080, .11, .34), WHITE, kind=PAINT, soft=.5, levels=2 if q == 0 else 1)
    n = (28, 14, 8)[q]; lathe(o, [(-.026, .001, SILVER, METAL), (-.026, .045, RUBBER, MATTE), (-.020, .075, RUBBER, MATTE), (0, .082, RUBBER, MATTE), (.020, .075, RUBBER, MATTE), (.026, .045, SILVER, METAL), (.026, .001, SILVER, METAL)], n, (0, .525, -3.48))


def gear(q):
    """Main wheel with its fork, drawn in during flight"""
    o = Mesh(); n = (40, 20, 10)[q]; h = .058; r = .18
    lathe(o, [(-h, .09, RUBBER, MATTE), (-h * 1.02, .125, RUBBER, MATTE), (-h * .82, .165, RUBBER, MATTE), (-h * .4, r, RUBBER, MATTE), (h * .4, r, RUBBER, MATTE), (h * .82, .165, RUBBER, MATTE), (h * 1.02, .125, RUBBER, MATTE), (h, .09, SILVER, METAL), (h * .75, .082, SILVER, METAL), (h * .6, .035, SILVER, METAL), (h * .9, .03, SILVER, METAL), (h * .9, .001, SILVER, METAL)], n, (0, .03, .30), sharp=50)
    lathe(o, [(-h, .001, SILVER, METAL), (-h * .9, .03, SILVER, METAL), (-h * .6, .035, SILVER, METAL), (-h * .75, .082, SILVER, METAL), (-h, .09, SILVER, METAL)], n, (0, .03, .30), sharp=50)
    if q == 0:
        for x in (-.15, .15): lathe(o, [(x * h * 2 - .002, r * 1.002, BLACK, MATTE), (x * h * 2 + .002, r * 1.002, BLACK, MATTE)], n, (0, .03, .30))
        for s in (1, -1): tube(o, [(s * .078, .03, .30), (s * .082, .20, .25), (s * .07, .40, .14)], .013, WHT, GLOSS, 10); tube(o, [(s * .05, .03, .30), (s * .088, .03, .30)], .012, SILVER, METAL, 10)
        tube(o, [(-.07, .40, .14), (.07, .40, .14)], .014, WHT, GLOSS, 10); tube(o, [(.082, .18, .255), (.06, .42, .46)], .010, SILVER, METAL, 8)
    return o


# ---- cockpit ---------------------------------------------------------------------
EYE, SEAT, FOOT = (0, .965, 1.13), (0, .215, 1.40), (.27, 2.30)
PC, PT = np.array([0, .665, 1.985]), .30  # middle of the panel and its lean
STICK = (0, .145, 1.80)
GRIP = (0, .40, -.10)  # where the hand lies, from the joint of the stick
BRAKE = (.215, .50, 1.66)  # blue handle
# instruments: x (left is positive), y, radius; the game draws their faces
DIALS = dict(speed=(.098, .062, .040), alt=(0, .078, .040), vario=(-.098, .062, .040), compass=(.088, -.032, .030), radio=(-.088, -.032, .030))
MAP = (0, -.030, .088, .100)  # display: x, y, width, height


def belt(o, pts, w, col=BELT, t=.004):
    """Flat strap along a line, lies flat about the x axis"""
    p = curve(pts, 5); a = np.gradient(p, axis=0); a /= np.linalg.norm(a, axis=1)[:, None]; s = np.cross(a, [0, 1, 0.3]); s /= np.linalg.norm(s, axis=1)[:, None]; n = np.cross(s, a); n *= np.sign(n[:, 1:2] + 1e-9)
    for h, g in ((t, 1), (0, -1)):
        A, B = p + s * w / 2 + n * h, p - s * w / 2 + n * h; T = np.concatenate([np.stack([A[:-1], B[:-1], B[1:]], 1), np.stack([A[:-1], B[1:], A[1:]], 1)]); N = np.concatenate([np.stack([n[:-1], n[:-1], n[1:]], 1), np.stack([n[:-1], n[1:], n[1:]], 1)]) * g
        bad = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * N[:, 0]).sum(1) < 0; T[bad], N[bad] = T[bad][:, ::-1], N[bad][:, ::-1]; o.add(T, N, col, MATTE)


def panel():
    """Mushroom with the instruments, facing -z, middle at 0"""
    m = Mesh(); e = [(-.060, -.50), (-.064, -.17), (-.150, -.088), (-.166, -.030), (-.162, .070), (-.128, .122), (-.055, .140)]; out = rounded(e + [(-x, y) for x, y in e[::-1]], .02, 4)
    prism(m, out, 0, .02, (.035, .036, .039), MATTE, "z", .003)
    top = [p for p in out if p[1] > -.088]; top.sort(key=lambda p: -math.atan2(p[0], p[1] + .02)); top = np.array(top)  # hood: runs round the upper edge and stands out towards the pilot
    hood = np.concatenate([top * 1.05 + [0, .004], top[::-1] * 1.0]); prism(m, hood, -.045, .13, (.022, .022, .024), MATTE, "z"); prism(m, top * 1.02, .125, .135, (.022, .022, .024), MATTE, "z")
    prism(m, rounded([(-.055, -.50), (-.055, -.06), (.055, -.06), (.055, -.50)], .02), .018, .12, TRIM, MATTE, "z", .004)
    ring = lambda x, y, r: lathe(m, [(-.002, r * 1.16, DARK, GLOSS), (.006, r * 1.14, DARK, GLOSS), (.008, r * 1.06, DARK, GLOSS), (.003, r, (.006, .006, .007), MATTE), (.003, .001, (.006, .006, .007), MATTE)], 36, (x, y, 0), (0, math.pi / 2, 0))
    for x, y, r in DIALS.values():
        ring(x, y, r)
        for a in range(4): t = (a + .5) * math.pi / 2; lathe(m, [(.0, .0035, SILVER, METAL), (.002, .0030, SILVER, METAL), (.002, .001, DARK, METAL)], 8, (x + math.cos(t) * r * 1.27, y + math.sin(t) * r * 1.27, 0), (0, math.pi / 2, 0))
    x, y, w, h = MAP; prism(m, rounded(rect(x - w / 2 - .008, x + w / 2 + .008, y - h / 2 - .008, y + h / 2 + .008), .008), -.008, .002, DARK, GLOSS, "z", .002)
    knob = lambda x, y, r, c: lathe(m, [(0, r, c, GLOSS), (.012, r * .92, c, GLOSS), (.014, r * .7, c, GLOSS), (.014, .001, c, GLOSS)], 16, (x, y, 0), (0, math.pi / 2, 0))
    knob(.034, .032, .005, GREY); knob(-.126, -.070, .007, DARK); knob(-.050, -.070, .005, DARK); knob(.050, -.066, .005, GREY)
    for i, c in enumerate(((.5, .03, .02), GREY, GREY)): tube(m, [(-.026 + i * .026, -.112, 0), (-.026 + i * .026, -.108, -.016)], [.0028, .004], c, GLOSS, 8)  # switches
    for i in range(3): box(m, (-.026 + i * .026, -.126, -.001), (.016, .005, .002), WHT, MATTE, 0)
    cushion(m, (.030, -.185, -.022), (.018, .045, .018), (.85, .55, .02), kind=GLOSS); tube(m, [(.030, -.185, 0), (.030, -.185, -.02)], .004, SILVER, METAL, 8)  # yellow: releases the cable
    lathe(m, [(0, .024, DARK, GLOSS), (.012, .022, DARK, GLOSS), (.012, .015, (.006, .006, .006), MATTE), (.004, .001, (.006, .006, .006), MATTE)], 20, (-.022, -.195, 0), (0, math.pi / 2, 0))  # air nozzle
    return m


def cockpit(o, moving):
    dom = rect(.70, 2.72, -math.pi, math.pi); us = np.linspace(.70, 2.72, 18); vs = np.linspace(-math.pi, math.pi, 41)
    lay(o, hull, dom, us, vs, [Region([canopy(-.022)], hole=True)], (0, 1, 0), (2.7, 0), d=.09, col=SHELL, kind=MATTE, inward=True, offset=-.022)
    # soft edge below the canopy, wall behind the head, floor
    e = canopy(-.014, 46); tube(o, hull(e, -.020), .0095, SEAL, MATTE, 8, True)
    for z, col, s in ((.705, SHELL, 1), (2.70, DARK, -1)):
        a = np.linspace(-math.pi, math.pi, 33); r = hull(np.stack([np.full(33, z2u(z)), a], 1), -.02); c = r.mean(0); T = np.stack([np.tile(c, (32, 1)), r[:-1], r[1:]], 1); T = T if np.cross(T[0, 1] - T[0, 0], T[0, 2] - T[0, 0])[2] * s > 0 else T[:, ::-1]; o.add(T, np.tile([0, 0, s], (32, 3, 1)), col, MATTE)
    box(o, (0, .135, 1.86), (.34, .02, .62), GREY, MATTE, .004)
    for s in (1, -1):  # consoles on both sides, with a fold for the arm
        zz = np.linspace(1.22, 2.02, 9); w = [float(hull(np.array([[z, s * angle(z, .44)]]))[0][0]) for z in zz]
        for a, b, x0, x1 in zip(zz[:-1], zz[1:], w[:-1], w[1:]):
            q = [[x0 - s * .012, .455, a], [x1 - s * .012, .455, b], [x1 - s * .085, .440, b], [x0 - s * .085, .440, a]]; d = [[x0 - s * .085, .440, a], [x1 - s * .085, .440, b], [x1 - s * .092, .16, b], [x0 - s * .092, .16, a]]
            for quad, n in ((q, [s * -.15, 1, 0]), (d, [-s, .03, 0])):
                n = np.array(n) / np.linalg.norm(n); t = np.array([[quad[0], quad[1], quad[2]], [quad[0], quad[2], quad[3]]]); t = t if np.cross(t[0, 1] - t[0, 0], t[0, 2] - t[0, 0]) @ n > 0 else t[:, ::-1]; o.add(t, np.tile(n, (2, 3, 1)), (.20, .205, .215) if n[1] > .5 else SHELL, MATTE)
    # seat: shell, cushions, head rest, straps
    lean = math.atan2(.42, .72); up, fw = np.array([0, math.cos(lean), -math.sin(lean)]), np.array([0, math.sin(lean), math.cos(lean)]); B = np.array([0, .165, 1.30]); at = lambda h, f=0., x=0.: B + up * h + fw * f + [x, 0, 0]
    cushion(o, at(.36, -.045), (.50, .84, .05), GREY, (-lean, 0, 0), soft=.3)
    for h, L in ((.14, .24), (.37, .24), (.58, .20)): cushion(o, at(h, .0), (.36, L, .075), SEATC, (-lean, 0, 0)); [cushion(o, at(h, .012, s * .195), (.07, L * .96, .09), tuple(c * .7 for c in SEATC), (-lean, 0, 0)) for s in (1, -1)]
    cushion(o, (0, .155, 1.44), (.40, .085, .30), SEATC, (-.10, 0, 0)); cushion(o, (0, .185, 1.68), (.40, .08, .26), SEATC, (-.28, 0, 0))
    cushion(o, at(.80, .005), (.22, .15, .07), SEATC, (-lean, 0, 0)); box(o, at(.72, -.03), (.06, .18, .02), SILVER, METAL, .006, rot=(-lean, 0, 0))
    for s in (1, -1):
        belt(o, [at(.66, .030, s * .07), at(.55, .046, s * .085), at(.35, .050, s * .09), at(.16, .048, s * .075), at(.06, .085, s * .03)], .045); belt(o, [(s * .205, .20, 1.30), (s * .15, .222, 1.40), (s * .07, .228, 1.47), (s * .02, .232, 1.50)], .045)
        box(o, at(.30, .058, s * .09), (.055, .035, .008), SILVER, METAL, .003, 1, (-lean, 0, 0))
    lathe(o, [(0, .03, SILVER, METAL), (.014, .028, SILVER, METAL), (.018, .018, RED, GLOSS), (.018, .001, RED, GLOSS)], 24, (0, .235, 1.51), (0, 0, math.pi / 2))
    # panel, pedals, cable to the stick
    T = matrix((PT, 0, 0)); o.join(panel(), PC, turn=T)
    for s in (1, -1):
        box(o, (s * .105, FOOT[0] - .01, FOOT[1] + .075), (.10, .17, .014), (.10, .10, .105), METAL, .005, rot=(.35, 0, 0)); tube(o, [(s * .105, .135, FOOT[1] + .02), (s * .105, FOOT[0], FOOT[1] + .085)], .009, SILVER, METAL, 8); tube(o, [(s * .15, FOOT[0] + .06, FOOT[1] + .07), (s * .06, FOOT[0] + .06, FOOT[1] + .07)], .006, DARK, MATTE, 8)
    # left: rod and blue handle of the air brakes, green trim, pocket. Right: lever of the wheel. White knobs: canopy; red: throws it off
    tube(o, [(.262, .475, 1.28), (.262, .475, 1.96)], .008, SILVER, METAL, 10); x, y, z = BRAKE; tube(o, [(.262, .475, z), (x - .012, y, z)], .008, SILVER, METAL, 8); tube(o, [(x - .012, y, z - .045), (x - .012, y, z + .045)], .013, (.02, .10, .48), GLOSS, 12)
    box(o, (.232, .452, 1.86), (.022, .006, .16), DARK, MATTE, .002, 1); cushion(o, (.230, .476, 1.85), (.024, .034, .024), (.03, .32, .06), kind=GLOSS)
    box(o, (-.235, .452, 1.66), (.022, .006, .34), DARK, MATTE, .002, 1); tube(o, [(-.235, .45, 1.77), (-.225, .525, 1.77)], .007, SILVER, METAL, 8); cushion(o, (-.223, .535, 1.77), (.034, .034, .05), DARK, kind=GLOSS)
    for s in (1, -1):
        z = 1.98; a = s * (sill(z) + .12); p = hull(np.array([[z, a]]), -.035)[0]; cushion(o, p, (.022, .024, .060), (.62, .02, .015), kind=GLOSS); z = 1.62; p = hull(np.array([[z, s * (sill(z) + .11)]]), -.034)[0]; cushion(o, p, (.020, .022, .055), WHT, kind=GLOSS)
        for z, L in ((1.80, .07), (1.34, .09)): p = hull(np.array([[z, s * angle(z, .60)]]), -.024)[0]; box(o, p, (.003, .030, L), WHT, GLOSS, .001, 1, (0, 0, -s * .1)); [box(o, p + [-s * .0018, .008 - i * .008, 0], (.0025, .002, L * .8), DARK, MATTE, 0, 1, (0, 0, -s * .1)) for i in range(3)]
    # stick, separate: its joint is the middle
    m = Mesh(); g = np.array(GRIP); tube(m, curve([(0, 0, 0), (0, .13, .012), (0, .25, -.015), g - [0, .07, -.022]], 5), .011, (.10, .10, .105), METAL, 12)
    tube(m, curve([g - [0, .075, -.024], g - [0, .05, -.016], g - [0, .01, -.002], g + [0, .03, -.010], g + [0, .052, -.016]], 4), [.014] + [.0175, .0185, .0175, .017, .0165, .017, .018, .0175, .0165, .017, .0185, .0195, .0195, .019, .0165, .010], (.018, .018, .019), MATTE, 14)
    lathe(m, [(0, .007, RED, GLOSS), (.005, .006, RED, GLOSS), (.006, .001, RED, GLOSS)], 12, g + [.004, .046, -.034], (0, math.pi / 2, .3)); moving["stick"] = (m, np.zeros(3), (1, 0, 0))
    cushion(o, (0, .15, STICK[2]), (.12, .07, .13), (.03, .03, .032), soft=.3)  # leather at its foot


def inner():
    """Places the game needs"""
    f = PC + matrix((PT, 0, 0)) @ np.array([0, .020, -.0095]); r = lambda p: [round(float(v), 4) for v in p]
    return dict(eye=r(EYE), seat=r(SEAT), foot=r(FOOT), stick=r(STICK), grip=r(GRIP), brake=r(BRAKE), dial=dict(at=r(f), w=.30, h=.21, tilt=PT), put=[])


def build(q):
    """-> body, glass, parts that move {name: (mesh, joint, axis)}"""
    o, g, moving = Mesh(), Mesh(), {}
    fuselage(o, g, q, moving); wings(o, q, moving); tailplane(o, q, moving)
    if q == 0: cockpit(o, moving)
    for n, (m, p, d) in moving.items(): moving[n] = (Mesh().join(m, -np.array(p, float)) if n != "stick" else m, np.array(p, float), np.array(d, float) / np.linalg.norm(d))
    return o, g, moving, gear(q)
