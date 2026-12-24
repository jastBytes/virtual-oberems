#!/usr/bin/env python3
"""Realistic cars -> game/cars.bin and game/cars.webp
Hatchback and Prius Hybrid from Open Robotics (Gazebo Fuel, CC0), the estate is the hatchback made longer, the panel van is our own.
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
    zs = sorted(zs)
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
    n4 = np.concatenate([P[:, 3:6] * 127, np.zeros((len(P), 1))], 1)
    return {"n": len(P), "i": put(inv.reshape(-1).astype("<u2")), "pos": put(np.round(P[:, :3] * 1e4).astype("<i2")), "nrm": put(np.round(n4).astype("i1")), "uv": put(np.round(P[:, 6:] * 65535).astype("<u2"))}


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

js = json.dumps(head, separators=(",", ":")).encode()
js += b" " * (-len(js) % 4)
(OUT / "cars.bin").write_bytes(struct.pack("<I", len(js)) + js + blob)
Image.fromarray(sheet, "RGBA").save(OUT / "cars.webp", quality=84, method=6, alpha_quality=95, exact=True)
print("bytes", (OUT / "cars.bin").stat().st_size, (OUT / "cars.webp").stat().st_size)
