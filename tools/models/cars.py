#!/usr/bin/env python3
"""Realistic cars and the bus -> game/cars.bin, game/cars.webp and game/bus.webp
Hatchback and Prius Hybrid from Open Robotics (Gazebo Fuel, CC0), the estate is the hatchback made longer, the panel van and the bus are our own.
python3 cars.py <folder with hatch/ red/ prius/> <out dir>      needs: pip install pillow numpy scipy (see README.md)

Alpha of the sheet says what a spot is: 255 = paint (takes the colour of the car), 128 = glass, 0 = everything else.
Same file layout as people.bin: uint32 length of the JSON head, the head, then the arrays."""
import json, math, pathlib, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd

SRC, OUT = map(pathlib.Path, sys.argv[1:3])
N = 1024
sheet = np.zeros((2 * N, 2 * N, 4), np.uint8)


def tex(name):
    return np.asarray(Image.open(SRC / name).convert("RGB")).astype(float)


def glass(rgb, seeds, tol):
    """Flood fill of the window areas: neighbours of nearly the same grey"""
    lum = rgb.mean(2)
    edge = nd.maximum_filter(lum, 3) - nd.minimum_filter(lum, 3) > tol
    lab, _ = nd.label(~edge)
    m = np.zeros(lum.shape, bool)
    for x, y in seeds:
        part = lab == lab[y, x]
        assert lab[y, x] and part.sum() < 90000, (x, y, part.sum())
        m |= part
    return nd.binary_closing(np.pad(m, 9), iterations=6)[9:-9, 9:-9]


def body(rgb, paint, win, at):
    """Write one car body to the sheet: dark glass, black rubber around it"""
    rgb = rgb.copy()
    paint = nd.binary_dilation(nd.binary_closing(paint, iterations=2), iterations=2)  # no bright rim between paint and lamps
    rgb[paint] = 255 * (rgb[paint] / 255) ** .7  # the painted shade is too strong, the game has its own light
    pillar = nd.binary_dilation(win, iterations=45) & ~win & ~paint & (rgb.mean(2) < 150) & (rgb.max(2) - rgb.min(2) < 25)
    rgb[pillar] *= .3
    frame = nd.binary_dilation(win, iterations=7) & ~win
    rgb[frame] = 16
    glow = nd.gaussian_filter(win.astype(float), 14)[win]
    rgb[win] = (np.array([[13, 16, 18]]) + 8 * glow[:, None])
    a = np.where(win, 128, np.where(paint & ~frame, 255, 0))
    x, y = at
    sheet[y:y + N, x:x + N] = np.dstack([rgb.clip(0, 255), a])


# hatchback: the red one differs from the white one exactly where there is paint
h, r = tex("hatch/materials/textures/hatchback.png"), tex("red/materials/textures/hatchback.png")
sat = lambda t: t.max(2) - t.min(2)
paint = (sat(r) > 25) & (sat(h) < 25)
paint[:, 522:762] = False  # floor
paint[640:, 762:] |= (h.mean(2) > 130)[640:, 762:] & (sat(h) < 25)[640:, 762:]  # no chrome on the tailgate
win = glass(h, [(296, 160), (300, 290), (300, 500), (425, 660), (840, 760)], 14)
body(h, paint, win, (0, 0))
# hybrid: grey and not dark = paint
p = tex("prius/materials/textures/Hybrid.png")
win = glass(p, [(365, 160), (250, 300), (250, 520), (370, 600)], 14)
paint = (sat(p) < 14) & (p.mean(2) > 62)
paint[:, :200] = (sat(p) < 14)[:, :200] & (p.mean(2) > 22)[:, :200]
paint[112:, 445:662] = False
paint[:272, 662:] = paint[338:560, 662:] = False  # what is left there is the mirror
body(p, paint, win, (N, 0))
# wheels, without the makers' badges
w = Image.open(SRC / "hatch/materials/textures/wheels3.png").convert("RGB")
d = ImageDraw.Draw(w)
for cx, cy, rad in ((128, 128, 11), (377, 122, 11), (383, 383, 12)):
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(52, 54, 57))
    d.ellipse([cx - rad + 3, cy - rad + 3, cx + rad - 3, cy + rad - 3], fill=(96, 99, 103))
w = np.asarray(w).astype(float)
w[256:, :256] *= .4  # tread
sheet[N:N + 512, N:N + 512, :3] = w

# ---- panel van ------------------------------------------------------------------
Q = 3  # drawn larger, then reduced
S = 189 * Q  # pixels per metre on the side
L, HW, BELT = 2.7, .985, 1.22
AXLES, RW, RA = (1.72, -1.62), .345, .44
rgb = Image.new("RGB", (N * Q, N * Q), (235, 235, 235))
msk = Image.new("L", (N * Q, N * Q), 255)
A, B = ImageDraw.Draw(rgb), ImageDraw.Draw(msk)


def poly(f, pts, col, m=0):
    q = [f(*k) for k in pts]
    A.polygon(q, fill=col)
    B.polygon(q, fill=m)


