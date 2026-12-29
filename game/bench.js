// Benchmark: measures every quality level, then the economy mode, at three fixed places, one of them also in rain, and writes a report for copying.
// The state lives in sessionStorage (emsbachtal-bench) because the economy mode only changes with a reload; index.html reads todo[0] from it.
'use strict';
{ const K = 'emsbachtal-bench', LOOK = { full: 'normal', lite: 'Sparmodus' }, X = window.__bench || 1, now = () => performance.now(), frame = () => new Promise(requestAnimationFrame);
  let st = null; try { st = JSON.parse(sessionStorage.getItem(K)); } catch (e) {}
  const put = () => { try { sessionStorage.setItem(K, JSON.stringify(st)); return true; } catch (e) { return false; } }, quit = () => { sessionStorage.removeItem(K); location.reload(); };
  const show = (title, text, go, stop) => { $('bench').classList.remove('off'); $('beH').textContent = title; $('beP').textContent = text; $('beGo').classList.toggle('off', !go); $('beGo').textContent = go || ''; $('beX').textContent = stop; };
  $('bBench').onclick = () => { $('menu').classList.add('off'); $('beDev').classList.remove('off'); show(tr('Leistung messen'), tr('Dauert drei bis vier Minuten. Das Spiel lädt dabei neu und misst alle Grafikstufen und den Sparmodus. Eine laufende Mission geht verloren, Stempel und Bestzeiten bleiben. Bitte Bildschirm anlassen und nichts anderes öffnen. Der Bericht bleibt auf deinem Gerät, bis du ihn selbst weitergibst.'), tr('Messen'), tr('Zurück')); };
  $('beDev').onkeydown = e => e.stopPropagation(); // otherwise the game takes the letters as commands
  $('beX').onclick = () => { if (st) return quit(); $('bench').classList.add('off'); $('menu').classList.remove('off'); };
  const copy = async () => { const a = $('beT'); try { await navigator.clipboard.writeText(a.value); return true; } catch (e) { a.focus(); a.select(); return document.execCommand('copy'); } };
  $('beI').onclick = () => { copy(); issue('2_absturz.yml', { kind: 'Es ruckelt oder ist zu langsam', device: st.dev || navigator.userAgent, report: st.text }); };
  $('beGo').onclick = async () => {
    if (st) { $('beGo').textContent = tr(await copy() ? 'Kopiert' : 'Bitte von Hand kopieren'); return; }
    st = { dev: $('beDev').value.trim(), todo: ['full', 'lite'], runs: [], game: `Modus ${LOOK[LITE ? 'lite' : 'full']}, Grafik ${QN[S.eco ? 0 : S.q]}, Effekte ${fxOn ? 'an' : 'aus'}, Auflösung x${+R.getPixelRatio().toFixed(2)}, Sichtweite ${viewDist()} m${S.vd ? ' (fest)' : ''}, ${fa.toFixed(1)} ms/Bild` };
    if (put()) location.reload(); else { st = null; $('beP').textContent = tr('Geht hier nicht: Der Browser erlaubt der Seite keinen Speicher.'); }
  };

  // Places: u = seconds since the start of the scene. The path is the same on every device
  const along = (way, d) => { let i = 1, L = 0; for (; i < way.length; i++) { L = Math.hypot(way[i][0] - way[i - 1][0], way[i][1] - way[i - 1][1]); if (d < L || i === way.length - 1) break; d -= L; } const a = way[i - 1], b = way[i], f = Math.min(1, d / L); P.x = lerp(a[0], b[0], f); P.z = lerp(a[1], b[1], f); P.y = surf(P.x, P.z) + .02; P.vy = 0; P.a = yaw = Math.atan2(b[0] - a[0], b[1] - a[1]); pitch = .2; };
  const near0 = main.reduce((m, p, i) => Math.hypot(p[0] - START[0], p[1] - START[1]) < Math.hypot(main[m][0] - START[0], main[m][1] - START[1]) ? i : m, 0), street = main.slice(Math.min(near0, main.length - 30)), track = HIKE.slice(HIKE.length >> 1);
  const PLACE = { Dorf: u => along(street, u * 8), Wald: u => along(track, u * 8), Luft: u => { const a = u * .07, r = 350; ride = GL; P.g.visible = false; Object.assign(GL, { x: START[0] + Math.sin(a) * r, z: START[1] + Math.cos(a) * r, a: a + Math.PI / 2 + .5, v: 25, p: 0, b: 0, air: 1, w: 0 }); GL.y = H(...START) + 130; yaw = GL.a; pitch = .2; } };

  PLACE.Regen = PLACE.Dorf; // the same street, wet

  async function cell(place) {
    ride = null; P.g.visible = true; tod = .5; snow = false; rain = place === 'Regen'; WX.pick(false, false); GU.uFogA.value = GU.uGust.value = 0; GU.uRain.value = GU.uWet.value = rain ? 1 : 0; const gl = R.getContext(), F = [], sum = [0, 0, 0, 0]; let a = await frame(), t0 = 0, u = 0, n = 0, hitch = 0; const s0 = a;
    const picture = dt => { u += dt; dragT = 9; PLACE[place](u); const c0 = now(); step(dt); hud(dt); const c1 = now(); R.info.reset(); R.shadowMap.needsUpdate = true; paint(); return [c1 - c0, now() - c1, R.info.render.calls, R.info.render.triangles / 1000]; };
    for (;;) { const t = await frame(), ms = t - a, warm = !t0; a = t; if (warm) hitch = Math.max(hitch, ms); else F.push(ms);
      const v = picture(Math.min(.05, ms / 1000)); if (warm) { if (++n > (X < 1 ? 0 : 8) && t - s0 > 1500 * X) t0 = t; } else { v.forEach((q, i) => { sum[i] += q; }); if (t - t0 > 3000 * X && F.length > (X < 1 ? 0 : 3)) break; } }
    if (gl.isContextLost()) throw new Error('Grafikkontext verloren');
    const N = F.length, all = F.reduce((x, y) => x + y, 0); F.sort((x, y) => x - y); const f1 = v => +v.toFixed(1), [lo, dr, calls, tri] = sum.map(v => v / N);
    return [place, +(1000 * N / all).toFixed(1000 * N < all ? 3 : 1), f1(all / N), f1(F[Math.floor((N - 1) * .95)]), f1(F[N - 1]), f1(lo), f1(dr), Math.round(calls), Math.round(tri), $('gl').width + 'x' + $('gl').height, viewDist(), Math.round(hitch)];
  }

  // Load test: more and more pixels until the frame rate really drops. A step that fails is measured again, so that one hiccup does not end the test.
  // measure(f) = pictures per second with f times the pixels, 0 = the device cannot make a picture that large. first = without additional load
  const ramp = async (measure, first, goal) => { if (first < goal) return { f: 0 }; let f = 1; for (const k of [1.5, 2, 3, 4, 6, 8, 12, 16]) { let v = await measure(k); if (v && v < goal) v = await measure(k); if (!v) return { f, end: 1 }; if (v < goal) return { f }; f = k; } return { f, end: 1 }; };
  window.BENCH = { ramp };

  async function device() {
    const gl = R.getContext(), e = gl.getExtension('WEBGL_debug_renderer_info'), n = navigator, u = n.userAgentData; let h = {}, b = null; try { if (u) h = await u.getHighEntropyValues(['platform', 'platformVersion', 'model', 'architecture', 'bitness']); } catch (_) {} try { if (n.getBattery) b = await n.getBattery(); } catch (_) {}
    return ['Browser: ' + n.userAgent, 'System: ' + ([h.platform, h.platformVersion, h.model, h.architecture, h.bitness && h.bitness + ' Bit'].filter(Boolean).join(' ') || 'keine Angabe'),
      'Grafik: ' + gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : gl.RENDERER) + ' / ' + gl.getParameter(e ? e.UNMASKED_VENDOR_WEBGL : gl.VENDOR) + ', Texturen bis ' + gl.getParameter(gl.MAX_TEXTURE_SIZE),
      'Prozessor: ' + (n.hardwareConcurrency || '?') + ' Kerne, Arbeitsspeicher: ' + (n.deviceMemory ? n.deviceMemory + ' GB (gerundet, vom Browser gedeckelt)' : 'keine Angabe'),
      `Anzeige: Bildschirm ${screen.width}x${screen.height}, Fenster ${innerWidth}x${innerHeight}, Pixelfaktor ${+devicePixelRatio.toFixed(2)}, Touch ${touch ? 'ja' : 'nein'}`, 'Akku: ' + (b ? Math.round(b.level * 100) + ' %, ' + (b.charging ? 'am Strom' : 'nicht am Strom') : 'keine Angabe')];
  }

  const report = info => ['Virtual Oberems Leistungsbericht 4, ' + new Date().toISOString().slice(0, 16).replace('T', ' ') + ' UTC, Version ' + (BUILD || 'lokal') + ', Spiel vom ' + document.lastModified, 'Gerät: ' + (st.dev || 'keine Angabe'), ...info, 'Im Spiel vor der Messung: ' + st.game, 'Szene: ' + ['Winter', 'Frühling', 'Sommer', 'Herbst'][SEA] + ', 12 Uhr, Auflösung und Sichtweite je Stufe fest',
    ...st.runs.flatMap(r => ['', `Modus ${LOOK[r.look]}` + (r.load ? `: geladen in ${r.load} s, Bildschirm ${r.hz} Hz` + (r.mem ? `, JS-Speicher ${r.mem} MB` : '') : ''), ...(r.load2 ? ['Belastungstest: ' + r.load2] : []), ...(r.err ? ['ABGEBROCHEN: ' + r.err] : []), ...(r.cells.length ? ['Grafik | Ort | Bilder/s | ms Mittel | ms 95% | ms max | ms Logik | ms Zeichnen (CPU) | Zeichenaufrufe | Tsd. Dreiecke | Auflösung | m Sichtweite | ms Ruckler beim Umschalten', ...r.cells.map(c => c.join(' | '))] : [])])].join('\n');
  const finish = () => { $('beT').value = st.text; $('beT').classList.remove('off'); $('beI').classList.remove('off'); $('bench').classList.remove('run'); show(tr('Messung fertig'), tr('Bericht kopieren und einfügen, wo du ihn brauchst, oder direkt melden. Bei GitHub ist er öffentlich, und du brauchst dort ein Konto.'), tr('Kopieren'), tr('Zurück zum Spiel')); };

  async function run() {
    window.__hold = 1; addEventListener('keydown', e => e.stopImmediatePropagation(), true); addEventListener('webglcontextlost', e => e.stopPropagation(), true); /* game.js would save the borrowed stamps; cell() notes the loss */ $('start').classList.add('off'); if (st.text) return finish();
    const next = async r => { st.runs.push(r); delete st.at; st.todo.shift(); if (!st.todo.length) st.text = report(await device()); put(); if (st.todo.length) location.reload(); else finish(); };
    const look = st.todo[0]; if (st.at) return next(Object.assign(st.at, { err: 'Seite neu geladen oder abgestürzt bei ' + st.at.now })); // the page died while measuring: note it and go on with the next look
    if ((look === 'lite') !== LITE) return next({ look, cells: [], err: 'Der Modus startet auf diesem Gerät nicht' });
    const r = st.at = { look, cells: [], now: 'Vorbereitung', load: +(now() / 1000).toFixed(1) }; put(); $('bench').classList.add('run'); show(tr('Messung läuft'), tr('Vorbereitung …'), '', tr('Abbrechen'));
    try { await navigator.wakeLock.request('screen'); } catch (e) {}
    try {
      let hid = false; document.addEventListener('visibilitychange', () => { hid = true; }); const w = now(); while (now() - w < 1000 || !PHOTO.ok && now() - w < 15000) await frame(); // shaders and the ground picture come a little later
      const G = []; let a = await frame(); for (let i = 0; i < 30; i++) { const t = await frame(); G.push(t - a); a = t; } G.sort((x, y) => x - y); r.hz = Math.round(1000 / G[15]);
      endTitle(); playing = true; paused = false; live = false; $('ui').classList.remove('off'); R.info.autoReset = false; S = { ...S, st: Object.fromEntries(STAMPS.map(s => [s.n, 1])), tips: TIPS.length }; delete S.vd; // only in memory: no stamps are collected on the way and no tips shown, both would save this copy, the page reloads afterwards
      const top = LITE ? 0 : 2, qs = LITE ? [[0, 0]] : touch ? [[2, 1], [1, 1], [1, 0], [0, 0]] : [[2, 1], [2, 0], [1, 0], [0, 0]], full = 4 * Object.keys(PLACE).length, p0 = PI0, v0 = VI0; let n = st.runs.length * full; // the first level is the most the automatic can reach: finest resolution, widest view
      for (const [q, most] of qs) { pi = most ? PR.length - 1 : p0; vi = most ? VD.length - 1 : v0; let ready = await shaders(q); quality(q); const label = t => t(QN[q]) + (most ? t(' voll') : '') + (q === 2 && !fxOn ? t(' (ohne Effekte)') : ''), name = label(s => s); // the report stays German, so that reports can be compared
        for (const p in PLACE) { r.now = name + ', ' + p; put(); $('beP').textContent = tr('{0} von {1}: Modus {2}, Grafik {3}, {4}', ++n, full + Object.keys(PLACE).length, tr(LOOK[look]), label(tr), tr(p)); let c; do { hid = false; c = await cell(p); } while (hid); c[11] = Math.max(c[11], Math.round(ready)); ready = 0; r.cells.push([name, ...c]); } }
      const goal = window.__benchGoal || .93 * Math.min(60, r.hz), hold = Math.min(60, r.hz), gl = R.getContext(), side = Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE), gl.getParameter(gl.MAX_RENDERBUFFER_SIZE)); pi = PR.length - 1; vi = VD.length - 1; quality(top);
      const gw = $('gl').width, gh = $('gl').height, l = await ramp(async f => { const k = Math.sqrt(f); if (gw * gh * f > 16e6 || Math.max(gw, gh) * k > side) return 0; // more than 16 million pixels could use up the memory
        r.now = 'Belastungstest x' + f; put(); $('beP').textContent = tr('Modus {0}, Belastungstest: {1}-fache Pixelzahl', tr(LOOK[look]), f); R.setPixelRatio(PR[pi] * k); size(); if (gl.drawingBufferWidth !== $('gl').width || gl.drawingBufferHeight !== $('gl').height) return 0;
        let c; do { hid = false; c = await cell('Regen'); } while (hid); r.cells.push(['Last x' + f, ...c]); return c[1]; }, r.cells.find(c => c[1] === 'Regen')[2], goal);
      r.load2 = !l.f ? `schon die höchste Stufe schafft bei Regen keine ${hold} Bilder/s` : `hält ${hold} Bilder/s bis zur ${l.f}-fachen Pixelzahl der höchsten Stufe` + (l.end ? ' (mindestens, mehr Pixel lässt der Test nicht zu)' : '');
      if (performance.memory) r.mem = Math.round(performance.memory.usedJSHeapSize / 1048576);
    } catch (e) { r.err = e.message + ' bei ' + r.now; }
    return next(r);
  }
  if (st) run();
}
