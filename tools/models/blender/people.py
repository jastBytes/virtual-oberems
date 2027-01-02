#!/usr/bin/env python3
"""People, second step: reworks the Rocketbox avatars (MIT) in Blender -> game/people.bin, game/people_s.bin (phones), game/people<N>.webp (colour), game/people<N>_n.webp (relief, shine, skin)
make people, or: python3 people.py <Rocketbox checkout> <file of people.mjs> <out dir> [number ...]      needs: pip install bpy numpy scipy pillow meshoptimizer

- shape: the coarse mesh is divided once more and rounded, then thinned out where it is flat
- hair: thin strips with single strands stand on the scalp and in beards, so that the outline of a head is not smooth. Desktops only
- shade: Cycles bakes the light that does not get under collars, hems and arms into the colour
- relief (red, green), roughness (blue) and skin (alpha) in a picture of their own, for person() in game/models.js
Numbers: only make these people, for trying out; the .bin files are always complete."""
import json, pathlib, struct, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from people_tex import picture  # noqa: E402

SHEET = 2048, 1536
# Places on the sheet: x, y, width, height
VILLAGER = dict(body=(0, 0, 1024, 1024), opacity=(0, 1024, 1024, 512), head=(1024, 0, 1024, 1024), strands=(1024, 1024, 1024, 512))
SUIT = dict(body=(0, 0, 1024, 1536), helmet=(1024, 0, 1024, 640), mask=(1024, 640, 1024, 384), head=(1024, 1024, 640, 512), opacity=(1664, 1024, 384, 384), flashlight=(1664, 1408, 128, 128))
COP = dict(body=(0, 0, 1024, 1536), head=(1024, 0, 1024, 1024), equipment=(1024, 1024, 512, 512), hat=(1536, 1024, 512, 512))
NEAR, FAR = 11000, 5200  # triangles without the strands, desktops and phones
# Strands: avatar -> length, how far they stand off, number, way they lie (tie = towards the knot at the back), length in the beard
HAIR = {"Male_Adult_07": (.016, .5, 700, "up", 0), "Female_Adult_07": (.034, .1, 220, "tie", 0), "Male_Adult_05": (.015, .4, 700, "down", 0), "Female_Adult_14": (.045, .12, 260, "down", 0), "Male_Adult_03": (.024, .4, 800, "down", 0),
        "Female_Adult_04": (.03, .16, 260, "tie", 0), "Delivery_Male_01": (.014, .3, 90, "down", .014), "Female_Adult_09": (.034, .1, 220, "tie", 0), "Male_Adult_12": (.007, .8, 900, "up", 0)}
SOFT = "Hand", "Finger", "Foot"  # bones where the picture of the body can show bare skin, the one of the head can everywhere
BALD = "Male_Adult_03",  # their own hair strips are brown and coarse, the strands take their place


class Raw:
    def __init__(self, f):
        b = f.read_bytes(); n = struct.unpack("<I", b[:4])[0]; self.h, self.b, self.o = json.loads(b[4:4 + n]), b, 4 + n

    def get(self, r, T, k=1):
        a = np.frombuffer(self.b, T, r[1], self.o + r[0]); return a.reshape(-1, k) if k > 1 else a