def line(f, pts, col=(70, 72, 75), wd=.012, k=S):
    A.line([f(*q) for q in pts], fill=col, width=max(1, round(wd * k)), joint="curve")


def rounded(pts, r, n=5):
    o = []
    for i, p1 in enumerate(pts):
        p0, p2 = pts[i - 1], pts[(i + 1) % len(pts)]
        a, b = [tuple(p1[k] + (q[k] - p1[k]) * min(r / math.dist(p1, q), .5) for k in (0, 1)) for q in (p0, p2)]
        o += [tuple((1 - t) ** 2 * a[k] + 2 * t * (1 - t) * p1[k] + t * t * b[k] for k in (0, 1)) for t in np.linspace(0, 1, n)]
    return o


RUB, PLA, GLS = (14, 14, 15), (38, 39, 41), (17, 20, 23)
side = lambda z, y: ((z + L) * S, (2.4 - y) * S)
for i in range(int(2.4 * S)):  # soft light from above
    y = 2.4 - i / S
    A.line([(0, i), (N * Q, i)], fill=(int(238 - 60 * max(0, (1.0 - y))),) * 3)
poly(side, [(-L, .1), (L, .1), (L, .4), (-L, .4)], PLA)
poly(side, [(-L, .1), (-2.42, .1), (-2.42, .62), (-L, .62)], PLA)
poly(side, [(L, .1), (2.3, .1), (2.36, .6), (L, .66)], PLA)
poly(side, [(-1.1, .74), (1.2, .74), (1.2, .8), (-1.1, .8)], PLA)
for z in AXLES:
    poly(side, [(z + .485 * math.cos(t), .35 + .485 * math.sin(t)) for t in np.linspace(-.6, 3.75, 40)], PLA)
    poly(side, [(z + RA * math.cos(t), .35 + RA * math.sin(t)) for t in np.linspace(-.8, 3.95, 40)], (6, 6, 6))
door = [(.38, 1.27), (.38, 1.92), (1.22, 1.92), (1.78, 1.40), (1.80, 1.27)]
poly(side, rounded([(z + (.03 if z > 1 else -.03) , y + (.035 if y > 1.3 else -.03)) for z, y in door], .1), RUB)
poly(side, rounded(door, .08), GLS, 128)
line(side, [(1.28, 1.84), (1.28, 1.27)], RUB, .035)
line(side, [(.3, .42), (.3, 2.02), (1.2, 2.02), (1.92, 1.36), (1.92, 1.05), (1.66, .84), (1.24, .8), (1.22, .42)])  # front door
line(side, [(.22, .42), (.22, 2.04), (-1.1, 2.04), (-1.1, .74), (-1.06, .42)])  # sliding door
line(side, [(.22, 1.2), (-2.4, 1.2)], (110, 112, 115), .03)
line(side, [(-1.1, 1.2), (-2.4, 1.2)], (30, 30, 32), .012)
line(side, [(-2.5, .62), (-2.5, 2.1)])
for z in (.45, .04):
    poly(side, rounded([(z, 1.06), (z + .2, 1.06), (z + .2, 1.11), (z, 1.11)], .02), RUB)
poly(side, rounded([(2.36, .86), (L, .8), (L, 1.02), (2.3, 1.08)], .04), (200, 204, 208))
poly(side, [(2.44, .9), (L, .86), (L, .97), (2.42, 1.02)], (120, 126, 132))
poly(side, rounded([(-L, .85), (-2.56, .85), (-2.56, 1.4), (-L, 1.4)], .03), (120, 14, 12))
line(side, [(2.0, 1.12), (2.0, 1.16)], (225, 120, 20), .07)
top_ = lambda z, x: ((z + L) * S, (2.45 + x) * S)
A.rectangle([0, 2.41 * S, N * Q, 3.55 * S], fill=(244, 244, 244))
B.rectangle([0, 2.41 * S, N * Q, 3.55 * S], fill=255)
poly(top_, [(1.2, -.03), (1.2, .84), (2.08, .93), (2.13, .5), (2.14, -.03)], RUB)
poly(top_, [(1.25, -.03), (1.25, .78), (2.0, .86), (2.03, .5), (2.04, -.03)], GLS, 128)
line(top_, [(2.05, .1), (1.99, .8)], RUB, .02)
line(top_, [(2.2, 0), (2.2, .8), (2.56, .74)], (90, 92, 95), .01)
for x in (.25, .5):
    line(top_, [(-2.4, x), (.9, x)], (205, 206, 207), .03)
F, FO = 250 * Q, (1.02 * 250 * Q, 1022 * Q)
front = lambda x, y: (FO[0] + x * F, FO[1] - y * F)
A.rectangle([0, 675 * Q, 522 * Q, N * Q], fill=(222, 222, 222))
B.rectangle([0, 675 * Q, 522 * Q, N * Q], fill=255)
poly(front, [(-1.02, .1), (1.02, .1), (1.02, .56), (-1.02, .56)], PLA)
poly(front, rounded([(-.5, .22), (.5, .22), (.56, .42), (-.56, .42)], .05), RUB)
poly(front, rounded([(-.5, .68), (.5, .68), (.56, .93), (-.56, .93)], .05), RUB)
for y in (.74, .8, .86):
    line(front, [(-.5, y), (.5, y)], (92, 95, 98), .014, F)
