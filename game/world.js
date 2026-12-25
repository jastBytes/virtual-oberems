// World data and mesh building for the Emsbachtal game.
// Mission points use map pixels (px); 1 unit = 1.97938 m, village square at (800,430).
'use strict';
const K = 1.97938, OX = 800, OY = 430;
const W = p => [(p[0] - OX) * K, (p[1] - OY) * K];
const BX0 = -1584, BX1 = 1488, BZ0 = -848, BZ1 = 688, CELL = 4;
const NX = (BX1 - BX0) / CELL, NZ = (BZ1 - BZ0) / CELL;
let seed = 7;
const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
const rr = (a, b) => a + rnd() * (b - a);
const pick = a => a[Math.floor(rnd() * a.length)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// Real open geodata, loaded by index.html: heights, buildings, roads, streams, trees.
// Road kinds: b = federal, l = main, s = village street, p = track. h = named street
const D0 = window.OBEREMS;
// Heights from the 1 m terrain model: 8 m nodes everywhere, 4 m nodes in the inhabited 192 m tiles (FINE).
// Outside of those the 4 m nodes lie exactly on the 8 m triangles, so H() always matches the drawn mesh.
const FINE = new Set(D0.hf[0]);
const HG = (() => {
  const G = new Float32Array((NX + 1) * (NZ + 1)), w = NX / 2 + 1, n = NZ / 2 + 1; let s = 0, r0 = 0;
  for (let j = 0; j < n; j++) for (let i = 0; i < w; i++) { const v = D0.h[j * w + i]; if (i) s += v; else { r0 += v; s = r0; } G[j * 2 * (NX + 1) + i * 2] = s / 100; }
  for (let j = 0; j <= NZ; j++) for (let i = 0; i <= NX; i++) { const q = j * (NX + 1) + i, a = i & 1, b = j & 1, R = NX + 1; if (a && b) G[q] = (G[q - R + 1] + G[q + R - 1]) / 2; else if (a) G[q] = (G[q - 1] + G[q + 1]) / 2; else if (b) G[q] = (G[q - R] + G[q + R]) / 2; }
  D0.hf[0].forEach((t, k) => { const i0 = t % 16 * 48, j0 = (t >> 4) * 48, V = D0.hf[1][k]; let c = 0; for (let j = 0; j <= 48; j++) for (let i = 0; i <= 48; i++) if ((i | j) & 1) { const v = V[c++], q = (j0 + j) * (NX + 1) + i0 + i; if ((i < 48 || i0 + 48 === NX || !FINE.has(t + 1)) && (j < 48 || j0 + 48 === NZ || !FINE.has(t + 16))) G[q] += v / 100; } });
  return G;
})();
const inPoly = (x, z, P) => { let c = false; for (let i = 0, j = P.length - 1; i < P.length; j = i++) { const a = P[i], b = P[j]; if ((a[1] > z) !== (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; };
const inAny = L => { const B = L.map(P => [P, Math.min(...P.map(p => p[0])), Math.max(...P.map(p => p[0])), Math.min(...P.map(p => p[1])), Math.max(...P.map(p => p[1]))]); return (x, z) => B.some(b => x > b[1] && x < b[2] && z > b[3] && z < b[4] && inPoly(x, z, b[0])); };
const inForest = inAny(D0.wood), inAir = inAny(D0.air), inVill = inAny(D0.sied);
// Brunnenplatz: the official centre line dips south at the junction; the aerial photo shows the carriageway further north
{ const fix = { '-60.6,0.3': [-60.6, -.4], '-48.4,2.9': [-48.4, .4], '-26,2.3': [-26, .9] }, F = P => { P.forEach((p, i) => { const q = fix[p.join()]; if (q) P[i] = q; }); }; const r = D0.r.find(q => q.n === 'Brunnenplatz'); if (r) r.p.splice(0, 1, [-56, .1], [-56.2, 7.5], [-52.5, 16.5]); D0.r.forEach(q => q.n !== 'Brunnenplatz' && F(q.p)); F(D0.main); D0.main.forEach((p, i) => { if (p[0] > -49 && p[0] < -47.5 && p[1] > 2) D0.main[i] = [-48.4, .4]; }); }
// Large trees around playground, fire station and town hall, read from the 20 cm orthophoto (x, z, conifer, height)
D0.t.push([-116.2, -27, 0, 14], [-101.6, -29, 0, 12.5], [-87.3, -14.5, 0, 12], [-88, -21, 0, 8.5], [-108, -36, 0, 6], [-103.6, -38.8, 0, 5], [-95.5, -55.5, 0, 13], [-94, -63, 0, 12], [-130.5, -36.5, 0, 7.5], [-126.5, -31.5, 0, 7]);
const ROADS = D0.r; ROADS.forEach(r => { r.h = (r.k === 's' || r.k === 'l') && !/Zufahrt|L3023/.test(r.n); });
const SEGG = new Map(); // road segments by 32 m cell
ROADS.forEach(r => { for (let i = 1; i < r.p.length; i++) { const a = r.p[i - 1], b = r.p[i], q = { a, b, r }, m = 14; for (let u = Math.floor((Math.min(a[0], b[0]) - m) / 32); u <= Math.floor((Math.max(a[0], b[0]) + m) / 32); u++) for (let v = Math.floor((Math.min(a[1], b[1]) - m) / 32); v <= Math.floor((Math.max(a[1], b[1]) + m) / 32); v++) { const k = u * 1000 + v; (SEGG.get(k) || SEGG.set(k, []).get(k)).push(q); } } });
const segDist = (x, z, a, b) => { const dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1), 0, 1); return Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t); };
// Centre dashes inside the village as they are on the road today (video, December 2026); 0 = none, 1 = dashes, undefined = as OpenStreetMap says
const midLine = (x, z) => Math.abs(z) < 30 && x > -262 && x < -60 ? 0 : x > -16 && x < 14 && z < -4 && z > -128 ? 1 : undefined;
const NOROAD = { n: '', k: '', w: 0 };
const roadAt = (x, z, f) => { let d = 14, r = NOROAD; for (const s of SEGG.get(Math.floor(x / 32) * 1000 + Math.floor(z / 32)) || []) { if (f && !f(s.r)) continue; const q = segDist(x, z, s.a, s.b) - s.r.w / 2; if (q < d) { d = q; r = s.r; } } return { d, r }; };
const streamDist = (x, z) => { let d = 1e9; for (const L of D0.w) for (let i = 1; i < L.length; i++) d = Math.min(d, segDist(x, z, L[i - 1], L[i])); return { d }; };
// Nearest point on a drivable road
const snap = p => { let bd = 1e9, o = p; for (const r of ROADS) if (r.k !== 'p') for (let i = 1; i < r.p.length; i++) { const a = r.p[i - 1], b = r.p[i], dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz || 1), 0, 1), x = a[0] + dx * t, z = a[1] + dz * t, d = Math.hypot(p[0] - x, p[1] - z); if (d < bd) { bd = d; o = [x, z]; } } return o; };
function H(x, z) {
  const u = clamp((x - BX0) / CELL, 0, NX - .001), v = clamp((z - BZ0) / CELL, 0, NZ - .001), i = u | 0, j = v | 0, f = u - i, g = v - j, q = j * (NX + 1) + i;
  const a = HG[q], b = HG[q + 1], c = HG[q + NX + 1], d = HG[q + NX + 2];
  return f + g < 1 ? a + f * (b - a) + g * (c - a) : d + (1 - f) * (c - d) + (1 - g) * (b - d);
}
// Roads are graded like real ones. The terrain grid is too coarse for them: banks and ditches beside a road end up as bumps in it. So the nodes around the roads
// move a little, all at once, to the smallest sum of (move)^2 + stiff * (change of slope along the road)^2 + level * (tilt across)^2. Crossings find their height by themselves
function gradeRoads() {
  const R = NX + 1, KINDS = { b: [6000, 60], l: [2000, 30], s: [6000, 30] }, STEP = 3, ptr = [0], id = [], val = [], no = new Map(), node = [];
  const dir = (P, end) => { const a = P[end ? P.length - 1 : 0], b = P[end ? P.length - 2 : 1], l = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; return [(a[0] - b[0]) / l, (a[1] - b[1]) / l]; }; // out of the road
  const put = (x, z, f, row) => { const u = clamp((x - BX0) / CELL, 0, NX - .001), v = clamp((z - BZ0) / CELL, 0, NZ - .001), i = u | 0, j = v | 0, a = u - i, b = v - j, q = j * R + i; for (const [n, w] of a + b < 1 ? [[q, 1 - a - b], [q + 1, a], [q + R, b]] : [[q + R + 1, a + b - 1], [q + R, 1 - a], [q + 1, 1 - b]]) row.set(n, (row.get(n) || 0) + w * f); }; // the same triangles as H()
  const add = (w, L) => { const row = new Map(); for (const [p, f] of L) put(p[0], p[1], f * w, row); row.forEach((v, q) => { if (!no.has(q)) { no.set(q, node.length); node.push(q); } id.push(no.get(q)); val.push(v); }); ptr.push(id.length); };
  for (const k in KINDS) { const pool = ROADS.filter(r => r.k === k).map(r => r.p.map(p => [p[0], p[1], r.w])), [stiff, level] = KINDS[k].map(Math.sqrt);
    while (pool.length) { let P = pool.shift(); // pieces that go on straight are one road
      for (let side = 0; side < 2; side++) { for (;;) { const e = P[P.length - 1], d = dir(P, 1); let b = -1, rev = 0, m = -.7; pool.forEach((q, n) => { for (const t of [0, 1]) { const c = q[t ? q.length - 1 : 0]; if (Math.hypot(c[0] - e[0], c[1] - e[1]) > 1.5) continue; const f = dir(q, t), g = f[0] * d[0] + f[1] * d[1]; if (g < m) { m = g; b = n; rev = t; } } }); if (b < 0) break; const q = pool.splice(b, 1)[0]; if (rev) q.reverse(); P = P.concat(q.slice(1)); } P.reverse(); }
      const Q = [], C = resample(P, 1), half = Math.max(...P.map(p => p[2])) / 2; let rest = 0; for (let i = 1; i < C.length; i++) { const a = C[i - 1], b = C[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]); for (; rest < l; rest += STEP) Q.push([lerp(a[0], b[0], rest / l), lerp(a[1], b[1], rest / l)]); rest -= l; }
      const T = Q.map((p, i) => { const a = Q[Math.max(0, i - 1)], b = Q[Math.min(Q.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, x = -(b[1] - a[1]) / l * half, z = (b[0] - a[0]) / l * half; return [[p[0] - x, p[1] - z], p, [p[0] + x, p[1] + z]]; });
      T.forEach((t, i) => { add(level, [[t[0], 1], [t[2], -1]]); add(level, [[t[0], .5], [t[1], -1], [t[2], .5]]); if (i && i < T.length - 1) for (const o of [0, 1, 2]) add(stiff, [[T[i - 1][o], 1], [t[o], -2], [T[i + 1][o], 1]]); }); } }
  // conjugate gradients for (fix + At A) move = - At A height
  const n = node.length, m = ptr.length - 1, I = Int32Array.from(id), V = Float64Array.from(val), t = new Float64Array(m), mul = (x, y) => { for (let r = 0; r < m; r++) { let s = 0; for (let k = ptr[r]; k < ptr[r + 1]; k++) s += V[k] * x[I[k]]; t[r] = s; } y.fill(0); for (let r = 0; r < m; r++) { const s = t[r]; for (let k = ptr[r]; k < ptr[r + 1]; k++) y[I[k]] += V[k] * s; } };
  const WALL = new Set(); D0.B.forEach(b => b[6].forEach(o => o[1].forEach(q => { const l = Math.ceil(Math.hypot(q[2] - q[0], q[3] - q[1]) / 200) + 1; for (let i = 0; i <= l; i++) { const u = Math.floor((b[0] + lerp(q[0], q[2], i / l) / 100 - BX0) / CELL), v = Math.floor((b[2] + lerp(q[1], q[3], i / l) / 100 - BZ0) / CELL); for (const e of [0, 1, R, R + 1]) WALL.add(v * R + u + e); } }))); // the ground at the houses stays
  const h = Float64Array.from(node, q => HG[q]), x = new Float64Array(n), r = new Float64Array(n), z = new Float64Array(n), p = new Float64Array(n), Ap = new Float64Array(n), dia = Float64Array.from(node, q => WALL.has(q) ? 1000 : 1 + 40 * sstep(.5, 4, roadAt(BX0 + q % R * CELL, BZ0 + (q / R | 0) * CELL, s => s.k !== 'p').d)), fix = dia.slice(); for (let k = 0; k < V.length; k++) dia[I[k]] += V[k] * V[k];
  mul(h, r); let rz = 0; for (let i = 0; i < n; i++) { r[i] = -r[i]; p[i] = z[i] = r[i] / dia[i]; rz += r[i] * z[i]; } const end = rz * 1e-7;
  for (let it = 0; it < 400 && rz > end; it++) { mul(p, Ap); let pq = 0; for (let i = 0; i < n; i++) { Ap[i] += fix[i] * p[i]; pq += p[i] * Ap[i]; } const a = rz / pq; let o = rz; rz = 0; for (let i = 0; i < n; i++) { x[i] += a * p[i]; r[i] -= a * Ap[i]; z[i] = r[i] / dia[i]; rz += r[i] * z[i]; } o = rz / o; for (let i = 0; i < n; i++) p[i] = z[i] + o * p[i]; }
  // all tiles around a moved node get the fine mesh
  node.forEach((q, i) => { HG[q] += x[i]; const u = q % R, v = q / R | 0; for (const a of [u - 1, u]) for (const b of [v - 1, v]) FINE.add(clamp(Math.floor(b / 48), 0, NZ / 48 - 1) * 16 + clamp(Math.floor(a / 48), 0, NX / 48 - 1)); });
}
gradeRoads();
// Free spot near a point: away from buildings and roads
// Marked parking lanes on the main street: side (1 = east), from z0 north to z1. at() gives the side when a point lies on such a stretch
// (OpenStreetMap: parallel parking on the left side of the first stretch; the three short ones further north are marked in the aerial photo)
const LANE = 2.05, STRIPS = [[-1, -208, -298], [1, -327, -341.5], [-1, -350, -389], [1, -403.5, -423]], stripAt = (x, z) => { if (Math.abs(x) > 14) return 0; for (const [s, a, b] of STRIPS) if (z < a && z > b) return s; return 0; };
// Pavements along the main street (width in metres behind the kerb)
const PAVE = 1.3, PV = new Set(), pvk = (x, z) => Math.round(x * 2) * 10000 + Math.round(z * 2), onPave = (x, z, m = 0) => { if (PV.has(pvk(x, z))) return true; if (m > .05) for (let k = 0; k < 8; k++) if (PV.has(pvk(x + Math.sin(k * .785) * m, z + Math.cos(k * .785) * m))) return true; return false; };
// Street facts from OpenStreetMap: pavement left/right (1 asphalt, 2 paving stones), no centre line, unlit, cobbled
const OSM = D0.osm || { s: [], signs: [], stops: [], props: [], bays: [] }, OG = new Map(); OSM.s.forEach(s => { const L = Math.hypot(s[7] - s[5], s[8] - s[6]) || 1; s.dx = (s[7] - s[5]) / L; s.dz = (s[8] - s[6]) / L; const S = new Set(); for (let i = 0; i <= Math.ceil(L / 8); i++) for (const u of [-8, 8]) for (const v of [-8, 8]) S.add(Math.floor((s[5] + s.dx * i * 8 + u) / 16) * 1000 + Math.floor((s[6] + s.dz * i * 8 + v) / 16)); S.forEach(k => (OG.get(k) || OG.set(k, []).get(k)).push(s)); });
const osmAt = (x, z, tx, tz) => { let b = null, d = 7; for (const s of OG.get(Math.floor(x / 16) * 1000 + Math.floor(z / 16)) || []) { if (tx !== undefined && Math.abs(s.dx * tx + s.dz * tz) < .75) continue; const q = segDist(x, z, [s[5], s[6]], [s[7], s[8]]); if (q < d) { d = q; b = s; } } return b; };
// Kind of pavement at a road point on the side the normal (nx, nz) points to
const walkAt = (x, z, nx, nz) => { const s = osmAt(x, z, nz, -nx); return s ? s[s.dz * nx - s.dx * nz > 0 ? 0 : 1] : 0; };
const spot = (p, r, road = 1) => { for (let q = 0; q < 70; q += 2) for (let k = 0; k < 16; k++) { const x = p[0] + Math.sin(k * .3927) * q, z = p[1] + Math.cos(k * .3927) * q; if (roadAt(x, z).d > r + road && !collide({ x, z }, r)) return [x, z]; } return p; };

// ---- mesh builder: flat-shaded triangles with vertex colours ----------------
// Compact vertex data: normals and colours take one byte per value
function packGeo(v, n, c, h, m) {
  const g = new THREE.BufferGeometry(), N = v.length / 3, P = new Float32Array(v), Q = new Int8Array(N * 4), C = new Uint8Array(N * 4);
  for (let i = 0; i < N; i++) for (let k = 0; k < 3; k++) C[i * 4 + k] = Math.round(clamp(c[i * 3 + k], 0, 1) * 255);
  if (n) for (let i = 0; i < N; i++) for (let k = 0; k < 3; k++) Q[i * 4 + k] = Math.round(clamp(n[i * 3 + k], -1, 1) * 127);
  else for (let i = 0; i < N; i += 3) { const a = i * 3, ux = P[a + 3] - P[a], uy = P[a + 4] - P[a + 1], uz = P[a + 5] - P[a + 2], wx = P[a + 6] - P[a], wy = P[a + 7] - P[a + 1], wz = P[a + 8] - P[a + 2], x = uy * wz - uz * wy, y = uz * wx - ux * wz, z = ux * wy - uy * wx, L = Math.hypot(x, y, z) || 1; for (let k = 0; k < 3; k++) { Q[(i + k) * 4] = Math.round(x / L * 127); Q[(i + k) * 4 + 1] = Math.round(y / L * 127); Q[(i + k) * 4 + 2] = Math.round(z / L * 127); } }
  // corners that repeat within the last few vertices are stored once
  const I = new Uint32Array(N), H2 = h ? new Float32Array(N) : null, W = 8, q4 = new Int32Array(Q.buffer), c4 = new Int32Array(C.buffer); if (m) for (let i = 0; i < N; i++) C[i * 4 + 3] = m[i]; let E = 0;
  for (let i = 0; i < N; i++) { const x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2], a = q4[i], b = c4[i]; let k = E - 1; for (const e = Math.max(0, E - W); k >= e; k--) if (P[k * 3] === x && P[k * 3 + 2] === z && P[k * 3 + 1] === y && q4[k] === a && c4[k] === b && (!h || Math.abs(H2[k] - h[i]) < 1e-3)) break; if (k < Math.max(0, E - W)) { k = E++; P[k * 3] = x; P[k * 3 + 1] = y; P[k * 3 + 2] = z; q4[k] = a; c4[k] = b; if (h) H2[k] = h[i]; } I[i] = k; }
  const at = (A, o) => new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(A, 4), 3, o, true); g.setAttribute('position', new THREE.BufferAttribute(P.slice(0, E * 3), 3)); g.setAttribute('normal', at(Q.slice(0, E * 4), 0)); g.setAttribute('color', at(C.slice(0, E * 4), 0)); if (m) g.setAttribute('aM', new THREE.InterleavedBufferAttribute(g.attributes.color.data, 1, 3, true));
  if (h) g.setAttribute('aH', new THREE.BufferAttribute(H2.slice(0, E), 1)); g.setIndex(new THREE.BufferAttribute(E < 65536 ? Uint16Array.from(I) : I, 1)); g.computeBoundingSphere(); return g;
}
class Geo {
  constructor() { this.v = []; this.c = []; this.h = []; this.m = []; this.t(0, 0, 0, 0); }
  t(x, y, z, r) { this.x = x; this.y = y; this.z = z; this.co = Math.cos(r); this.si = Math.sin(r); return this; }
  tri(a, b, c, col) { const k = col.isColor ? col : new THREE.Color(col), id = MATOF[col] || 0; this.m.push(id, id, id); for (const p of [a, b, c]) { this.v.push(this.x + p[0] * this.co + p[2] * this.si, this.y + p[1], this.z - p[0] * this.si + p[2] * this.co); this.c.push(k.r, k.g, k.b); this.h.push(p[1]); } }
  quad(a, b, c, d, col) { this.tri(a, b, c, col); this.tri(a, c, d, col); }
  box(x, y, z, w, h, d, col) {
    const a = x - w / 2, b = x + w / 2, e = y + h, f = z - d / 2, g = z + d / 2;
    this.quad([a, y, g], [b, y, g], [b, e, g], [a, e, g], col); this.quad([b, y, f], [a, y, f], [a, e, f], [b, e, f], col);
    this.quad([b, y, g], [b, y, f], [b, e, f], [b, e, g], col); this.quad([a, y, f], [a, y, g], [a, e, g], [a, e, f], col);
    this.quad([a, e, g], [b, e, g], [b, e, f], [a, e, f], col); this.quad([a, y, f], [b, y, f], [b, y, g], [a, y, g], col);
  }
  // Box that sits on a facade: only the outward face and the two sides are drawn
  fbox(x, y, z, w, h, d, col) { const a = x - w / 2, b = x + w / 2, e = y + h, s = z < 0 ? -1 : 1, g = z + s * d / 2, f = z - s * d / 2; this.quad([a, y, g], [b, y, g], [b, e, g], [a, e, g], col); if (d > .05) { this.quad([b, y, g], [b, y, f], [b, e, f], [b, e, g], col); this.quad([a, y, f], [a, y, g], [a, e, g], [a, e, f], col); if (d > .15) this.quad([a, e, g], [b, e, g], [b, e, f], [a, e, f], col); } }
  cone(x, y, z, r, h, n, col, r2 = 0) { for (let i = 0; i < n; i++) { const a = i / n * 6.2832, b = (i + 1) / n * 6.2832, A = [x + Math.sin(a) * r, y, z + Math.cos(a) * r], B = [x + Math.sin(b) * r, y, z + Math.cos(b) * r]; if (r2) { const C = [x + Math.sin(b) * r2, y + h, z + Math.cos(b) * r2], D = [x + Math.sin(a) * r2, y + h, z + Math.cos(a) * r2]; this.quad(A, B, C, D, col); this.tri(D, C, [x, y + h, z], col); } else this.tri(A, B, [x, y + h, z], col); } }
  make() { return packGeo(this.v, null, this.c, this.h, this.m); }
}
// Window panes: the colour carries the place in the pane (across together with a random number of the window, up) and its size, for the room behind it (ROOM in gfx.js)
class Panes extends Geo { quad(a, b, c, d) { super.quad(a, b, c, d, '#fff'); const L = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]), s = (Math.min(14, L(a, b) * 4 | 0) * 16 + Math.min(15, L(a, d) * 5 | 0)) / 255, n = this.v.length - 18, k = Math.abs(Math.round(this.v[n] * 7 + this.v[n + 1] * 13 + this.v[n + 2] * 11)) % 127, l = k / 255, r = (k + 128) / 255; this.c.splice(-18, 18, l, 0, s, r, 0, s, r, 1, s, l, 0, s, r, 1, s, l, 1, s); } }