def rounded(P, F, N, U, S, W, part):
    """Divides every edge once, new points lie on the round surface. -> corners: place, normal, picture, bones, part"""
    import bpy, bmesh  # noqa: F401  bmesh is there once bpy is
    _, first, at = np.unique(np.round(P * 2e4).astype(int), axis=0, return_index=True, return_inverse=True); at = at.ravel()
    bm = bmesh.new(); L = [bm.loops.layers.uv.new(k) for k in ("uv", "nxy", "nz")]; D = bm.verts.layers.deform.new()
    V = [bm.verts.new(P[i]) for i in first]
    for v, i in zip(V, first):
        for b, w in zip(S[i], W[i]):
            if w > 0: v[D][int(b)] = float(w)
    for f in F:
        t = [V[at[i]] for i in f]
        if len(set(t)) < 3: continue
        try: q = bm.faces.new(t)
        except ValueError:  # second side of a thin part
            c = [bm.verts.new(v.co) for v in t]; q = bm.faces.new(c)
            for v, o in zip(c, t):
                for g, x in o[D].items(): v[D][g] = x
        q.material_index = int(part[f[0]]); q.smooth = True
        for l, i in zip(q.loops, f): l[L[0]].uv = U[i]; l[L[1]].uv = N[i, :2]; l[L[2]].uv = N[i, 2], 0
    bm.normal_update()
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .006], cuts=1, smooth=.7, use_grid_fill=True, use_only_quads=False)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    p, n, u, s, w, k = [], [], [], [], [], []
    for f in bm.faces:
        for l in f.loops:
            p.append(l.vert.co[:]); u.append(l[L[0]].uv[:]); n.append((*l[L[1]].uv, l[L[2]].uv[0])); k.append(f.material_index)
            d = sorted(l.vert[D].items(), key=lambda x: -x[1])[:4]; d += [(0, 0.)] * (4 - len(d)); s.append([x[0] for x in d]); w.append([x[1] for x in d])
    bm.free(); n = np.array(n); w = np.array(w); return np.array(p), n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None], np.array(u), np.array(s), w / w.sum(1)[:, None], np.array(k)


def placed(u, k, parts, C):
    """Place in the part -> place on the sheet"""
    B = np.array([C[p] for p in parts], float)[k]; return (B[:, :2] + np.clip(u, .002, .998) * B[:, 2:]) / SHEET