poly(front, [(-.26, .46), (.26, .46), (.26, .57), (-.26, .57)], (232, 232, 228))
for k in (-1, 1):
    poly(front, rounded([(k * .6, .72), (k * 1.0, .78), (k * 1.0, 1.02), (k * .62, .95)], .05), (60, 64, 68))
    poly(front, rounded([(k * .63, .755), (k * .98, .81), (k * .98, .98), (k * .65, .92)], .04), (196, 201, 206))
    A.ellipse([*front(k * .76 - .06, .91), *front(k * .76 + .06, .79)], fill=(244, 247, 250), outline=(90, 94, 98), width=2 * Q)
    A.ellipse([*front(k * .8 - .05, .4), *front(k * .8 + .05, .3)], fill=(170, 175, 180))
RO = 205 * Q
RB, RO0 = 145 * Q, ((530 + 150) * Q, 1022 * Q)
rear = lambda x, y: (RO0[0] + x * RB, RO0[1] - y * RB)
A.rectangle([524 * Q, 675 * Q, 836 * Q, N * Q], fill=(214, 214, 214))
B.rectangle([524 * Q, 675 * Q, 836 * Q, N * Q], fill=255)
poly(rear, [(-1.06, .1), (1.06, .1), (1.06, .55), (-1.06, .55)], PLA)
line(rear, [(0, .55), (0, 2.12)], wd=.016, k=RB)
line(rear, [(-.8, .55), (-.8, 2.1), (.8, 2.1), (.8, .55)], wd=.014, k=RB)
for k in (-1, 1):
    w4 = [(k * .1, 1.32), (k * .7, 1.32), (k * .66, 1.92), (k * .1, 1.92)]
    poly(rear, rounded([(x + (k * .03 if abs(x) > .3 else -k * .03), y + (.03 if y > 1.5 else -.03)) for x, y in w4], .08), RUB)
    poly(rear, rounded(w4, .07), GLS, 128)
    poly(rear, rounded([(k * .84, .85), (k * 1.03, .85), (k * 1.03, 1.42), (k * .86, 1.42)], .03), (128, 14, 12))
    poly(rear, [(k * .85, 1.02), (k * 1.03, 1.02), (k * 1.03, 1.12), (k * .85, 1.12)], (225, 218, 210))
    poly(rear, [(k * .85, 1.14), (k * 1.03, 1.14), (k * 1.03, 1.22), (k * .85, 1.22)], (214, 110, 20))
poly(rear, [(-.26, .62), (.26, .62), (.26, .73), (-.26, .73)], (232, 232, 228))
poly(rear, rounded([(.04, 1.0), (.16, 1.0), (.16, 1.05), (.04, 1.05)], .02), RUB)
# plain dark and plain grey patches for the small parts
A.rectangle([850 * Q, 700 * Q, 930 * Q, 1000 * Q], fill=(12, 12, 13)); B.rectangle([850 * Q, 700 * Q, 930 * Q, 1000 * Q], fill=0)
A.rectangle([940 * Q, 700 * Q, 1020 * Q, 1000 * Q], fill=(14, 17, 19)); B.rectangle([940 * Q, 700 * Q, 1020 * Q, 1000 * Q], fill=128)
van = np.dstack([np.asarray(rgb.resize((N, N), Image.LANCZOS)), np.asarray(msk.resize((N, N), Image.BOX))])
sheet[N:, :N] = van


def top(z):
    return float(np.interp(z, [-2.7, -2.66, -2.55, -2.3, .7, 1.1, 1.28, 2.1, 2.3, 2.5, 2.62, 2.7], [2.05, 2.12, 2.17, 2.2, 2.2, 2.16, 2.09, 1.27, 1.17, 1.06, .97, .86]))


def half(z):
    return float(np.interp(z, [-2.7, -2.66, -2.58, -2.4, 1.6, 2.1, 2.4, 2.55, 2.64, 2.7], [.9, .94, .97, .985, .985, .965, .93, .88, .82, .73]))


def floor(z):
    y = .26
    for a in AXLES:
        if abs(z - a) < RA:
            y = max(y, .35 + math.sqrt(RA * RA - (z - a) ** 2))
    return y


def section(z):
    t, b, hw = top(z), floor(z), half(z)
    rad = float(np.interp(z, [-2.7, -2.5, 1, 1.4, 2.1, 2.7], [.08, .16, .16, .07, .1, .1]))
    wd = lambda y: hw - .035 * max(0, .5 - y) / .5 - .105 * max(0, y - BELT) ** 1.15
    ys = np.linspace(b, t - rad, 10)
    o = [(wd(y), y) for y in ys]
    xe = wd(t - rad)
    o += [(xe - rad * (1 - math.cos(a)), t - rad + rad * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)[1:]]
    xr = o[-1][0]
    o += [(xr * (1 - s), t + .035 * (1 - (1 - s) ** 2)) for s in (.33, .66, 1)]
    return o


