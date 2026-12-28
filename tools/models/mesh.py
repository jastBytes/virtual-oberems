# Tools for simple models with vertex colours, used by street.py and props.py: fewer triangles, normals, the file for the game (same layout as animals.bin)
import ctypes, json, struct
import numpy as np
import meshoptimizer as mo
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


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
    """parts: (corners, colour) or (corners, colour, number of the material as in MATOF of game/real.js). Such a picture lies along the faces, they stay flat; numbers from 20 on are paint without a picture"""
    solid = lambda v: np.linalg.norm(np.diff(np.round(v[:, [0, 1, 2, 0]] / 1e-5), axis=1), axis=2).min(1) > 0  # no triangles without area
    A = [(*shade(v[solid(v)], 1 if m and m[0] < 20 else 42), np.broadcast_to(c, v.shape)[solid(v)], np.full((solid(v).sum(), 3, 1), m[0] if m else 0)) for v, c, *m in parts if len(v)]; V, N, C, M = [np.concatenate([a[i] for a in A]).reshape(-1, k) for i, k in enumerate((3, 3, 3, 1))]; q = float(np.abs(V).max() / 32767)
    R = np.c_[np.round(V / q), np.round(N * 127), np.round(C * 255), M].astype(np.int32); R, I = np.unique(R, axis=0, return_inverse=True); I = I.ravel(); assert len(R) < 65536; Z = np.zeros((len(R), 1))
    head[name] = {"n": len(R), "q": q, "pos": put(R[:, :3], "<i2"), "nrm": put(np.c_[R[:, 3:6], Z], "i1"), "col": put(R[:, 6:], "u1"), "i": put(I, "<u2")}; print(f"{name:10} {len(I) // 3:5} triangles {len(R):5} points", V.min(0).round(3), V.max(0).round(3))
def write(out):
    j = json.dumps(head, separators=(",", ":")).encode(); j += b" " * (-len(j) % 4); out.write_bytes(struct.pack("<I", len(j)) + j + blob); print(out, out.stat().st_size)
