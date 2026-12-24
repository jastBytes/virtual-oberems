"use strict";
// ---- bus line 223 ---------------------------------------------------------------
// Route and stops are real; the departures are a simplified regular service, not the official timetable
const BUSD = (() => { const f = (() => { try { return new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Berlin', year: 'numeric', month: '2-digit', day: '2-digit' }); } catch (e) { return null; } })(); return ms => { const [y, m, d] = f ? f.format(ms).split('-').map(Number) : (q => [q.getFullYear(), q.getMonth() + 1, q.getDate()])(new Date(ms)); return new Date(Date.UTC(y, m - 1, d)); }; })();
// 0 working day, 1 Saturday, 2 Sunday or public holiday in Hesse
function dayKind(D) { const y = D.getUTCFullYear(), k = (D.getUTCMonth() + 1) * 100 + D.getUTCDate(), a = y % 19, b = y / 100 | 0, c = y % 100, d = (19 * a + b - (b >> 2) - ((b - ((b + 8) / 25 | 0) + 1) / 3 | 0) + 15) % 30, e = (32 + 2 * (b % 4) + 2 * (c >> 2) - d - c % 4) % 7, f = (a + 11 * d + 22 * e) / 451 | 0, n = d + e - 7 * f + 114, E = Date.UTC(y, (n / 31 | 0) - 1, n % 31 + 1), o = Math.round((D - E) / 864e5); if ([101, 501, 1003, 1225, 1226].includes(k) || [-2, 1, 39, 50, 60].includes(o)) return 2; const w = D.getUTCDay(); return w === 0 ? 2 : w === 6 || k === 1224 || k === 1231 ? 1 : 0; }
// Departures at "Am Pol" in minutes after midnight: [time, destination]
function busTimes(kind) { const L = []; for (let h = 5; h < 24; h++) for (const [m, to, r] of [[18, 'Idstein', [[6, 22, 1], [9, 22, 1], [10, 20, 2]]], [43, 'Königstein', [[6, 22, 1], [9, 22, 1], [10, 20, 2]]]]) { const [a, b, s] = r[kind]; if (h >= a && h <= b && (h - a) % s === 0) L.push([h * 60 + m, to]); } return L; }
const hm = t => String(t / 60 | 0).padStart(2, '0') + ':' + String(t % 60).padStart(2, '0');
function busInfo(ms, min) { const L = busTimes(dayKind(BUSD(ms))), n = to => { const q = L.find(q => q[1] === to && q[0] >= min - 1); return q ? 'nach ' + to + ' gegen ' + hm(q[0]) : 'nach ' + to + ' heute nicht mehr'; }; const o = ['Königstein', 'Idstein'].map(to => [(L.find(q => q[1] === to && q[0] >= min - 1) || [1e4])[0], n(to)]).sort((a, b) => a[0] - b[0]); return 'Linie 223 ' + o[0][1] + ', ' + o[1][1] + '. Vereinfachter Takt, echte Zeiten auf rmv.de.'; }
function busMesh() {
  if (RM) return busSigns(realBus());
  const g = new THREE.Group(), S = new Soft(), G = new Geo(), L = 4.7, W = 1.24, body = '#f1efe6', red = '#2b8c86', dark = '#1c2329';
  S.hull([[-L, 1.55, 1.12, W * .95], [-L + .12, 1.55, 1.2, W], [L - .35, 1.55, 1.2, W], [L - .08, 1.5, 1.12, W * .97], [L, 1.4, .98, W * .92]], 9, body, 28);
  G.box(0, .42, 0, W * 2 + .02, .42, L * 2 - .7, red); G.box(0, 2.74, -1.2, 1.5, .2, 3.2, '#dcdad0');
  for (const k of [-1, 1]) { G.box(k * (W + .005), 1.42, -.25, .03, .98, L * 2 - 1.3, dark); for (let i = 0; i < 6; i++) G.box(k * (W + .015), 1.42, -4 + i * 1.5, .03, .98, .07, body); G.box(k * (W + .16), 1.75, L - .1, .1, .5, .22, dark); }
  for (const z of [3.55, -.35]) { G.box(-W - .01, .45, z, .05, 1.96, 1.15, dark); G.box(-W - .03, .45, z, .05, 1.96, .05, body); }
  G.box(0, 1.22, L - .02, W * 1.78, 1.12, .06, dark); G.box(0, 1.22, L + .012, .04, 1.12, .02, body); G.box(0, 1.5, -L - .01, W * 1.6, .8, .08, dark); G.box(0, .5, L - .04, 2.1, .12, .1, dark);
  for (const k of [-1, 1]) G.box(k * .95, .72, -L - .01, .2, .34, .06, '#b3221c'); S.add(G);
  const m = new THREE.Mesh(S.make(), PAINT); m.castShadow = true; g.add(m); g.W = [];
  const wg = new THREE.CylinderGeometry(.48, .48, .3, 18); wg.rotateZ(Math.PI / 2); const wm = LMat({ color: 0x15171a }), hg = new THREE.CylinderGeometry(.25, .25, .32, 10); hg.rotateZ(Math.PI / 2); const hmat = LMat({ color: 0x9aa0a4 });
  for (const [x, z] of [[-1.06, 2.75], [1.06, 2.75], [-1.06, -2.6], [1.06, -2.6]]) { const w = new THREE.Group(), t = new THREE.Mesh(wg, wm); t.castShadow = true; w.add(t, new THREE.Mesh(hg, hmat)); w.position.set(x, .48, z); w.rotation.order = 'YXZ'; g.add(w); g.W.push(w); }
  // lamps, and warm windows at night
  const lg = new Geo(); for (const k of [-1, 1]) lg.box(k * .92, .72, L - .01, .34, .2, .06, '#ffffff'); g.lamp = new THREE.MeshBasicMaterial({ color: 0xffffff }); g.add(new THREE.Mesh(lg.make(), g.lamp));
  const ig = new Geo(); for (const k of [-1, 1]) for (let i = 0; i < 5; i++) ig.box(k * (W + .022), 1.5, -3.25 + i * 1.5, .02, .82, 1.36, '#ffffff'); g.win = new THREE.MeshBasicMaterial({ color: 0xffdf9c }); g.wins = new THREE.Mesh(ig.make(), g.win); g.add(g.wins);
  g.at = [[0, 2.52, L + .03, -.05, 0], [-W - .035, 2.56, 1.9, 0, -Math.PI / 2]]; return busSigns(g);
}
// destination displays in front and on the door side; g.at = place, turn and size
function busSigns(g) {
  g.dest = {}; for (const to of ['Königstein', 'Idstein']) { const c = document.createElement('canvas'); c.width = 512; c.height = 80; const q = c.getContext('2d'); q.fillStyle = '#101214'; q.fillRect(0, 0, 512, 80); q.fillStyle = '#ffb52e'; q.font = '700 58px "Baloo 2",sans-serif'; q.textBaseline = 'middle'; q.textAlign = 'center'; q.fillText('223  ' + to, 256, 44, 490); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; g.dest[to] = t; }
  const sg = new THREE.PlaneGeometry(1.9, .3); g.sm = new THREE.MeshBasicMaterial({ map: g.dest.Königstein }); for (const [x, y, z, rx, ry, s = 1] of g.at) { const m = new THREE.Mesh(sg, g.sm); m.position.set(x, y, z); m.rotation.set(rx, ry, 0, 'YXZ'); m.scale.setScalar(s); g.add(m); }
  return g;
}
// The bus comes in from Glashütten or Oberrod by Frankfurter Straße, turns at the north end and leaves the same way
function makeBus(scene, way, pace) {
  const g = busMesh(), n = { way, i: 1.5, d: 1, v: 0, max: 10, g, x: 1e6, z: 1e6, y: 0, a: 0, bus: 1, idle: 1, L: 2.7, wait: 0, k: 0 }; g.visible = false; scene.add(g);
  const at = ([x, z]) => { let b = 0, bd = 1e9; way.forEach((p, i) => { const d = Math.hypot(p[0] - x, p[1] - z); if (d < bd) { bd = d; b = i; } }); return b; };
  // stops on the right-hand side for each direction
  n.stops = []; for (const s of OSM.stops) { const i = clamp(at(s), 1, way.length - 2), a = way[i - 1], b = way[i + 1], side = (b[0] - a[0]) * (s[1] - way[i][1]) - (b[1] - a[1]) * (s[0] - way[i][0]); n.stops.push([i, side > 0 ? 1 : -1, s[2]]); }
  n.run = [...n.stops.filter(s => s[1] > 0).sort((a, b) => a[0] - b[0]), ...n.stops.filter(s => s[1] < 0).sort((a, b) => b[0] - a[0])];
  let len = 0; for (let i = 1; i < n.run[0][0]; i++) len += Math.hypot(way[i][0] - way[i - 1][0], way[i][1] - way[i - 1][1]) / Math.min(16.5, pace[i]); n.lead = (len + 4) / 60; let done = -1;
  // clock in minutes, day kind; live: the first stop is reached on time
  n.clock = (min, kind, live) => { if (!n.idle) return; for (const [t, to] of busTimes(kind)) { const w = t - min; if (t !== done && w < (live ? n.lead : .5) && w > (live ? n.lead - 3 : -4)) { done = t; Object.assign(n, { idle: 0, i: 1.5, d: 1, v: 9, k: 0, wait: 0, to, y: surf(...way[1]), a: Math.atan2(way[2][0] - way[1][0], way[2][1] - way[1][1]) }); g.sm.map = g.dest[to]; } } };
  // speed limit before the next stop
  n.limit = (dt, top) => { if (n.wait > 0) { n.wait -= dt; return 0; } const s = n.run[n.k]; if (!s || s[1] !== n.d) return top; const d = (s[0] - n.i) * n.d * 3; if (d < -9) { n.k++; return top; } if (d < .6) { n.wait = 7; n.k++; return 0; } return Math.min(top, Math.sqrt(2.6 * d) + .4); };
  n.light = night => { g.lamp.color.setHex(night > .2 ? 0xfff2cf : 0xc8c8c0); g.wins.visible = night > .3; if (g.lamps) g.lamps.visible = night > .2; };
  return n;
}