def van_mesh():
    zs = {-2.7, -2.66, -2.6, -2.5, -2.3, .7, 1.1, 1.28, 1.5, 1.8, 2.1, 2.3, 2.42, 2.52, 2.6, 2.66, 2.7, -.9, -.3, .3}
    for a in AXLES:
        zs |= {round(a + RA * math.cos(t), 4) for t in np.linspace(0, math.pi, 13)} | {round(a + (RA + .004) * k, 4) for k in (-1, 1)}
    return loft(sorted(zs), section)


def loft(zs, section):
    """Body from half outlines along z, both ends closed flat"""
    R_ = [section(z) for z in zs]
    tri = []
    for k in (1, -1):
        P = [[(k * x, y, z) for x, y in s] for z, s in zip(zs, R_)]
        for i in range(len(zs) - 1):
            for j in range(len(P[0]) - 1):
                q = [P[i][j], P[i][j + 1], P[i + 1][j + 1], P[i + 1][j]]
                tri += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if k > 0 else [[q[2], q[1], q[0]], [q[3], q[2], q[0]]]
        for i, s in ((0, -1), (-1, 1)):  # flat ends
            c = P[i]
            for j in range(len(c) - 1):
                a, b, m0, m1 = c[j], c[j + 1], (0, c[j][1], c[j][2]), (0, c[j + 1][1], c[j + 1][2])
                for t in ([a, b, m1], [a, m1, m0]):
                    tri.append(t if s * k > 0 else t[::-1])
    return np.array(tri, float)


def van_uv(p, n):
    x, y, z = p
    ax = np.abs(n)
    if n[2] > .72 and z > 2.3:
        u, v = front(x, y)
    elif n[2] < -.72:
        u, v = rear(-x, y)
    elif ax[0] > .6 or (ax[0] > ax[1] and ax[0] > .35):
        u, v = side(z, y)
    else:
        u, v = top_(z, abs(x))
    return u / Q / N, v / Q / N


def smooth(tri, crease=48):
    """Corner normals: average of the faces at the same place that do not turn away too far"""
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ar = np.linalg.norm(fn, axis=1)
    keep = ar > 1e-9
    tri, fn, ar = tri[keep], fn[keep], ar[keep]
    un = fn / ar[:, None]
    at = {}
    for i, t in enumerate(tri):
        for p in t:
            at.setdefault(tuple(np.round(p, 4)), []).append(i)
    c = math.cos(math.radians(crease))
    nor = np.zeros_like(tri)
    for i, t in enumerate(tri):
        for k, p in enumerate(t):
            f = np.array(at[tuple(np.round(p, 4))])
            f = f[un[f] @ un[i] > c]
            v = fn[f].sum(0)
            nor[i, k] = v / np.linalg.norm(v)
    return tri, un, nor, keep


def box(c, s):
    o = []
    c, s = np.array(c), np.array(s) / 2
    for ax in range(3):
        for sg in (-1, 1):
            a, b = (ax + 1) % 3, (ax + 2) % 3
            q = []
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = c.copy(); p[ax] += sg * s[ax]; p[a] += u * s[a]; p[b] += v * s[b]; q.append(p)
            q = q if sg > 0 else q[::-1]
            o += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return np.array(o)


# ---- OBJ files ------------------------------------------------------------------
def obj(path, scale):
    V, T, G, g = [], [], {}, ""
    for l in open(path):
        q = l.split()
        if not q: continue
        if q[0] == "v": x, y, z = map(float, q[1:4]); V.append((x * scale, z * scale, -y * scale))  # front is -y there and +z here
        if q[0] == "vt": T.append((float(q[1]), 1 - float(q[2])))
        if q[0] == "g": g = q[1]
        if q[0] == "f":
            k = [tuple(int(a) - 1 for a in w.split("/")[:2]) for w in q[1:]]
            for i in range(1, len(k) - 1):
                G.setdefault(g, []).append([k[0], k[i], k[i + 1]])
    return {g: (np.array([[V[a] for a, _ in f] for f in F]), np.array([[T[b] for _, b in f] for f in F])) for g, F in G.items()}


def cell(uv, x, y, s):
    return np.array([x, y]) + np.clip(uv, .001, .999) * s


head, blob = {"cars": {}}, b""


def put(a):
    global blob
    at = len(blob)
    b = a.tobytes()
    blob += b + b"\0" * (-len(b) % 4)
    return [at, a.size]


