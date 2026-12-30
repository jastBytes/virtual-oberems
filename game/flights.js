// Ten slow camera flights with traffic, people and animals by day and night and in all weathers, on the ground and in the air. They run behind the start screen, and bench.js measures on them.
'use strict';
const FLIGHT = (() => { const TIME = 8000; // ms per scene
  // Scenes: t = time of day (setTime), w = weather (setWx), way = where the camera goes, see = where it looks: [x, z, metres above the ground], the way takes TIME. air = no grass
  // On the ground the way keeps beside the road, so that no bus comes through the picture; the bench test measures it
  // The cast is at the same places on every run: cars and bus = [x, z, direction] on the main road (1 = to the north end), folk = [x, z, direction, metres to the right of the line] along the main road or lane, every third with a dog,
  // cats and sheep = [x, z], fox = [x, z, heading], squirrels = [x, z], the nearest tree is theirs
  const wood = resample((() => { const { a, near, path } = NET, p = path(a, near(872, -608)); return (p ? p.slice(p.length >> 1) : HIKE).map(q => [q[0], q[1]]); })(), 2);
  const SCENE = {
    Dorf: { t: 2, w: 'klar', way: [[-49.5, 41, 1.7], [-49.2, 33, 1.8], [-49.5, 25, 2]], see: [[-49, 11, 1.5], [-52, 5, 2.5], [-58, -4, 3]], lane: [[-54, 48], [-53.5, 8]],
      cars: [[-80, 0, 1], [-125, 2, 1], [-15, -4, -1], [5, -60, -1]], bus: [[8, -30, -1]], folk: [[-54, 24, 1, 0], [-54, 16, -1, -1.5], [-54, 30, 1, 2.4], [-54, 20, 1, 8.5], [-54, 12, -1, 7]], cats: [[-55, 22], [-44, 28]] },
    Wald: { t: 2, w: 'klar', way: [0, 6, 12].map(i => [...wood[i], 1.6]), see: [12, 18, 26].map(i => [...wood[i], 1.6]), lane: wood, folk: [[...wood[17], -1, .8], [...wood[14], 1, -.6], [...wood[24], -1, -.5]], squirrels: [wood[9], wood[15]] },
    Abendrot: { t: 3, w: 'klar', way: [[-480, -560, 1.5], [-486, -550, 1.6], [-494, -541, 1.8]], see: [[-640, -330, 8], [-640, -330, 8], [-630, -310, 8]], lane: [[-460, -528], [-540, -572]],
      folk: [[-482, -540, 1, 0], [-506, -553, -1, 2], [-508, -554, -1, .8]], sheep: [[-511, -517], [-515, -514], [-508, -512], [-519, -521], [-503, -513], [-524, -515]], fox: [-512, -520, 1.9] },
    Schnee: { t: 2, w: 'schnee', way: [[-36.4, 6.9, 1.7], [-41.5, 7.2, 1.8], [-47, 7.6, 1.9]], see: [[-49, 9, 2], [-60, 6, 3], [-75, 0, 3]], cars: [[-75, 0, 1], [-105, 2, 1], [-40, 3, -1], [5, -20, -1]], bus: [[-10, -8, -1]], folk: [[-62, 0, 1, 4.6], [-52, 2, 1, -4.6], [-75, 0, 1, 4.4], [-66, 0, -1, -4.4]], cats: [[-55, 14]] },
    Nacht: { t: 4, w: 'klar', way: [[9.9, -61, 1.4], [11.4, -53, 1.4], [12.1, -45, 1.4]], see: [[11, -34, 1.4], [9, -26, 1.4], [5, -18, 1.4]], cars: [[-14, -4, 1], [-45, 3, 1], [5, -66, -1], [1, -84, -1]], bus: [[-78, 0, 1]], folk: [[6, -26, 1, 4.1], [4, -21, 1, 4.6], [7, -48, -1, -4.2], [8, -36, 1, -4.2]], cats: [[14, -38]] },
    Regennacht: { t: 4, w: 'regen', way: [[-5, -176, 1.4], [-5, -168, 1.4], [-5.2, -160, 1.5]], see: [[-8, -140, 1.5], [-8, -130, 1.5], [-7, -122, 1.5]], cars: [[-3, -105, 1], [3, -72, 1], [-9, -182, -1], [-8, -205, -1]], bus: [[1, -86, 1]], folk: [[-8, -141, 1, 4.1], [-7, -128, 1, 4.3], [-10, -156, -1, -4.2], [-9, -138, 1, -4.2]] },
    Gewitter: { t: 4, w: 'gewitter', way: [[4.9, -340, 2.4], [4.9, -331, 2.8], [4.8, -322, 3.2]], see: [[-3, -270, 4], [-3, -260, 4], [-3, -250, 4]], cars: [[-5, -245, 1], [-8, -205, 1], [1, -345, -1], [3, -380, -1]], bus: [[-9, -180, 1]], folk: [[-2, -300, 1, 4], [-1, -318, -1, -4], [-3, -285, 1, 4]], fox: [-9, -309, 1.6] },
    Luft: { t: 2, w: 'klar', air: 1, way: [[32, -58, 30], [38, -105, 29], [42, -150, 28]], see: [[2, -84, 0], [-5, -124, 0], [-10, -166, 0]], cars: [[-8, -130, 1], [3, -72, 1], [8, -40, 1], [-3, -105, -1], [-10, -165, -1], [6, -58, -1]], bus: [[-14, -4, 1], [-10, -145, -1]], folk: [[2, -76, 1, 4.2], [-4, -112, -1, 4.2], [-6, -118, 1, -4.2], [5, -60, 1, -4.2]] },
    Nebelmeer: { t: 1, w: 'nebel', air: 1, way: [[-655, 352, 26], [-632, 322, 24], [-612, 290, 22]], see: [[-560, 170, 6], [-545, 140, 6], [-530, 110, 6]], cars: [[-605, 252, -1], [-558, 170, -1], [-500, 88, -1], [-617, 273, 1], [-644, 311, 1]], bus: [[-546, 149, -1]] },
    'Luft Regennacht': { t: 4, w: 'regen', air: 1, way: [[42, -190, 30], [34, -140, 27], [26, -95, 24]], see: [[-6, -115, 0], [0, -72, 0], [2, -28, 0]], cars: [[-8, -130, 1], [3, -72, 1], [8, -40, 1], [-3, -105, -1], [-10, -165, -1], [6, -58, -1]], bus: [[-14, -4, 1], [-10, -145, -1]], folk: [[2, -76, 1, 4.2], [-4, -112, -1, 4.2], [-6, -118, 1, -4.2], [5, -60, 1, -4.2]] }
  };
  // A smooth curve through the points. The heights come from the points alone, so kerbs and bumps do not shake the picture
  const curve = way => { const Q = way.map(([x, z, h]) => [x, surf(x, z) + h, z]), at = i => Q[clamp(i, 0, Q.length - 1)]; return (f, v) => { const k = clamp(f, 0, 1) * (Q.length - 1), i = Math.min(Math.floor(k), Q.length - 2), t = k - i, [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)]; return v.fromArray(b.map((_, j) => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t))); }; };
  // Brings the cast to its places. Returns when the pictures of the people are there
  const near = (way, x, z) => way.reduce((b, p, i) => { const d = Math.hypot(p[0] - x, p[1] - z); return d < b[0] ? [d, i] : b; }, [1e9, 0])[1];
  const cast = ({ lane, cars = [], bus = [], folk = [], cats = [], sheep = [], fox, squirrels = [] }) => {
    const way = lane ? resample(lane, 2) : main, dogs = FOLK.filter(q => q.dog), alone = FOLK.filter(q => !q.dog); let n = 0;
    for (const v of NPC) if (!v.bus && cars[n]) { const [x, z, d] = cars[n++], i = near(main, x, z); Object.assign(v, { way: main, i: clamp(i, 2, main.length - 4), d, idle: 0, w: 0 }); v.v = pace(v); v.g.visible = false; } // unseen: then step() turns and lifts it at once
    BUSES.forEach((b, k) => { b.idle = 1; if (bus[k]) { const [x, z, d] = bus[k]; b.start(BUST[0].find(q => q[4] === d && q[1]), d, near(main, x, z)); } });
    const who = folk.map(([x, z, d, w], k) => { const q = k % 3 || !dogs.length ? alone.shift() : dogs.shift(), i = clamp(near(way, x, z), 1.1, way.length - 3.1), a = way[Math.floor(i)], b = way[Math.floor(i) + 1]; Object.assign(q, { p: way, i, d, w, x, z, h: Math.atan2((b[0] - a[0]) * d, (b[1] - a[1]) * d) }); q.a = q.h; if (q.dog) { q.dog.stop = 0; q.dog.q.h = null; } return q.n; });
    cats.forEach(([x, z], k) => { const q = WILD.C[k]; if (q) Object.assign(q, { x, z, home: [x, z], s: 'sit', t: 1 + k * 2, in: 0 }); });
    sheep.forEach(([x, z], k) => Object.assign(SHEEP[k], { x, z, hx: x, hz: z, v: 0 }));
    if (fox) Object.assign(WILD.F, { x: fox[0], z: fox[1], a: fox[2], s: 'on', v: 1.3, stop: 0 }).g.visible = true;
    squirrels.forEach(([x, z], k) => { const L = world.TL.filter(t => !t[5] && t[6] > .5), t = L[near(L, x, z)], q = WILD.A[k], a = Math.atan2(x - t[0], z - t[1]); Object.assign(q, { tree: t, x: t[0] + Math.sin(a) * 1.5, z: t[1] + Math.cos(a) * 1.5, a, s: 'sit', t2: 1 + k }).g.visible = true; });
    return Promise.all(who.map(n => RM.man(n).catch(() => {}))); };
  // Puts the camera at part = 0..1 of the way with each step(). The player stands unseen below the camera, or in the middle of the picture if it is in the air: grass, fine shadows, people and animals follow them
  let part = 0; const aim = name => { const { way, see, air } = SCENE[name], a = curve(way), b = curve(see); shot = () => { a(part, camP); b(part, look); }; shot.air = air; };
  const stand = () => { shot(); const q = shot.air ? look : camP; P.x = q.x; P.z = q.z; P.y = surf(P.x, P.z); P.vy = P.v = 0; yaw = P.a = Math.atan2(look.x - camP.x, look.z - camP.z); dragT = 9; }, go = (f = part) => { part = f; stand(); };
  // Everything at once as it shall be, otherwise the weather would come only while measuring
  const set = (name, t = SCENE[name].t, w = SCENE[name].w) => { const wet = w === 'regen' || w === 'gewitter'; ride = null; setTime(t); setWx(w); GU.uRain.value = GU.uWet.value = +wet; GU.uGust.value = +(w === 'gewitter'); GU.uFogA.value = +(w === 'nebel'); WX.dull = 0; aim(name); part = 0; P.g.visible = false; stand(); return cast(SCENE[name]); };

  // From one scene to the next: the last picture stays on top (grab, right after paint()) and melts away over the new scene. So nothing is drawn twice, and the jolt of the change stays behind it
  const veil = $('veil'), show = (v, s) => { veil.style.transition = s ? `opacity ${s}s` : 'none'; veil.style.opacity = v; };
  const grab = () => { const g = $('gl'); veil.width = g.width; veil.height = g.height; veil.getContext('2d').drawImage(g, 0, 0); show(1); }, melt = s => show(0, s), clear = () => { show(0); veil.width = veil.height = 1; };

  // Behind the start screen. A Pixel 11 Pro XL lost its graphics while starting, and the lamps or the wet road may be the cause, see diag.js, which tries them one by one. So phones begin with the two lightest flights, both by day,
  // and a night flight leaves a mark while it runs: if the mark is still there at the next start, the page died in it, and this device gets no more of them
  const MARK = 'emsbachtal-night', dark = n => SCENE[n].t === 4, mark = on => { if (!touch || D) return; try { if (on) localStorage.setItem(MARK, '1'); else if (!R.getContext().isContextLost()) localStorage.removeItem(MARK); } catch (e) {} };
  let day = false; try { day = touch && !!localStorage.getItem(MARK); } catch (e) {}
  const D = window.DIAG, list = D ? [D.has('wet') ? 'Regennacht' : D.has('dusk') ? 'Nacht' : 'Dorf'] : [...(touch ? ['Wald', 'Abendrot', 'Regennacht', 'Luft', 'Nacht', 'Nebelmeer', 'Gewitter', 'Dorf', 'Luft Regennacht', 'Schnee'] : ['Regennacht', 'Luft', 'Nacht', 'Abendrot', 'Gewitter', 'Nebelmeer', 'Dorf', 'Luft Regennacht', 'Wald', 'Schnee'])].filter(n => !day || !dark(n));
  const calm = matchMedia('(prefers-reduced-motion: reduce)'); let k = 0, ready = 0, n = 0, ms = 0;
  const load = () => { const me = ++ready; n = ms = 0; if (!day) mark(dark(list[k]) || TI.t === 4); set(list[k], TI.t || undefined, TI.w || undefined).then(() => { if (me === ready) n = 1; }); if (calm.matches) part = .5; };
  // after each picture. n = pictures since the people are there; the camera moves once the ground picture is there, too
  const next = dt => { if (!TI || !n || !PHOTO.ok) return; if (n < 12) { if (++n === 12) melt(1.8); return; } ms += Math.min(dt, 100); if (ms < TIME) return calm.matches || go(ms / TIME); if (list.length > 1) { grab(); k = (k + 1) % list.length; load(); } };
  const away = () => { if (TI && !day) mark(0); }; addEventListener('pagehide', away); document.addEventListener('visibilitychange', () => document.hidden && away()); // left on purpose
  // The world as it was before, for the start of the game
  const keep = () => { const all = [...NPC, ...FOLK, ...SHEEP, ...WILD.all].map(o => [o, { ...o }, o.g.visible]), v = [tod, live, zi, zt, rain, snow, pitch], fl = flakes.visible, gone = [...GONE], wx = WX.keep(), U = [GU.uRain, GU.uWet, world.uSnow].map(u => [u, u.value]);
    return () => { for (const [o, q, on] of all) { Object.assign(o, q); o.g.visible = on; if (o.dog) o.dog.q.h = null; } for (const o of NPC) o.g.visible = false; /* then step() puts them in their places at once */ for (const b of BUSES) if (b.trip) b.g.sign(b.trip[2], b.trip[3]); GONE.splice(0, GONE.length, ...gone);
      [tod, live, zi, zt, rain, snow, pitch] = v; if (live) syncClock(); flakes.visible = fl; for (const [u, q] of U) u.value = q; wx(); WX.booms.length = 0; shot = null; dragT = P.v = P.vy = 0; P.g.visible = true; clear(); if (!day) mark(0); }; };
  // at = place where the game begins, t, w = time and weather picked in the settings meanwhile: all flights show them, and the game begins with them
  const begin = () => { TI = { t: 0, w: '', at: [P.x, P.z, P.a], back: keep() }; load(); }, pick = q => { Object.assign(TI, q); if (!$('gl').width) return; paint(); grab(); load(); };
  return { SCENE, TIME, set, go, grab, melt, clear, begin, next, pick, list, get name() { return list[k]; }, get part() { return part; } }; })();
// Ends the flights when the game begins. at = where it begins, because the unseen player goes with the camera
function endTitle() { if (!TI) return; const { t, w, at, back } = TI; TI = null; back(); [P.x, P.z, P.a] = at; P.y = surf(P.x, P.z); yaw = P.a; if (t) setTime(t); if (w) setWx(w); wxLabel(); }
FLIGHT.begin();
