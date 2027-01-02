#!/usr/bin/env python3
"""Vehicles with cabins, made with Blender -> game/cars.bin (medium and far) and game/car_*.bin (near, with cabin)

pip install bpy scipy        # Blender as a Python module, needs exactly the Python version it was made for (see README.md)
python3 vehicles.py ../../../game                       # or: make cars
python3 vehicles.py --look folder [--only hatch]        # pictures of the models instead of the files"""
import argparse, json, math, os, pathlib, struct, sys, time
import numpy as np
import bpy
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from shape import *
from body import Body
import cars, glider, parts

STEEL = {"van", "fire", "truck", "polvan"}


def plates(s, b):
    """Number plates: place, lean, front (1) or rear (-1)"""
    pl = s.get("plates", {}); o = []
    for f, v in ((1, pl.get("front", (.515, 0))), (-1, pl.get("rear", (.77, .1)))):
        if not v: continue  # placed in "more"
        y, tilt = v
        u = 0 if f > 0 else b.L; yb, yt = float(b.yb(b.C(u)[1])), float(b.yt(b.C(u)[1])); p = b.wall(np.array([[u, (y - yb) / (yt - yb) * s["h"]]]))[0]
        o.append((0, y, p[2] + f * pl.get("off", .004), tilt, f))
    return o


def model(k, q):
    """-> body, glass, one wheel, places"""
    s = cars.ALL[k]
    b = Body(s, q).build(); o, g = b.out, b.glass
    side = Mesh(); front = Mesh()
    if s["mirror"]: x, y, z = s["mirror"]; parts.side_mirror(side, (float(b.edge_x(z)) - .03, y, z), s.get("mirrorsize", (.19, .13, .1)), q, *s.get("mirrorcol", (PAINT, WHITE)))
    for z, y in s["handles"]:
        u, v = b.at("S", z, y); p = b.wall(np.array([[u, v]]))[0]; parts.handle(side, p, b.normal(np.array([u]))[0][[0, 1, 1]] * [1, 0, 1], q, L=s.get("handle", .17))
    for x, y in s["lens"] if q == 0 else ():
        u, v = b.at("F", x, y); p = b.wall(np.array([[u, v]]))[0]; r = s.get("lensr", .032)
        lathe(side, [(-.02, r * 1.12, (.5, .5, .52), METAL), (.012, r * 1.12, (.5, .5, .52), METAL), (.012, r * .92, (.9, .92, .95), LAMP), (.02, r * .5, (.95, .96, 1), LAMP), (.022, .001, (.95, .96, 1), LAMP)], 20, p + [0, 0, -.045], (0, -math.pi / 2, 0))
    o.join(side.mirrored())
    s.get("more", lambda *a: None)(b, o, g, q)
    for *at, tilt, f in plates(s, b): parts.plate(o, at, f, q, tilt)
    inner = None
    if q == 0:
        m, inner = parts.cabin(s, b); o.join(m); inner["big"] = bool(s["inside"].get("big"))
    return o, g, parts.wheel(s["r"], s["tyre"], s.get("spokes", 5), q, k in STEEL, s.get("rim", .66), s.get("alloy", parts.ALLOY)), inner


def to_blender(name, m, at=(0, 0, 0)):
    """Mesh with corner colours, z up"""
    p, n, c = m.arrays(); k = len(p)
    me = bpy.data.meshes.new(name); me.vertices.add(k * 3); me.loops.add(k * 3); me.polygons.add(k)
    me.vertices.foreach_set("co", ((p.reshape(-1, 3) + at)[:, [0, 2, 1]] * [1, -1, 1]).ravel()); me.loops.foreach_set("vertex_index", np.arange(k * 3)); me.polygons.foreach_set("loop_start", np.arange(k) * 3)
    me.update(); me.validate(); me.polygons.foreach_set("use_smooth", np.ones(k, bool)); me.normals_split_custom_set_from_vertices((n.reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1]).tolist())
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", c.reshape(-1, 4).ravel())
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = 10; s.cycles.use_denoising = True; s.cycles.max_bounces = 5; s.render.use_persistent_data = True; s.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    return s