// ---- collision -----------------------------------------------------------
const GRID = new Map(), gk = (i, j) => i * 1000 + j;
function addCol(o) { const r = o.r || Math.hypot(o.hw, o.hd), S = 24; for (let i = Math.floor((o.x - r) / S); i <= Math.floor((o.x + r) / S); i++) for (let j = Math.floor((o.z - r) / S); j <= Math.floor((o.z + r) / S); j++) { const k = gk(i, j); (GRID.get(k) || GRID.set(k, []).get(k)).push(o); } }
// Push a circle out of all obstacles; returns true when something was hit.
function collide(p, r, high) {
  let hit = false; const L = GRID.get(gk(Math.floor(p.x / 24), Math.floor(p.z / 24))) || [], N = new Set(L);
  for (const [a, b] of [[r, 0], [-r, 0], [0, r], [0, -r]]) (GRID.get(gk(Math.floor((p.x + a) / 24), Math.floor((p.z + b) / 24))) || []).forEach(o => N.add(o));
  for (const o of N) {
    if (high && o.low) continue;
    const dx = p.x - o.x, dz = p.z - o.z;
    if (o.r) { const d = Math.hypot(dx, dz), m = o.r + r; if (d < m && d > .001) { p.x = o.x + dx / d * m; p.z = o.z + dz / d * m; hit = true; } continue; }
    const lx = dx * o.c - dz * o.s, lz = dx * o.s + dz * o.c, ex = o.hw + r, ez = o.hd + r;
    if (Math.abs(lx) < ex && Math.abs(lz) < ez) { let nx = lx, nz = lz; if (ex - Math.abs(lx) < ez - Math.abs(lz)) nx = Math.sign(lx) * ex; else nz = Math.sign(lz) * ez; p.x = o.x + nx * o.c + nz * o.s; p.z = o.z - nx * o.s + nz * o.c; hit = true; }
  }
  return hit;
}

