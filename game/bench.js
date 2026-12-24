// Benchmark: measures every quality level in both looks at three fixed places and writes a report for copying.
// The state lives in sessionStorage (emsbachtal-bench) because the look only changes with a reload; index.html reads todo[0] from it.
'use strict';
{ const K = 'emsbachtal-bench', LOOK = { real: 'realistisch', painted: 'gemalt' }, X = window.__bench || 1, now = () => performance.now(), frame = () => new Promise(requestAnimationFrame);
  let st = null; try { st = JSON.parse(sessionStorage.getItem(K)); } catch (e) {}
  const put = () => { try { sessionStorage.setItem(K, JSON.stringify(st)); return true; } catch (e) { return false; } }, quit = () => { sessionStorage.removeItem(K); location.reload(); };
  const show = (title, text, go, stop) => { $('bench').classList.remove('off'); $('beH').textContent = title; $('beP').textContent = text; $('beGo').classList.toggle('off', !go); $('beGo').textContent = go || ''; $('beX').textContent = stop; };
  $('bBench').onclick = () => { $('menu').classList.add('off'); $('beDev').classList.remove('off'); show('Leistung messen', 'Dauert etwa drei Minuten. Das Spiel lädt dabei neu und misst alle Grafikstufen in beiden Stilen. Eine laufende Mission geht verloren, Stempel und Bestzeiten bleiben. Bitte Bildschirm anlassen und nichts anderes öffnen. Der Bericht bleibt auf deinem Gerät, bis du ihn selbst weitergibst.', 'Messen', 'Zurück'); };
  $('beDev').onkeydown = e => e.stopPropagation(); // otherwise the game takes the letters as commands
  $('beX').onclick = () => { if (st) return quit(); $('bench').classList.add('off'); $('menu').classList.remove('off'); };
  $('beGo').onclick = async () => {
    if (st) { const a = $('beT'); let ok = true; try { await navigator.clipboard.writeText(a.value); } catch (e) { a.focus(); a.select(); ok = document.execCommand('copy'); } $('beGo').textContent = ok ? 'Kopiert' : 'Bitte von Hand kopieren'; return; }
    const a = REAL ? 'real' : 'painted'; st = { dev: $('beDev').value.trim(), todo: [a, REAL ? 'painted' : 'real'], runs: [], game: `Stil ${LOOK[a]}, Grafik ${QN[S.q]}, Effekte ${fxOn ? 'an' : 'aus'}, Auflösung x${+R.getPixelRatio().toFixed(2)}, Sichtweite ${viewDist()} m${S.vd ? ' (fest)' : ''}, ${fa.toFixed(1)} ms/Bild` };
    if (put()) location.reload(); else { st = null; $('beP').textContent = 'Geht hier nicht: Der Browser erlaubt der Seite keinen Speicher.'; }
  };

  // Places: u = seconds since the start of the scene. The path is the same on every device
  const along = (way, d) => { let i = 1, L = 0; for (; i < way.length; i++) { L = Math.hypot(way[i][0] - way[i - 1][0], way[i][1] - way[i - 1][1]); if (d < L || i === way.length - 1) break; d -= L; } const a = way[i - 1], b = way[i], f = Math.min(1, d / L); P.x = lerp(a[0], b[0], f); P.z = lerp(a[1], b[1], f); P.y = surf(P.x, P.z) + .02; P.vy = 0; P.a = yaw = Math.atan2(b[0] - a[0], b[1] - a[1]); pitch = .2; };
  const near0 = main.reduce((m, p, i) => Math.hypot(p[0] - START[0], p[1] - START[1]) < Math.hypot(main[m][0] - START[0], main[m][1] - START[1]) ? i : m, 0), street = main.slice(Math.min(near0, main.length - 30)), track = HIKE.slice(HIKE.length >> 1);
  const PLACE = { Dorf: u => along(street, u * 8), Wald: u => along(track, u * 8), Luft: u => { const a = u * .07, r = 350; ride = GL; P.g.visible = false; Object.assign(GL, { x: START[0] + Math.sin(a) * r, z: START[1] + Math.cos(a) * r, a: a + Math.PI / 2 + .5, v: 25, p: 0, b: 0, air: 1, w: 0 }); GL.y = H(...START) + 130; yaw = GL.a; pitch = .2; } };

  async function cell(place) {
    ride = null; P.g.visible = true; tod = .5; snow = rain = false; GU.uRain.value = GU.uWet.value = 0; const gl = R.getContext(), px = new Uint8Array(4), F = []; let a = await frame(), t0 = 0; const s0 = a; let u = 0, n = 0, hitch = 0, lo = 0, dr = 0;
    for (;;) { const t = await frame(), ms = t - a, dt = Math.min(.05, ms / 1000); a = t; u += dt; dragT = 9; PLACE[place](u);
      const warm = !t0; if (warm) hitch = Math.max(hitch, ms); else F.push(ms);
      const c0 = now(); step(dt); hud(dt); const c1 = now(); R.info.reset(); R.shadowMap.needsUpdate = true; paint(); const c2 = now();
      if (warm) { if (++n > 8 && t - s0 > 1500 * X) t0 = t; } else { lo += c1 - c0; dr += c2 - c1; if (t - t0 > 4000 * X && F.length > 3) break; } }
    const info = R.info.render, calls = info.calls, tri = info.triangles;
    // Without the screen's frame limit: one picture after the other, reading a pixel waits until the graphics chip is done
    const sync = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); sync(); const b0 = now(); let k = 0; do { R.shadowMap.needsUpdate = true; paint(); sync(); k++; } while (now() - b0 < 1000 * X || k < 3); const raw = (now() - b0) / k;
    if (gl.isContextLost()) throw new Error('Grafikkontext verloren');
    const N = F.length, sum = F.reduce((x, y) => x + y, 0); F.sort((x, y) => x - y); const f1 = v => +v.toFixed(1);
    return [place, f1(1000 * N / sum), f1(sum / N), f1(F[Math.floor((N - 1) * .95)]), f1(F[N - 1]), f1(raw), f1(lo / N), f1(dr / N), calls, Math.round(tri / 1000), $('gl').width + 'x' + $('gl').height, Math.round(hitch)];
  }

  async function device() {
    const gl = R.getContext(), e = gl.getExtension('WEBGL_debug_renderer_info'), n = navigator, u = n.userAgentData; let h = {}, b = null; try { if (u) h = await u.getHighEntropyValues(['platform', 'platformVersion', 'model', 'architecture', 'bitness']); } catch (_) {} try { if (n.getBattery) b = await n.getBattery(); } catch (_) {}
    return ['Browser: ' + n.userAgent, 'System: ' + ([h.platform, h.platformVersion, h.model, h.architecture, h.bitness && h.bitness + ' Bit'].filter(Boolean).join(' ') || 'keine Angabe'),
      'Grafik: ' + gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : gl.RENDERER) + ' / ' + gl.getParameter(e ? e.UNMASKED_VENDOR_WEBGL : gl.VENDOR) + ', Texturen bis ' + gl.getParameter(gl.MAX_TEXTURE_SIZE),
      'Prozessor: ' + (n.hardwareConcurrency || '?') + ' Kerne, Arbeitsspeicher: ' + (n.deviceMemory ? n.deviceMemory + ' GB (gerundet, vom Browser gedeckelt)' : 'keine Angabe'),
      `Anzeige: Bildschirm ${screen.width}x${screen.height}, Fenster ${innerWidth}x${innerHeight}, Pixelfaktor ${+devicePixelRatio.toFixed(2)}, Touch ${touch ? 'ja' : 'nein'}`, 'Akku: ' + (b ? Math.round(b.level * 100) + ' %, ' + (b.charging ? 'am Strom' : 'nicht am Strom') : 'keine Angabe')];
  }

  const report = info => ['Emsbachtal Leistungsbericht 1, ' + new Date().toISOString().slice(0, 16).replace('T', ' ') + ' UTC, Spiel vom ' + document.lastModified, 'Gerät: ' + (st.dev || 'keine Angabe'), ...info, 'Im Spiel vor der Messung: ' + st.game, 'Szene: ' + ['Winter', 'Frühling', 'Sommer', 'Herbst'][SEA] + ', 12 Uhr, trocken, Auflösung und Sichtweite fest',
    ...st.runs.flatMap(r => ['', `Stil ${LOOK[r.look]}` + (r.load ? `: geladen in ${r.load} s, Bildschirm ${r.hz} Hz, Sichtweite ${r.vd} m` + (r.mem ? `, JS-Speicher ${r.mem} MB` : '') : ''), ...(r.err ? ['ABGEBROCHEN: ' + r.err] : []), ...(r.cells.length ? ['Grafik | Ort | Bilder/s | ms Mittel | ms 95% | ms max | ms ungebremst | ms Logik | ms Zeichnen (CPU) | Zeichenaufrufe | Tsd. Dreiecke | Auflösung | ms Ruckler beim Umschalten', ...r.cells.map(c => c.join(' | '))] : [])])].join('\n');
  const finish = () => { $('beT').value = st.text; $('beT').classList.remove('off'); $('bench').classList.remove('run'); show('Messung fertig', 'Bericht kopieren und einfügen, wo du ihn brauchst.', 'Kopieren', 'Zurück zum Spiel'); };

  async function run() {
    window.__hold = 1; addEventListener('keydown', e => e.stopImmediatePropagation(), true); addEventListener('webglcontextlost', e => e.stopPropagation(), true); /* game.js would save the borrowed stamps; cell() notes the loss */ $('start').classList.add('off'); if (st.text) return finish();
    const next = async r => { st.runs.push(r); delete st.at; st.todo.shift(); if (!st.todo.length) st.text = report(await device()); put(); if (st.todo.length) location.reload(); else finish(); };
    const look = st.todo[0]; if (st.at) return next(Object.assign(st.at, { err: 'Seite neu geladen oder abgestürzt bei ' + st.at.now })); // the page died while measuring: note it and go on with the next look
    if ((look === 'real') !== REAL) return next({ look, cells: [], err: 'Der Stil startet auf diesem Gerät nicht' });
    const r = st.at = { look, cells: [], now: 'Vorbereitung', load: +(now() / 1000).toFixed(1) }; put(); $('bench').classList.add('run'); show('Messung läuft', 'Vorbereitung …', '', 'Abbrechen');
    try { await navigator.wakeLock.request('screen'); } catch (e) {}
    try {
      let hid = false; document.addEventListener('visibilitychange', () => { hid = true; }); const w = now(); while (now() - w < 1000 || !PHOTO.ok && now() - w < 15000) await frame(); // shaders and the ground picture come a little later
      const G = []; let a = await frame(); for (let i = 0; i < 30; i++) { const t = await frame(); G.push(t - a); a = t; } G.sort((x, y) => x - y); r.hz = Math.round(1000 / G[15]);
      playing = true; paused = false; live = false; $('ui').classList.remove('off'); R.info.autoReset = false; S = { ...S, st: Object.fromEntries(STAMPS.map(s => [s.n, 1])) }; delete S.vd; // only in memory: no stamps are collected on the way, the page reloads afterwards
      const qs = touch ? [1, 0] : [2, 1, 0], total = 2 * qs.length * 3; let n = st.runs.length * qs.length * 3;
      for (const q of qs) { quality(q); if (q === qs[0]) r.vd = viewDist(); const name = QN[q] + (q === 2 && !fxOn ? ' (ohne Effekte)' : '');
        for (const p in PLACE) { r.now = QN[q] + ', ' + p; put(); $('beP').textContent = `${++n} von ${total}: Stil ${LOOK[look]}, Grafik ${QN[q]}, ${p}`; let c; do { hid = false; c = await cell(p); } while (hid); r.cells.push([name, ...c]); } }
      if (performance.memory) r.mem = Math.round(performance.memory.usedJSHeapSize / 1048576);
    } catch (e) { r.err = e.message + ' bei ' + r.now; }
    return next(r);
  }
  if (st) run();
}
