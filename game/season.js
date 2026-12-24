"use strict";
// ---- season -------------------------------------------------------------------
// 0 winter, 1 spring, 2 summer, 3 autumn: by today's date, or as chosen in the menu
const SEA_AUTO = (d => { const k = (d.getMonth() + 1) * 100 + d.getDate(); return k < 401 || k > 1119 ? 0 : k < 515 ? 1 : k < 1005 ? 2 : 3; })(new Date());
const SEA = (() => { try { const s = JSON.parse(localStorage.getItem('emsbachtal') || '{}').sea; return s >= 0 && s < 4 ? +s : SEA_AUTO; } catch (e) { return SEA_AUTO; } })();
// Christmas decoration (xmas.js): from the first Sunday in Advent to the 6th of January, or as chosen in the menu
const xmasTime = d => { const y = d.getFullYear(), a = new Date(y, 11, 24); a.setDate(a.getDate() - a.getDay() - 21); return d >= a || d < new Date(y, 0, 7); };
const XMAS = (() => { let s = {}; try { s = JSON.parse(localStorage.getItem('emsbachtal') || '{}'); } catch (e) {} return s.xmas === 1 || s.xmas !== 0 && SEA === 0 && xmasTime(new Date()); })();
// flowers outdoors: only greenery is left in winter
const blooms = a => SEA ? a : a.map(() => '#48583a');
// meadows and fields fade in winter
const GROUND_SEA = ['float ws=dot(diffuseColor.rgb,vec3(.3,.6,.1));diffuseColor.rgb=mix(diffuseColor.rgb,ws*vec3(1.2,1.02,.62),.5*gr);', 'diffuseColor.rgb*=mix(vec3(1.),vec3(.98,1.12,.85),gr);', '', 'diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(1.22,.98,.72),.6*gr);'][SEA];
// Atlas of the realistic leaves in another season: bare twigs, fresh green or autumn colours in the upper half; fir and bark stay
function seasonLeaves(im) {
  const n = 1024, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, n, n);
  if (SEA === 0) { g.clearRect(0, 0, n, n / 2); let s = 11; const r = (a, b) => a + (s = s * 16807 % 2147483647) / 2147483647 * (b - a); g.lineCap = 'round';
    for (const X of [0, 512]) { g.save(); g.beginPath(); g.rect(X + 2, 0, 508, 510); g.clip(); const go = (x, y, a, l, w, k) => { let px = x, py = y; for (let i = 0; i < 4; i++) { a += r(-.16, .16); const qx = px + Math.sin(a) * l / 4, qy = py - Math.cos(a) * l / 4, t = r(.8, 1.15); g.strokeStyle = `rgb(${70 * t | 0},${61 * t | 0},${52 * t | 0})`; g.lineWidth = Math.max(2.4, w * (1 - i * .16)); g.beginPath(); g.moveTo(px, py); g.lineTo(qx, qy); g.stroke(); px = qx; py = qy; if (k > 0 && i > 0) for (const e of i % 2 ? [1] : [-1, 1]) if (r(0, 1) < .86) go(px, py, a + e * r(.4, .85), l * r(.42, .66), w * .55, k - 1); } }; go(X + 256, 512, 0, 400, 10, 3); go(X + 256, 430, -.5, 300, 6, 2); go(X + 256, 430, .55, 300, 6, 2); g.restore(); } }
  const I = g.getImageData(0, 0, n, n), D = I.data, fill = [[70, 61, 52], [90, 120, 40], 0, [150, 90, 30]][SEA];
  for (let i = 0, p = 0; p < n * n; p++, i += 4) { const up = p < n * n / 2, a = D[i + 3]; if (!a) { const q = up ? fill : [50, 80, 35]; D[i] = q[0]; D[i + 1] = q[1]; D[i + 2] = q[2]; continue; } if (!up || !SEA) continue; const R = D[i], G = D[i + 1]; if (R > G * 1.02) continue; const l = (R * .4 + G * .6) * 1.15, m = SEA === 1 ? [1.12, 1.35, .5] : p % n < 512 ? [1.75, 1.12, .3] : [2.1, 1.3, .25]; for (let k = 0; k < 3; k++) D[i + k] = Math.min(255, l * m[k]); }
  const t = new THREE.DataTexture(new Uint8Array(D.buffer), n, n, THREE.RGBAFormat); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; return t;
}
// Painted look: bare tree from thin limbs
function bareTree(hi) {
  const S = new Soft(), C = LC('#6a584a'), C2 = LC('#7d6c5e'); let s = 7; const r = (a, b) => a + (s = s * 16807 % 2147483647) / 2147483647 * (b - a);
  const limb = (a, b, r0, r1, n) => { const d = b.map((v, i) => v - a[i]), L = Math.hypot(...d), u = d.map(v => v / L), x = Math.abs(u[1]) > .9 ? [1, 0, 0] : [u[2], 0, -u[0]], xl = Math.hypot(...x), X = x.map(v => v / xl), Y = [u[1] * X[2] - u[2] * X[1], u[2] * X[0] - u[0] * X[2], u[0] * X[1] - u[1] * X[0]], P = (t, k) => { const w = t / n * 6.28319, N = X.map((v, i) => v * Math.cos(w) + Y[i] * Math.sin(w)), q = k ? b : a, R = k ? r1 : r0; return [q.map((v, i) => v + N[i] * R), N]; }; for (let i = 0; i < n; i++) for (const [p, m] of [P(i, 0), P(i, 1), P(i + 1, 0), P(i + 1, 0), P(i, 1), P(i + 1, 1)]) { const c = r0 < .06 ? C2 : C; S.v.push(...p); S.n.push(...m); S.c.push(c.r, c.g, c.b); } };
  const grow = (a, d, l, w, k) => { const L = Math.hypot(...d), e = a.map((v, i) => v + d[i] / L * l); limb(a, e, w, w * .55, k > 1 ? 5 : 3); if (!k) return; const m = k > 1 ? (hi ? 5 : 4) : hi ? 4 : 3; for (let i = 0; i < m; i++) { const f = i === m - 1 ? 1 : r(.45, .95), o = a.map((v, j) => v + (e[j] - v) * f), g = i * 2.4 + r(0, 1.4); grow(o, [d[0] / L + Math.cos(g) * .85, d[1] / L * .8 + r(.1, .45), d[2] / L + Math.sin(g) * .85], l * r(.5, .72), Math.max(.022, w * .5), k - 1); } };
  limb([0, -.2, 0], [0, 2.3, 0], .24, .17, hi ? 7 : 5); for (let i = 0; i < 6; i++) { const a = i * 2.4; grow([0, 1.9 + i * .12, 0], [Math.cos(a) * (i ? .8 : .1), 1, Math.sin(a) * (i ? .8 : .1)], i ? 2.1 : 2.5, .1, 2); }
  return S.make();
}
const PAINT_LEAF = { 1: ['#a9c95a', '#8fb648', '#9bbf4e', '#88ae44', '#b9d76a', '#4a6a2c'], 3: ['#d59a34', '#c97a2a', '#dcb044', '#b8622a', '#e0b84c', '#6a3f1c'] }[SEA];
