#!/usr/bin/env python3
"""Benches, picnic table, rocks and things for the gardens -> game/props.bin: vertex colours, no pictures. All of Poly Haven (CC0), see README.md and CREDITS.md.
python3 props.py <folder with <name>/<name>.gltf> <out file>      needs: pip install numpy scipy pillow meshoptimizer

Metres, y up, everything stands on y = 0. Benches and chairs look to +z, the picnic table is long in x. Rocks fill the box from -1 to 1, the game stretches them.
Names ending in _s have few triangles, for phones; rocks have _m between. Wood carries the number of the wood in the material pictures (MATOF in game/real.js), so its grain comes from there."""
import pathlib, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from glb import Glb, look
from mesh import rgb, save, thin, write

SRC, OUT = map(pathlib.Path, sys.argv[1:3])
WOOD, IRON, STEEL = 2, rgb("#3c4247"), rgb("#6f777c")
parts = lambda n: Glb(SRC / n / (n + ".gltf")).parts()
def one(n, only=lambda n, m: True):
    """corners, colour at each corner"""
    v, c = zip(*[(v, look(im, uv)[..., :3]) for q, m, v, uv, im in parts(n) if only(q, m)]); return np.concatenate(v), np.concatenate(c)
def tinted(v, c, n, k=6, gain=1.):
    """fewer triangles, each corner takes the mean colour of the nearest old ones"""
    q = thin(v, n); t = cKDTree(v.reshape(-1, 3)); return q, np.clip(c.reshape(-1, 3)[t.query(q.reshape(-1, 3), k)[1]].mean(1).reshape(q.shape) * gain, 0, 1)
turn = lambda v: v[..., [2, 1, 0]] * [1, 1, -1]  # z -> x

# ---- bench of steel and slats, put together from the kit
B = {n: v for n, _, v, _, _ in parts("modular_street_seating")}; mid = np.array([1.16, 0, 0])
legs = np.concatenate([B["legs_double"] + [x, -.004, 0] for x in (-2.12, -.2)]); frame = [legs, B["crossbar"], B["suspended_support_01"], B["back_support_l"], B["back_support_r"]]
for s, a, b in (("", 170, 1), ("_s", 45, .25)):
    save("bench" + s, *[(thin(v + mid, max(12, int(n * b))), IRON) for v, n in zip(frame, (340, 12, 110, 130, 130))], *[(thin(B[k] + mid, a if s == "" else 60), rgb("#8a6240"), WOOD) for k in ("seat", "seat_back")])

# ---- picnic table, shorter than the original
v, _ = one("wooden_picnic_table"); v = turn(v) * [.75, 1, .9]
for s, n in (("", 900), ("_s", 260)): save("table" + s, (thin(v, n), rgb("#7a5a3e"), WOOD))

# ---- rocks: the shape only, colour and moss come from the game
R = [v for k in ("rock_moss_set_01", "rock_moss_set_02") for n, _, v, _, _ in parts(k) if n[-6:] in ("rock01", "rock02", "rock04", "rock05", "rock06", "rock12", "rock11", "rock07")]
for i, v in enumerate(R):
    lo, hi = v.reshape(-1, 3).min(0), v.reshape(-1, 3).max(0); v = (v - (lo + hi) / 2) / (hi - lo) * 2
    for s, n in (("", 340), ("_m", 130), ("_s", 56)): save(f"rock{i}{s}", (thin(v, n), np.ones(3)))

# ---- gardens
for k, name in (("chair", "seat"), ("table", "coffee")):
    P = [(m, v, look(im, uv)[..., :3]) for q, m, v, uv, im in parts("outdoor_table_chair_set_01") if q.endswith("chair_01" if k == "chair" else "table")]; v, c = np.concatenate([p[1] for p in P]), np.concatenate([p[2] for p in P]); w = np.ptp(c.mean(1), axis=1) > .12; lo, hi = v.reshape(-1, 3).min(0), v.reshape(-1, 3).max(0); v = v - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]
    if k == "chair" and v[v[..., 1].mean(1) > .7][..., 2].mean() > 0: v = v * [-1, 1, -1]
    for s, a, b in (("", 420, 380), ("_s", 130, 100)): save(name + s, (thin(v[w], a), rgb("#a06c34"), WOOD), (thin(v[~w], b), STEEL))
for k, name, n, gain in (("plastic_monobloc_chair_01", "plastic", 700, 1.05), ("Barrel_02", "barrel", 420, 1), ("planter_pot_clay", "pot", 200, 1), ("garden_gnome", "gnome", 1500, 1), ("watering_can_metal_01", "can", 460, 1)):
    v, c = one(k); lo, hi = v.reshape(-1, 3).min(0), v.reshape(-1, 3).max(0); v = v - [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]; g = c.mean(-1, keepdims=True)
    if name == "barrel": c = np.where(np.ptp(c, axis=-1, keepdims=True) > .12, g / g.mean() * rgb("#2f5a3c"), c)  # a green one, as for rain
    for s, q in (("", n), ("_s", max(60, n // 4))): save(name + s, tinted(v, c, q, gain=gain))
v, c = one("planter_box_03"); foil = (c.mean((1, 2)) < .045) & (v[..., 1].mean(1) > .4); w = ~foil & (np.ptp(v[..., 1], axis=1) >= 0)
for s, n in (("", 420), ("_s", 150)): save("planter" + s, (thin(v[w], n), rgb("#8a6a45"), WOOD))
write(OUT)