def mesh(tri, uv, crease=48):
    tri, un, nor, keep = smooth(tri, crease)
    P = np.concatenate([tri, nor, uv[keep]], 2).reshape(-1, 8)
    key = np.round(P * [1e4, 1e4, 1e4, 100, 100, 100, 1e4, 1e4]).astype(int)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    P = P[first]
    q = 1e-4 if np.abs(P[:, :3]).max() < 3.2 else 2e-4  # step in metres, 16 bit reach 3.27 m or 6.55 m
    assert np.abs(P[:, :3]).max() < 6.5, "too long for 16 bit"
    n4 = np.concatenate([P[:, 3:6] * 127, np.zeros((len(P), 1))], 1)
    return {"n": len(P), "q": q, "i": put(inv.reshape(-1).astype("<u2")), "pos": put(np.round(P[:, :3] / q).astype("<i2")), "nrm": put(np.round(n4).astype("i1")), "uv": put(np.round(P[:, 6:] * 65535).astype("<u2"))}


def wheel(tri, uv):
    c = (tri.reshape(-1, 3).min(0) + tri.reshape(-1, 3).max(0)) / 2
    return tri - c, c


def car(name, parts, wheels, body_at, warp=None, front_wheel=None):
    tri = np.concatenate([p[0] for p in parts]); uv = np.concatenate([p[1] for p in parts])
    w, c = wheel(*wheels["front"])
    f, r = c, wheel(*wheels["rear"])[1]
    rad = (w[..., 1].max() - w[..., 1].min()) / 2
    if warp:
        tri = np.apply_along_axis(warp, 2, tri); f, r = np.array(warp(f)), np.array(warp(r))
    lift = rad - f[1]
    mid = (tri[..., 2].min() + tri[..., 2].max()) / 2
    tri = tri + [0, lift, -mid]
    m = {"body": mesh(tri, uv), "wheel": mesh(w, wheels["front"][1], 40), "r": round(rad, 3), "len": round(np.ptp(tri[..., 2]), 2),
         "w": [[round(k * abs(q[0]), 3), round(rad, 3), round(q[2] - mid, 3)] for q in (f, r) for k in (1, -1)]}
    head["cars"][name] = m
    print(name, len(tri), "+", len(w), "triangles, size", np.ptp(tri.reshape(-1, 3), axis=0).round(2), "wheels", m["w"])


def left(part, lo=0):  # the wheel on the +x side
    t, u = part
    k = t[..., 0].mean(1) > lo
    return t[k], u[k]


H = obj(SRC / "hatch/meshes/hatchback.obj", .0254)
RIMS = {"five": (-249 / 512, 0), "disc": (0, 0), "six": (6 / 512, 261 / 512)}  # three rims on the sheet, the meshes use "disc"


def wu(p, rim="six"):
    uv = p[1].copy()
    face = (uv[:, :, 0] > .5).all(1) & (uv[:, :, 1] < .5).all(1)
    uv[face] += RIMS[rim]
    return p[0], cell(uv, .5, .5, .25)


rims = lambda a, b, rim: {"front": wu(a, rim), "rear": wu(left(b), rim)}
hw = rims(H["Wheel_Front_Right"], H["Wheels_Rear"], "six")
up = lambda t: t * [.96, 1, 1] + np.stack([t[..., 0] * 0, np.maximum(0, t[..., 1] - .55) * .1, t[..., 0] * 0], -1)  # a little taller and narrower
hb = [(up(H["Hatchback"][0]), cell(H["Hatchback"][1], 0, 0, .5))]
car("hatch", hb, hw, None)
rz = wheel(*hw["rear"])[1][2]


def estate(p):  # longer behind the rear axle and between the axles, roof stays high to the end
    x, y, z = p
    if y > .95 and z < rz + .5: y += .05 * min(1, (rz + .5 - z) / .6) * min(1, (y - .95) / .3)
    if z < rz: z = rz + (z - rz) * 1.55
    elif z > rz + .4: z += .16
    else: z += .16 * (z - rz) / .4
    return x, y, z


car("estate", hb, rims(H["Wheel_Front_Right"], H["Wheels_Rear"], "five"), None, estate)
Z = obj(SRC / "prius/meshes/Hybrid.obj", .01)
glassuv = np.full(Z["Hybrid_Windows"][1].shape, 0.) + [980 / 2048, .5 + 850 / 2048]
car("hybrid", [(Z["Hybrid"][0], cell(Z["Hybrid"][1], .5, 0, .5)), (Z["Hybrid_Windows"][0], glassuv)], rims(Z["Wheel_Front_Left_"], Z["Wheels_Rear"], "five"), None)
v = van_mesh()
fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-9)[:, None]
vu = np.array([[van_uv(p, n) for p in t] for t, n in zip(v, fn)]) * .5 + [0, .5]
extra = np.concatenate([box((0, .55, 0), (1.5, .56, 5.1))] + [box((k * 1.09, 1.36, 1.83), (.15, .25, .09)) for k in (-1, 1)] + [box((k * .99, 1.3, 1.83), (.1, .05, .06)) for k in (-1, 1)])
eu = np.full((len(extra), 3, 2), 0.) + [890 / 2048, .5 + 850 / 2048]
grow = RW / .32
vf, vr = hw["front"][0], hw["rear"][0]
ww = lambda part, z: ((wheel(*part)[0] * [1, grow, grow]) + [.86, RW, z], part[1])
car("van", [(v, vu), (extra, eu)], {"front": ww(hw["front"], AXLES[0]), "rear": ww(hw["rear"], AXLES[1])}, None)

