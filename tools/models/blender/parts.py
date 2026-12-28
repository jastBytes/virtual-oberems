"""Wheels, mirrors, handles, plates and the cabin with seats, dashboard and steering wheel"""
import math
import numpy as np
from shape import *

ALLOY, DISC, DARKRIM = (.50, .51, .53), (.36, .35, .34), (.05, .05, .055)


def wheel(r, w, spokes=5, q=0, steel=False, rim=.66, col=ALLOY):
    """Wheel for the left side, its outer face at +x, middle at 0"""
    o = Mesh(); h = w / 2; R = r * rim
    n = (40, 18, 8)[q]
    if q == 2:
        lathe(o, [(-h, .02, RUBBER, MATTE), (-h, r * .97, RUBBER, MATTE), (h, r * .97, RUBBER, MATTE), (h, R, tuple(c * .6 for c in col), METAL), (h * .7, .001, col, METAL)], n)
        return o
    sh = r - R
    lathe(o, [(-h * .8, R * .96, RUBBER, MATTE), (-h * .97, R + sh * .3, RUBBER, MATTE), (-h, R + sh * .62, RUBBER, MATTE), (-h * .86, r * .988, RUBBER, MATTE), (-h * .45, r, RUBBER, MATTE), (h * .45, r, RUBBER, MATTE), (h * .86, r * .988, RUBBER, MATTE), (h, R + sh * .62, RUBBER, MATTE), (h * .97, R + sh * .3, RUBBER, MATTE), (h * .84, R * 1.02, col, METAL), (h * .86, R * .985, col, METAL), (h * .74, R * .93, col, METAL), (h * .3, R * .9, DARKRIM, MATTE), (-h * .3, R * .88, DARKRIM, MATTE), (-h * .3, .02, DARKRIM, MATTE)], n, sharp=50)
    if q == 0:  # grooves of the tread, brake
        for x in (-.45, -.15, .15, .45):
            lathe(o, [(x * h - .003, r * 1.0015, (.006, .006, .006), MATTE), (x * h + .003, r * 1.0015, BLACK, MATTE)], n)
        lathe(o, [(-h * .1, .02, DISC, METAL), (-h * .1, R * .7, DISC, METAL), (h * .05, R * .7, DISC, METAL), (h * .05, .02, DISC, METAL)], 28)
        box(o, (h * .02, R * .5 * .5, -R * .5), (w * .3, R * .42, R * .26), (.09, .09, .1), GLOSS, .008, rot=(-.5, 0, 0))
    if steel:  # hub cap of a van: a dish with holes
        lathe(o, [(h * .74, R * .93, col, METAL), (h * .58, R * .8, col, METAL), (h * .66, R * .62, col, METAL), (h * .5, R * .34, col, METAL), (h * .78, R * .25, col, METAL), (h * .8, .001, col, METAL)], n, sharp=30)
        for i in range(8 if q == 0 else 0):
            t = i * math.pi / 4
            lathe(o, [(h * .60, .001, BLACK, MATTE), (h * .635, R * .085, BLACK, MATTE), (h * .67, .001, BLACK, MATTE)][::1], 10, (h * .02, R * .71 * math.sin(t), R * .71 * math.cos(t)))
        for i in range(5 if q == 0 else 0):
            t = i * 2 * math.pi / 5
            lathe(o, [(0, R * .045, col, METAL), (h * .14, R * .045, col, METAL), (h * .14, .001, col, METAL)], 6, (h * .56, R * .45 * math.sin(t), R * .45 * math.cos(t)))
        return o
    lathe(o, [(h * .1, R * .2, col, METAL), (h * .62, R * .2, col, METAL), (h * .68, R * .16, col, METAL), (h * .62, R * .13, (.06, .06, .065), GLOSS), (h * .62, .001, (.06, .06, .065), GLOSS)], 20 if q == 0 else 10)
    for i in range(spokes):
        for k in ((-1, 1) if q == 0 else (0,)):
            a = i * 2 * math.pi / spokes + k * .13
            w0, w1 = (R * .085, R * .075) if k else (R * .2, R * .26)
            L = R * .8
            def shape(x, y, z, k=k):
                f = (y + 1) / 2
                return ((x * .5 - .1) + (.95 - .55 * (1 - f) ** 1.5) * .55, y, z * (1 + (w1 / w0 - 1) * f) + k * f * .9)
            m = Mesh(); box(m, (h * .26, R * .56, 0), (h * .52, L, w0 * 2), col, METAL, .004 if q == 0 else 0, 1, taper=shape)
            o.join(m, turn=matrix((a, 0, 0)))
    if q == 0:
        for i in range(5):
            t = i * 2 * math.pi / 5 + .3
            lathe(o, [(0, R * .035, DARKRIM, METAL), (h * .08, R * .035, DARKRIM, METAL), (h * .08, .001, DARKRIM, METAL)], 6, (h * .6, R * .165 * math.sin(t), R * .165 * math.cos(t)))
    return o


