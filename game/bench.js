// Benchmark: measures one quality level, picked before the start, on ten slow camera flights with traffic, people and animals by day and night and in all weathers, on the ground and in the air, and writes a report for copying.
// The state lives in sessionStorage (emsbachtal-bench) because the economy mode only changes with a reload; index.html reads todo[0] from it.
'use strict';
{ const K = 'emsbachtal-bench', TIME = 8000 /* ms per scene */, X = window.__bench || 1, now = () => performance.now(), frame = () => new Promise(requestAnimationFrame);
  let st = null; try { st = JSON.parse(sessionStorage.getItem(K)); } catch (e) {}
  const put = () => { try { sessionStorage.setItem(K, JSON.stringify(st)); return true; } catch (e) { return false; } }, quit = () => { sessionStorage.removeItem(K); location.reload(); };
  const show = (title, text, go, stop) => { $('bench').classList.remove('off'); $('beH').textContent = title; $('beP').textContent = text; $('beGo').classList.toggle('off', !go); $('beGo').textContent = go || ''; $('beX').textContent = stop; };
  $('bBench').onclick = () => { $('menu').classList.add('off'); $('beQ').innerHTML = $('selQ').innerHTML; $('beQ').value = $('selQ').value; for (const e of ['beR', 'beDev']) $(e).classList.remove('off'); show(tr('Leistung messen'), tr('Dauert etwa zwei Minuten. Das Spiel lädt neu und misst die gewählte Grafikstufe auf zehn belebten Kamerafahrten: bei Tag und Nacht, Regen, Nebel, Schnee und Gewitter. Eine laufende Mission geht verloren, Stempel und Bestzeiten bleiben. Bitte Bildschirm anlassen und nichts anderes öffnen. Der Bericht bleibt auf deinem Gerät, bis du ihn selbst weitergibst.'), tr('Messen'), tr('Zurück')); };
  $('beDev').onkeydown = $('beQ').onkeydown = e => e.stopPropagation(); // otherwise the game takes the letters as commands
  $('beX').onclick = () => { if (st) return quit(); $('bench').classList.add('off'); $('menu').classList.remove('off'); };
  const copy = async () => { const a = $('beT'); try { await navigator.clipboard.writeText(a.value); return true; } catch (e) { a.focus(); a.select(); return document.execCommand('copy'); } };
  $('beI').onclick = () => { copy(); issue('2_absturz.yml', { kind: 'Es ruckelt oder ist zu langsam', device: st.dev || navigator.userAgent, report: st.text }); };
  $('beGo').onclick = async () => {
    if (st) { $('beGo').textContent = tr(await copy() ? 'Kopiert' : 'Bitte von Hand kopieren'); return; }
    st = { dev: $('beDev').value.trim(), todo: [$('beQ').value === 'lite' ? 'lite' : 'full'], q: +$('beQ').value || 0, game: `Grafik ${LITE ? 'Sparmodus' : QN[ql]}, Effekte ${fxOn ? 'an' : 'aus'}, Auflösung x${+R.getPixelRatio().toFixed(2)}, Sichtweite ${viewDist()} m${S.vd ? ' (fest)' : ''}, ${fa.toFixed(1)} ms/Bild` };
    if (put()) location.reload(); else { st = null; $('beP').textContent = tr('Geht hier nicht: Der Browser erlaubt der Seite keinen Speicher.'); }
  };

  // Scenes: t = time of day (setTime), w = weather (setWx), way = where the camera goes, see = where it looks: [x, z, metres above the ground], the way takes TIME. air = no grass
  // The cast is at the same places on every run: cars and bus = [x, z, direction] on the main road (1 = to the north end), folk = [x, z, direction, metres to the right of the line] along the main road or lane, every third with a dog,
  // cats and sheep = [x, z], fox = [x, z, heading], squirrels = [x, z], the nearest tree is theirs
  const wood = resample((() => { const { a, near, path } = NET, p = path(a, near(872, -608)); return (p ? p.slice(p.length >> 1) : HIKE).map(q => [q[0], q[1]]); })(), 2);
  const SCENE = {
    Dorf: { t: 2, w: 'klar', way: [[-49.5, 41, 1.7], [-49.2, 33, 1.8], [-49.5, 25, 2]], see: [[-49, 11, 1.5], [-52, 5, 2.5], [-58, -4, 3]], lane: [[-54, 48], [-53.5, 8]],
      cars: [[-80, 0, 1], [-125, 2, 1], [-15, -4, -1], [5, -60, -1]], bus: [[8, -30, -1]], folk: [[-54, 24, 1, 0], [-54, 16, -1, -1.5], [-54, 30, 1, 2.4], [-54, 20, 1, 8.5], [-54, 12, -1, 7]], cats: [[-55, 22], [-44, 28]] },
    Wald: { t: 2, w: 'klar', way: [0, 6, 12].map(i => [...wood[i], 1.6]), see: [12, 18, 26].map(i => [...wood[i], 1.6]), lane: wood, folk: [[...wood[17], -1, .8], [...wood[14], 1, -.6], [...wood[24], -1, -.5]], squirrels: [wood[9], wood[15]] },
    Abendrot: { t: 3, w: 'klar', way: [[-480, -560, 1.5], [-486, -550, 1.6], [-494, -541, 1.8]], see: [[-640, -330, 8], [-640, -330, 8], [-630, -310, 8]], lane: [[-460, -528], [-540, -572]],
      folk: [[-482, -540, 1, 0], [-506, -553, -1, 2], [-508, -554, -1, .8]], sheep: [[-511, -517], [-515, -514], [-508, -512], [-519, -521], [-503, -513], [-524, -515]], fox: [-512, -520, 1.9] },
    Schnee: { t: 2, w: 'schnee', way: [[-29, -1, 1.7], [-34, 3, 1.8], [-39, 6, 2]], see: [[-49, 9, 2], [-60, 6, 3], [-75, 0, 3]], cars: [[-75, 0, 1], [-105, 2, 1], [-40, 3, -1], [5, -20, -1]], bus: [[-10, -8, -1]], folk: [[-62, 0, 1, 4.6], [-52, 2, 1, -4.6], [-75, 0, 1, 4.4], [-66, 0, -1, -4.4]], cats: [[-55, 14]] },
    Nacht: { t: 4, w: 'klar', way: [[8.8, -61, 1.4], [10.6, -53, 1.4], [12, -45, 1.4]], see: [[11, -34, 1.4], [9, -26, 1.4], [5, -18, 1.4]], cars: [[-14, -4, 1], [-45, 3, 1], [5, -66, -1], [1, -84, -1]], bus: [[-78, 0, 1]], folk: [[8, -34, 1, 4.1], [8, -29, 1, 4.6], [7, -48, -1, -4.2], [8, -36, 1, -4.2]], cats: [[14, -38]] },
    Regennacht: { t: 4, w: 'regen', way: [[-5.6, -176, 1.4], [-5.5, -168, 1.4], [-5.3, -160, 1.5]], see: [[-8, -140, 1.5], [-8, -130, 1.5], [-7, -122, 1.5]], cars: [[-3, -105, 1], [3, -72, 1], [-9, -182, -1], [-8, -205, -1]], bus: [[1, -86, 1]], folk: [[-8, -141, 1, 4.1], [-7, -128, 1, 4.3], [-10, -156, -1, -4.2], [-9, -138, 1, -4.2]] },
    Gewitter: { t: 4, w: 'gewitter', way: [[4.6, -340, 2.4], [4.6, -331, 2.8], [4.6, -322, 3.2]], see: [[-3, -270, 4], [-3, -260, 4], [-3, -250, 4]], cars: [[-5, -245, 1], [-8, -205, 1], [1, -345, -1], [3, -380, -1]], bus: [[-9, -180, 1]], folk: [[-2, -300, 1, 4], [-1, -318, -1, -4], [-3, -285, 1, 4]], fox: [-9, -309, 1.6] },
    Luft: { t: 2, w: 'klar', air: 1, way: [[32, -58, 30], [38, -105, 29], [42, -150, 28]], see: [[2, -84, 0], [-5, -124, 0], [-10, -166, 0]], cars: [[-8, -130, 1], [3, -72, 1], [8, -40, 1], [-3, -105, -1], [-10, -165, -1], [6, -58, -1]], bus: [[-14, -4, 1], [-10, -145, -1]], folk: [[2, -76, 1, 4.2], [-4, -112, -1, 4.2], [-6, -118, 1, -4.2], [5, -60, 1, -4.2]] },
    Nebelmeer: { t: 1, w: 'nebel', air: 1, way: [[-655, 352, 26], [-632, 322, 24], [-612, 290, 22]], see: [[-560, 170, 6], [-545, 140, 6], [-530, 110, 6]], cars: [[-605, 252, -1], [-558, 170, -1], [-500, 88, -1], [-617, 273, 1], [-644, 311, 1]], bus: [[-546, 149, -1]] },
    'Luft Regennacht': { t: 4, w: 'regen', air: 1, way: [[42, -190, 30], [34, -140, 27], [26, -95, 24]], see: [[-6, -115, 0], [0, -72, 0], [2, -28, 0]], cars: [[-8, -130, 1], [3, -72, 1], [8, -40, 1], [-3, -105, -1], [-10, -165, -1], [6, -58, -1]], bus: [[-14, -4, 1], [-10, -145, -1]], folk: [[2, -76, 1, 4.2], [-4, -112, -1, 4.2], [-6, -118, 1, -4.2], [5, -60, 1, -4.2]] }
  };
  // A smooth curve through the points. The heights come from the points alone, so kerbs and bumps do not shake the picture
  const curve = way => { const Q = way.map(([x, z, h]) => [x, surf(x, z) + h, z]), at = i => Q[clamp(i, 0, Q.length - 1)]; return (f, v) => { const k = clamp(f, 0, 1) * (Q.length - 1), i = Math.min(Math.floor(k), Q.length - 2), t = k - i, [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)]; return v.fromArray(b.map((_, j) => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t))); }; };
  // Puts the camera at f = 0..1 of the way with each step(). The player stands unseen below the camera, or in the middle of the picture if it is in the air: grass, fine shadows, people and animals follow them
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
  let part = 0; const aim = name => { const { way, see, air } = SCENE[name], a = curve(way), b = curve(see); shot = () => { a(part, camP); b(part, look); }; shot.air = air; };
  const stand = () => { shot(); const q = shot.air ? look : camP; P.x = q.x; P.z = q.z; P.y = surf(P.x, P.z); P.vy = P.v = 0; yaw = P.a = Math.atan2(look.x - camP.x, look.z - camP.z); dragT = 9; };
  // Everything at once as it shall be, otherwise the weather would come only while measuring
  const set = name => { const { t, w } = SCENE[name], wet = w === 'regen' || w === 'gewitter'; ride = null; setTime(t); setWx(w); GU.uRain.value = GU.uWet.value = +wet; GU.uGust.value = +(w === 'gewitter'); GU.uFogA.value = +(w === 'nebel'); WX.dull = 0; aim(name); part = 0; P.g.visible = false; stand(); return cast(SCENE[name]); };

  async function cell(name) {
    await set(name); const gl = R.getContext(), F = [], sum = [0, 0, 0, 0], when = hhmm(); let a = await frame(), t0 = 0, n = 0, hitch = 0; const s0 = a;
    const picture = dt => { stand(); const c0 = now(); step(dt); hud(dt); const c1 = now(); R.info.reset(); R.shadowMap.needsUpdate = true; paint(); return [c1 - c0, now() - c1, R.info.render.calls, R.info.render.triangles / 1000]; };
    for (;;) { const t = await frame(), ms = t - a, warm = !t0; a = t; if (warm) hitch = Math.max(hitch, ms); else { F.push(ms); part = (t - t0) / TIME / X; } // by the clock: slow devices show the whole way, too
      const v = picture(Math.min(.05, ms / 1000)); if (warm) { if (++n > (X < 1 ? 0 : 8) && t - s0 > 1500 * X) t0 = t; } else { v.forEach((q, i) => { sum[i] += q; }); if (t - t0 > TIME * X && F.length > (X < 1 ? 0 : 3)) break; } }
    if (gl.isContextLost()) throw new Error('Grafikkontext verloren');
    const N = F.length, all = F.reduce((x, y) => x + y, 0); F.sort((x, y) => x - y); const f1 = v => +v.toFixed(1), [lo, dr, calls, tri] = sum.map(v => v / N);
    return [name, when, +(1000 * N / all).toFixed(1000 * N < all ? 3 : 1), f1(all / N), f1(F[Math.floor((N - 1) * .95)]), f1(F[N - 1]), f1(lo), f1(dr), Math.round(calls), Math.round(tri), $('gl').width + 'x' + $('gl').height, viewDist(), Math.round(hitch)];
  }

  window.BENCH = { SCENE, set, go(f) { part = f; stand(); } }; // for the tests

  async function device() {
    const gl = R.getContext(), e = gl.getExtension('WEBGL_debug_renderer_info'), n = navigator, u = n.userAgentData; let h = {}, b = null; try { if (u) h = await u.getHighEntropyValues(['platform', 'platformVersion', 'model', 'architecture', 'bitness']); } catch (_) {} try { if (n.getBattery) b = await n.getBattery(); } catch (_) {}
    return ['Browser: ' + n.userAgent, 'System: ' + ([h.platform, h.platformVersion, h.model, h.architecture, h.bitness && h.bitness + ' Bit'].filter(Boolean).join(' ') || 'keine Angabe'),
      'Grafik: ' + gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : gl.RENDERER) + ' / ' + gl.getParameter(e ? e.UNMASKED_VENDOR_WEBGL : gl.VENDOR) + ', Texturen bis ' + gl.getParameter(gl.MAX_TEXTURE_SIZE),
      'Prozessor: ' + (n.hardwareConcurrency || '?') + ' Kerne, Arbeitsspeicher: ' + (n.deviceMemory ? n.deviceMemory + ' GB (gerundet, vom Browser gedeckelt)' : 'keine Angabe'),
      `Anzeige: Bildschirm ${screen.width}x${screen.height}, Fenster ${innerWidth}x${innerHeight}, Pixelfaktor ${+devicePixelRatio.toFixed(2)}, Touch ${touch ? 'ja' : 'nein'}`, 'Akku: ' + (b ? Math.round(b.level * 100) + ' %, ' + (b.charging ? 'am Strom' : 'nicht am Strom') : 'keine Angabe')];
  }

  const report = (info, r) => ['Virtual Oberems Leistungsbericht 5, ' + new Date().toISOString().slice(0, 16).replace('T', ' ') + ' UTC, Version ' + VERSION + ', Spiel vom ' + document.lastModified, 'Gerät: ' + (st.dev || 'keine Angabe'), ...info, 'Im Spiel vor der Messung: ' + st.game, 'Gemessen: Grafik ' + (r.name || (r.look === 'lite' ? 'Sparmodus' : QN[st.q])) + ', Jahreszeit ' + ['Winter', 'Frühling', 'Sommer', 'Herbst'][SEA] + ', Auflösung und Sichtweite fest',
    ...(r.load ? [`Geladen in ${r.load} s, Bildschirm ${r.hz} Hz` + (r.mem ? `, JS-Speicher ${r.mem} MB` : '')] : []), ...(r.err ? ['ABGEBROCHEN: ' + r.err] : []),
    ...(r.cells.length ? ['', 'Szene | Uhrzeit | Bilder/s | ms Mittel | ms 95% | ms max | ms Logik | ms Zeichnen (CPU) | Zeichenaufrufe | Tsd. Dreiecke | Auflösung | m Sichtweite | ms Ruckler am Anfang', ...r.cells.map(c => c.join(' | '))] : [])].join('\n');
  const finish = () => { $('beT').value = st.text; $('beT').classList.remove('off'); $('beI').classList.remove('off'); $('bench').classList.remove('run'); show(tr('Messung fertig'), tr('Bericht kopieren und einfügen, wo du ihn brauchst, oder direkt melden. Bei GitHub ist er öffentlich, und du brauchst dort ein Konto.'), tr('Kopieren'), tr('Zurück zum Spiel')); };

  async function run() {
    window.__hold = 1; addEventListener('keydown', e => e.stopImmediatePropagation(), true); addEventListener('webglcontextlost', e => e.stopPropagation(), true); /* game.js would save the borrowed stamps; cell() notes the loss */ $('start').classList.add('off'); if (st.text) return finish();
    const next = async r => { delete st.at; st.todo = []; st.text = report(await device(), r); put(); finish(); };
    const look = st.todo[0]; if (st.at) return next(Object.assign(st.at, { err: 'Seite neu geladen oder abgestürzt bei ' + st.at.now })); // the page died while measuring: note it
    if ((look === 'lite') !== LITE) return next({ look, cells: [], err: 'Der Modus startet auf diesem Gerät nicht' });
    const r = st.at = { look, cells: [], now: 'Vorbereitung', load: +(now() / 1000).toFixed(1) }; put(); $('bench').classList.add('run'); show(tr('Messung läuft'), tr('Vorbereitung …'), '', tr('Abbrechen'));
    try { await navigator.wakeLock.request('screen'); } catch (e) {}
    try {
      let hid = false; document.addEventListener('visibilitychange', () => { hid = true; }); const w = now(); while (now() - w < 1000 || !PHOTO.ok && now() - w < 15000) await frame(); // shaders and the ground picture come a little later
      const G = []; let a = await frame(); for (let i = 0; i < 30; i++) { const t = await frame(); G.push(t - a); a = t; } G.sort((x, y) => x - y); r.hz = Math.round(1000 / G[15]);
      endTitle(); playing = true; paused = false; live = false; $('ui').classList.remove('off'); $('ui').style.visibility = $('msg').style.visibility = 'hidden'; R.info.autoReset = false; S = { ...S, st: Object.fromEntries(STAMPS.map(s => [s.n, 1])), tips: TIPS.length }; delete S.vd; // only in memory: no stamps are collected on the way and no tips shown, both would save this copy, the page reloads afterwards
      const q = LITE ? 0 : st.q, names = Object.keys(SCENE); pi = PI0; vi = VI0; let ready = await shaders(q), n = 0; quality(q); // the values the game starts with, so that reports can be compared
      const label = t => LITE ? t('Sparmodus') : t(QN[q]) + (q === 2 && !fxOn ? t(' (ohne Effekte)') : ''); r.name = label(s => s); // the report stays German
      for (const p of names) { r.now = p; put(); $('beP').textContent = tr('{0} von {1}: Grafik {2}, {3}', ++n, names.length, label(tr), tr(p)); let c; do { hid = false; c = await cell(p); } while (hid); c[12] = Math.max(c[12], Math.round(ready)); ready = 0; r.cells.push(c); }
      if (performance.memory) r.mem = Math.round(performance.memory.usedJSHeapSize / 1048576);
    } catch (e) { r.err = e.message + ' bei ' + r.now; }
    return next(r);
  }
  if (st) run();
}
