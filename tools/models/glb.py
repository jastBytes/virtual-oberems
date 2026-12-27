# Reads the GLB (and glTF) files for animals.py, street.py and props.py
import io, json, pathlib, struct
import numpy as np
from PIL import Image
class Glb:
    """The parts of a GLB file that are needed here: meshes in world space with one colour per corner, skins, animations"""
    def __init__(s, path):
        s.dir = pathlib.Path(path).parent; b = pathlib.Path(path).read_bytes()
        if pathlib.Path(path).suffix == ".gltf": s.j = json.loads(b); s.b = (s.dir / s.j["buffers"][0]["uri"]).read_bytes()
        else: n = struct.unpack("<I", b[12:16])[0]; s.j = json.loads(b[20:20 + n]); s.b = b[28 + n:]
        N = s.j["nodes"]
        s.up = {c: i for i, q in enumerate(N) for c in q.get("children", [])}
    def acc(s, i):
        a = s.j["accessors"][i]; v = s.j["bufferViews"][a["bufferView"]]; T = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4", 5120: "i1", 5122: "<i2"}[a["componentType"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        d = np.dtype(T); st = v.get("byteStride", d.itemsize * k); o = v.get("byteOffset", 0) + a.get("byteOffset", 0); r = np.lib.stride_tricks.as_strided(np.frombuffer(s.b, d, offset=o, count=(st * (a["count"] - 1)) // d.itemsize + k), (a["count"], k), (st, d.itemsize)).copy()
        return r / {"u1": 255., "<u2": 65535.}[T] if a.get("normalized") else r
    def image(s, mat):
        q = s.j["materials"][mat].get("pbrMetallicRoughness", {}); t = q.get("baseColorTexture"); f = np.array(q.get("baseColorFactor", [1, 1, 1, 1]))
        if t is None: e = s.j["materials"][mat].get("extensions", {}).get("KHR_materials_pbrSpecularGlossiness", {}); t = e.get("diffuseTexture"); f = np.array(e.get("diffuseFactor", [1, 1, 1, 1]))
        if t is None: return np.ones((1, 1, 4)) * f
        g = s.j["images"][s.j["textures"][t["index"]]["source"]]
        if "uri" in g: return np.asarray(Image.open(s.dir / g["uri"]).convert("RGBA")) / 255 * f
        v = s.j["bufferViews"][g["bufferView"]]; o = v.get("byteOffset", 0); return np.asarray(Image.open(io.BytesIO(s.b[o:o + v["byteLength"]])).convert("RGBA")) / 255 * f
    def pose(s, anim=None, t=0):
        P = {}
        if anim is not None:
            A = s.j["animations"][anim]
            for c in A["channels"]:
                q = A["samplers"][c["sampler"]]; T = s.acc(q["input"])[:, 0]; V = s.acc(q["output"]); i = np.clip(np.searchsorted(T, t) - 1, 0, max(len(T) - 2, 0)); k = min(i + 1, len(T) - 1); f = np.clip((t - T[i]) / max(T[k] - T[i], 1e-9), 0, 1); a, b = V[i], V[k]
                if c["target"]["path"] == "rotation" and a @ b < 0: b = -b
                r = a * (1 - f) + b * f; P[c["target"]["node"], c["target"]["path"]] = r / np.linalg.norm(r) if c["target"]["path"] == "rotation" else r
        L = []
        for i, q in enumerate(s.j["nodes"]):
            if "matrix" in q and not any((i, k) in P for k in ("translation", "rotation", "scale")): L.append(np.array(q["matrix"]).reshape(4, 4).T); continue
            x, y, z, w = P.get((i, "rotation"), q.get("rotation", [0, 0, 0, 1])); M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * P.get((i, "scale"), q.get("scale", [1, 1, 1])); M[:3, 3] = P.get((i, "translation"), q.get("translation", [0, 0, 0])); L.append(M)
        W = {}
        def world(i):
            if i not in W: W[i] = (world(s.up[i]) if i in s.up else np.eye(4)) @ L[i]
            return W[i]
        return [world(i) for i in range(len(L))]
    def parts(s, anim=None, t=0):
        """name, material name, corners (n, 3, 3), places in the picture (n, 3, 2), picture"""
        W = s.pose(anim, t)
        for i, q in enumerate(s.j["nodes"]):
            if "mesh" not in q: continue
            for p in s.j["meshes"][q["mesh"]]["primitives"]:
                if p.get("mode", 4) != 4: continue  # lines
                A = p["attributes"]; v = np.c_[s.acc(A["POSITION"]), np.ones(s.j["accessors"][A["POSITION"]]["count"])]
                if "skin" in q:
                    k = s.j["skins"][q["skin"]]; B = s.acc(k["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); J = np.stack([W[n] @ b for n, b in zip(k["joints"], B)]); v = np.einsum("ni,nijk,nk->nj", s.acc(A["WEIGHTS_0"]), J[s.acc(A["JOINTS_0"]).astype(int)], v)
                else: v = v @ W[i].T
                I = s.acc(p["indices"])[:, 0].astype(int) if "indices" in p else np.arange(len(v)); uv = s.acc(A["TEXCOORD_0"]) if "TEXCOORD_0" in A else np.zeros((len(v), 2)); m = p.get("material", 0)
                yield q.get("name", ""), s.j["materials"][m].get("name", ""), v[I, :3].reshape(-1, 3, 3), uv[I].reshape(-1, 3, 2), s.image(m)
def look(img, uv):
    h, w = img.shape[:2]; x = (uv[..., 0] % 1 * w).astype(int) % w; y = (uv[..., 1] % 1 * h).astype(int) % h; return img[y, x]