def side_mirror(o, at, size=(.19, .13, .1), q=0, kind=PAINT, col=WHITE):
    """at = where it is fixed to the door"""
    x, y, z = at; w, h, d = size
    if q == 2:
        return o
    if q == 1:
        return box(o, (x + w * .62, y + h * .35, z), (w, h, d), col, kind, .02, 1)
    box(o, (x + .02, y - .01, z), (.12, .035, .06), BLACK, GLOSS, .012)
    cushion(o, (x + .03 + w / 2, y + h * .42, z), (w, h, d * 1.15), col, kind=kind, soft=.55, shape=lambda a, b, c: (a, b * (1 - .18 * (a + .5)), c * (1 - .25 * (a + .5)) if c > 0 else c * .35))
    box(o, (x + .03 + w / 2, y + h * .42, z - d * .33), (w * .84, h * .76, .012), (.03, .03, .032), GLOSS, .005, rot=(0, .06, 0))
    box(o, (x + .03 + w / 2, y + h * .42, z - d * .345), (w * .78, h * .7, .012), (.62, .66, .7), METAL, .004, rot=(0, .06, 0))
    box(o, (x + .03 + w * .62, y + h * .36, z + d * .52), (w * .5, .014, .012), (.9, .36, .04), LAMP, .004, rot=(0, .22, 0))
    return o


def handle(o, at, n, q=0, kind=PAINT, col=WHITE, L=.17):
    """Door handle over a dark hollow; n = direction away from the door"""
    if q: return o
    x, y, z = at
    yaw = -math.asin(max(-1, min(1, n[2])))
    box(o, (x - .004, y - .004, z), (.012, .042, L * .62), BLACK, MATTE, .005)
    box(o, (x + .022, y, z), (.017, .024, L), col, kind, .008, 2, rot=(0, yaw, 0))
    for k in (-1, 1): box(o, (x + .010, y, z + k * L * .4), (.03, .02, .026), col, kind, .006, 1)
    return o


def plate(o, at, face, q=0, tilt=0.):
    """Number plate without any number"""
    if q == 2: return o
    x, y, z = at
    box(o, (x, y, z), (.53, .125, .012), BLACK, GLOSS, .004, 1, rot=(tilt * face, 0, 0))
    box(o, (x, y, z + face * .004), (.515, .11, .012), (.86, .86, .83), GLOSS, .003, 1, rot=(tilt * face, 0, 0))
    box(o, (x - face * .235, y, z + face * .0055), (.042, .104, .012), (.01, .07, .4), GLOSS, .002, 1, rot=(tilt * face, 0, 0))
    return o


# ---- cabin -----------------------------------------------------------------------
CLOTH, TRIM, SOFT, SILVER = (.085, .088, .096), (.05, .05, .054), (.075, .075, .08), (.45, .46, .48)