# ---- line bus, low floor, 9.4 m: its own sheet, two different sides ---------------
BN, BQ, BL, BW = 2048, 2, 4.7, 1.24
BS = 216 * BQ
BAX, BRA, BRW = (2.75, -2.6), .57, .48
rgb = Image.new("RGB", (BN * BQ, BN * BQ), (241, 239, 230)); msk = Image.new("L", rgb.size, 255)
A, B = ImageDraw.Draw(rgb), ImageDraw.Draw(msk)
TEAL, GAP = (43, 140, 134), (60, 62, 64)
DOORS, PANES = ((3.44, 4.3), (-.95, .25)), {}
for right in (0, 1):
    y0 = 3.0 + right * 2.98
    f = lambda z, y, y0=y0: ((z + BL + .03) * BS, (y0 - y) * BS)
    ln = lambda pts, col=GAP, wd=.014: line(f, pts, col, wd, BS)
    poly(f, [(-BL - .03, .1), (BL + .03, .1), (BL + .03, .78), (-BL - .03, .78)], TEAL, 255)
    poly(f, [(-BL - .03, .78), (BL + .03, .78), (BL + .03, .82), (-BL - .03, .82)], (226, 170, 60), 255)
    poly(f, [(-BL - .03, .1), (BL + .03, .1), (BL + .03, .36), (-BL - .03, .36)], PLA)
    for z in np.arange(-4.2, 4.3, .94):  # flaps and panels
        ln([(z, .37), (z, 1.18)], (150, 150, 146) if z % 2 < 1 else GAP, .008)
    ln([(-BL, 1.0), (BL, 1.0)], (190, 188, 182), .008)
    poly(f, [(-4.62, 1.2), (BL + .03, 1.2), (BL + .03, 2.52), (-4.5, 2.52), (-4.62, 2.4)], RUB)
    doors = DOORS if right else ()
    cuts = [-4.5, -3.05, -1.6, -.95, .25, 1.75, 3.3] if right else [-4.5, -3.05, -1.6, -.1, 1.4, 2.9, 4.3]
    P = []
    for a, b in zip(cuts, cuts[1:]):
        if (a, b) != (-.95, .25) or not right: P.append((a + .035, b - .035))
    for a, b in P:
        poly(f, rounded([(a, 1.27), (a, 2.45), (b, 2.45), (b, 1.27)], .06), GLS, 128)
        ln([(a + .05, 2.08), (b - .05, 2.08)], (34, 36, 38), .018)
    PANES["right" if right else "left"] = [[round(a, 3), round(b, 3)] for a, b in P]
    poly(f, [(4.4, 1.3), (BL + .03, 1.25), (BL + .03, 2.45), (4.4, 2.45)], GLS, 128)
    if not right:
        ln([(3.4, .4), (3.4, 1.2)]); ln([(4.35, .4), (4.35, 2.5)], RUB, .05)
    for a, b in doors:
        poly(f, rounded([(a - .05, .33), (a - .05, 2.5), (b + .05, 2.5), (b + .05, .33)], .05), RUB)
        m = (a + b) / 2
        for p, q in ((a, m - .02), (m + .02, b)):
            poly(f, rounded([(p + .03, .42), (p + .03, 2.36), (q - .03, 2.36), (q - .03, .42)], .06), GLS, 128)
            ln([(p + .08, .95), (p + .08, 1.75)], (226, 170, 60), .026)
        ln([(m, .36), (m, 2.42)], (44, 46, 48), .02)
    for z in BAX:
        for r_, c in ((BRA + .05, PLA), (BRA, (6, 6, 6))):
            poly(f, [(z + r_ * math.cos(t), BRW + r_ * math.sin(t)) for t in np.linspace(-.8, 3.95, 40)], c)
    for z in (-3.6, -1.7, .7, 4.38):
        poly(f, rounded([(z, .84), (z + .1, .84), (z + .1, .88), (z, .88)], .015), (222, 120, 24))
    poly(f, [(-BL - .03, .8), (-4.62, .8), (-4.62, 1.5), (-BL - .03, 1.5)], (128, 14, 12))