// ---- landmarks and collectibles ---------------------------------------------
const RUNWAY = [[-645, -795], [-150, -300]]; // start on the rise in the north-west, view and winch towards the village
const STAMPS = [['Dorfbrunnen',-44.6,13.5],['Altes Rathaus',-120,-1],['Feuerwehr',-108,-56],['Kindergarten',-196,-104],['Deutsches Haus',-306,-8],['Kirche',-128,32],['Segelflugplatz',-690,-660],['Umspannwerk',-560,-70],['Hühnerberg',872,-608],['Felsen im Taunuswald',925,290],['Obstwiese',-330,-640],['Emsbachbrücke',-24,62],['Friedhof',158,64],['Blick von der B 8',-800,70],['Seelenberger Kehre',460,-742],['Ende des Mühlwegs',330,650]].map(([n, x, z]) => ({ n, x, z }));

// Height of the drawn road surface: the road triangles, indexed by 6 m cells. surf() is what wheels and feet stand on.
const ROADT = new Map();
function roadTri(a, b, c) { const D = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2]); if (Math.abs(D) < 1e-6) return; const t = [a, b, c, D], S = 6; for (let i = Math.floor(Math.min(a[0], b[0], c[0]) / S); i <= Math.floor(Math.max(a[0], b[0], c[0]) / S); i++) for (let j = Math.floor(Math.min(a[2], b[2], c[2]) / S); j <= Math.floor(Math.max(a[2], b[2], c[2]) / S); j++) { const k = i * 1000 + j; (ROADT.get(k) || ROADT.set(k, []).get(k)).push(t); } }
const surf = (x, z) => Math.max(H(x, z), roadY(x, z, -1e9));
function roadY(x, z, y = 1e9) { const none = y; y = -1e9; for (const [a, b, c, D] of ROADT.get(Math.floor(x / 6) * 1000 + Math.floor(z / 6)) || []) { const u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / D, v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / D; if (u >= -.001 && v >= -.001 && u + v <= 1.001) y = Math.max(y, a[1] * u + b[1] * v + c[1] * (1 - u - v)); } return y > -1e8 ? y : none; } // road surface only, `none` beside the roads