def seat(o, x, y, z, col=CLOTH, w=.5, h=.62, lean=.32, seam=(.16, .16, .17), rest=True):
    """Seat with side bolsters. y = top of the cushion, z = middle of the cushion"""
    box(o, (x, y - .21, z), (w * .8, .16, .46), TRIM, MATTE, .02)
    cushion(o, (x, y - .055, z + .02), (w * .62, .15, .5), col)
    for k in (-1, 1): cushion(o, (x + k * w * .4, y - .035, z + .0), (w * .22, .16, .5), tuple(c * .8 for c in col))
    s, c = math.sin(lean), math.cos(lean)
    P = lambda up, fw: (y + up * c + fw * s, z - .23 - up * s + fw * c)
    a, b = P(h * .5, 0); cushion(o, (x, a, b), (w * .64, h, .12), col, (-lean, 0, 0))
    for k in (-1, 1): a, b = P(h * .43, .035); cushion(o, (x + k * w * .4, a, b), (w * .2, h * .84, .15), tuple(v * .8 for v in col), (-lean, 0, 0))
    a, b = P(h * .5, -.045); cushion(o, (x, a, b), (w * .84, h * 1., .07), TRIM, (-lean, 0, 0))
    if rest:
        for k in (-1, 1): p, q_ = P(h * .98, -.01), P(h * 1.12, -.01); tube(o, [(x + k * .06, *p), (x + k * .06, *q_)], .006, SILVER, METAL, 6)
        a, b = P(h * 1.18, .0); cushion(o, (x, a, b), (w * .5, .17, .1), col, (-lean, 0, 0))
    return o


def bench(o, y, z, w, col=CLOTH, h=.6, lean=.42):
    cushion(o, (0, y - .06, z + .02), (w, .17, .5), col, soft=.3)
    s, c = math.sin(lean), math.cos(lean)
    P = lambda up, fw=0: (y + up * c + fw * s, z - .22 - up * s + fw * c)
    for x in (-w / 3, 0, w / 3):
        a, b = P(h * .5); cushion(o, (x, a, b), (w / 3.05, h, .13), col, (-lean, 0, 0))
        a, b = P(h * 1.1); cushion(o, (x, a, b), (w * .19, .13, .08), col, (-lean, 0, 0))
    return o


def steering(r=.185, bus=False):
    """Steering wheel round the z axis, the driver looks along +z"""
    o = Mesh(); n = 44
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    flat = lambda t: 1 if bus else 1 - .07 * max(0, -math.sin(t)) ** 6
    tube(o, [(r * math.cos(t), r * math.sin(t) * flat(t), 0) for t in a], .0155, (.022, .022, .024), MATTE, 10, True)
    for t in (0.16, math.pi - .16):  # thicker grips
        tube(o, [(r * math.cos(t + k), r * math.sin(t + k), -.001) for k in np.linspace(-.28, .28, 7)], [.015, .0178, .0185, .0185, .0185, .0178, .015], (.03, .03, .033), MATTE, 10)
    cushion(o, (0, -.008, .012), (.155, .125, .06), (.03, .03, .033), soft=.6)
    lathe(o, [(0, .024, SILVER, METAL), (.004, .024, SILVER, METAL), (.004, .02, (.03, .03, .033), GLOSS), (.005, .001, (.03, .03, .033), GLOSS)], 20, (0, .0, -.02), (0, math.pi / 2, 0))
    for k in (-1, 1):
        box(o, (k * .125, .005, .012), (.11, .036, .018), SILVER, METAL, .006, taper=lambda x, y, z: (x, y * (1.25 - .25 * x * k), z))
        box(o, (k * .098, .005, .001), (.05, .028, .012), (.015, .015, .017), GLOSS, .004)
        for j in (-1, 1): box(o, (k * (.098 + j * .012), .005, -.006), (.017, .017, .004), (.2, .2, .21), MATTE, .002, 1)
        box(o, (k * .03, -.115, .014), (.022, .115, .016), SILVER, METAL, .005, rot=(0, 0, k * .13))
    return o