BF = lambda cx: (lambda x, y: ((cx + x) * BS, (8.97 - y) * BS))
bf, br = BF(1.3), BF(3.95)
for f, back in ((bf, 0), (br, 1)):
    ln = lambda pts, col=GAP, wd=.014: line(f, pts, col, wd, BS)
    poly(f, [(-1.28, .1), (1.28, .1), (1.28, .78), (-1.28, .78)], TEAL, 255)
    poly(f, [(-1.28, .78), (1.28, .78), (1.28, .82), (-1.28, .82)], (226, 170, 60), 255)
    poly(f, [(-1.28, .1), (1.28, .1), (1.28, .4), (-1.28, .4)], PLA)
    poly(f, [(-.26, .45), (.26, .45), (.26, .56), (-.26, .56)], (232, 232, 228))
    if not back:
        poly(f, [(-1.28, 1.2), (1.28, 1.2), (1.28, 2.75), (-1.28, 2.75)], RUB)
        poly(f, rounded([(-1.22, 1.27), (1.22, 1.27), (1.22, 2.34), (-1.22, 2.34)], .07), GLS, 128)
        poly(f, rounded([(-1.05, 2.38), (1.05, 2.38), (1.05, 2.7), (-1.05, 2.7)], .04), (17, 18, 20), 128)
        for x in (-.95, -.05):  # wipers
            ln([(x, 1.24), (x + .72, 1.36)], (30, 31, 33), .035)
        for y in (.9, .96, 1.02): ln([(-.5, y), (.5, y)], GAP, .022)
        ln([(-1.1, 1.12), (1.1, 1.12)])
        for k in (-1, 1):
            poly(f, rounded([(k * .56, .5), (k * 1.12, .54), (k * 1.14, .76), (k * .6, .7)], .05), (52, 56, 60))
            for x, r_ in ((.71, .072), (.92, .082)):
                a, b = f(k * x - r_, .625 + r_), f(k * x + r_, .625 - r_)
                A.ellipse([*a, *b], fill=(205, 211, 216), outline=(110, 114, 118), width=3 * BQ)
                A.ellipse([*f(k * x - r_ * .5, .625 + r_ * .5), *f(k * x + r_ * .5, .625 - r_ * .5)], fill=(243, 246, 249))
            poly(f, [(k * 1.04, .57), (k * 1.11, .58), (k * 1.12, .72), (k * 1.05, .71)], (225, 125, 28))
    else:
        poly(f, rounded([(-1.0, 1.62), (1.0, 1.62), (.95, 2.42), (-.95, 2.42)], .1), RUB)
        poly(f, rounded([(-.95, 1.67), (.95, 1.67), (.9, 2.37), (-.9, 2.37)], .08), GLS, 128)
        ln([(-.85, .84), (-.85, 1.5), (.85, 1.5), (.85, .84)])
        for y in np.arange(.95, 1.4, .07): ln([(-.6, y), (.6, y)], (42, 44, 46), .028)
        for k in (-1, 1):
            for y, c in ((.88, (150, 16, 13)), (1.08, (222, 120, 24)), (1.28, (150, 16, 13)), (.68, (222, 216, 208))):
                A.ellipse([*f(k * 1.06 - .075, y + .075), *f(k * 1.06 + .075, y - .075)], fill=c, outline=(40, 40, 42), width=3 * BQ)
                B.ellipse([*f(k * 1.06 - .075, y + .075), *f(k * 1.06 + .075, y - .075)], fill=0)
# wheel, dark and plain patches
WX, WY, WR = 6.1 * BS, 6.75 * BS, .62 * BS
ring = lambda r, c: A.ellipse([WX - WR * r, WY - WR * r, WX + WR * r, WY + WR * r], fill=c)
B.rectangle([5.4 * BS, 6.05 * BS, 6.8 * BS, 7.45 * BS], fill=0); A.rectangle([5.4 * BS, 6.05 * BS, 6.8 * BS, 7.45 * BS], fill=(24, 24, 25))
for r_, c in ((1, (24, 24, 25)), (.9, (31, 31, 32)), (.87, (25, 25, 26)), (.66, (70, 72, 75)), (.64, (176, 178, 180)), (.57, (120, 122, 125)), (.55, (164, 166, 168))): ring(r_, c)
for i in range(10):
    t = i * .6283
    x, y = WX + WR * .45 * math.cos(t), WY + WR * .45 * math.sin(t); A.ellipse([x - WR * .055, y - WR * .055, x + WR * .055, y + WR * .055], fill=(28, 28, 29))
    x, y = WX + WR * .29 * math.cos(t + .3), WY + WR * .29 * math.sin(t + .3); A.ellipse([x - WR * .03, y - WR * .03, x + WR * .03, y + WR * .03], fill=(92, 94, 97))
for r_, c in ((.21, (104, 106, 109)), (.19, (140, 142, 145)), (.08, (90, 92, 95))): ring(r_, c)
A.rectangle([7.0 * BS, 6.1 * BS, 7.6 * BS, 7.4 * BS], fill=(13, 13, 14)); B.rectangle([7.0 * BS, 6.1 * BS, 7.6 * BS, 7.4 * BS], fill=0)
bus = np.dstack([np.asarray(rgb.resize((BN, BN), Image.LANCZOS)), np.asarray(msk.resize((BN, BN), Image.BOX))])


