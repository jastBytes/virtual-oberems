#!/usr/bin/env python3
"""Street lamps and pedestrian crossing lights -> game/street.bin: vertex colours, no pictures. Sources and licences are in README.md and CREDITS.md.
python3 street.py <folder with lantern/street_lamp_01.gltf led.glb signal.glb button.glb> <out file>      needs: pip install numpy scipy pillow meshoptimizer

Metres, y up, everything stands on y = 0. pole: height 1, the game stretches it. head: y = 0 is the top of the pole, the light looks to +z. signal: cars see +x, people across the road +z, the pavement is at -z.
Names ending in _s have few triangles, for phones. Same file layout as animals.bin."""
import ctypes, json, pathlib, struct, sys
import numpy as np
import meshoptimizer as mo
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from glb import Glb, look

SRC, OUT = map(pathlib.Path, sys.argv[1:3])
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
IRON, ZINC, GREY, DARK, BLACK = map(rgb, ("#23282a", "#8d9598", "#7d8487", "#1d2022", "#0b0c0d"))


def weld(v, eps):
    """Corners (n, 3, 3) -> points, triangles"""
    k = np.round(v.reshape(-1, 3) / eps).astype(np.int64); _, inv, n = np.unique(k, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel()
    F = inv.reshape(-1, 3); return np.stack([np.bincount(inv, v.reshape(-1, 3)[:, i]) for i in range(3)], 1) / n[:, None], F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]


def pieces(v, eps):
    """Number of the connected piece for each triangle"""
    F = np.unique(np.round(v.reshape(-1, 3) / eps).astype(np.int64), axis=0, return_inverse=True)[1].ravel().reshape(-1, 3); e = np.concatenate([F[:, :2], F[:, 1:]]); n = F.max() + 1
    return connected_components(coo_matrix((np.ones(len(e)), e.T), (n, n)))[1][F[:, 0]]


def thin(v, tris, eps=1e-4):
    """Corners -> corners with about so many triangles"""
    P, F = weld(v, eps)
    if len(F) > tris:
        s = ctypes.c_size_t; d = np.zeros(F.size, np.uint32)
        for sloppy in (False, True):  # many loose parts: the exact way may stop too early
            f = mo.simplify_sloppy if sloppy else mo.simplify
            if sloppy and n <= tris * 3 * 1.6: break
            n = f(d, F.astype(np.uint32).ravel(), P.astype(np.float32), index_count=s(F.size), vertex_count=s(len(P)), vertex_positions_stride=s(12), target_index_count=s(int(tris) * 3), target_error=ctypes.c_float(.2 if not sloppy else 1.))
        F = d[:n].astype(int).reshape(-1, 3)
    return P[F]


def shade(v, crease=42):
    """Normals for each corner: round where the faces meet at a flat angle, sharp elsewhere"""
    P, F = weld(v, 1e-5); v = P[F]; f = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); u = f / np.maximum(np.linalg.norm(f, axis=1), 1e-15)[:, None]; at = [[] for _ in P]; N = np.zeros_like(v); c = np.cos(np.radians(crease))
    for i, t in enumerate(F):
        for p in t: at[p].append(i)
    for i, t in enumerate(F):
        for j, p in enumerate(t): q = np.array(at[p]); n = f[q[u[q] @ u[i] > c]].sum(0) if len(q) else f[i]; n = n if n @ n > 0 else u[i]; N[i, j] = n / max(np.linalg.norm(n), 1e-15)
    return v, N


blob, head = b"", {}
def put(a, T):
    global blob
    a = np.ascontiguousarray(np.asarray(a).astype(T)); blob += b"\0" * (-len(blob) % 4); r = [len(blob), a.size]; blob += a.tobytes(); return r
def save(name, *parts):
    """parts: (corners, colour)"""
    solid = lambda v: np.linalg.norm(np.diff(np.round(v[:, [0, 1, 2, 0]] / 1e-5), axis=1), axis=2).min(1) > 0  # no triangles without area
    A = [(*shade(v[solid(v)]), np.broadcast_to(c, v.shape)[solid(v)]) for v, c in parts if len(v)]; V, N, C = [np.concatenate([a[i] for a in A]).reshape(-1, 3) for i in range(3)]; q = float(np.abs(V).max() / 32767)
    R = np.c_[np.round(V / q), np.round(N * 127), np.round(C * 255)].astype(np.int32); R, I = np.unique(R, axis=0, return_inverse=True); I = I.ravel(); assert len(R) < 65536; Z = np.zeros((len(R), 1))
    head[name] = {"n": len(R), "q": q, "pos": put(R[:, :3], "<i2"), "nrm": put(np.c_[R[:, 3:6], Z], "i1"), "col": put(np.c_[R[:, 6:], Z], "u1"), "i": put(I, "<u2")}; print(f"{name:10} {len(I) // 3:5} triangles {len(R):5} points", V.min(0).round(3), V.max(0).round(3))