def look(names, folder):
    """Pictures for judging the shapes, made with Cycles"""
    s = scene(); nt = s.world.node_tree; bg = nt.nodes["Background"]
    tc, gr, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeSeparateXYZ")
    e = gr.color_ramp.elements; e[0].position, e[0].color = .48, (.10, .10, .09, 1); e[1].position, e[1].color = .52, (.75, .82, .9, 1); x = e.new(.75); x.color = (.25, .42, .75, 1)
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = add.inputs[2].default_value = .5
    nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs["Z"], add.inputs[0]); nt.links.new(add.outputs[0], gr.inputs[0]); nt.links.new(gr.outputs[0], bg.inputs[0])
    sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 3; sun.data.angle = .03; sun.rotation_euler = (.7, .3, .8); s.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=60); fl = bpy.context.object; gm = bpy.data.materials.new("g"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.09, .09, .09, 1); fl.data.materials.append(gm)

    def mat(glass, paint):
        m = bpy.data.materials.new("m"); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; L = t.links.new
        if glass:
            a, f, x, tr, gl = t.nodes.new("ShaderNodeVertexColor"), t.nodes.new("ShaderNodeFresnel"), t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeBsdfTransparent"), t.nodes.new("ShaderNodeBsdfGlossy")
            gl.inputs["Roughness"].default_value = .02; tr.inputs[0].default_value = (.62, .67, .66, 1); f.inputs[0].default_value = 1.5; L(f.outputs[0], x.inputs[0]); L(tr.outputs[0], x.inputs[1]); L(gl.outputs[0], x.inputs[2]); L(x.outputs[0], t.nodes["Material Output"].inputs[0]); return m
        a = t.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"
        def ramp(vals):
            r = t.nodes.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"; el = r.color_ramp.elements
            while len(el) > 1: el.remove(el[-1])
            el[0].position = 0; el[0].color = (vals[0],) * 3 + (1,)
            for p, v in zip((.12, .32, .47, .62, .77, .92), vals[1:]): x = el.new(p); x.color = (v,) * 3 + (1,)
            L(a.outputs[1], r.inputs[0]); return r.outputs[0]
        mx = t.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[7].default_value = (*paint, 1); L(a.outputs[0], mx.inputs[6]); L(ramp([0, 0, 0, 0, 0, 0, 1]), mx.inputs[0]); L(mx.outputs[2], b.inputs["Base Color"])
        #              matte tail lamp glass gloss metal paint
        L(ramp([.75, .08, .1, .04, .2, .25, .35]), b.inputs["Roughness"]); L(ramp([0, 0, 0, 0, 0, 1, 0]), b.inputs["Metallic"]); L(ramp([0, 1, 0, 1, 1, 0, 1]), b.inputs["Coat Weight"]); L(a.outputs[0], b.inputs["Emission Color"]); L(ramp([0, .3, 1.2, 0, 0, 0, 0]), b.inputs["Emission Strength"]); return m
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; s.render.resolution_x, s.render.resolution_y = 760, 440
    pathlib.Path(folder).mkdir(exist_ok=True)
    col = dict(hatch=(.55, .035, .02), estate=(.03, .11, .33), hybrid=(.35, .36, .38), sport=(.8, .32, .015), suv=(.10, .13, .055), van=(.02, .22, .2), bus=(1, 1, 1), fire=(.5, .01, .02), truck=(.75, .25, .02), pol=(.48, .50, .52), polvan=(.48, .50, .52))
    sh = None
    def shoot(k, views, pane):
        for v, (p, t, f) in views.items():
            if args.view and v not in args.view.split(","): continue
            pane.hide_render = v in ("seat", "look", "back", "door", "down", "knees"); bg.inputs[1].default_value = 3 if pane.hide_render else 1
            p, t = ((a, -c, b) for a, b, c in (p, t)); cam.location = p; cam.data.lens = f; cam.data.clip_start = .02; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); s.render.filepath = str(pathlib.Path(folder).resolve() / f"{k}_{v}.png"); bpy.ops.render.render(write_still=True)
    for k in names:
        if k == "glider":
            o, g, mv, wh = glider.build(args.q); print(k, "body", o.count, "glass", g.count, {n: m[0].count for n, m in mv.items()}, flush=True); o.join(wh)
            for n, (m, p, _) in mv.items(): n.startswith("door") or o.join(m, glider.STICK if n == "stick" else p)
            o = Mesh().join(o, (0, .15, 0)); obs = [to_blender("b", o)] + ([to_blender("g", g, (0, .15, 0))] if g.count else []); obs[0].data.materials.append(mat(False, (.8, .8, .78))); g.count and obs[1].data.materials.append(mat(True, None)); x, y, z = glider.EYE; y += .15
            shoot(k, dict(front=((4.2, 2.3, 7), (0, .7, .6), 34), rear=((-4.5, 2.4, -7.2), (0, .9, -1.4), 34), nose=((1.9, 1.7, 3.4), (0, .8, 1.5), 36), below=((3, -2.5 + 4, 4.5), (0, .6, 0), 30), top=((.9, 2.3, .6), (0, .6, 1.6), 30), seat=((x, y, z), (x, y - .25, z + 2), 18), down=((x, y, z), (x, y - 1.1, z + 1.3), 18), look=((x, y, z), (x + 1, y - .9, z + 1), 18), door=((x, y, z), (x - 1, y - .9, z + 1), 18), tail=((-1.6, 1.9, -5.2), (0, 1.3, -3.2), 36)), obs[-1])
            for ob in obs: bpy.data.objects.remove(ob)
            continue
        o, g, wh, inner = model(k, args.q); s.view_settings.exposure = 0; print(k, "body", o.count, "glass", g.count, "wheel", wh.count, flush=True)
        S = cars.ALL[k]
        if inner:
            sh = sh or parts.shared(); o = Mesh().join(o)
            for n, *at in inner["put"]: o.join(sh[n], at)
            x, y, z, t = inner["wheel"]; o.join(sh["buswheel" if inner["big"] else "steering"], (x, y, z), turn=matrix((t, 0, 0)))
        obs = [to_blender("b", o), to_blender("g", g)] if g.count else [to_blender("b", o)]; obs[0].data.materials.append(mat(False, col[k]))
        if g.count: obs[1].data.materials.append(mat(True, None))
        for z in S.get("wheels", S["axles"]):
            for f in (0, 1): m = Mesh().join(wh, (S["track"], S["r"], z)); m = Mesh().join(m, flip=True) if f else m; w = to_blender("w", m); w.data.materials.append(obs[0].data.materials[0]); obs.append(w)
        L = S["plan"][0][1]; B = S.get("back", L); views = dict(corner=((3.2, 1.9, -B - 1.6), (1, 1.4, -B + .7), 40), behind=((-4.2, 3.6, -B - 5), (0, 1.5, -B + 1.6), 34), tall=((5.5, 2.6, L + 4.2), (0, 1.3, L - 2.2), 30), tail=((-5.5, 2.6, L + 4.2), (0, 1.3, L - 3), 30), front=((3.6, 1.5, L + 2.6), (0, .6, .3), 40), rear=((3.4, 1.6, -B - 2.6), (0, .65, -.2), 40), side=((8.5, 1.2, 0), (0, .68, 0), 60))
        if inner:
            x, y, z = inner["eye"]; views.update(seat=((x, y, z), (x - .04, y - .45, z + 3), 18), look=((x, y, z), (x - 3, y - 1.1, z + 1.2), 18), back=((x - .1, y, z), (x - 1.2, y - .6, z - 2.5), 18), door=((x, y, z), (x + 3, y - 1.2, z + 1), 18))
        if args.cam: c = [float(v) for v in args.cam.split(",")]; views = dict(cam=(c[:3], c[3:6], c[6]))
        shoot(k, views, obs[1])
        for ob in obs: bpy.data.objects.remove(ob)


