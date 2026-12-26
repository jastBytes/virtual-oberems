// Title picture while the game loads: a simple model of the village grows out of the same geodata. It runs as a worker with a 2D canvas,
// so it keeps moving while the page builds the world, and it needs no second WebGL context (phones have little room for one).
'use strict';
const BX0 = -1584, BZ0 = -1424, W = 385, HN = 313, FOV = 62 * Math.PI / 180; // the grid of world.js, the angle of the camera in game.js
const clamp = (v, a, b) => v < a ? a : v > b ? b : v, sstep = (a, b, v) => { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); };
const rgb = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16));
let c, g, G, start, yaw0, goal = 0, shown = 0, last = 0, items = [], sky, night, sun;
const at = (i, j) => G[clamp(j, 0, HN - 1) * W + clamp(i, 0, W - 1)];
const H = (x, z) => { const u = clamp((x - BX0) / 8, 0, W - 1.001), v = clamp((z - BZ0) / 8, 0, HN - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j; return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b; };
// Height of the sun, good to a degree, for day or night colours
const sunUp = d => { const n = (d - Date.UTC(d.getUTCFullYear(), 0, 1)) / 864e5, e = -.4091 * Math.cos((n + 10) * .017203), h = (d.getUTCHours() + d.getUTCMinutes() / 60 + 8.4 / 15 - 12) * Math.PI / 12, f = 50.24 * Math.PI / 180; return Math.sin(f) * Math.sin(e) + Math.cos(f) * Math.cos(e) * Math.cos(h); };

function build(D) {
  const n = D.h.length; G = new Float32Array(n); let s = 0, r0 = 0; for (let q = 0; q < n; q++) { if (q % W) s += D.h[q]; else { r0 += D.h[q]; s = r0; } G[q] = s / 100; }
  const now = new Date(), m = now.getMonth(), winter = m < 3 || m > 10; night = 1 - sstep(-.08, .12, sunUp(now)); sun = [-.45, .75, -.48];
  const dark = [.42, .5, .68], tone = C => C.map((v, i) => v * (1 - night + night * dark[i])); sky = [tone([128, 178, 214]), tone([204, 221, 226])];
  // born: when it appears, 0..1 of the loading; from the square outwards
  const far = (x, z) => Math.hypot(x - start[0], z - start[1]), born = (x, z, a, b) => a + (b - a) * Math.min(1, Math.sqrt(far(x, z) / 1300)) + Math.random() * .04;
  const add = (x, z, b, k, o) => items.push({ x, z, b, k, d: 0, ...o }), lit = (C, nx, ny, nz) => { const l = .62 + .42 * Math.max(0, nx * sun[0] + ny * sun[1] + nz * sun[2]); return tone(C.map(v => Math.min(255, v * l))); };
  const meadow = winter ? [141, 146, 104] : [128, 156, 82];
  for (let j = 0; j < HN - 1; j += 4) for (let i = 0; i < W - 1; i += 4) { const near = far(BX0 + i * 8 + 16, BZ0 + j * 8 + 16) < 420, st = near ? 2 : 4; for (let v = j; v < j + 4; v += st) for (let u = i; u < i + 4; u += st) {
    const x = BX0 + u * 8, z = BZ0 + v * 8, w = st * 8, a = at(u, v), b = at(u + st, v), e = at(u, v + st), f = at(u + st, v + st), nx = (a + e - b - f) / (2 * w), nz = (a + b - e - f) / (2 * w), l = Math.hypot(nx, 1, nz), q = .94 + Math.random() * .1;
    add(x + w / 2, z + w / 2, born(x, z, 0, .2), 0, { c: lit(meadow.map(t => t * q), nx / l, 1 / l, nz / l), p: [x, a, z, x + w, b, z, x + w, f, z + w, x, e, z + w], back: w * .75 }); } }
  const strip = (P, w, C, a, b, up) => { for (let i = 1; i < P.length; i++) { const A = P[i - 1], B = P[i], L = Math.hypot(B[0] - A[0], B[1] - A[1]), n = Math.ceil(L / 12), sx = -(B[1] - A[1]) / (L || 1) * w / 2, sz = (B[0] - A[0]) / (L || 1) * w / 2; for (let k = 0; k < n; k++) { const x = A[0] + (B[0] - A[0]) * k / n, z = A[1] + (B[1] - A[1]) * k / n, X = A[0] + (B[0] - A[0]) * (k + 1) / n, Z = A[1] + (B[1] - A[1]) * (k + 1) / n, y = H(x, z) + up, Y = H(X, Z) + up;
    add((x + X) / 2, (z + Z) / 2, born(x, z, a, b), 1, { c: C, p: [x + sx, y, z + sz, X + sx, Y, Z + sz, X - sx, Y, Z - sz, x - sx, y, z - sz], back: 6 }); } } };
  const tar = tone([118, 120, 122]), path = tone([170, 160, 132]), water = tone([92, 132, 150]);
  for (const r of D.r) if (r.k !== 'p') strip(r.p, r.w, tar, .12, .34, .15); else if (r.w > 1.5) strip(r.p, r.w, path, .16, .4, .1);
  for (const L of D.w) strip(L, 2 * L[0][3], water, .12, .34, .1);
  for (const [x, y0, z, , roof, , parts] of D.B) { const F = [], y = y0 + 0, wall = [[250, 244, 228], [244, 230, 200], [252, 250, 244]][items.length % 3], R0 = rgb(roof), mid = (R0[0] + R0[1] + R0[2]) / 3, R = R0.map(v => clamp(mid + (v - mid) * 1.9, 0, 255)); // the colours from the aerial photo are pale
   
    const top = Math.max(...parts.flatMap(p => p[2].flatMap(r => r.filter((v, i) => i % 3 === 1)))) / 100;
    for (const p of parts) {
      for (const q of p[1]) { const [ax, az, bx, bz, lo] = q, L = Math.hypot(bx - ax, bz - az) || 1, nx = -(bz - az) / L, nz = (bx - ax) / L, P = [ax / 100, Math.min(lo / 100, 0), az / 100, bx / 100, Math.min(lo / 100, 0), bz / 100]; for (let i = q.length - 2; i > 5; i -= 2) { const t = q[i] / 100 / L * 100; P.push((ax + (bx - ax) * t) / 100, q[i + 1] / 100, (az + (bz - az) * t) / 100); } F.push({ n: [nx, 0, nz], c: lit(wall, nx, 0, nz), p: P, roof: 0 }); }
      for (const r of p[2]) { let nx = 0, ny = 0, nz = 0; for (let i = 0; i < r.length; i += 3) { const k = (i + 3) % r.length; nx += (r[i + 1] - r[k + 1]) * (r[i + 2] + r[k + 2]); ny += (r[i + 2] - r[k + 2]) * (r[i] + r[k]); nz += (r[i] - r[k]) * (r[i + 1] + r[k + 1]); } const l = (Math.hypot(nx, ny, nz) || 1) * (ny < 0 ? -1 : 1); nx /= l; ny /= l; nz /= l; F.push({ n: [nx, ny, nz], c: lit(R, nx, ny, nz), p: r.map(v => v / 100), roof: 1 }); } }
    add(x, z, born(x, z, .26, .82), 2, { y, F, top, back: 0 }); }
  const fir = lit([62, 88, 60], .2, .8, 0), leaf = lit(winter ? [128, 112, 92] : [98, 134, 62], .2, .8, 0);
  const tree = (x, z, kind, h, r) => { const f = far(x, z), k = f > 500 ? 2 : 1; if (k > 1 && Math.random() < .5) return; add(x, z, born(x, z, .5, .92), 3, { y: H(x, z), h, r: r * k ** .5, fir: kind, c: (kind ? fir : leaf).map(v => v * (.88 + Math.random() * .2)), back: 0 }); };
  for (const [x, z, k, h, w] of D.t) if (far(x, z) < 1200) tree(x, z, k, h, w * .5); for (const [x, z, r] of D.S) tree(x, z, 0, r * 1.6, r);
}

// Colours come from a small table, making the strings is the slow part otherwise
const TAB = []; const paint = (C, f) => { const s = sky[1], r = C[0] + (s[0] - C[0]) * f >> 2, q = C[1] + (s[1] - C[1]) * f >> 2, b = C[2] + (s[2] - C[2]) * f >> 2, k = r << 12 | q << 6 | b; return TAB[k] || (TAB[k] = `rgb(${r << 2},${q << 2},${b << 2})`); };
const pop = t => t >= 1 ? 1 : 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2; // a little too high, then settles

function frame() {
  const t = Date.now(), dt = Math.min(.1, (t - last) / 1000); last = t; shown = Math.min(goal, shown + dt * (goal >= 1 ? .6 : .22));
  const w = c.width, h = c.height, yaw = 2.4 + (t - yaw0) * 5e-5, f = h / 2 / Math.tan(FOV / 2), y0 = H(...start), cx = start[0] - Math.sin(yaw) * 170, cy = y0 + 85, cz = start[1] - Math.cos(yaw) * 170;
  const p = Math.atan2(77, 170), sy = Math.sin(yaw), cw = Math.cos(yaw), sp = Math.sin(p), cp = Math.cos(p), hor = h / 2 - f * Math.tan(p);
  const s = g.createLinearGradient(0, Math.min(-1, hor - h * .5), 0, Math.max(0, hor)); s.addColorStop(0, paint(sky[0], 0)); s.addColorStop(1, paint(sky[1], 0)); g.fillStyle = s; g.fillRect(0, 0, w, h);
  let X = 0, Y = 0, Z = 0; const proj = (x, y, z) => { x -= cx; y -= cy; z -= cz; const e = x * sy + z * cw; Z = e * cp - y * sp; X = w / 2 - (x * cw - z * sy) * f / Z; Y = h / 2 - (y * cp + e * sp) * f / Z; return Z > 1; };
  const poly = (P, ox, oy, oz, k) => { g.beginPath(); for (let i = 0; i < P.length; i += 3) { if (!proj(P[i] + ox, P[i + 1] * k + oy, P[i + 2] + oz)) return false; if (i) g.lineTo(X, Y); else g.moveTo(X, Y); } g.closePath(); return true; };
  const wide = w / 2 / f, V = []; for (const o of items) { if (o.b > shown) continue; const x = o.x - cx, z = o.z - cz, e = x * sy + z * cw; if (e < -20 || Math.abs(x * cw - z * sy) > e * wide * 1.15 + 45) continue; o.d = Math.hypot(x, z) + o.back; V.push(o); }
  V.sort((a, b) => b.d - a.d); g.lineWidth = 1; g.lineJoin = 'round';
  for (const o of V) { const k = pop((shown - o.b) / .07), fog = 1 - Math.exp(-((o.d / 1150) ** 2)), fade = o.k < 2 ? 1 - clamp(k, 0, 1) : 0;
    if (o.k < 2) { if (poly(o.p, 0, -14 * fade * (o.k ? 0 : 1), 0, 1)) { g.fillStyle = paint(o.c, Math.max(fog, fade)); g.fill(); if (!o.k) { g.strokeStyle = g.fillStyle; g.stroke(); } } }
    else if (o.k === 2) for (const r of [0, 1]) for (const q of o.F) { if (q.roof !== r) continue; const P = q.p, a = o.x + P[0] - cx, b = o.y + P[1] * k - cy, e = o.z + P[2] - cz; if (q.n[0] * a + q.n[1] * b + q.n[2] * e > 0) continue; if (poly(P, o.x, o.y, o.z, k)) { g.fillStyle = paint(q.c, fog); g.fill(); g.strokeStyle = g.fillStyle; g.stroke(); } }
    else if (proj(o.x, o.y, o.z)) { const x = X, y = Y, u = f / Z, r = o.r * u * clamp(k, 0, 1.2), e = o.h * u * cp * k; if (r < .4) continue; g.fillStyle = paint(o.c, fog); g.beginPath(); if (o.fir) { g.moveTo(x - r, y - e * .08); g.lineTo(x, y - e); g.lineTo(x + r, y - e * .08); } else { if (r > 3) g.rect(x - r * .07, y - e * .3, r * .14, e * .3); g.ellipse(x, y - e * .58, r, Math.max(.5, Math.abs(e) * .42), 0, 0, 7); } g.fill(); } }
}

onmessage = ({ data: m }) => {
  if (m.size) { [c.width, c.height] = m.size; frame(); }
  if (m.goal) goal = Math.max(goal, m.goal);
  if (m.data) { c = m.canvas; g = c.getContext('2d', { alpha: false, willReadFrequently: true }); start = m.start; yaw0 = m.t0; build(m.data); last = Date.now(); const tick = () => { const a = performance.now(); frame(); if (!tick.n) { tick.n = 1; postMessage(items.length); } setTimeout(tick, Math.max(8, 33 - performance.now() + a)); }; tick(); }
};