def bus_section(z):
    b, t = .3, float(np.interp(z, [-4.7, -4.62, -4.45, 4.3, 4.55, 4.7], [2.8, 2.87, 2.9, 2.9, 2.87, 2.78]))
    hw = float(np.interp(z, [-4.7, -4.64, -4.5, 4.2, 4.45, 4.6, 4.67, 4.7], [1.14, 1.2, BW, BW, 1.225, 1.18, 1.13, 1.08]))
    for a in BAX:
        if abs(z - a) < BRA: b = max(b, BRW + math.sqrt(BRA ** 2 - (z - a) ** 2))
    r = float(np.interp(z, [-4.7, -4.45, 4.3, 4.7], [.1, .2, .2, .1])); wd = lambda y: hw - .05 * max(0, y - 1.2) / 1.5
    o = [(wd(y), y) for y in np.linspace(b, t - r, 12)]
    o += [(wd(t - r) - r * (1 - math.cos(a)), t - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)[1:]]
    return o + [(o[-1][0] * (1 - s), t + .04 * (1 - (1 - s) ** 2)) for s in (.33, .66, 1)]


zs = {-4.7, -4.67, -4.62, -4.55, -4.45, -1.2, 0, 1.2, 3.8, 4.2, 4.35, 4.45, 4.55, 4.62, 4.67, 4.7}
for a in BAX: zs |= {round(a + BRA * math.cos(t), 4) for t in np.linspace(0, math.pi, 15)} | {round(a + (BRA + .004) * k, 4) for k in (-1, 1)}
v = loft(sorted(zs), bus_section)
fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-9)[:, None]


def bus_uv(p, n):
    x, y, z = p
    if n[2] > .6: u, w = bf(x, y)
    elif n[2] < -.6: u, w = br(-x, y)
    elif abs(n[0]) > .45: u, w = (z + BL + .03) * BS, ((3.0 if x > 0 else 5.98) - y) * BS
    else: u, w = (7.75 + abs(x) * .8) * BS, (6.1 + (z + BL) * .14) * BS  # roof: plain paint
    return u / BQ / BN, w / BQ / BN


vu = np.array([[bus_uv(p, n) for p in t] for t, n in zip(v, fn)])
rake = v[..., 2] > 4.2
v[..., 2] -= rake * np.maximum(0, v[..., 1] - 1.15) * .09 * (v[..., 2] - 4.2) / .5  # windscreen leans back
spot = lambda t, x, y: np.full((len(t), 3, 2), 0.) + [x * BS / BQ / BN, y * BS / BQ / BN]
blk = np.concatenate([box((0, .75, 0), (2.0, .85, 8.9))] + [np.concatenate([box((k * 1.4, 1.98, 4.72), (.17, .42, .12)), box((k * 1.4, 1.65, 4.72), (.17, .26, .12)), box((k * 1.29, 2.2, 4.6), (.39, .05, .3))]) for k in (-1, 1)])
wht = np.concatenate([box((0, 3.0, -1.5), (1.7, .2, 2.7)), box((0, 2.97, 2.2), (.8, .09, .8)), box((0, 2.97, -3.7), (.8, .09, .7))])
o = wht[:, :, 1] > 3.05; wht[..., 0] *= np.where(o, .9, 1); wht[..., 2] += np.where(o, -.12 * np.sign(wht[..., 2] + 1.5), 0)
tri = np.concatenate([v, blk, wht]); uv = np.concatenate([vu, spot(blk, 7.3, 6.7), spot(wht, 8.0, 6.7)])
prof = [(-.15, .3), (-.15, .455), (-.12, .48), (.12, .48), (.15, .455), (.15, .31), (.1, .295), (.05, .13), (.13, .1), (.14, .001)]
n, wt, wu_ = 28, [], []
pt = lambda i, j: (prof[j][0], prof[j][1] * math.sin(i / n * 2 * math.pi), prof[j][1] * math.cos(i / n * 2 * math.pi))
for i in range(n):
    for j in range(len(prof) - 1):
        q = [pt(i, j), pt(i, j + 1), pt(i + 1, j + 1), pt(i + 1, j)]
        for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
            wt.append(t); wu_.append([((WX + p[2] / .48 * WR) / BQ / BN, (WY - p[1] / .48 * WR) / BQ / BN) for p in t])
wt, wu_ = np.array(wt), np.array(wu_)
c = np.cross(wt[:, 1] - wt[:, 0], wt[:, 2] - wt[:, 0]); print("bus wheel outward", ((c * wt.mean(1)).sum(1) >= -1e-9).mean())
head["cars"]["bus"] = {"body": mesh(tri, uv), "wheel": mesh(wt, wu_, 35), "r": BRW, "len": 9.4, "panes": PANES, "w": [[k * 1.06, BRW, z] for z in BAX for k in (1, -1)]}
print("bus", len(tri), "+", len(wt), "triangles, size", np.ptp(tri.reshape(-1, 3), axis=0).round(2))

js = json.dumps(head, separators=(",", ":")).encode()
js += b" " * (-len(js) % 4)
(OUT / "cars.bin").write_bytes(struct.pack("<I", len(js)) + js + blob)
Image.fromarray(sheet, "RGBA").save(OUT / "cars.webp", quality=84, method=6, alpha_quality=95, exact=True)
Image.fromarray(bus, "RGBA").save(OUT / "bus.webp", quality=84, method=6, alpha_quality=95, exact=True)
print("bytes", (OUT / "cars.bin").stat().st_size, (OUT / "cars.webp").stat().st_size, (OUT / "bus.webp").stat().st_size)