def shade(m, around=(), n=40, far=.7):
    """Darken every corner by what stands close to it: rays over the half space, Blender's search tree. around = other meshes that only throw shade"""
    from mathutils.bvhtree import BVHTree
    P = [o.arrays()[0] for o in (m, *around)]; A = np.concatenate(P).reshape(-1, 3)
    tree = BVHTree.FromPolygons(A.tolist(), np.arange(len(A)).reshape(-1, 3).tolist())
    p, nn, c = m.arrays(); k = np.round(np.concatenate([p.reshape(-1, 3) * 500, nn.reshape(-1, 3) * 8], 1)).astype(int); _, first, back = np.unique(k, axis=0, return_index=True, return_inverse=True)
    i = np.arange(n) + .5; z = np.sqrt(1 - i / n); r = np.sqrt(i / n); a = i * 2.399963; D = np.stack([r * np.cos(a), r * np.sin(a), z], 1)  # spread like the light that counts (cosine)
    out = np.empty(len(first)); ps, ns = p.reshape(-1, 3)[first], nn.reshape(-1, 3)[first]
    for j, (q, w) in enumerate(zip(ps, ns)):
        t = np.cross(w, [1, 0, 0] if abs(w[0]) < .7 else [0, 1, 0]); t /= np.linalg.norm(t) + 1e-12; b = np.cross(w, t); R = D @ np.array([t, b, w]); o = Vector(q + w * .004); s = 0.
        for d in R.tolist():
            h = tree.ray_cast(o, d, far)[3]
            if h is not None: s += 1 - (h / far) ** 2
        out[j] = 1 - s / n
    ao = out[back.ravel()].reshape(-1, 3); m.p, m.n = [p], [nn]
    paint = c[..., 3] > .9; c = c.copy(); c[..., :3] *= np.where(paint, .45 + .55 * ao, .18 + .82 * ao)[..., None]; m.c = [c]; return m