def dark(p, uv, size, samples=40):
    """Share of the sky every spot of the surface sees, baked by Cycles"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.device = "CPU"; s.render.threads_mode = "FIXED"; s.render.threads = 1
    s.world = bpy.data.worlds.new("w"); s.world.light_settings.distance = .22
    m = bpy.data.meshes.new("p"); m.from_pydata(np.c_[p[:, 0], -p[:, 2], p[:, 1]].tolist(), [], np.arange(len(p)).reshape(-1, 3).tolist()); m.uv_layers.new(name="uv").data.foreach_set("uv", np.c_[uv[:, 0], 1 - uv[:, 1]].astype("f4").ravel())
    o = bpy.data.objects.new("p", m); s.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=1e-5, use_sharp_edge_from_normals=False); bpy.ops.object.mode_set(mode="OBJECT"); m.shade_smooth()
    im = bpy.data.images.new("ao", *size, float_buffer=True); a = bpy.data.materials.new("m"); a.use_nodes = True; n = a.node_tree.nodes.new("ShaderNodeTexImage"); n.image = im; a.node_tree.nodes.active = n; m.materials.append(a)
    bpy.ops.object.bake(type="AO", margin=4); r = np.empty(size[0] * size[1] * 4, "f4"); im.pixels.foreach_get(r)
    return gaussian_filter(r.reshape(size[1], size[0], 4)[::-1, :, 0], .8)


def relief(im):
    """Normal picture -> slope to the right and downwards. The makers used both directions for green: the right one makes the slopes fit together (a surface has no whirls)"""
    a = np.asarray(im).astype(float) / 127.5 - 1; g = lambda q: gaussian_filter(q, 2); x, y = g(a[..., 0]), g(a[..., 1])
    return a[..., 0], a[..., 1] * (1 if (np.gradient(x, axis=0) * np.gradient(y, axis=1)).sum() > 0 else -1)


def skin(rgb):
    """How much a colour looks like skin, 0..1"""
    r, g, b = np.moveaxis(rgb / 255, -1, 0); up = lambda x, a, c: np.clip((x - a) / (c - a), 0, 1)
    return up(r - b, .1, .2) * up(r, .3, .45) * up(g / np.maximum(r, .01), .42, .52) * up(g / np.maximum(r, .01), .95, .86) * up(b / np.maximum(r, .01), .2, .3)


def scalp(who, u, v, c):
    """Where on the picture of the head (place 0..1, colour) hair grows, and where a beard. All avatars share the layout: face in the middle, ears 0.25 to the left and right of it"""
    d = np.abs(u - .5); lum = c.mean(-1); bright = who in ("Male_Adult_03", "Female_Adult_04")
    line = np.interp(d, [0, .1, .16, .17, .2, .21, .3, .33, .36, .5], [.1, .13, .15, .2, .22, .24, .24, .3, .36, .37]); hair = (v < line) & (bright | (lum < 80)) & (v > .015)
    if who == "Delivery_Male_01": hair = (d > .37) & (v > .385) & (v < .45) & (lum < 70)  # below the cap
    if who == "Male_Adult_03": hair &= np.ptp(c, axis=-1) < 48  # not the pink skin between the hair
    return hair, (d < .235) & (v > .36) & (v < .57) & ((d > .07) | (v > .43)) & (lum < 60)


def strands(who, p, n, u, col):
    """Strips of hair on the head: p, n, u = corners of the head. -> corners like those of rounded(), without bones"""
    L, off, count, way, beard = HAIR[who]; g = np.random.default_rng(3); T = p.reshape(-1, 3, 3); area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    knot = p[p[:, 1] > np.percentile(p[:, 1], 70)]; knot = np.array([0, knot[:, 1].mean(), knot[:, 2].min() - .01]); P, N, U = [], [], []; tone = np.array([t.mean() for t in tones(who, col)])
    for face, (l0, num) in enumerate(((L, count), (beard, 420))):
        if not l0: continue
        t = g.choice(len(T), num * 30, p=area / area.sum()); b = g.dirichlet((1, 1, 1), len(t))[..., None]; at = lambda a: (a.reshape(len(T), 3, -1)[t] * b).sum(1)
        q, m, w = at(p), at(n), at(u); soft = gaussian_filter(col.mean(-1), 6); c = col[(w[:, 1].clip(0, .999) * len(col)).astype(int), (w[:, 0].clip(0, .999) * len(col)).astype(int)]; ok = np.flatnonzero(scalp(who, w[:, 0], w[:, 1], c)[face])[:num]
        near = np.abs(soft[(w[ok, 1].clip(0, .999) * len(col)).astype(int), (w[ok, 0].clip(0, .999) * len(col)).astype(int)][:, None] - tone).argmin(1)  # tile with the brightness of the spot
        for x, y, tile in zip(q[ok], m[ok] / np.linalg.norm(m[ok], axis=1)[:, None], near):
            d = np.array([0, -1, .1]) if face or way == "down" else knot - x if way == "tie" else np.array([0, .1, 1.])
            d = d / np.linalg.norm(d) + g.normal(0, .12 if way == "tie" else .3, 3); d -= y * (d @ y); d /= np.linalg.norm(d) + 1e-9; k = np.cross(d, y); l = l0 * g.uniform(.6, 1.25); wide = .0075 if l0 > .01 else .005; f = (.35 if face else off) * l
            r = [x - y * .0015 + d * (l * a) + y * (f * a ** (.8 if off > .3 else 2) + (.002 * np.sin(a * 3.1))) for a in (0, .5, 1)]
            for a in (0, 1):
                e = [(r[a + i] + k * wide * j, ((tile + (j + 1) / 2 * .94 + .03) / 4, .99 - (a + i) * .485)) for i, j in ((0, -1), (0, 1), (1, 1), (0, -1), (1, 1), (1, -1))]; P += [v for v, _ in e]; U += [v for _, v in e]; N += [y + d * .15] * 6
    N = np.array(N); return np.array(P), N / np.linalg.norm(N, axis=1)[:, None], np.array(U)


def tones(who, col):
    """Colours of the hair (or the beard under a cap), sorted from dark to bright, in four parts of the same size"""
    y, x = np.mgrid[:len(col), :len(col)] / len(col); hair, beard = scalp(who, x, y, col); lum = col.mean(-1); c = col[(hair if hair.sum() > 500 else beard) & (lum > {"Male_Adult_03": 128, "Female_Adult_04": 85}.get(who, 8))]; return np.array_split(c[np.argsort(c.mean(-1))], 4)


def strandPicture(who, col, w, h):
    """Four tiles of single hairs from dark to bright, dense at the root (below), in colours taken from the head"""
    c = tones(who, col); mid = [np.median(t, 0) for t in c]; g = np.random.default_rng(5); im = Image.new("RGBA", (w * 2, h * 2)); d = ImageDraw.Draw(im); W = w / 2
    for t in range(4):
        d.rectangle((t * W, 0, t * W + W, h * 2), (*mid[t].astype(int).tolist(), 0))
        for _ in range(60):
            x0 = g.uniform(.06, .94); l = g.uniform(.45, 1) * (1 - .5 * abs(x0 - .5)); lean, turn = g.normal(0, .1), g.normal(0, .08); k = tuple((mid[t] * .5 + c[t][g.integers(len(c[t]))] * .5).clip(0, 255).astype(int).tolist())
            q = [((np.clip(x0 + lean * a + turn * np.sin(a * 5), .03, .97) + t) * W, h * 2 * (1 - a * l)) for a in np.linspace(0, 1, 9)]
            for i in range(8): d.line((q[i], q[i + 1]), (*k, 255), 6 if i < 4 else 4 if i < 6 else 3)
    return im


def clean(who, c):
    """Takes the soot off a face: cheeks and forehead get the brightness of the skin around them. Then a little less orange"""
    k = len(c)
    if who == "Delivery_Male_01":
        m = Image.new("L", (k, k)); d = ImageDraw.Draw(m)
        for f in (-1, 1):
            for q in (((0, .18), (.13, .195), (.18, .24), (.18, .3), (.14, .29), (.125, .245), (.03, .243), (0, .25)), ((.035, .318), (.09, .312), (.14, .28), (.18, .27), (.18, .325), (.12, .345), (.05, .36))): d.polygon([((.5 + f * a) * k, b * k) for a, b in q], 255)
        m = gaussian_filter(np.asarray(m) / 255., k * .006)[..., None]; low = np.stack([gaussian_filter(c[..., i], k * .0035) for i in range(3)], -1); c = c * (1 - m) + c * np.clip(np.array([178, 128, 104]) / np.maximum(low, 1), .8, 2.6) * m
    s = gaussian_filter(skin(c), 2)[..., None] * (.3 if who == "Male_Adult_03" else .16); return c * (1 - s) + c.mean(-1, keepdims=True) * np.array([1.06, .99, .95]) * s


face = lambda src, who: np.asarray(picture(src, who, 'head').resize((1024, 1024), Image.LANCZOS)).astype(float)


def sheets(src, who, C, bare, ao, n, out):
    """bare = where on the sheet skin is possible"""
    col = np.zeros((SHEET[1], SHEET[0], 4)); col[...] = 60, 50, 45, 255; nx, ny, rough, sk = np.zeros(SHEET[::-1]), np.zeros(SHEET[::-1]), np.full(SHEET[::-1], .8), np.zeros(SHEET[::-1])
    up = np.asarray(Image.fromarray(ao).resize(SHEET, Image.BICUBIC))
    name = who.split("/")[1]
    for part, (x, y, w, h) in C.items():
        im = picture(src, who, part); at = np.s_[y:y + h, x:x + w]
        if not im: continue
        fit = lambda i: np.asarray(i.resize((w, h), Image.LANCZOS)).astype(float); c = fit(im.convert("RGBA"))
        if part == "head": c[..., :3] = clean(name, c[..., :3])
        col[at] = c
        s = picture(src, who, part, "specular"); s = fit(s).mean(-1) / 255 if s else np.zeros((h, w)); r = np.clip(.88 - 1.3 * s, .3, .95)
        if part in ("body", "head"):
            k = gaussian_filter(skin(c[..., :3]) * bare[at], 1.5); sk[at] = k; r = r * (1 - k) + np.clip(.6 - .7 * s, .34, .6) * k
        if part == "head":  # the eye, in the corner below on the left, is wet; teeth too
            r[int(h * .8):, int(w * .17):int(w * .36)] = .15; sk[at][int(h * .62):, :int(w * .36)] = 0
        if part == "opacity": r = np.full((h, w), .7)
        if part == "helmet": r = np.clip(.45 - s, .25, .5) + 0 * s
        rough[at] = r
        m = picture(src, who, part, "normal")  # the helmet stays smooth, its relief shows the badge that is painted over
        if m and part != "helmet": nx[at], ny[at] = (np.asarray(Image.fromarray(q.astype("f4")).resize((w, h), Image.BOX)) for q in relief(m))
    k = 1 - .8 * (1 - np.clip(up * 1.08, 0, 1)); x, y, w, h = C.get('opacity', (0, 0, 0, 0)); k[y:y + h, x:x + w] = .75;  k = k[..., None] ** np.where(sk[..., None] > .3, [.88, 1.02, 1.05], 1.)  # shade on skin is red
    col[..., :3] *= k
    if name in HAIR:
        x, y, w, h = C["strands"]; q = strandPicture(name, face(src, who), w, h).resize((w, h), Image.LANCZOS); col[y:y + h, x:x + w] = q; rough[y:y + h, x:x + w] = .7; a = np.linspace(1.08, .8, h)[:, None, None]; col[y:y + h, x:x + w, :3] *= a  # darker at the root
    name = out / f"people{n}"; Image.fromarray(col.clip(0, 255).astype("u1"), "RGBA").save(f"{name}.webp", quality=78, method=6, alpha_quality=80, exact=True)
    e = np.stack([nx * 127.5 + 127.5, ny * 127.5 + 127.5, rough * 255, 255 - sk * 200], -1)
    Image.fromarray(e.clip(0, 255).astype("u1"), "RGBA").resize((SHEET[0] // 2, SHEET[1] // 2), Image.BOX).save(f"{name}_n.webp", quality=82, method=6, alpha_quality=60, exact=True)
    return [pathlib.Path(f"{name}{e}.webp").stat().st_size for e in ("", "_n")]


def region(uv, s, w, names, C):
    """Picture of the places where the bones allow bare skin"""
    x, y, a, b = C["head"]; ok = np.array([any(k in b for k in SOFT) for b in names]); t = ((ok[s] * w).sum(1) > .4).reshape(-1, 3).any(1); im = Image.new("L", SHEET); d = ImageDraw.Draw(im)
    for q in (uv.reshape(-1, 3, 2)[t] * SHEET).tolist(): d.polygon([tuple(v) for v in q], 255, 255)
    d.rectangle((x, y, x + a, y + b), 255); return np.asarray(im) / 255


def thin(p, n, uv, s, w, tris):
    """Fewer triangles where it is flat; seams of the picture and hard edges stay. tris = 0: all of them stay, corners are only shared"""
    import ctypes, meshoptimizer as mo
    z = ctypes.c_size_t  # the package hands plain numbers over in the wrong size
    k = np.concatenate([np.round(p * 1e4), np.round(n * 24), np.round(uv * 8192)], 1).astype(int); _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); F = inv.reshape(-1, 3); F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    P, A = p[first].astype("f4").copy(order="C"), np.c_[n, uv * 2][first].astype("f4").copy(order="C"); o = F.astype("u4").ravel(); m = F.size
    if tris: m = mo.simplify_with_attributes(o, F.astype("u4").ravel(), P, A, np.array([.25, .25, .25, 1, 1], "f4"), z(F.size), z(len(P)), z(12), z(20), z(5), None, z(tris * 3), ctypes.c_float(.03))
    ix = o[:m]
    u, at = np.unique(ix, return_index=True); u = u[np.argsort(at)]; new = np.zeros(len(P), int); new[u] = np.arange(len(u)); r = first[u]
    return new[ix], p[r], n[r], uv[r], s[r], w[r]


def person(job):
    src, raw, out, n, draw = job; R = Raw(raw); h = R.h; q = h["who"][n]; C = {1: SUIT, 2: COP}.get(q.get("suit"), VILLAGER); name = q["id"]; put = lambda A, B: [np.concatenate(t) for t in zip(A, B)]
    A = [R.get(q[k], T, c) for k, T, c in (("pos", "<f4", 3), ("nrm", "<f4", 3), ("uv", "<f4", 2), ("si", "<u4", 4), ("sw", "<f4", 4), ("part", "<u4", 1))]; F = R.get(q["i"], "<u4", 3); fine = np.array([p == "opacity" for p in q["parts"]])[A[5][F[:, 0]]]; F, fine = (F[~fine], fine[~fine]) if name in BALD else (F, fine)
    p, nn, u, s, w, k = rounded(A[0], F[~fine], *A[1:]); solid = p, nn, placed(u, k, q["parts"], C), s, w
    cards = [A[i][F[fine].ravel()] for i in range(6)]; cards[2] = placed(cards[2], cards[5], q["parts"], C); cards = cards[:5]  # hair and visors as they are
    full = put(solid, cards); note = f"{n} {name} {len(full[0]) // 3} triangles"
    if draw: note += f", pictures {sheets(src, q['dir'], C, region(*full[2:], h['bones'], C), dark(solid[0], solid[2], (SHEET[0] // 4, SHEET[1] // 4)), n, out)}"
    levels = []
    for t in (NEAR, FAR):
        m = thin(*solid, t - fine.sum()); c = cards
        if t == NEAR and name in HAIR:
            i = k == q["parts"].index("head"); P, N, U = strands(name, p[i], nn[i], u[i], face(src, q["dir"])); S = np.zeros((len(P), 4), int); S[:, 0] = h["bones"].index("Bip01_Head"); c = put(cards, (P, N, placed(U, np.zeros(len(P), int), ["strands"], C), S, np.eye(4)[np.zeros(len(P), int)]))
        if len(c[0]): e = thin(*c, 0); m = (np.concatenate([m[0], e[0] + len(m[1])]), *put(m[1:], e[1:]))
        levels.append(m)
    print(note, [len(l[0]) // 3 for l in levels], flush=True); return levels


def write(f, h, R, L):
    b = bytearray()
    def put(a, T):
        nonlocal b
        a = np.ascontiguousarray(a).astype(T); b += b"\0" * (-len(b) % 4); r = [len(b), a.size]; b += a.tobytes(); return r
    H = {"bones": h["bones"], "parent": h["parent"], "clips": {k: {"t": put(R.get(c["t"], "<f4"), "<f4"), "v": c["v"], "q": put(R.get(c["q"], "<i2"), "<i2"), "p": put(R.get(c["p"], "<f4"), "<f4")} for k, c in h["clips"].items()}, "who": []}
    for q, (ix, p, n, uv, s, w) in zip(h["who"], L):
        w = np.round(w * 255).astype(int); w[:, 0] += 255 - w.sum(1)
        H["who"].append({**{k: q[k] for k in ("id", "sex", "suit", "rest") if k in q}, "n": len(p), "i": put(ix, "<u2"), "pos": put(np.round(p * 1e4), "<i2"), "nrm": put(np.c_[np.round(n * 127), 0 * p[:, 0]], "i1"), "uv": put(np.round(uv * 65535), "<u2"), "si": put(s, "u1"), "sw": put(w, "u1")})
    j = json.dumps(H, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); f.write_bytes(struct.pack("<I", len(j)) + j + b); print(f, f.stat().st_size)


if __name__ == "__main__":
    src, raw, out = map(pathlib.Path, sys.argv[1:4]); only = [int(a) for a in sys.argv[4:]]; R = Raw(raw)
    with ProcessPoolExecutor() as pool: L = list(pool.map(person, [(src, raw, out, n, not only or n in only) for n in range(len(R.h["who"]))]))
    for i, f in enumerate(("people.bin", "people_s.bin")): write(out / f, R.h, R, [l[i] for l in L])