# ---- lantern of the old village: cast iron, without the arm for the ladder (English)
L = {"": [], "glass": [], "bulb": []}
for _, m, v, _, _ in Glb(SRC / "lantern/street_lamp_01.gltf").parts(): L[m[len("street_lamp_01"):].strip("_")].append(v)
iron, glass, bulb = [np.concatenate(L[k]) for k in ("", "glass", "bulb")]; k = pieces(iron, 1e-6); size = np.bincount(k)[k]
c = iron.mean(1); arm = (abs(c[:, 0]) > .05) & (c[:, 1] > 2.3) & (c[:, 1] < 2.9); base = size > 10000; print("arm", iron[arm].reshape(-1, 3).min(0), iron[arm].reshape(-1, 3).max(0))
iron, base, size, k = [a[~arm] for a in (iron, base, size, k)]; lamp = ~base & (size > 40) & (size != 56) & (size != 104)
for s, a, b in (("", 2200, 1700), ("_s", 420, 420)): save("old" + s, (thin(iron[base], a), IRON), (thin(iron[lamp], b), IRON))
# outer side of the panes only
g = np.cross(glass[:, 1] - glass[:, 0], glass[:, 2] - glass[:, 0]); g /= np.linalg.norm(g, axis=1)[:, None]; m = glass.mean(1) * [1, 0, 1]; save("oldGlass", (glass[(g * m).sum(1) > .5 * np.linalg.norm(m, axis=1)], np.ones(3))); save("oldBulb", (thin(bulb, 60), np.ones(3)))

# ---- lamp on a pole: housing and arm; without base, printed circuits and other things behind the glass
K = .011; G = [(m, v) for _, m, v, _, _ in Glb(SRC / "led.glb").parts()]; pole = next(v for m, v in G if m == "Color_M08"); kp = pieces(pole, 1e-3); pole = pole[kp == next(i for i in np.unique(kp) if np.ptp(pole[kp == i][..., 1]) > 400)]
P = pole.reshape(-1, 3); top = P[P[:, 1] > 590]; O = np.array([(top[:, 0].min() + top[:, 0].max()) / 2, top[:, 1].max(), (top[:, 2].min() + top[:, 2].max()) / 2]); foot = P[:, 1].min()
p = (pole - O) * [K, 1, K]; p[..., 1] = (pole[..., 1] - foot) / (O[1] - foot); p[..., 1] = np.where(p[..., 1] < .01, -.05, p[..., 1])  # a bit into the ground
p[..., [0, 2]] *= .62 + .38 * np.clip(p[..., 1:2], 0, 1)  # as slender as a lamp in a village
for s, n in (("", 200), ("_s", 60)): save("pole" + s, (thin(p, n), ZINC))
H, B, W = [], [], None
for m, v in G:
    if m == "Color_M09": B.append(v)
    if m == "Translucent_Glass_Gray": W = v
    if m == "Color_M02":
        k = pieces(v, 1e-3)
        for i in np.unique(k):
            q = v[k == i]; y = q[..., 1]; inner = y.min() > 579 and y.max() < 581 or np.ptp(q.reshape(-1, 3), axis=0).max() < 3
            if not inner: H.append(q)
H, B = np.concatenate(H), np.concatenate(B); f = lambda v: (v - O) * K
for s, a, b in (("", 1300, 60), ("_s", 260, 20)): save("head" + s, (thin(f(H), a), GREY), (thin(f(B), b), BLACK))
w = f(W).reshape(-1, 3); (x0, y0, z0), (x1, _, z1) = w.min(0), w.max(0); y0 -= .004; save("light", (np.array([[[x0, y0, z0], [x1, y0, z0], [x1, y0, z1]], [[x0, y0, z0], [x1, y0, z1], [x0, y0, z1]]]), np.ones(3))); print("light at", (z0 + z1) / 2, y0)

# ---- crossing light: measures as in Germany (200 mm lenses, heads from 2.25 m), only red man and green for cars are lit; loudspeaker left out, push button from another model
K = .28; v, c = [np.concatenate(q) for q in zip(*[(v, look(im, uv)[..., :3].mean(1) * 255) for n, _, v, uv, im in Glb(SRC / "signal.glb").parts() if "Sign" not in n])]; k = pieces(v, 1e-4); up = lambda v: v * K + [0, 2.25 - 2.45 * K, 0]
part = {q: [] for q in ("pole", "clamp", "case", "red", "yellow", "green", "disc")}
for i in np.unique(k):
    j = k == i; q, col = v[j], c[j]; y0, y1 = q[..., 1].min(), q[..., 1].max(); m = col.mean(0)
    if y1 - y0 > 5: part["pole"].append(q)
    elif m[2] > 90 and y1 - y0 < .5 and len(q) > 200: y1 > 2.5 and part["clamp"].append(q)
    elif np.ptp(col.mean(0)) > 100 or m[0] > 17 and (np.ptp(col, axis=0) < 5).all(): continue  # small button, loudspeaker
    else:
        r, g, b = col.T; hue = np.select([(r > 150) & (g < 60), (r > 150) & (b < 60), g > r + 90, b > r + 20], ["red", "yellow", "green", "disc"], "case")
        for h in np.unique(hue): part[h].append(q[hue == h])
