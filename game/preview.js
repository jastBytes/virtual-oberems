// Title picture while the game loads: the plan of the village is drawn from the same geodata, then the village is built on it, from the back to the front,
// and the lights go on. It runs as a worker with a 2D canvas, so it keeps moving while the page builds the world, and it needs no second WebGL context
// (phones have little room for one). The camera stands still: what is finished is painted once into `base`, a frame only draws what is growing just now.
'use strict';
const BX0 = -1584, BZ0 = -1424, W = 385, HN = 385, FOV = 62 * Math.PI / 180; // the grid of world.js, the angle of the camera in game.js
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const rgb = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16));
const YAW = 2.4, PITCH = Math.atan2(77, 170), sy = Math.sin(YAW), cw = Math.cos(YAW), sp = Math.sin(PITCH), cp = Math.cos(PITCH); // over the square, looking down
const PLAN = .3, GROW = .5, LAMPS = 2.5; // part of the loading that belongs to the plan, seconds a near piece grows, seconds until all lights are on
const PAPER = '#0f2622', INK = [['#8fd0b0', .2], ['#7cc4dc', .6], ['#f4ecd0', .28], ['#f4ecd0', .6], ['#ffd23f', .85]]; // lines: height, stream, track, road, house
let c, g, base, B, G, start, goal = 0, shown = 0, last = 0, items = [], lines = [], sky, sun, w, h, f, cx, cy, cz, V, panes, drawn, head, front, dark; // B paints into base. lines up to drawn and pieces of V up to head are in it, those up to front grow
const at = (i, j) => G[clamp(j, 0, HN - 1) * W + clamp(i, 0, W - 1)];
const H = (x, z) => { const u = clamp((x - BX0) / 8, 0, W - 1.001), v = clamp((z - BZ0) / 8, 0, HN - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j; return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b; };

function build(D) {
  const n = D.h.length; G = new Float32Array(n); let s = 0, r0 = 0; for (let q = 0; q < n; q++) { if (q % W) s += D.h[q]; else { r0 += D.h[q]; s = r0; } G[q] = s / 100; }
  const m = new Date().getMonth(), winter = m < 3 || m > 10; sun = [-.45, .75, -.48];
  const dark = [.6, .56, .68], tone = C => C.map((v, i) => v * dark[i]); sky = [[66, 66, 104], [186, 118, 96]]; // evening, like the title picture of the game
  const far = (x, z) => Math.hypot(x - start[0], z - start[1]), add = (x, z, k, o) => items.push({ x, z, k, d: 0, t: 0, ...o });
  // b: when the line appears, 0..1 of the plan; from the square outwards
  const line = (ink, a, b, p) => lines.push({ ink, p, b: a + (b - a) * Math.min(1, far(p[0], p[2]) / 1100) + Math.random() * .06 }), lit = (C, nx, ny, nz) => { const l = .62 + .42 * Math.max(0, nx * sun[0] + ny * sun[1] + nz * sun[2]); return tone(C.map(v => Math.min(255, v * l))); };
  const meadow = winter ? [141, 146, 104] : [128, 156, 82];
  for (let j = 0; j < HN - 1; j += 4) for (let i = 0; i < W - 1; i += 4) { const near = far(BX0 + i * 8 + 16, BZ0 + j * 8 + 16) < 420, st = near ? 2 : 4; for (let v = j; v < j + 4; v += st) for (let u = i; u < i + 4; u += st) {
    const x = BX0 + u * 8, z = BZ0 + v * 8, w = st * 8, a = at(u, v), b = at(u + st, v), e = at(u, v + st), f = at(u + st, v + st), nx = (a + e - b - f) / (2 * w), nz = (a + b - e - f) / (2 * w), l = Math.hypot(nx, 1, nz), q = .94 + Math.random() * .1;
    add(x + w / 2, z + w / 2, 0, { c: lit(meadow.map(t => t * q), nx / l, 1 / l, nz / l), p: [x, a, z, x + w, b, z, x + w, f, z + w, x, e, z + w], back: w * .75 }); } }
  const strip = (P, w, C, ink, up) => { for (let i = 1; i < P.length; i++) { const A = P[i - 1], B = P[i], L = Math.hypot(B[0] - A[0], B[1] - A[1]), n = Math.ceil(L / 12), sx = -(B[1] - A[1]) / (L || 1) * w / 2, sz = (B[0] - A[0]) / (L || 1) * w / 2; for (let k = 0; k < n; k++) { const x = A[0] + (B[0] - A[0]) * k / n, z = A[1] + (B[1] - A[1]) * k / n, X = A[0] + (B[0] - A[0]) * (k + 1) / n, Z = A[1] + (B[1] - A[1]) * (k + 1) / n, y = H(x, z) + up, Y = H(X, Z) + up;
    add((x + X) / 2, (z + Z) / 2, 1, { c: C, p: [x + sx, y, z + sz, X + sx, Y, Z + sz, X - sx, Y, Z - sz, x - sx, y, z - sz], back: 6 });
    if (ink === 2) line(2, .2, .75, [x, y, z, X, Y, Z]); else for (const s of [1, -1]) line(ink, .2, .75, [x + sx * s, y, z + sz * s, X + sx * s, Y, Z + sz * s]); } } };
  // Lines of equal height every 10 m: where a level crosses the sides of a cell of 16 m
  for (let j = 0; j < HN - 2; j += 2) for (let i = 0; i < W - 2; i += 2) { const x = BX0 + i * 8, z = BZ0 + j * 8; if (far(x, z) > 1100 || (x - start[0]) * sy + (z - start[1]) * cw < -170) continue; const q = [[x, z, at(i, j)], [x + 16, z, at(i + 2, j)], [x + 16, z + 16, at(i + 2, j + 2)], [x, z + 16, at(i, j + 2)]], v = q.map(a => a[2]);
    for (let y = Math.ceil(Math.min(...v) / 10) * 10; y < Math.max(...v); y += 10) { const P = []; for (let n = 0; n < 4; n++) { const a = q[n], b = q[(n + 1) % 4]; if (a[2] < y !== b[2] < y) { const t = (y - a[2]) / (b[2] - a[2]); P.push(a[0] + (b[0] - a[0]) * t, y, a[1] + (b[1] - a[1]) * t); } } for (let n = 0; n + 5 < P.length; n += 6) line(0, 0, .5, P.slice(n, n + 6)); } }
  const tar = tone([118, 120, 122]), path = tone([170, 160, 132]), water = tone([92, 132, 150]);
  for (const r of D.r) if (r.k !== 'p') strip(r.p, r.w, tar, 3, .15); else if (r.w > 1.5) strip(r.p, r.w, path, 2, .1);
  for (const L of D.w) strip(L, 2 * L[0][3], water, 1, .1);
  for (const [x, y0, z, , roof, , parts] of D.B) { const F = [], y = y0 + 0, wall = [[250, 244, 228], [244, 230, 200], [252, 250, 244]][items.length % 3], R0 = rgb(roof), mid = (R0[0] + R0[1] + R0[2]) / 3, R = R0.map(v => clamp(mid + (v - mid) * 1.9, 0, 255)); // the colours from the aerial photo are pale
    const top = Math.max(...parts.flatMap(p => p[2].flatMap(r => r.filter((v, i) => i % 3 === 1)))) / 100, near = far(x, z) < 450;
    for (const p of parts) {
      for (const q of p[1]) { const [ax, az, bx, bz, lo] = q, L = Math.hypot(bx - ax, bz - az) || 1, nx = -(bz - az) / L, nz = (bx - ax) / L, P = [ax / 100, Math.min(lo / 100, 0), az / 100, bx / 100, Math.min(lo / 100, 0), bz / 100]; for (let i = q.length - 2; i > 5; i -= 2) { const t = q[i] / 100 / L * 100; P.push((ax + (bx - ax) * t) / 100, q[i + 1] / 100, (az + (bz - az) * t) / 100); } F.push({ n: [nx, 0, nz], c: lit(wall, nx, 0, nz), p: P, roof: 0 });
        line(4, .45, .94, [x + ax / 100, y, z + az / 100, x + bx / 100, y, z + bz / 100]);
        // Windows are invented: a row for each floor below the eaves
        const eave = Math.min(...q.filter((v, i) => i > 6 && i % 2)) / 100, m = L / 100, N = Math.floor((m - .8) / 2.8); if (near && top > 4.5) for (let e = .9; e + 1.5 < eave; e += 2.7) for (let i = 0; i < N; i++) { const s = (i + .5) * m / N - .55, X = s => ax / 100 + nz * s, Z = s => az / 100 - nx * s; F.push({ n: [nx, 0, nz], pane: 1, p: [X(s), e, Z(s), X(s + 1.1), e, Z(s + 1.1), X(s + 1.1), e + 1.2, Z(s + 1.1), X(s), e + 1.2, Z(s)], roof: 0 }); } }
      for (const r of p[2]) { let nx = 0, ny = 0, nz = 0; for (let i = 0; i < r.length; i += 3) { const k = (i + 3) % r.length; nx += (r[i + 1] - r[k + 1]) * (r[i + 2] + r[k + 2]); ny += (r[i + 2] - r[k + 2]) * (r[i] + r[k]); nz += (r[i] - r[k]) * (r[i + 1] + r[k + 1]); } const l = (Math.hypot(nx, ny, nz) || 1) * (ny < 0 ? -1 : 1); nx /= l; ny /= l; nz /= l; F.push({ n: [nx, ny, nz], c: lit(R, nx, ny, nz), p: r.map(v => v / 100), roof: 1 }); } }
    add(x, z, 2, { y, F, back: 0 }); }
  const fir = lit([62, 88, 60], .2, .8, 0), leaf = lit(winter ? [128, 112, 92] : [98, 134, 62], .2, .8, 0);
  const tree = (x, z, kind, h, r) => { const f = far(x, z), k = f > 500 ? 2 : 1; if (k > 1 && Math.random() < .5) return; add(x, z, 3, { y: H(x, z), h, r: r * k ** .5, fir: kind, c: (kind ? fir : leaf).map(v => v * (.88 + Math.random() * .2)), back: 0 }); };
  for (const [x, z, k, h, w] of D.t) if (far(x, z) < 1200) tree(x, z, k, h, w * .5); for (const [x, z, r] of D.S) tree(x, z, 0, r * 1.6, r);
}

// Colours come from a small table, making the strings is the slow part otherwise
const TAB = []; const paint = (C, f) => { const s = sky[1], r = C[0] + (s[0] - C[0]) * f >> 2, q = C[1] + (s[1] - C[1]) * f >> 2, b = C[2] + (s[2] - C[2]) * f >> 2, k = r << 12 | q << 6 | b; return TAB[k] || (TAB[k] = `rgb(${r << 2},${q << 2},${b << 2})`); };
const pop = t => t >= 1 ? 1 : 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2; // a little too high, then settles

let X = 0, Y = 0, Z = 0; const proj = (x, y, z) => { x -= cx; y -= cy; z -= cz; const e = x * sy + z * cw; Z = e * cp - y * sp; X = w / 2 - (x * cw - z * sy) * f / Z; Y = h / 2 - (y * cp + e * sp) * f / Z; return Z > 1; };
const poly = (q, P, ox, oy, oz, k) => { q.beginPath(); for (let i = 0; i < P.length; i += 3) { if (!proj(P[i] + ox, P[i + 1] * k + oy, P[i + 2] + oz)) return false; if (i) q.lineTo(X, Y); else q.moveTo(X, Y); } q.closePath(); return true; };

// The camera for this size of the window, and what it sees, from the back to the front. Starts again with empty paper, the next frame catches up
function fit(size) {
  [w, h] = [c.width, c.height] = [base.width, base.height] = size; f = h / 2 / Math.tan(FOV / 2); cx = start[0] - sy * 170; cy = H(...start) + 85; cz = start[1] - cw * 170;
  V = []; for (const o of items) { const x = o.x - cx, z = o.z - cz, e = x * sy + z * cw; if (e < -20 || Math.abs(x * cw - z * sy) > e * w / 2 / f * 1.15 + 45) continue; o.d = Math.hypot(x, z) + o.back; o.s = GROW * clamp(1.15 - o.d / 600, .12, 1); V.push(o); } // far away it is over sooner: there are thousands, too small to see it
  V.sort((a, b) => b.d - a.d); V.unshift(SKY);
  // b: when its turn comes, 0..1 of the building. Half by number, half by height in the picture, otherwise the many small things far away take all the time
  let low = 0; const top = h / 2 - f * Math.tan(PITCH); V.forEach((o, i) => { if (i && proj(o.x, H(o.x, o.z), o.z)) low = Math.max(low, clamp((Y - top) / (h - top), 0, 1)); o.b = .5 * i / V.length + .5 * low; });
  B.fillStyle = PAPER; B.fillRect(0, 0, w, h); B.lineJoin = B.lineCap = g.lineJoin = 'round'; panes = []; drawn = head = front = 0;
}

// One piece of the village, k = how far it has grown. kept: for good, then its windows are noted for the lights
function piece(q, o, k, kept) {
  if (o.k === 4) { const y = h / 2 - f * Math.tan(PITCH), s = q.createLinearGradient(0, Math.min(-1, y - h * .5), 0, Math.max(0, y)); s.addColorStop(0, paint(sky[0], 0)); s.addColorStop(1, paint(sky[1], 0)); q.fillStyle = s; q.globalAlpha = clamp(k, 0, 1); q.fillRect(0, 0, w, Math.max(0, y + h * .02)); q.globalAlpha = 1; return; }
  const fog = 1 - Math.exp(-((o.d / 1150) ** 2)), glow = 1 - clamp(k, 0, 1);
  if (o.k < 2) { if (poly(q, o.p, 0, 0, 0, 1)) { q.fillStyle = paint(glow ? o.c.map((v, i) => v + ([255, 226, 140][i] - v) * glow * .7) : o.c, fog * (1 - glow)); q.fill(); if (!o.k) { q.strokeStyle = q.fillStyle; q.stroke(); } } }
  else if (o.k === 2) for (const r of [0, 1]) for (const e of o.F) { if (e.roof !== r) continue; const P = e.p; if (e.n[0] * (o.x + P[0] - cx) + e.n[1] * (o.y + P[1] * k - cy) + e.n[2] * (o.z + P[2] - cz) > 0) continue; if (!poly(q, P, o.x, o.y, o.z, k)) continue;
    if (e.pane) { q.fillStyle = `rgb(${DARK})`; q.fill(); if (kept && Math.random() < .7) panes.push({ o, P, b: Math.random() }); // not everybody is at home
     } else { q.fillStyle = paint(e.c, fog); q.fill(); q.strokeStyle = q.fillStyle; q.stroke(); } }
  else if (proj(o.x, o.y, o.z)) { const x = X, y = Y, u = f / Z, r = o.r * u * clamp(k, 0, 1.2), e = o.h * u * cp * k; if (r < .4) return; q.fillStyle = paint(o.c, fog); q.beginPath(); if (o.fir) { q.moveTo(x - r, y - e * .08); q.lineTo(x, y - e); q.lineTo(x + r, y - e * .08); } else { if (r > 3) q.rect(x - r * .07, y - e * .3, r * .14, e * .3); q.ellipse(x, y - e * .58, r, Math.max(.5, Math.abs(e) * .42), 0, 0, 7); } q.fill(); }
}
const SKY = { k: 4, t: 0, s: .2 }, DARK = [46, 52, 74]; // a window without light, a colour nothing else has

function plan(upto) {
  const from = drawn; while (drawn < lines.length && lines[drawn].b <= upto) drawn++; if (from === drawn) return;
  INK.forEach(([col, a], ink) => { B.strokeStyle = col; B.globalAlpha = a; B.lineWidth = Math.max(.7, h / 1000) * (ink > 2 ? 1.3 : 1); B.beginPath(); for (let i = from; i < drawn; i++) { const { ink: k, p } = lines[i]; if (k !== ink || !proj(p[0], p[1], p[2])) continue; const x = X, y = Y; if (proj(p[3], p[4], p[5])) { B.moveTo(x, y); B.lineTo(X, Y); } } B.stroke(); }); B.globalAlpha = B.lineWidth = 1;
}

// A window lights up if nothing stands in front of it: then its middle and corners still have the dark colour
function lamp({ o, P }) {
  let x = 0, y = 0; const q = []; for (let i = 0; i < 12; i += 3) { if (!proj(P[i] + o.x, P[i + 1] + o.y, P[i + 2] + o.z)) return; q.push([X, Y]); x += X / 4; y += Y / 4; }
  for (const [a, b] of [[x, y], ...q.map(([a, b]) => [x + (a - x) * .6, y + (b - y) * .6])]) { if (a < 0 || b < 0 || a >= w || b >= h) return; const p = B.getImageData(a, b, 1, 1).data; if (DARK.some((v, i) => Math.abs(v - p[i]) > 40)) return; }
  B.fillStyle = Math.random() < .5 ? '#ffd98a' : '#ffc663'; B.beginPath(); for (const [a, b] of q) B.lineTo(a, b); B.fill();
}

// Gives back whether anything is left to do
function frame() {
  const t = Date.now(), dt = Math.min(.1, (t - last) / 1000), from = [drawn, head, front].join(); last = t; shown = Math.min(goal, shown + dt * (goal >= 1 ? .35 : .22));
  plan(shown / PLAN); const upto = (shown - PLAN) / (1 - PLAN); if (upto > 0) while (front < V.length && V[front].b <= upto) { if (!V[front].t) V[front].t = t; front++; }
  const grown = o => (t - o.t) / 1000 / o.s; while (head < front && grown(V[head]) >= 1) piece(B, V[head++], 1, true); // in this order only, so that the near covers the far
  const end = head === V.length; if (end) { if (!dark) dark = t; const k = (t - dark) / 1000 / LAMPS; panes = panes.filter(p => p.b > k || lamp(p)); }
  if (!end && head === front && from === [drawn, head, front].join()) return true; // waits for the loading
  g.drawImage(base, 0, 0); for (let i = head; i < front; i++) piece(g, V[i], pop(grown(V[i])), false); return !end || panes.length > 0;
}

let timer = 0; const tick = () => { const a = performance.now(); timer = frame() ? setTimeout(tick, Math.max(5, 16 - performance.now() + a)) : 0; };
onmessage = ({ data: m }) => {
  if (m.goal) goal = Math.max(goal, m.goal);
  if (m.data) { c = m.canvas; base = new OffscreenCanvas(1, 1);
    // willReadFrequently keeps a canvas in main memory. Never for the one that is shown on phones: with it PowerVR chips in Chrome lose the graphics as soon as the game compiles its shaders (measured with a C-Series CXTP-48-1536, Chrome 159)
    [g, B] = [!m.phone, true].map((soft, i) => [c, base][i].getContext('2d', { alpha: false, willReadFrequently: soft })); start = m.start; build(m.data); lines.sort((a, b) => a.b - b.b); fit([c.width, c.height]); last = Date.now(); tick(); postMessage([items.length, !!g.getContextAttributes().willReadFrequently]); }
  if (m.size) { fit(m.size); clearTimeout(timer); tick(); }
};