function buildWorld(scene) {
  const out = { lamps: [], houses: [], uSnow: GU.uSnow };
  // terrain: 4 x 2 photo tiles of 768 m, cut into smaller meshes for culling
  const ld = new THREE.TextureLoader();
  const ground = (m, i0, j0, n, st) => { // n x n quads, st nodes apart
    const pos = [], uv = [], nor = [], ix = [], P = 192, pi = Math.floor(i0 / P) * P, pj = Math.floor(j0 / P) * P;
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) { const gi = i0 + i * st, gj = j0 + j * st, x = BX0 + gi * CELL, z = BZ0 + gj * CELL, g = 6, y = HG[gj * (NX + 1) + gi], dx = (H(x - g, z) - H(x + g, z)) / 12, dz = (H(x, z - g) - H(x, z + g)) / 12, L = Math.hypot(dx, 1, dz), q = j * (n + 1) + i; pos.push(x, y, z); uv.push((gi - pi) / P, 1 - (gj - pj) / P); nor.push(dx / L, 1 / L, dz / L); if (i < n && j < n) ix.push(q, q + n + 1, q + 1, q + 1, q + n + 1, q + n + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(ix); const M = new THREE.Mesh(g, m); M.receiveShadow = true; M.renderOrder = 2; scene.add(M); // after everything that hides it
  };
  for (let a = 0; a < 4; a++) for (let b = 0; b < 2; b++) {
    const t = ld.load('p' + a + b + '.jpg'); t.anisotropy = LOWEND ? 4 : 8; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
    t.colorSpace = THREE.SRGBColorSpace; const m = patch(LMat({ map: t }), 'ground', { fh: FIELD_FH + (LOWEND ? '' : 'uniform sampler2D uV;uniform float uVon;'), fc: fieldGround(GROUND_R) + 'diffuseColor.rgb*=1.-.22*uWet*(1.-pv);', wet: 'pv', fn: NRM('1.'), fr: 'roughnessFactor=clamp(tn.z+.05,.6,1.);' });
    for (let u = 0; u < 2; u++) for (let v = 0; v < 2; v++) { const T = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([i, j]) => [a * 4 + u * 2 + i, b * 4 + v * 2 + j]), f = ([i, j]) => FINE.has(j * 16 + i); if (!T.some(f)) ground(m, T[0][0] * 48, T[0][1] * 48, 48, 2); else T.forEach(q => f(q) ? ground(m, q[0] * 48, q[1] * 48, 48, 1) : ground(m, q[0] * 48, q[1] * 48, 24, 2)); }
  }

  // ribbons for roads and water
  // house walls that stand closer to a road axis than half the road width: the road gets narrower there
  const WP = new Map(), wk = (x, z) => Math.floor(x / 8) * 1000 + Math.floor(z / 8); D0.B.forEach(b => b[6].forEach(p => p[1].forEach(q => { const n = Math.ceil(Math.hypot(q[2] - q[0], q[3] - q[1]) / 80) + 1; for (let i = 0; i <= n; i++) { const x = b[0] + lerp(q[0], q[2], i / n) / 100, z = b[2] + lerp(q[1], q[3], i / n) / 100; if (roadAt(x, z).d < 2.2) (WP.get(wk(x, z)) || WP.set(wk(x, z), []).get(wk(x, z))).push([x, z]); } })));
  const halfAt = (x, z, nx, nz, w) => { const h = [w, w]; for (let u = -8; u <= 8; u += 8) for (let v = -8; v <= 8; v += 8) for (const q of WP.get(wk(x + u, z + v)) || []) { const dx = q[0] - x, dz = q[1] - z, l = dx * nx + dz * nz; if (Math.abs(dx * nz - dz * nx) < 1.6 && Math.abs(l) < w + .45) { const s = l > 0 ? 1 : 0; h[s] = Math.min(h[s], Math.max(.9, Math.abs(l) - .45)); } } return h; };
  // free width beside a main road up to the next house wall
  const room = (x, z, nx, nz, s) => { let m = 9; for (let u = -8; u <= 8; u += 8) for (let v = -8; v <= 8; v += 8) for (const q of WP.get(wk(x + u, z + v)) || []) { const dx = q[0] - x, dz = q[1] - z, l = (dx * nx + dz * nz) * s; if (Math.abs(dx * nz - dz * nx) < 1.3 && l > 0) m = Math.min(m, l); } return m; };
  const roadG = new Geo(), lineG = new Geo(), postG = new Geo(), waterG = new Geo();
  // r (roads only): the surface is lifted wherever the ground would poke through; a pale kerb runs along both sides inside the village
  const ribbon = (G, P, w, off, col, step, r) => {
    const pts = resample(P, step || 4), K = r ? [-1, -.5, 0, .5, 1] : [-1, -.33, .33, 1];
    const rows = pts.map((p, i) => { const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / L, nz = (b[0] - a[0]) / L; const hw = r ? halfAt(p[0], p[1], nx, nz, w / 2) : [w / 2, w / 2]; return K.map(k => { const W = hw[k > 0 ? 1 : 0], x = p[0] + nx * W * k, z = p[1] + nz * W * k; return [x, landH(x, z) + off + landEdge(x, z) * .004, z, nx * Math.sign(k), nz * Math.sign(k), ...(r && r.k !== 'p' && Math.abs(k) === 1 && inVill(x, z) ? (w => w ? [Math.min(PAVE, room(p[0], p[1], nx, nz, k) - W - .16), w] : [0, 0])(walkAt(p[0], p[1], nx * k, nz * k)) : [0, 0])]; }); });
    if (r) { // even out along the road first (a line fitted to the metres around each point, so the ends keep their slope); where the ground pokes through, the road rises gently towards the spot and level across
      const Y = rows.map(q => q.map(p => p[1])), n = rows.length, near = 12 / (step || 4); for (let i = 0; i < n; i++) for (let k = 0; k < K.length; k++) { let w = 0, x = 0, y = 0, xx = 0, xy = 0; for (let j = Math.max(-near, -i); j <= Math.min(near, n - 1 - i); j++) { const g = near + 1 - Math.abs(j), h = Y[i + j][k]; w += g; x += g * j; y += g * h; xx += g * j * j; xy += g * j * h; } rows[i][k][1] = (y * xx - x * xy) / (w * xx - x * x); }
      // where the road meets one built before it takes over that height and comes back to its own on the next metres, so there is no step at the edge
      const meet = rows.map(q => { let a = 0, m = 0; for (const p of q) { const y = roadY(p[0], p[2]); if (y < 1e8) { a += y - .012 - p[1]; m++; } } return m ? a / m : null; }), run = 24 / (step || 4);
      rows.forEach((q, i) => { let w = 0, d = 0; for (let j = Math.max(0, i - run); j <= Math.min(n - 1, i + run); j++) if (meet[j] !== null) { const v = 1 - sstep(0, run + 1, Math.abs(i - j)); if (v > w) { w = v; d = meet[j]; } } q.forEach(p => { p[1] += w * d; }); });
      const up = new Float32Array(n); for (let i = 1; i < n; i++) { let m = 0; for (let k = 1; k < K.length; k++) { const q = [rows[i - 1][k - 1], rows[i - 1][k], rows[i][k - 1], rows[i][k]]; for (const u of [0, .33, .67, 1]) for (const v of [0, .33, .67, 1]) { const g = [(1 - u) * (1 - v), (1 - u) * v, u * (1 - v), u * v], c = t => q[0][t] * g[0] + q[1][t] * g[1] + q[2][t] * g[2] + q[3][t] * g[3]; m = Math.max(m, H(c(0), c(2)) + .05 - c(1)); } } up[i - 1] = Math.max(up[i - 1], m); up[i] = Math.max(up[i], m); }
      const far = 16 / (step || 4); for (let i = 0; i < n; i++) { let m = 0; for (let j = Math.max(0, i - far); j <= Math.min(n - 1, i + far); j++) m = Math.max(m, up[j] * (1 - sstep(0, far + 1, Math.abs(i - j)))); rows[i].forEach(p => { p[1] += m; }); }
      rows.forEach(q => q.forEach(p => { const y = roadY(p[0], p[2]); if (y < p[1]) p[1] = y - .012; })); } // a road that joins does not lie on top of the one built before
    for (let i = 1; i < rows.length; i++) { const A = rows[i - 1], B = rows[i]; for (let k = 1; k < K.length; k++) { G.quad(A[k], A[k - 1], B[k - 1], B[k], col); if (r) { roadTri(A[k], A[k - 1], B[k - 1]); roadTri(A[k], B[k - 1], B[k]); } }
      // main street: kerb stone and asphalt pavement on both sides
      if (r) for (const k of [0, K.length - 1]) { const a = A[k], b = B[k]; if (a[5] < .45 || b[5] < .45) continue; const other = q => q !== r && q.k !== 'p' && (r.k !== 'l' || q.k !== 'l') && q.n !== r.n, at = (p, d, h) => [p[0] + p[3] * d, p[1] + h, p[2] + p[4] * d], cross = p => [0, .7, p[5]].some(d => roadAt(p[0] + p[3] * d, p[2] + p[4] * d, other).d < .25); if (cross(a) || cross(b)) continue;
        const row = p => { const t = .15, w = p[5], o = at(p, t + w, 0), m = at(p, t + w / 2, .1), f = Math.max(p[1] + .1, H(m[0], m[2]) + .06), g = clamp(H(o[0], o[2]) + .07, f - .1, f + .3); m[1] = Math.max(f, (f + g) / 2, H(m[0], m[2]) + .05); o[1] = g; return [at(p, 0, -.05), at(p, .02, .11), at(p, t, .11), m, o, [o[0], o[1] - .45, o[2]]]; }, X = row(a), Y = row(b), pc = a[6] === 2 ? '#98938b' : '#7c7b7d', cols = ['#b3aea4', '#b3aea4', pc, pc, '#8d8980'];
        for (let u = 0; u <= 1; u += .2) for (let q = .1; q <= .15 + Math.min(a[5], b[5]); q += .3) PV.add(pvk(lerp(a[0] + a[3] * q, b[0] + b[3] * q, u), lerp(a[2] + a[4] * q, b[2] + b[4] * q, u)));
        for (let j = 1; j < 6; j++) { const T = k ? [X[j - 1], Y[j - 1], Y[j], X[j]] : [X[j - 1], X[j], Y[j], Y[j - 1]]; G.quad(...T, cols[j - 1]); if (j < 5) { roadTri(T[0], T[1], T[2]); roadTri(T[0], T[2], T[3]); } }
        const pa = A[k].done, end = (E, q) => { for (let j = 1; j < 5; j++) G.quad(E[j - 1], E[j], [E[j][0], E[j][1] - .4, E[j][2]], [E[j - 1][0], E[j - 1][1] - .4, E[j - 1][2]], '#8d8980'); }; if (!pa) end(X); b.done = 1; if (i === rows.length - 1) end(Y); a.pv = b.pv = 1; }
      if (r && inVill(pts[i][0], pts[i][1])) for (const k of [0, K.length - 1]) { const a = A[k], b = B[k]; if (a.pv && b.pv) continue; const o = (p, d, h) => [p[0] + p[3] * d, p[1] + h, p[2] + p[4] * d], low = (q, p) => { q[1] = clamp(H(q[0], q[2]) + .05, p[1] - .17, p[1]); return q; }, c = low(o(a, .35, 0), a), d = low(o(b, .35, 0), b), other = q => q !== r && q.k !== 'p'; if (roadAt(c[0], c[2], other).d < .3 || roadAt(d[0], d[2], other).d < .3) continue; const T = [[a, b, d, c], [c, d, [d[0], d[1] - .3, d[2]], [c[0], c[1] - .3, c[2]]]]; for (const t of T) k ? G.quad(...t, '#a29b8f') : G.quad(t[0], t[3], t[2], t[1], '#a29b8f'); } }
  };
  ROADS.map((r, n) => [r, n]).sort((a, b) => 'blsp'.indexOf(a[0].k) - 'blsp'.indexOf(b[0].k)).forEach(([r, n]) => { const e = (n % 40) * .0015; if (r.k !== 'p') ribbon(roadG, r.p, r.w, (r.k === 'l' && inVill(...r.p[r.p.length >> 1]) ? .16 : { b: .3, l: .26, s: .2, p: .07 }[r.k]) + e, { b: '#55585d', l: '#5b5d62', s: (o => o && o[4])(osmAt(...r.p[r.p.length >> 1])) ? '#857f76' : r.n === 'Brunnenplatz' ? '#807b74' : '#696a6e', p: '#a2947a' }[r.k], r.k === 's' || inVill(...r.p[r.p.length >> 1]) ? 2 : 4, r);
    if (r.k === 'b' || r.k === 'l') { const pts = resample(r.p, 3); for (let i = 1; i < pts.length - 2; i += 3) { const a = pts[i], b = pts[i + 1]; if (r.k === 'l' && (stripAt(...a) || (m => m === undefined ? (o => o && o[2])(osmAt(a[0], a[1])) : !m)(midLine(...a)))) continue; const L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / L * .09, nz = (b[0] - a[0]) / L * .09; lineG.quad([a[0] + nx, surf(a[0], a[1]) + .05, a[1] + nz], [a[0] - nx, surf(a[0], a[1]) + .05, a[1] - nz], [b[0] - nx, surf(b[0], b[1]) + .05, b[1] - nz], [b[0] + nx, surf(b[0], b[1]) + .05, b[1] + nz], '#e9e6da'); } } });
  // main roads: dashed line across the mouth of village streets; outside the village solid edge lines and marker posts
  ROADS.forEach(r => { if (r.k !== 'l' && r.k !== 'b') return; const p = resample(r.p, 1), N = p.map((a, i) => { const u = p[Math.max(0, i - 1)], v = p[Math.min(p.length - 1, i + 1)], L = Math.hypot(v[0] - u[0], v[1] - u[1]) || 1; return [-(v[1] - u[1]) / L, (v[0] - u[0]) / L]; }), at = (i, o) => [p[i][0] + N[i][0] * o, p[i][1] + N[i][1] * o], line = (i, j, o, w) => lineG.quad(...[at(i, o + w), at(i, o - w), at(j, o - w), at(j, o + w)].map(q => [q[0], surf(q[0], q[1]) + .05, q[1]]), '#e9e6da');
    for (const s of [-1, 1]) for (let i = 1; i < p.length; i++) { const near = roadAt(...at(i, s * (r.w / 2 + .5)), q => q !== r && q.k !== 'p' && !(q.n === r.n && q.k === r.k)); if (inVill(...p[i])) { if (r.k === 'l' && near.r.k === 's' && near.d < 0 && i % 2) line(i - 1, i, s * (r.w / 2 - .05), .1); } else if (near.d > .3) { line(i - 1, i, s * (r.w / 2 - .2), .07); if (i % 40 === 20) { const [x, z] = at(i, s * (r.w / 2 + 1)); if (!inVill(x, z) && roadAt(x, z).d > .6) { postG.t(x, H(x, z), z, Math.atan2(N[i][0], N[i][1])); postG.box(0, -.2, 0, .13, 1.15, .1, '#f2f2ee'); postG.box(0, .7, 0, .135, .2, .105, '#1f2327'); } } } } });
  // edge line of the parking lanes, with a short line across at both ends; parked cars keep clear of junctions, missions and vehicles
  out.lane = []; ROADS.forEach(r => { if (r.k !== 'l') return; const p = resample(r.p, 1), Q = p.map((a, i) => { const s = stripAt(...a); if (!s) return null; const u = p[Math.max(0, i - 1)], v = p[Math.min(p.length - 1, i + 1)], L = Math.hypot(v[0] - u[0], v[1] - u[1]) || 1; let nx = -(v[1] - u[1]) / L, nz = (v[0] - u[0]) / L; if (nx * s < 0) { nx = -nx; nz = -nz; } return { a, nx, nz, at: o => [a[0] + nx * o, a[1] + nz * o], h: r.w / 2 - LANE, w: r.w / 2, free: roadAt(a[0] + nx * r.w / 2, a[1] + nz * r.w / 2, q => q !== r && q.k !== 'p' && q.k !== 'l').d > 4 }; });
    const bar = (a, b, c, d) => lineG.quad(...[a, b, c, d].map(q => [q[0], surf(q[0], q[1]) + .045, q[1]]), '#e9e6da'); let run = 0;
    for (let i = 1; i < Q.length; i++) { const a = Q[i - 1], b = Q[i]; if (a && b && a.free && b.free) { bar(a.at(a.h - .06), a.at(a.h + .06), b.at(b.h + .06), b.at(b.h - .06)); if (!run || i === Q.length - 1 || !Q[i + 1] || !Q[i + 1].free) { const q = run ? b : a, t = [-q.nz * .06, q.nx * .06], [e, f] = [q.at(q.h), q.at(q.w)]; bar([e[0] - t[0], e[1] - t[1]], [e[0] + t[0], e[1] + t[1]], [f[0] + t[0], f[1] + t[1]], [f[0] - t[0], f[1] - t[1]]); } run++; if (run % 6 === 4 && Q[i + 3] && Q[i + 3].free && (run * 7 + i) % 5 && Math.abs(b.a[1] + 327) > 9 && b.a[1] > -400) out.lane.push([...b.at(b.w - 1.02), Math.atan2(b.nz, -b.nx)]); } else run = 0; } });
  // parking bays beside the road: some of the places are taken
  OSM.bays.forEach(([x, z, ux, uz, L, W], n) => { const m = Math.floor(L / 2.7); for (let i = 0, c = 0; i < m && c < 4; i++) { if ((i * 5 + n * 3) % 7 > 3) continue; const u = (i + .5) / m * L - L / 2, a = x + ux * u, b = z + uz * u; if (roadAt(a, b).d < 1.6 || !inVill(a, b)) continue; out.lane.push([a, b, Math.atan2(-uz, ux) + (i % 3 ? 0 : Math.PI), 1]); c++; } });
  D0.w.forEach(L => ribbon(waterG, L, 2.2, .1, '#5b93a3'));
  const lam = o => LMat(Object.assign({ vertexColors: true, side: THREE.DoubleSide }, o));
  const rm = new THREE.Mesh(roadG.make(), MATS.road()); rm.receiveShadow = true; rm.renderOrder = 1; scene.add(rm); scene.add(new THREE.Mesh(lineG.make(), lam())); scene.add(new THREE.Mesh(postG.make(), lam())); scene.add(new THREE.Mesh(waterG.make(), MATS.water()));

  // buildings: real footprint, height class and roof colour from the aerial photo
  const cells = new Map(), cell = (x, z) => { const k = Math.floor(x / 160) + ',' + Math.floor(z / 160); return cells.get(k) || cells.set(k, { w: new Geo(), r: new Geo(), g: new Panes(), d: new Geo() }).get(k); };
  // Small parts are only drawn close to the camera
  out.near = []; const near = (m, d = 0) => { m.geometry.boundingSphere || m.geometry.computeBoundingSphere(); const c = m.geometry.boundingSphere.center.clone().add(m.position); out.near.push({ m, x: c.x, z: c.z, r: m.geometry.boundingSphere.radius, d }); };
  const walls = ['#f3ead2', '#f0d9a4', '#efe6d4', '#f6f1e4', '#e9c98f', '#f0cfae', '#cfdcd6', '#e8b98f', '#f3e3b8', '#dfe4d2', '#f6f1e4', '#e6d3b8'];
  const roofCol = rc => { const SR = THREE.SRGBColorSpace, c = new THREE.Color(rc).getRGB({}, SR), q = {}; new THREE.Color(rc).getHSL(q, SR); const warm = c.r - c.b, L = clamp(q.l, .28, .62), v = rnd() * .06 - .03; return warm > .055 ? new THREE.Color().setHSL(.03 + clamp(q.h, 0, .07) * .35 + v * .3, clamp(.26 + q.s * .55, .3, .42) + v, .27 + (L - .28) * .42 + v, SR) : q.l > .6 ? new THREE.Color().setHSL(.09, .12, .5 + v, SR) : new THREE.Color().setHSL(.6 + v, .1, .2 + (L - .28) * .4 + v, SR); };
  const house = ([x, z, w, d, rot, ht, rc, type], id) => {
    // Turn the front towards the nearest street
    let road = null, bd = 60; for (const r of ROADS) if (r.k !== 'p') for (let i = 1; i < r.p.length; i++) { const q = segDist(x, z, r.p[i - 1], r.p[i]); if (q < bd) { bd = q; road = [r, i]; } }
    let foot = null; if (road) { const [r, i] = road, a = r.p[i - 1], b = r.p[i], dx = b[0] - a[0], dz = b[1] - a[1], t = clamp(((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1), 0, 1); foot = [a[0] + dx * t, a[1] + dz * t]; if (Math.sin(rot) * (foot[0] - x) + Math.cos(rot) * (foot[1] - z) < 0) rot += Math.PI; }
    const c = Math.cos(rot), s = Math.sin(rot); let lo = 1e9, hi = -1e9;
    for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const q = H(x + a * w / 2 * c + b * d / 2 * s, z - a * w / 2 * s + b * d / 2 * c); lo = Math.min(lo, q); hi = Math.max(hi, q); }
    const C = cell(x, z), small = w * d < 32, base = Math.min(hi - lo, 2.6), flat = type === 2 || (type === 1 && w * d > 260); if (small && type === 0) ht = Math.min(ht, 3.5); if (type === 3) ht = 9;
    const ro = flat ? .25 : Math.min(d * .42, ht * .45), h = base * .6 + Math.max(2.4, ht - ro), k3 = roofCol(rc), wc = plaster(type === 1 ? pick(['#d9d5ca', '#cfcac0', '#e2dccf']) : pick(walls)); 
    C.w.t(x, lo, z, rot); C.r.t(x, lo, z, rot); C.g.t(x, lo, z, rot); C.d.t(x, lo, z, rot); C.w.box(0, -1, 0, w, h + 1, d, wc); if (base > .5) C.w.box(0, -1, 0, w + .1, base * .6 + 1.2, d + .1, '#a19a90');
    if (flat) { C.r.box(0, h, 0, w + .3, .25, d + .3, k3); }
    else { for (const k of [-1, 1]) C.w.tri([k * w / 2, h, k * d / 2], [k * w / 2, h, -k * d / 2], [k * w / 2, h + ro, 0], wc); const ov = small ? .25 : .5, e = ro / (d / 2) * ov, q = .16; C.r.quad([-w / 2 - ov, h - e + q, d / 2 + ov], [w / 2 + ov, h - e + q, d / 2 + ov], [w / 2 + ov, h + ro + q, 0], [-w / 2 - ov, h + ro + q, 0], k3); C.r.quad([w / 2 + ov, h - e + q, -d / 2 - ov], [-w / 2 - ov, h - e + q, -d / 2 - ov], [-w / 2 - ov, h + ro + q, 0], [w / 2 + ov, h + ro + q, 0], k3); if (!small) { for (const f of [-1, 1]) C.d.box(0, h - e + q - .1, f * (d / 2 + ov + .05), w + ov * 2, .12, .13, '#7d8387'); C.d.box(w / 2 - .15, 0, d / 2 + .08, .09, h, .09, '#7d8387'); C.r.box(0, h + ro + q - .04, 0, w + ov * 2, .12, .26, k3); } if (type === 0 && !small) { C.w.box(w * .22, h + ro * .5, -d * .12, .6, ro * .5 + .9, .6, '#8a5a48'); C.w.box(w * .22, h + ro + .85, -d * .12, .74, .1, .74, '#6d6a66'); if (rnd() < .5) { const sx = -w * .2, m = .45, y0 = h + ro * m + q + .05, z0 = d / 2 * (1 - m), k = ro / (d / 2); C.w.quad([sx - .45, y0 - k * .55, z0 + .55], [sx + .45, y0 - k * .55, z0 + .55], [sx + .45, y0 + k * .55, z0 - .55], [sx - .45, y0 + k * .55, z0 - .55], '#5b6064'); C.g.quad([sx - .37, y0 - k * .47 + .03, z0 + .47], [sx + .37, y0 - k * .47 + .03, z0 + .47], [sx + .37, y0 + k * .47 + .03, z0 - .47], [sx - .37, y0 + k * .47 + .03, z0 - .47], '#fff'); } } }
    addCol({ x, z, hw: w / 2, hd: d / 2, c, s });
    // gable ends: windows, cladding or timber framing
    if (type === 0 && !small && !flat && id !== 296) { const old = Math.hypot(x + 60, z) < 230, style = old && rnd() < .3 ? 'timber' : rnd() < .3 ? 'slate' : rnd() < .35 ? 'wood' : '', b1 = base * .6, st = Math.max(1, Math.round((h - b1) / 2.9)), tb = '#4b3429';
      for (const k of [-1, 1]) { C.w.t(x, lo, z, rot + k * Math.PI / 2); C.d.t(x, lo, z, rot + k * Math.PI / 2); C.g.t(x, lo, z, rot + k * Math.PI / 2); const q = w / 2, gw = (a, y, ww, hh) => { C.w.fbox(a, y - .1, q + .03, ww + .24, hh + .2, .06, '#ffffff'); C.d.fbox(a, y - .2, q + .08, ww + .35, .08, .2, '#c9c2b4'); C.g.quad([a - ww / 2, y, q + .07], [a + ww / 2, y, q + .07], [a + ww / 2, y + hh, q + .07], [a - ww / 2, y + hh, q + .07], '#fff'); C.d.fbox(a, y, q + .085, .05, hh, .03, '#ffffff'); C.d.fbox(a, y + hh * .62, q + .085, ww, .05, .03, '#ffffff'); };
        if (style === 'slate' || style === 'wood') { const n = style === 'slate' ? 9 : 14, cA = style === 'slate' ? ['#454b54', '#4d545e', '#3e444c'] : ['#8a6240', '#7b5637', '#956c48']; if (style === 'slate') for (let i = 0; i < n; i++) { const y0 = h + ro * i / n, hw = d / 2 * (1 - (i + 1) / n) + .06; C.w.fbox(0, y0 - .02, q + .03 + .012 * (i % 2), hw * 2, ro / n + .02, .05, cA[i % 3]); } else for (let i = 0; i < n; i++) { const a = (i + .5) / n * d - d / 2, t = Math.max(.05, ro * (1 - (Math.abs(a) + d / n / 2) / (d / 2)) + .1); C.w.fbox(a, h - .1, q + .03, d / n - .03, t, .05, cA[i % 3]); } }
        if (style === 'timber') { for (const v of [b1 + 2.8, h - .1]) C.w.fbox(0, v, q + .03, d, .2, .07, tb); const n = 4; for (let i = 0; i <= n; i++) C.w.fbox(-d / 2 + .1 + i / n * (d - .2), b1 + 2.8, q + .03, .18, h - b1 - 2.8, .07, tb); for (const u of [-1, 1]) { C.w.quad([u * d * .48, b1 + 3, q + .075], [u * d * .48 - u * .2, b1 + 3, q + .075], [u * d * .27, h - .1, q + .075], [u * d * .27 + u * .2, h - .1, q + .075], tb); for (const t of [.22]) C.w.fbox(u * d * t, h, q + .03, .18, ro * (1 - t * 2), .07, tb); } C.w.fbox(0, h + ro * .48, q + .03, d * .5, .18, .07, tb); C.w.fbox(0, h, q + .03, .18, ro * .48, .07, tb); }
        const two = d > 8.4; for (let f = 0; f < st; f++) for (const a of two ? [-d * .22, d * .22] : [0]) if (rnd() < .78) gw(a, b1 + f * 2.8 + 1, 1, 1.2); if (ro > 2.4) gw(0, h + ro * .18, ro > 3.2 ? 1 : .8, ro > 3.2 ? 1.1 : .8); }
      C.w.t(x, lo, z, rot); C.g.t(x, lo, z, rot); }
    C.d.t(x, lo, z, rot);
    const shut = type === 0 && !small && rnd() < .45 ? pick(['#4d6b52', '#6b4433', '#5b6d80', '#7a3a34', '#8a7a5e']) : null, side = w / Math.max(1, Math.floor(w / 3)) > 2.7;
    const win = (a, y, f, ww = 1.1, hh = 1.2) => { const q = f * (d / 2 + .06), t = f * ww / 2; C.d.fbox(a, y - .2, q, ww + .35, .08, .22, '#c9c2b4'); C.d.fbox(a, y, q + f * .012, .05, hh, .03, '#ffffff'); C.d.fbox(a, y + hh * .62, q + f * .012, ww, .05, .03, '#ffffff'); if (shut && side && hh < 2) for (const k of [-1, 1]) { C.d.fbox(a + k * (ww / 2 + .34), y - .08, q - f * .02, .5, hh + .16, .06, shut); C.d.fbox(a + k * (ww / 2 + .34), y + .1, q + f * .012, .36, hh - .2, .03, shut); } C.w.quad([a - t * 1.25, y - .12, q - f * .02], [a + t * 1.25, y - .12, q - f * .02], [a + t * 1.25, y + hh + .12, q - f * .02], [a - t * 1.25, y + hh + .12, q - f * .02], '#ffffff'); C.g.quad([a - t, y, q], [a + t, y, q], [a + t, y + hh, q], [a - t, y + hh, q], '#ffffff'); };
    const n = clamp(Math.floor(w / 3), 1, 14), b0 = base * .6;
    if (type === 2 || (small && type !== 3)) C.w.fbox(0, b0, d / 2, Math.min(w - .6, 2.6), 2.1, .12, type === 2 ? '#8f959b' : '#7a6248');
    else { const st = type === 3 ? 1 : Math.max(1, Math.round((h - b0) / 2.9)); for (let f = 0; f < st; f++) for (let i = 0; i < n; i++) { const a = (i + .5) / n * w - w / 2, tall = type === 3 ? 3 : 1.2; if (!(f === 0 && i === (n >> 1))) win(a, b0 + f * 2.8 + 1, 1, 1.1, tall); win(a, b0 + f * 2.8 + 1, -1, 1.1, tall); } const a = ((n >> 1) + .5) / n * w - w / 2; C.w.fbox(a, b0, d / 2, 1.1, 2.1, .16, pick(['#6b4a33', '#3f5a4a', '#7a2f2a', '#3a4b63'])); C.d.fbox(a, b0 - .6, d / 2 + .5, 1.6, .6, 1, '#a59d92'); C.d.fbox(a, b0 + 1.3, d / 2 + .09, .5, .5, .04, '#a9bcc4'); if (type === 0) { C.d.quad([a - 1, b0 + 2.35, d / 2 + 1.15], [a + 1, b0 + 2.35, d / 2 + 1.15], [a + 1, b0 + 2.75, d / 2], [a - 1, b0 + 2.75, d / 2], k3); for (const k of [-.85, .85]) C.d.fbox(a + k, b0 + 1.7, d / 2 + .5, .07, .75, .07, '#6b4a33'); } }
    if (type === 3) { const tx = x + (w / 2 - 1.6) * c, tz = z - (w / 2 - 1.6) * s, y = lo + h + ro; C.w.t(tx, y - 1, tz, rot); C.w.box(0, 0, 0, 1.5, 2.6, 1.5, '#4a4e57'); C.r.t(tx, y - 1, tz, rot + Math.PI / 4); C.r.cone(0, 2.6, 0, 1.35, 6.2, 4, '#454954'); C.w.box(0, 8.8, 0, .07, 1.1, .07, '#d9b44a'); C.w.box(0, 9.4, 0, .5, .07, .07, '#d9b44a'); }
    if (id === 296) for (const k of [-1, 1]) { C.w.t(x, lo, z, rot + k * Math.PI / 2); const q = w / 2 + .05, tb = '#4b3429'; for (const a of [-d / 2 + .1, 0, d / 2 - .1]) C.w.box(a, 0, q, .16, h, .06, tb); for (const v of [.3, h * .5, h - .1]) C.w.box(0, v, q, d, .16, .06, tb); for (const u of [-1, 1]) C.w.quad([u * d * .45, .4, q + .04], [u * d * .45 - u * .18, .4, q + .04], [u * .1, h * .5, q + .04], [u * .1 + u * .18, h * .5, q + .04], tb); }
    if (type === 0 && !small && foot && road[0].h) { const L = Math.hypot(foot[0] - x, foot[1] - z) || 1; out.houses.push({ x, z, dx: foot[0] + (x - foot[0]) / L * road[0].w / 2, dz: foot[1] + (z - foot[1]) / L * road[0].w / 2, n: road[0].n, rot, w, d }); }
  };
  out.fountain = buildPlaces(scene, cell);
  const real = new Map(D0.bx.map(i => i < 0 ? [-i - 1, 0] : [i, 1])); // rectangles replaced by surveyed buildings; they still serve as obstacles
  D0.b.forEach((b, i) => { if (PLACE_SKIP.has(i)) return; if (!real.has(i)) house(b, i); else if (real.get(i)) addCol({ x: b[0], z: b[1], hw: b[2] / 2, hd: b[3] / 2, c: Math.cos(b[4]), s: Math.sin(b[4]) }); });
  buildReal(cell, out, walls, roofCol, scene); buildSheds(cell); buildSteps(cell);
  // tree trunks first, so that sheds, cars and fences keep clear of them
  const TL = []; for (let [x, z, f, h] of D0.t) { if (inAir(x, z) || Math.hypot(x - CHESTNUT[0], z - CHESTNUT[1]) < 7) continue; 
    // a crown seen above the road belongs to a trunk beside it; crowns next to walls stay smaller than the gap
    const vil = inVill(x, z), clearT = (x, z) => roadAt(x, z, q => q.k !== 'p').d > (vil ? 1.3 : 1) && !(vil && onPave(x, z, .5)) && roadAt(x, z).d > .5 && !collide({ x, z }, vil ? .9 : .3); if (!clearT(x, z)) { let ok = 0; for (let q = .7; q < 6 && !ok; q += .7) for (let k = 0; k < 16 && !ok; k++) { const X = x + Math.sin(k * .3927) * q, Z = z + Math.cos(k * .3927) * q; if (clearT(X, Z)) { x = X; z = Z; ok = 1; } } if (!ok) continue; }
    if (vil) for (let i = 0; i < 6 && h > 4 && collide({ x, z }, h * (f ? .17 : .24), 1); i++) h *= .85; const s = h / (f ? 8.8 : 7.2); TL.push([x, z, s, rnd() * 6.3, H(x, z) - .3, f]); addCol({ x, z, r: .22 * s }); }
  out.parked = buildGardens(scene, out.houses, cell, near, out.lane);

  // small landmarks, placed on free ground near their real position
  const put = (p, r, f) => { const [x, z] = spot(p, r), C = cell(x, z); C.w.t(x, H(x, z), z, 0); f(C.w, x, z); addCol({ x, z, r: r * .8 }); return [x, z]; };
  for (const p of [[8, -330], [-6, -150]]) { const q = snap(p); put([q[0] + 6, q[1]], 1.5, w => { w.box(-.8, 0, 0, .1, 2.3, 3.4, '#9fc0c8'); w.box(0, 0, -1.7, 1.6, 2.3, .1, '#9fc0c8'); w.box(0, 0, 1.7, 1.6, 2.3, .1, '#9fc0c8'); w.box(0, 2.3, 0, 2, .15, 3.8, '#3f5a4a'); w.box(-.5, .45, 0, .4, .1, 2.6, '#8a6a45'); }); }
  put([878, -615], 1, w => { w.box(0, 0, 0, .35, 5.5, .35, '#6b4a33'); w.box(0, 3.8, 0, 2.6, .35, .35, '#6b4a33'); w.box(0, -.3, 0, 2, 1, 2, '#8d8a84'); });
  { const S = new Soft(); for (const [rx, rz, ar] of D0.rocks) { const R0 = clamp(Math.sqrt(ar) / 2.6, 3, 11); for (let i = 0; i < 8 + R0; i++) { const a = rnd() * 6.3, q = i < 2 ? rr(0, 1.5) : rr(0, R0), X = rx + Math.cos(a) * q, Z = rz + Math.sin(a) * q, r = rr(1.5, 3.4) * (i < 2 ? 1.25 : 1), hh = rr(1.4, 3.8) * (1 - q / R0 * .75); if (roadAt(X, Z).d < r || collide({ x: X, z: Z }, .1)) continue; crag(S, X, H(X, Z) + hh * .15, Z, r, hh, i * 1.7 + rx); addCol({ x: X, z: Z, r: r * .85 }); } }
    for (let i = 0; i < (LOWEND ? 160 : 380); i++) { const X = rr(BX0 + 40, BX1 - 40), Z = rr(BZ0 + 40, BZ1 - 40); if (!inForest(X, Z) || roadAt(X, Z).d < 2.5) continue; const r = rr(.35, 1.1); crag(S, X, H(X, Z) + r * .1, Z, r, r * .75, i, 1); if (r > .6) addCol({ x: X, z: Z, r: r * .8 }); }
    S.n = null; const m = new THREE.Mesh(S.make(), MATS.rock()); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); }
  buildPower(scene, cell); buildTrails(scene, cell, near);
  { const x = -640, z = -640, C = cell(x, z); C.w.t(x, H(x, z), z, .8); C.w.box(0, 0, 0, .15, 6, .15, '#ddd'); ['#e06030', '#fff', '#e06030'].forEach((c, i) => C.w.box(0, 5.5, .6 + i, .7 - i * .15, .7 - i * .15, 1, c)); }
  for (let i = 0; i <= 14; i++) for (const o of [-14, 14]) { const a = RUNWAY[0], b = RUNWAY[1], t = i / 14, L = Math.hypot(b[0] - a[0], b[1] - a[1]), x = lerp(a[0], b[0], t) - (b[1] - a[1]) / L * o, z = lerp(a[1], b[1], t) + (b[0] - a[0]) / L * o, C = cell(x, z); C.w.t(x, H(x, z), z, -.8); C.w.box(0, 0, 0, 1.6, .3, .6, i % 2 ? '#fff' : '#d8452e'); }
  out.wallMat = MATS.wall(); out.roofMat = MATS.roof(); out.winMat = MATS.glass();
  for (const C of cells.values()) for (const [G, M, sd] of [[C.w, out.wallMat, 1], [C.r, out.roofMat, 1], [C.g, out.winMat, 0], [C.d, out.wallMat, 0]]) if (G.v.length) { const m = new THREE.Mesh(G.make(), M); m.castShadow = !!sd; m.receiveShadow = G !== C.g; scene.add(m); if (G === C.d) near(m); G.v = G.c = G.h = G.m = []; }

  // street lamps
  const lg = new Geo(); lg.box(0, 0, 0, .13, 5, .13, '#ffffff'); lg.box(0, 5, .5, .13, .1, 1.1, '#ffffff'); const hg = new Geo(); hg.box(0, 4.8, .95, .4, .18, .5, '#fff');
  // lantern of the old village west of the well
  const lo = new Geo(), ho = new Geo(); lo.box(0, 0, 0, .14, .9, .14, '#fff'); lo.box(0, .9, 0, .08, 2.7, .08, '#fff'); lo.box(0, 3.55, 0, .3, .06, .3, '#fff'); lo.cone(0, 4.1, 0, .33, .22, 4, '#fff', .08); for (const u of [-.15, .15]) for (const v of [-.15, .15]) lo.box(u, 3.6, v, .03, .5, .03, '#fff'); ho.box(0, 3.62, 0, .24, .44, .24, '#fff');
  ROADS.filter(r => r.h).forEach(r => { const pts = resample(r.p, 2); for (let i = 6; i < pts.length - 2; i += 19) { const p = pts[i], q = pts[i + 1], L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, nx = -(q[1] - p[1]) / L, nz = (q[0] - p[0]) / L, big = r.k === 'l', o = r.w / 2 + (walkAt(p[0], p[1], nx, nz) ? PAVE - .1 : .9), x = p[0] + nx * o, z = p[1] + nz * o; if (!inVill(p[0], p[1]) || (o => o && o[3])(osmAt(p[0], p[1])) || roadAt(x, z).d < .5 || collide({ x, z }, .3)) continue; out.lamps.push({ x, z, y: onPave(x, z) ? surf(x, z) : H(x, z), r: Math.atan2(-nx, -nz), h: big ? 1.4 : 1 }); } });
  out.lamps.forEach(l => { l.old = l.x < -45 && l.x > -330 && Math.abs(l.z) < 75; if (l.old) l.h = 1; });
  out.lamps.forEach(l => addCol({ x: l.x, z: l.z, r: .15 })); out.lampMat = new THREE.MeshBasicMaterial({ color: 0xdddddd });
  const tintL = new THREE.Color(), D = new THREE.Object3D(); for (const [g, m, old] of [[lg, lam()], [hg, out.lampMat], [lo, lam(), 1], [ho, out.lampMat, 1]]) { const L = out.lamps.filter(l => !!l.old === !!old), I = new THREE.InstancedMesh(g.make(), m, L.length); L.forEach((l, i) => { D.position.set(l.x, l.y, l.z); D.rotation.set(0, l.r, 0); D.scale.set(1, l.h, 1); D.updateMatrix(); I.setMatrixAt(i, D.matrix); if (m !== out.lampMat) I.setColorAt(i, tintL.set(old ? '#24282b' : '#59636a')); }); I.frustumCulled = false; scene.add(I); }

  // trees where the aerial photo shows them, grouped in tiles so that off-screen ones are skipped
  out.forest = makeForest(scene, R, TL.concat(landTrees())); out.trees = TL.length; out.TL = TL; out.land = makeLand(scene);
  // garden shrubs
  { const L = []; for (const [x, z, r] of D0.S) if (roadAt(x, z).d > r * .7 && !collide({ x, z }, .3, 1)) L.push([x, z, r / .75]); const cl = new THREE.Color(), BG = TREES.bush(), BM = MATS.leaf('card'), T = new Map(); L.forEach((q, i) => { q[3] = i; const k = Math.floor(q[0] / 128) + ',' + Math.floor(q[1] / 128); (T.get(k) || T.set(k, []).get(k)).push(q); }); for (const Q of T.values()) { const g = new THREE.BufferGeometry(), B = new THREE.Box3(), V = new THREE.Vector3(); for (const a in BG.attributes) g.setAttribute(a, BG.attributes[a]); const I = new THREE.InstancedMesh(g, BM, Q.length); Q.forEach((q, n) => { const i = q[3], y = H(q[0], q[1]) - .1; D.position.set(q[0], y, q[1]); D.rotation.set(0, i, 0); D.scale.setScalar(q[2]); D.updateMatrix(); I.setMatrixAt(n, D.matrix); B.expandByPoint(V.copy(D.position)); const t = i % 9; I.setColorAt(n, t === 0 ? cl.setRGB(1.5, .8, 1.1) : t === 1 ? cl.setRGB(1.5, 1.1, .7) : cl.setRGB(.8 + i % 5 * .09, .95, .85)); }); g.boundingSphere = B.getBoundingSphere(new THREE.Sphere()); g.boundingSphere.radius += 3; I.boundingSphere = g.boundingSphere; I.castShadow = !LOWEND; scene.add(I); near(I); } }
  return out;
}
function resample(P, step) { const o = []; for (let i = 1; i < P.length; i++) { const a = P[i - 1], b = P[i], L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.round(L / step)); for (let k = 0; k < n; k++) o.push(smooth(P, i, k / n)); } o.push(P[P.length - 1]); return o; }
// Rounded corners without drifting off the official centre line: tangents are limited to a few metres
function smooth(P, i, t) { const b = P[i - 1], c = P[i], a = P[Math.max(0, i - 2)], d = P[Math.min(P.length - 1, i + 1)], L = Math.min(10, Math.hypot(c[0] - b[0], c[1] - b[1])), T = (u, v) => { const x = v[0] - u[0], y = v[1] - u[1], q = Math.hypot(x, y) || 1; return [x / q * L, y / q * L]; }, s0 = T(b, c), m0 = i > 1 ? T(a, c) : s0, m1 = i < P.length - 1 ? T(b, d) : s0, full = [c[0] - b[0], c[1] - b[1]], F = Math.hypot(...full) || 1;
  // straight part plus a small correction near both ends
  const x = t * F, e = Math.max(L, 1e-6), h = q => q < e ? q * (1 - q / e) * (1 - q / e) : 0, k0 = h(x) / e, k1 = h(F - x) / e; return [0, 1].map(k => b[k] + full[k] * t + (m0[k] - s0[k]) * k0 - (m1[k] - s0[k]) * k1); }