part = {h: up(np.concatenate(q)) for h, q in part.items()}; q = part["pole"]; q[..., 1] = np.where(q[..., 1] < 1.8, -.3, q[..., 1])
print({h: len(q) for h, q in part.items()})
# our own men in place of the blocky ones: standing in front view, walking in side view, drawn on the dark discs. Unit: radius of the disc
def drop(a, b, r, s=None):  # two circles and what lies between them
    a, b = np.array(a, float), np.array(b, float); s = r if s is None else s; d = b - a; t = np.arctan2(d[1], d[0]) if d @ d else 0; w = np.linspace(np.pi / 2, 3 * np.pi / 2, 9) + t; o = np.concatenate([a + r * np.c_[np.cos(w), np.sin(w)], b + s * np.c_[np.cos(w + np.pi), np.sin(w + np.pi)]]); return np.stack([np.repeat(o[:1], 16, 0), o[1:-1], o[2:]], 1)
STAND = np.concatenate([drop((0, .6), (0, .6), .145), drop((0, .28), (0, -.02), .19, .15), *[q for s in (-1, 1) for q in (drop((s * .2, .32), (s * .28, -.08), .065), drop((s * .085, -.05), (s * .1, -.72), .085))]])
WALK = np.concatenate([drop((-.05, .6), (-.05, .6), .145), drop((0, .3), (.02, 0), .16, .13), drop((-.06, .33), (-.24, .1), .06), drop((-.24, .1), (-.42, .08), .055), drop((.06, .33), (.26, .04), .06), drop((0, -.05), (-.2, -.36), .09), drop((-.2, -.36), (-.34, -.72), .075), drop((.03, -.05), (.14, -.4), .09), drop((.14, -.4), (.44, -.64), .075)])
def man(q, F):
    p = q.reshape(-1, 3); mid = (p.min(0) + p.max(0)) / 2; r = np.ptp(p[:, 0]) / 2; near = p[np.hypot(p[:, 0] - mid[0], p[:, 1] - mid[1]) < r * .9]; n = np.linalg.lstsq(np.c_[near[:, :2] - mid[:2], np.ones(len(near))], near[:, 2], rcond=None)[0]
    xy = F * r * .92; z = xy @ n[:2] + n[2]; return np.concatenate([xy + mid[:2], z[..., None] + max((near[:, 2] - (near[:, :2] - mid[:2]) @ n[:2] - n[2]).max(), 0) + .003], -1)
d = part["disc"]; hi = d[..., 1].mean(1) > (d[..., 1].min() + d[..., 1].max()) / 2; red, green = man(d[hi], STAND), man(d[~hi], WALK)
# push button at 1.05 m, looks to the pavement
b, c = zip(*[(v, look(im, uv)[..., :3]) for _, _, v, uv, im in Glb(SRC / "button.glb").parts()]); b, c = np.concatenate(b), np.concatenate(c).mean(1); m = b.mean(1); j = (m[:, 0] < 4.5) & (abs(m[:, 2] - (b[..., 2].min() + b[..., 2].max()) / 2) < 4); b, c = b[j], c[j]
mid = (b.reshape(-1, 3).min(0) + b.reshape(-1, 3).max(0)) / 2; tree = cKDTree(b.mean(1)); MAST = part["pole"].reshape(-1, 3); mx, mz = [(MAST[:, i].min() + MAST[:, i].max()) / 2 for i in (0, 2)]; print("mast", mx, mz, np.ptp(MAST, axis=0))
def button(n):
    q = thin(b, n, 1e-3); k = np.clip(c[tree.query(q.mean(1), 12)[1]].mean(1) * 1.15, 0, 1); w = q - mid; return np.stack([mx - w[..., 2] * .0185, 1.05 + w[..., 1] * .0185, mz - .055 + (q[..., 0] - 4.5) * .0185], -1), k[:, None]
for s, a in (("", 1), ("_s", .28)):
    save("signal" + s, *[(thin(part[h], n * a), col) for h, n, col in (("pole", 120, ZINC), ("clamp", 700, ZINC), ("case", 5200, DARK), ("red", 90, rgb("#4a1414")), ("yellow", 90, rgb("#4a3a10")), ("disc", 160, BLACK))], (green, rgb("#11301f")), button(900 * a))
save("signalOn", (thin(part["green"], 90), rgb("#2fd68a")), (red, rgb("#ff3524")))

j = json.dumps(head, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); OUT.write_bytes(struct.pack("<I", len(j)) + j + blob); print(OUT, OUT.stat().st_size)