def cabin(s, body):
    """Everything inside, seen from the seat as well as through the windows. Returns the mesh and the places the game needs"""
    c = s["inside"]; o = Mesh()
    w = c["w"]; fl = c["floor"]; dz, dy = c["dash"]  # rear edge of the dashboard and height of its top
    x0 = c["x"]; ez, ey = c["eye"]
    accent = c.get("accent", SILVER); seats = c.get("seats", CLOTH)
    # floor, tunnel, firewall
    box(o, (0, fl - .02, (c["front"] + c["back"]) / 2), (w * 2 + .06, .04, c["front"] - c["back"]), (.02, .02, .022), MATTE, 0)
    # dashboard: one profile from the windscreen to the knees, drawn across the car
    zs = c["screen"]  # where the windscreen meets the dashboard
    prof = [(zs, dy - .015), (zs - .1, dy + .004), (dz + .16, dy + .002), (dz + .06, dy - .008), (dz + .018, dy - .035), (dz + .012, dy - .07), (dz + .03, dy - .12), (dz + .035, dy - .2), (dz + .06, dy - .27), (dz + .16, dy - .36), (dz + .3, dy - .4), (zs, dy - .42)]
    prism(o, prof, -w, w, SOFT, MATTE)
    prism(o, [(dz + .004, dy - .078), (dz + .004, dy - .088), (dz + .03, dy - .092), (dz + .03, dy - .074)], -w * .98, w * .98, accent, METAL)
    box(o, (0, fl + .25, zs - .02), (w * 2, .8, .04), (.02, .02, .022), MATTE, 0)
    # instruments: hood and dark glass; the picture on it is drawn by the game
    gx, gy, gz = x0, dy + .035, dz + .07
    hood = [(math.cos(t) * .17, math.sin(t) * .1) for t in np.linspace(-.12, math.pi + .12, 15)]
    m = Mesh(); outer = [(a * 1.0, b) for a, b in hood]; inner = [(a * .92, b * .86 - .004) for a, b in hood]
    prism(m, outer + inner[::-1], -.028, .08, SOFT, MATTE, "z")
    prism(m, [(a * .96, b * .93) for a, b in hood], .015, .06, BLACK, GLOSS, "z")
    tilt = matrix((.16, 0, 0)); o.join(m, (gx, gy - .055, gz), turn=tilt)
    dial = dict(at=[gx, round(gy - .055 + .0316, 4), round(gz + .0175, 4)], w=.272, h=.085, tilt=.16)
    # middle: screen, vents, controls, console with gear lever
    box(o, (0, dy + .045, dz + .075), (.27, .155, .018), BLACK, GLOSS, .008, rot=(.16, 0, 0))
    screen = dict(at=[0, round(dy + .0466, 4), round(dz + .065, 4)], w=.245, h=.132, tilt=.16)
    vent = lambda x, vw: (box(o, (x, dy - .043, dz + .022), (vw, .05, .03), (.015, .015, .016), MATTE, .008), [box(o, (x, dy - .043 + k * .013, dz + .006), (vw * .9, .003, .012), (.06, .06, .065), GLOSS, 0) for k in (-1, 0, 1)], box(o, (x, dy - .043, dz + .003), (.008, .03, .012), accent, METAL, .002, 1))
    for x in (-.075, .075): vent(x, .125)
    for k in (-1, 1): vent(k * (w - .1), .12)
    box(o, (0, dy - .165, dz + .03), (.25, .07, .03), (.014, .014, .015), GLOSS, .008)
    for k in (-1, 0, 1): lathe(o, [(0, .023, accent, METAL), (.018, .021, accent, METAL), (.018, .017, BLACK, GLOSS), (.0185, .001, BLACK, GLOSS)], 18, (k * .078, dy - .165, dz + .016), (0, math.pi / 2, 0))
    box(o, (-x0, dy - .2, dz + .035), (.4, .13, .012), tuple(v * .8 for v in SOFT), MATTE, .01); box(o, (-x0, dy - .15, dz + .026), (.1, .014, .012), accent, METAL, .004)
    cz = c.get("console", True)
    if cz:
        L = dz + .12 - (ez - .3); box(o, (0, fl + .15, dz + .12 - L / 2), (.2, .3, L), TRIM, MATTE, .03)
        box(o, (0, fl + .303, dz - .13), (.15, .012, .3), (.013, .013, .014), GLOSS, .006)
        tube(o, [(0, fl + .3, dz - .12), (0, fl + .4, dz - .135)], .009, SILVER, METAL); cushion(o, (0, fl + .425, dz - .138), (.05, .07, .055), (.025, .025, .027)); box(o, (0, fl + .32, dz - .12), (.09, .04, .1), (.02, .02, .022), MATTE, .015, taper=lambda x, y, z: (x * (1 - .35 * y), y, z * (1 - .35 * y)))
        cushion(o, (0, fl + .35, ez - .13), (.17, .12, .32), CLOTH)
        for k in (0, 1): lathe(o, [(0, .038, SILVER, METAL), (.004, .038, SILVER, METAL), (.004, .034, BLACK, MATTE), (-.05, .032, BLACK, MATTE), (-.05, .001, BLACK, MATTE)], 18, (0, fl + .307, dz - .3 + k * .085 - .06), (0, 0, math.pi / 2))
    else:
        box(o, (0, dy - .24, dz + .0), (.3, .22, .2), TRIM, MATTE, .03); tube(o, [(-.02, dy - .16, dz - .06), (-.02, dy - .07, dz - .13)], .009, SILVER, METAL); cushion(o, (-.02, dy - .05, dz - .14), (.05, .06, .055), (.025, .025, .027))
    # column, levers and pedals
    sz, sy, st = c["wheel"]; big = c.get('big') or not c.get('console', True); sy, sz = round(sy + (.03 if big else -.025), 4), round(sz - (.07 if big else .05), 4)  # within reach of the arms  # middle of the steering wheel and its lean
    ax = np.array([0, -math.sin(st), math.cos(st)])
    tube(o, [np.array([x0, sy, sz]) + ax * .045, np.array([x0, sy, sz]) + ax * .28], .042, (.022, .022, .024), MATTE, 12)
    for k in (-1, 1): p = np.array([x0, sy, sz]) + ax * .075; tube(o, [p + [k * .04, .01, 0], p + [k * .17, .035, .0]], [.008, .006], (.02, .02, .022), GLOSS, 8)
    for x, wd in ((x0 - .1, .05), (x0 + .02, .07), (x0 + .12, .06)): box(o, (x, fl + .13, dz + .25), (wd, .09, .015), (.03, .03, .032), MATTE, .004, 1, rot=(.6, 0, 0)); tube(o, [(x, fl + .15, dz + .26), (x, fl + .35, dz + .33)], .007, (.05, .05, .05), METAL, 6)
    # seats and belts
    sy_, sz_ = c["seat"]; sy_ -= .05; ey += .03
    red = "red" if seats[0] > 2 * seats[1] else ""
    put = [["seat" + red, x, sy_, sz_] for x in ((x0,) if c.get("one") else (x0, -x0))] + c.get("more_seats", []) + ([["bench", 0, *c["bench"]]] if "bench" in c else [])
    # doors: lining with arm rest, pull handle, pocket, loudspeaker; follows the body
    m = Mesh()
    for z1, z0 in c["doors"]:
        zz = np.linspace(z1, z0, 12)
        hs = [(fl - .02, .0), (fl + .2, .012), (dy - .2, .0), (dy - .1, -.012), (dy + .02, .012), (dy + .06, .05)]
        P = np.zeros((len(zz), len(hs), 3))
        for i, z in enumerate(zz):
            xb = float(body.edge_x(z)); yb = c.get("sill", dy + .03)
            for j, (h, e) in enumerate(hs): P[i, j] = (min(xb - .055, w + .035) + e - (.012 if 0 < j < 4 else 0), h + (yb - (dy + .03) if j > 3 else 0), z)
        for i in range(len(zz) - 1):
            for j in range(len(hs) - 1):
                a, b, d, e = P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]
                n = np.cross(b - a, e - a); n /= np.linalg.norm(n); n = n if n[0] < 0 else -n
                t = [[a, b, d], [a, d, e]]; t = [q if np.cross(q[1] - q[0], q[2] - q[0]) @ n > 0 else q[::-1] for q in t]
                m.add(t, [[n] * 3] * 2, [TRIM, TRIM, seats, SOFT, SOFT][j], MATTE)
        zm = (z0 + z1) / 2; xb = min(float(body.edge_x(zm)) - .055, w + .035)
        cushion(m, (xb - .045, dy - .215, zm - .05), (.09, .05, (z1 - z0) * .55), SOFT); box(m, (xb - .02, dy - .1, zm + .17), (.02, .022, .13), accent, METAL, .006); box(m, (xb - .035, fl + .1, zm), (.06, .13, (z1 - z0) * .6), TRIM, MATTE, .015)
        box(m, (xb - .06, dy - .185, zm + .1), (.05, .012, .16), (.013, .013, .014), GLOSS, .004)
    o.join(m).join(m, flip=True)
    # rear mirror, sun visors
    mz, my = c["mirror"]
    box(o, (0, my, mz), (.23, .065, .03), (.015, .015, .016), GLOSS, .014); box(o, (0, my, mz - .013), (.215, .052, .01), (.6, .63, .66), METAL, .004, 1, rot=(0, 0, 0)); tube(o, [(0, my + .02, mz + .015), (0, my + .06, mz + .06)], .008, (.02, .02, .02), MATTE)
    for x in (x0, -x0): box(o, (x, my + .062, mz - .15), (.34, .014, .12), tuple(v * .8 for v in s.get('lining', (.185, .185, .205))), MATTE, .008, rot=(.12, 0, 0))
    return o, dict(eye=[x0, ey, ez], wheel=[x0, sy, sz, st], dial=dial, screen=screen, seat=[x0, sy_, sz_], foot=[round(fl + .1, 3), round(dz + .12, 3)], put=put)