class File:
    """uint32 length of the head, head as JSON, numbers. A mesh: n corners, whole numbers for place (q = metres of a step), normal, colour (sRGB) with kind, and the index"""

    def __init__(self): self.b, self.head = bytearray(), {}

    def put(self, a):
        while len(self.b) % 4: self.b.append(0)
        at = len(self.b); self.b += a.tobytes(); return [at, int(a.size)]

    def mesh(self, m):
        p, n, c = (a.reshape(len(a) * 3, -1) for a in m.arrays()); q = max(1e-4, float(np.abs(p).max()) / 32000)
        lin = np.clip(c[:, :3], 0, 1); srgb = np.where(lin < .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
        k = np.concatenate([np.round(p / q), np.round(n * 127), np.round(srgb * 255), np.round(c[:, 3:] * 255)], 1).astype(np.int32)
        u, inv = np.unique(k, axis=0, return_inverse=True); t = inv.ravel().reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        order = np.full(len(u), -1); s = np.unique(t.ravel(), return_index=True); r = s[0][np.argsort(s[1])]; order[r] = np.arange(len(r)); u, t = u[r], order[t]  # corners in the order of their use
        return dict(n=len(u), q=round(q, 7), pos=self.put(u[:, :3].astype(np.int16)), nrm=self.put(np.concatenate([u[:, 3:6], u[:, :1] * 0], 1).astype(np.int8)), col=self.put(u[:, 6:].astype(np.uint8)), i=self.put(t.ravel().astype(np.uint16 if len(u) < 65536 else np.uint32)))

    def save(self, f):
        h = json.dumps(self.head, separators=(",", ":")).encode(); h += b" " * (-len(h) % 4); f.write_bytes(struct.pack("<I", len(h)) + h + self.b); print(f.name, f.stat().st_size, "bytes")


def places(k):
    """Lamps, wheels, number plates and windows of a vehicle, for the game"""
    s = cars.ALL[k]; b = Body(s, 0); b.house(); r3 = lambda p: [round(float(v), 3) for v in p]; at = lambda p: b.wall(np.array([p]))[0]
    lens = [at(b.at("F", x, y)) for x, y in s["lens"]]; red = [b.make(r)[0] for r in s["wall"] if r.get("kind") == TAIL and r["col"][0] > 2 * r["col"][1]]
    far = s["tail"] if "tail" in s else at(max(red, key=lambda p: np.ptp(p[:, 0]) * np.ptp(p[:, 1])).mean(0))
    o = dict(w=[[f * s["track"], s["r"], z] for z in s.get("wheels", s["axles"]) for f in (1, -1)], lamps=[r3(np.mean(lens, 0)), r3(far)], lens=[r3(p) for p in lens])
    if k not in ("bus", "fire", "truck", "pol", "polvan"): o["plates"] = [[round(float(v), 4) for v in p[1:]] for p in plates(s, b)]  # height, z, lean, front or rear: for the E of electric cars
    if "bar" in s: o["bar"] = s["bar"]  # blue lights: width, height, z
    if k == "bus":
        o["panes"] = []
        for f, S in ((1, s), (-1, {**s, **s["right"]})):
            z = b.A(b.p_)[:, 1]
            for r in S["cabin"]:
                if "span" not in r or r.get("tag") != "glass": continue
                z0, z1, t0, t1 = r["span"]; p = [float(np.interp(-v, -z, b.p_)) for v in (z0, z1)]; q = b.green(np.array([[b.up(a), t * b.g] for a, t in ((p[0], t0), (p[1], t0), (p[1], t1), (p[0], t1))])); q[:, 0] = (q[:, 0] + .012) * f; o["panes"].append([r3(v) for v in q])
        o["at"] = []  # displays with line and destination: on the front, on the door side; place, lean, turn, size
        for f, a, t, s_ in ((1, 0, .867, .72), (-1, float(np.interp(-2.565, -b.A(b.p_)[:, 1], b.p_)), .70, .74)):
            m = b.green(np.array([[b.up(a), (t + k) * b.g] for k in (0, -.05, .05)])); d = m[2] - m[1]; o["at"].append([*r3(m[0] + [0, 0, .008] if f > 0 else [-m[0][0] - .014, *m[0][1:]]), round(-math.atan2(-(d[2] if f > 0 else d[0]), d[1]), 3), 0 if f > 0 else round(-math.pi / 2, 4), s_])
    return o


def make(job):
    """One vehicle in all its levels, runs in a process of its own"""
    k, q = job; t = time.time()
    if k == "shared": o = {n: shade(m) for n, m in parts.shared().items()}
    elif k == "glider":
        b, g, mv, w = glider.build(q); o = {f"b{q}": shade(b, [w], 40 if q == 0 else 24), f"w{q}": shade(w)}
        if q == 0: o["g0"] = g; o["inner"] = {**glider.inner(), "parts": {n: [[round(float(v), 4) for v in p], [round(float(v), 4) for v in d]] for n, (_, p, d) in mv.items()}}; o.update({n: shade(m, far=.1) for n, (m, *_) in mv.items()})
    elif k == "tractor": m, inner = parts.tractor(); o = dict(b0=shade(m), inner=inner)
    else:
        b, g, w, inner = model(k, q); around = []
        if q == 0:
            sh = parts.shared(); a = Mesh()
            for n, *p in inner["put"]: a.join(sh[n], p)
            around = [a]
        o = {f"b{q}": shade(b, around, 40 if q == 0 else 24), f"w{q}": shade(w)}
        if q == 0: o["g0"] = g; o["inner"] = inner
    print(k, q, {n: m.count for n, m in o.items() if n != "inner"}, f"{time.time() - t:.0f} s", flush=True); return k, o


def export(folder, names=None):
    """All of them, or only some: the others stay in cars.bin as they are (another processor rounds differently, which changes every file a little)"""
    from multiprocessing import get_context
    jobs = [(k, q) for k in names or [*cars.ALL, "glider"] for q in (0, 1, 2)] + [("shared", 0)] + ([] if names else [("tractor", 0)]); jobs.sort(key=lambda j: j[1])
    far = File(); far.head["cars"] = {k: places(k) if k in cars.ALL else {} for k in names or [*cars.ALL, "glider"]}
    if names:
        old = (pathlib.Path(folder) / "cars.bin").read_bytes(); n = struct.unpack("<I", old[:4])[0]; head = json.loads(old[4:4 + n]); raw = old[4 + n:]; size = dict(pos=2, nrm=1, col=1)
        for k, m in head["cars"].items():
            for b in m.values() if k not in names else ():
                if isinstance(b, dict) and "pos" in b:
                    for t in ("pos", "nrm", "col", "i"): at, c = b[t]; b[t] = [far.put(np.frombuffer(raw, np.uint8, c * size.get(t, 2 if b["n"] < 65536 else 4), at))[0], c]
        far.head["cars"] = {**head["cars"], **far.head["cars"]}
    sys.path[:] = [p for p in sys.path if "/bpy/" not in p]; os.environ["OPENBLAS_NUM_THREADS"] = "1"  # otherwise the new processes find the inner part of bpy first
    with get_context("spawn").Pool() as pool: done = sorted(pool.imap_unordered(make, jobs), key=lambda r: (r[0], sorted(r[1])))
    sh = next(o for k, o in done if k == "shared")
    for k, o in done:
        if k == "shared": continue
        if "inner" in o:
            m = o.pop("inner"); far.head["cars"].setdefault(k, {})["in"] = m; near = File(); near.head = {n.rstrip("0"): near.mesh(x) for n, x in o.items()}  # b body and cabin, g glass, w wheel; parts of the cabin and what moves on the glider by name
            for n in {p[0] for p in m["put"]} | ({"buswheel" if m.get("big") else "steering"} if "wheel" in m else set()): near.head[n] = near.mesh(sh[n])
            near.save(pathlib.Path(folder) / f"car_{k}.bin")
        else:
            for n, x in o.items(): far.head["cars"][k][n] = far.mesh(x)
    far.save(pathlib.Path(folder) / "cars.bin")


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out", nargs="?"); a.add_argument("--only"); a.add_argument("--look"); a.add_argument("--view"); a.add_argument("--cam", help="x,y,z,tx,ty,tz,lens: one more view from a solved camera"); a.add_argument("--q", type=int, default=0); args = a.parse_args()
    names = args.only.split(",") if args.only else [*cars.ALL, "glider"]
    if args.look: look(names, args.look)
    else: export(args.out, args.only and names)
