// Squirrels in the wood and a fox in the twilight. Both were seen around Oberems (SIGHT in ambient.js); where exactly they run, and what they do, is invented.
'use strict';
function makeWild(scene) {
  const rnd = (a, b) => a + Math.random() * (b - a);
  // trees by cells of 24 m; only broad ones carry a squirrel
  const G = new Map(), key = (x, z) => Math.floor(x / 24) * 1000 + Math.floor(z / 24); for (const t of world.TL) { const k = key(t[0], t[1]); if (!t[5] && t[6] > .5 && !inVill(t[0], t[1])) (G.get(k) || G.set(k, []).get(k)).push(t); }
  const treesAt = (x, z, lo, hi) => { const o = [], k = Math.ceil(hi / 24); for (let i = -k; i <= k; i++) for (let j = -k; j <= k; j++) for (const t of G.get(key(x + i * 24, z + j * 24)) || []) { const d = Math.hypot(t[0] - x, t[1] - z); if (d > lo && d < hi) o.push(t); } return o; };
  const turn = (a, b, k) => { let d = (b - a) % 6.2832; if (d > Math.PI) d -= 6.2832; if (d < -Math.PI) d += 6.2832; return a + clamp(d, -k, k); };
  const A = [0, 1].map(i => ({ ...realSquirrel(), kind: 'squirrel', s: 'off', wait: 2 + i * 9, x: 0, y: 0, z: 0, a: 0, h: 0, ph: 0 })), F = { ...realFox(), kind: 'fox', s: 'off', wait: 12, x: 0, y: 0, z: 0, a: 0, v: 0, ph: 0 }; for (const q of [...A, F]) { q.g.visible = false; scene.add(q.g); }
  const at = q => { q.g.position.set(q.x, q.y, q.z); q.g.rotation.y = q.a; };
  return { all: [...A, F], A, F, onCall: null,
    // s: x, z of the player, yaw = where the camera looks, fast = in a vehicle, air = flying, sun = sine of its height, rain
    update(dt, s) {
      const day = s.sun > .02 && s.rain < .5, back = (x, z) => (x - s.x) * Math.sin(s.yaw) + (z - s.z) * Math.cos(s.yaw) < 0;
      for (const q of A) { const d = Math.hypot(q.x - s.x, q.z - s.z);
        if (q.s === 'off') { if ((q.wait -= dt) > 0 || !day || s.air) continue; q.wait = 3; const L = treesAt(s.x, s.z, 15, 42).filter(t => A.every(o => o === q || !o.tree || o.tree !== t) && (Math.hypot(t[0] - s.x, t[1] - s.z) > 26 || back(t[0], t[1]))); if (!L.length) continue; q.tree = L[Math.floor(Math.random() * L.length)]; const a = rnd(0, 6.28); q.x = q.tree[0] + Math.sin(a) * 2; q.z = q.tree[1] + Math.cos(a) * 2; q.y = H(q.x, q.z); q.a = a; q.s = 'sit'; q.t2 = rnd(1, 3); q.g.visible = true; }
        else if (d > 75 || !day) { q.s = 'off'; q.g.visible = false; q.wait = rnd(2, 8); continue; }
        const T0 = q.tree, r = .235 * T0[6] + .06, flee = d < (s.fast ? 16 : 8.5); q.b.rotation.x = 0; q.b.position.set(0, 0, 0); q.g.rotation.set(0, 0, 0);
        if (q.s === 'up') { q.y += dt * 3.4; q.ph += dt * 3.4; const a = q.a0 + q.ph * .35; q.x = T0[0] + Math.sin(a) * r; q.z = T0[1] + Math.cos(a) * r; at(q); q.g.rotation.y = a + Math.PI; q.b.rotation.x = -.8 + .12 * Math.sin(q.ph * 9); q.t.rotation.set(-.75, 0, 0); if (q.ph > 9) { q.s = 'off'; q.g.visible = false; q.wait = rnd(20, 45); } continue; }
        if (flee && q.s !== 'run') { q.s = 'run'; const a = Math.atan2(T0[0] - s.x, T0[1] - s.z); q.go = [T0[0] + Math.sin(a) * r, T0[1] + Math.cos(a) * r]; } // to the far side of its tree and up
        if (q.s === 'sit') { q.tm = (q.tm || 0) + dt; q.b.rotation.x = .34 * sstep(0, .3, Math.sin(q.tm * .9)); q.t.rotation.x = .12 * Math.sin(q.tm * 7) * sstep(.6, .9, Math.sin(q.tm * .7)); if ((q.t2 = (q.t2 || rnd(1.5, 4)) - dt) <= 0) { q.t2 = 0; const a = rnd(0, 6.28), k = rnd(1, 5); q.go = [T0[0] + Math.sin(a) * k, T0[1] + Math.cos(a) * k]; if (!collide({ x: q.go[0], z: q.go[1] }, .2)) q.s = 'hop'; } }
        else { const run = q.s === 'run', dx = q.go[0] - q.x, dz = q.go[1] - q.z, e = Math.hypot(dx, dz), v = run ? 5.5 : 1.7; q.a = turn(q.a, Math.atan2(dx, dz), dt * 12); const l = Math.min(e, v * dt); if (e > .01) { q.x += dx / e * l; q.z += dz / e * l; } q.ph = (q.ph + dt * (run ? 5.5 : 3.6)) % 1; q.y = H(q.x, q.z) + Math.sin(q.ph * Math.PI) * (run ? .13 : .07); q.b.rotation.x = .5 - Math.cos(q.ph * Math.PI) * .4; q.t.rotation.x = -.5 - .3 * Math.sin(q.ph * Math.PI); if (e < .06) { if (run) { q.s = 'up'; q.ph = 0; q.a0 = Math.atan2(q.x - T0[0], q.z - T0[1]); } else q.s = 'sit'; } }
        if (q.s === 'sit') q.y = H(q.x, q.z); at(q); }
      // The fox trots along when it gets dark, and keeps away from people
      const q = F, dusk = s.sun < .1; if (q.s === 'off') { if ((q.wait -= dt) > 0 || !dusk || s.air) return; q.wait = 4; for (let i = 0; i < 12; i++) { const a = rnd(0, 6.28), r = rnd(38, 60), x = s.x + Math.sin(a) * r, z = s.z + Math.cos(a) * r; if (r < 50 && !back(x, z) || cropHeight(x, z) > .3 || collide({ x, z }, .6)) continue; q.x = x; q.z = z; q.a = a + (Math.random() < .5 ? 1.7 : -1.7); q.s = 'on'; q.v = 1.3; q.g.visible = true; break; } if (q.s === 'off') return; }
      const d = Math.hypot(q.x - s.x, q.z - s.z); if (d > 130 || !dusk && d > 60) { q.s = 'off'; q.g.visible = false; q.wait = rnd(40, 110); return; }
      const flee = d < 24, want = flee ? 7.5 : (q.stop = (q.stop || 0) - dt) > 0 ? 0 : 1.3; if (q.stop < -9) q.stop = rnd(1.5, 4); q.v = lerp(q.v, want, 1 - Math.exp(-dt * 3)); if (flee) q.a = turn(q.a, Math.atan2(q.x - s.x, q.z - s.z), dt * 4); else q.a += Math.sin(T * .23) * .12 * dt;
      const X = q.x + Math.sin(q.a) * q.v * dt, Z = q.z + Math.cos(q.a) * q.v * dt; if (collide({ x: X + Math.sin(q.a) * .5, z: Z + Math.cos(q.a) * .5 }, .3)) q.a += dt * 5; else { q.x = X; q.z = Z; } q.y = surf(q.x, q.z); q.walk(q.v, dt); at(q); q.g.rotation.x = 0; } };
}