def tractor():
    """Cab of the tractor from the inside. The outside, with frame and panes, is made by realTractor in game/cars.js"""
    o = Mesh(); green = (.03, .12, .05)
    box(o, (0, 1.14, -.66), (1.14, .05, 1.48), (.025, .025, .027), MATTE, 0)
    box(o, (0, 1.36, .02), (.46, .5, .22), TRIM, MATTE, .05); box(o, (0, 1.66, -.01), (.52, .16, .24), SOFT, MATTE, .05, rot=(.35, 0, 0))
    box(o, (0, 1.70, -.128), (.40, .125, .012), BLACK, GLOSS, .012, rot=(.55, 0, 0))
    for k in (-1, 1):
        box(o, (k * .47, 1.38, -.88), (.20, .46, .94), TRIM, MATTE, .06); box(o, (k * .55, 1.36, -.2), (.05, .42, .5), TRIM, MATTE, .02)
        box(o, (k * .13, 1.20, -.12), (.09, .02, .12), (.05, .05, .05), METAL, .005, 1, rot=(-.6, 0, 0))
    tube(o, [(0, 1.40, -.05), (0, 1.60, -.43)], .035, (.022, .022, .024), MATTE, 12)
    for i, (c, z) in enumerate((((.55, .03, .02), -.55), ((.75, .5, .03), -.66), ((.03, .13, .5), -.77), ((.02, .02, .02), -.88))):  # levers of the hydraulics
        tube(o, [(-.46, 1.60, z), (-.45, 1.74, z + .03)], .007, SILVER, METAL, 8); cushion(o, (-.45, 1.76, z + .034), (.032, .05, .032), c)
    tube(o, [(.40, 1.58, -.5), (.38, 1.72, -.44)], .009, SILVER, METAL); cushion(o, (.38, 1.74, -.435), (.045, .05, .045), (.02, .02, .02))
    box(o, (0, 1.38, -1.37), (1.1, .44, .04), TRIM, MATTE, .01)
    seat(o, 0, 1.33, -.86, (.04, .075, .05))
    box(o, (0, 1.24, -.84), (.3, .2, .36), (.02, .02, .022), MATTE, .03)
    return o, dict(eye=[0, 2.02, -.80], wheel=[0, 1.64, -.47, .75], dial=dict(at=[0, 1.7044, -.1348], w=.36, h=.105, tilt=.55), seat=[0, 1.33, -.86], foot=[1.24, -.22], put=[])


def shared():
    """Parts that several vehicles have in common, stored once"""
    o = {}
    for k, f in (("seat", lambda m: seat(m, 0, 0, 0)), ("seatred", lambda m: seat(m, 0, 0, 0, (.20, .022, .02))), ("bench", lambda m: bench(m, 0, 0, 1.2)), ("busseat", busseat)):
        o[k] = Mesh(); f(o[k])
    o["steering"] = steering(); o["buswheel"] = steering(.225, True)
    return o


def busseat(o):
    """Double seat of the bus, invented colours"""
    c = (.03, .10, .13)
    for x in (-.23, .23):
        cushion(o, (x, -.04, .02), (.43, .09, .44), c); cushion(o, (x, .33, -.26), (.43, .72, .08), c, (-.14, 0, 0))
    box(o, (0, -.24, 0), (.12, .34, .3), (.10, .10, .105), MATTE, .01, 1); tube(o, [(-.42, .70, -.33), (-.38, .76, -.34), (.38, .76, -.34), (.42, .70, -.33)], .014, (.75, .42, .05), GLOSS, 8)
