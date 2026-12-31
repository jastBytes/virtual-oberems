// Benchmark: measures one quality level, picked before the start, on the ten camera flights of flights.js, and writes a report for copying.
// The state lives in sessionStorage (emsbachtal-bench) because the economy mode only changes with a reload; index.html reads todo[0] from it.
'use strict';
{ const K = 'emsbachtal-bench', { SCENE, TIME, set, go, grab, melt, clear } = FLIGHT, X = window.__bench || 1, now = () => performance.now(), frame = () => new Promise(requestAnimationFrame);
  // Comparing (?coarse=0 or 1): only the scene that turns and the same place without turning, picture after picture without waiting for the display, and each one is waited for (readPixels). Otherwise a fast device shows 60 pictures per second either way
  // ?upscale=0 or 1: all scenes with the resolution a device starts with, because the finest one leaves nothing to upscale
  const UPS = /[?&]upscale=/.test(location.search), CMP = /[?&]coarse=/.test(location.search), port = new MessageChannel(), one = new Uint8Array(4), beat = CMP ? () => new Promise(ok => { port.port1.onmessage = () => ok(now()); port.port2.postMessage(0); }) : frame;
  let st = null; try { st = JSON.parse(sessionStorage.getItem(K)); } catch (e) {}
  const put = () => { try { sessionStorage.setItem(K, JSON.stringify(st)); return true; } catch (e) { return false; } }, quit = () => { sessionStorage.removeItem(K); location.reload(); };
  const show = (title, text, go, stop) => { $('bench').classList.remove('off'); $('beH').textContent = title; $('beP').textContent = text; $('beGo').classList.toggle('off', !go); $('beGo').textContent = go || ''; $('beX').textContent = stop; };
  $('bBench').onclick = () => { $('menu').classList.add('off'); $('beQ').innerHTML = $('selQ').innerHTML; $('beQ').value = $('selQ').value; for (const e of ['beR', 'beDev']) $(e).classList.remove('off'); show(tr('Leistung messen'), tr('Dauert zwei bis drei Minuten. Das Spiel lädt neu und misst die gewählte Grafikstufe auf zehn belebten Kamerafahrten: bei Tag und Nacht, Regen, Nebel, Schnee und Gewitter. Eine laufende Mission geht verloren, Stempel und Bestzeiten bleiben. Bitte Bildschirm anlassen und nichts anderes öffnen. Der Bericht bleibt auf deinem Gerät, bis du ihn selbst weitergibst.'), tr('Messen'), tr('Zurück')); };
  $('beDev').onkeydown = $('beQ').onkeydown = e => e.stopPropagation(); // otherwise the game takes the letters as commands
  $('beX').onclick = () => { if (st) return quit(); $('bench').classList.add('off'); $('menu').classList.remove('off'); };
  const copy = async () => { const a = $('beT'); try { await navigator.clipboard.writeText(a.value); return true; } catch (e) { a.focus(); a.select(); return document.execCommand('copy'); } };
  $('beI').onclick = () => { copy(); issue('2_absturz.yml', { kind: 'Es ruckelt oder ist zu langsam', device: st.dev || navigator.userAgent, report: st.text }); };
  $('beGo').onclick = async () => {
    if (st) { $('beGo').textContent = tr(await copy() ? 'Kopiert' : 'Bitte von Hand kopieren'); return; }
    st = { dev: $('beDev').value.trim(), todo: [$('beQ').value === 'lite' ? 'lite' : 'full'], q: +$('beQ').value || 0, game: `Grafik ${LITE ? 'Sparmodus' : QN[ql]}, Effekte ${fxOn ? 'an' : 'aus'}, Auflösung x${+R.getPixelRatio().toFixed(2)}, Sichtweite ${viewDist()} m${S.vd ? ' (fest)' : ''}, ${fa.toFixed(1)} ms/Bild` };
    if (put()) location.reload(); else { st = null; $('beP').textContent = tr('Geht hier nicht: Der Browser erlaubt der Seite keinen Speicher.'); }
  };

  // Time the graphics chip itself needs, where the browser tells it: one question at a time, the answer comes some pictures later
  const chip = () => { const gl = R.getContext(), x = gl.getExtension('EXT_disjoint_timer_query_webgl2'), L = []; let q = null, open = false;
    return { from() { if (!x || q) return; q = gl.createQuery(); gl.beginQuery(x.TIME_ELAPSED_EXT, q); open = true; }, to() { if (open) gl.endQuery(x.TIME_ELAPSED_EXT); open = false; },
      read() { if (!q || open || !gl.getQueryParameter(q, gl.QUERY_RESULT_AVAILABLE)) return; const v = gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6; if (!gl.getParameter(x.GPU_DISJOINT_EXT) && v > 0) L.push(v); gl.deleteQuery(q); q = null; },
      forget() { L.length = 0; }, end() { if (q) gl.deleteQuery(q); q = null; L.sort((a, b) => a - b); return L.length ? +L[L.length >> 1].toFixed(1) : 'keine Angabe'; } }; };

  async function cell(name) {
    await set(name); const gl = R.getContext(), F = [], sum = [0, 0, 0, 0], when = hhmm(); let a = await beat(), t0 = 0, n = 0, hitch = 0, f0 = a, fn = 0; const s0 = a, G = chip();
    const picture = dt => { go(); const c0 = now(); step(dt); hud(dt); const c1 = now(); R.info.reset(); R.shadowMap.needsUpdate = true; G.read(); G.from(); paint(); G.to(); if (CMP) gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one); return [c1 - c0, now() - c1, R.info.render.calls, R.info.render.triangles / 1000]; };
    for (;;) { const t = await beat(), ms = t - a, warm = !t0; a = t; fn++; if (t - f0 > 500) { const f = 1000 * fn / (t - f0); $('beF').textContent = tr('{0} Bilder/s', f < 10 ? f.toFixed(1) : Math.round(f)); f0 = t; fn = 0; } /* twice a second, so that it can be read */ if (warm) hitch = Math.max(hitch, ms); else { F.push(ms); go((t - t0) / TIME / X); } // by the clock: slow devices show the whole way, too
      const v = picture(Math.min(.05, ms / 1000)); if (warm) { if (++n > (X < 1 ? 0 : 8) && t - s0 > 1500 * X) { t0 = t; clear(); G.forget(); } else if (n === 3) melt(.9); } else { v.forEach((q, i) => { sum[i] += q; }); if (t - t0 > TIME * X && F.length > (X < 1 ? 0 : 3)) break; } }
    grab(); // the next scene comes through this picture while it warms up
    if (gl.isContextLost()) throw new Error('Grafikkontext verloren');
    const N = F.length, all = F.reduce((x, y) => x + y, 0); F.sort((x, y) => x - y); const f1 = v => +v.toFixed(1), [lo, dr, calls, tri] = sum.map(v => v / N);
    return [name, when, +(1000 * N / all).toFixed(1000 * N < all ? 3 : 1), f1(all / N), f1(F[Math.floor((N - 1) * .95)]), f1(F[N - 1]), f1(lo), f1(dr), Math.round(calls), Math.round(tri), $('gl').width + 'x' + $('gl').height, viewDist(), Math.round(hitch), G.end(), Math.round(100 * F.filter(v => v > 20).length / N), inner()];
  }
  const inner = () => Math.round($('gl').width * FINER.k) + 'x' + Math.round($('gl').height * FINER.k); // what the scene is drawn with, less than the canvas while upscaling

  // What slows this device down? The same picture again and again, each time with one thing changed. Not held back by the display, and each picture is waited for (readPixels), so only the differences count
  async function compare(name, row) {
    await set(name); clear(); const gl = R.getContext(), o = R.getPixelRatio(), v0 = vi, less = f => () => { R.setPixelRatio(o * f); size(); }, tick = () => new Promise(ok => { port.port1.onmessage = ok; port.port2.postMessage(0); });
    const V = [['wie gemessen'], ['halb so viele Pixel', less(Math.SQRT1_2)], ['ein Sechzehntel der Pixel', less(.25)], ...ql && !LOWEND && fx ? [['ohne MSAA', () => fx.msaa(false)]] : [], ...ql ? [['Schatten in jedem Bild neu', () => {}, 1], ['kurze Sicht', () => { vi = VMIN; }]] : [], ['wie gemessen, noch einmal']];
    for (const [what, on, stale] of V) { if (on) on(); const T = [], C = [], D = [], K3 = [], G = chip(); let n = 0, t0 = 0; const s0 = now();
      for (;;) { go(.5); step(1 / 60); if (stale) SH.stale = true; R.info.reset(); R.shadowMap.needsUpdate = true; const a = now(); G.read(); G.from(); paint(); G.to(); const b = now(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, one); const c = now(); await tick();
        if (!t0) { if (++n >= (X < 1 ? 1 : 8) && c - s0 > 700 * X) { t0 = c; G.forget(); } continue; } T.push(c - a); C.push(b - a); D.push(R.info.render.calls); K3.push(R.info.render.triangles / 1000); if (c - t0 > 1000 * X && T.length > (X < 1 ? 0 : 5)) break; }
      if (gl.isContextLost()) throw new Error('Grafikkontext verloren'); G.read(); const mid = L => +L.sort((x, y) => x - y)[L.length >> 1].toFixed(1);
      row([name, what, mid(T), mid(C), G.end(), mid(D), Math.round(mid(K3)), inner(), viewDist()]); vi = v0; if (fx) fx.msaa(true); R.setPixelRatio(o); size(); }
  }

  async function device() {
    const gl = R.getContext(), e = gl.getExtension('WEBGL_debug_renderer_info'), n = navigator, u = n.userAgentData; let h = {}, b = null; try { if (u) h = await u.getHighEntropyValues(['platform', 'platformVersion', 'model', 'architecture', 'bitness']); } catch (_) {} try { if (n.getBattery) b = await n.getBattery(); } catch (_) {}
    return ['Browser: ' + n.userAgent, 'System: ' + ([h.platform, h.platformVersion, h.model, h.architecture, h.bitness && h.bitness + ' Bit'].filter(Boolean).join(' ') || 'keine Angabe'),
      'Grafik: ' + gl.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : gl.RENDERER) + ' / ' + gl.getParameter(e ? e.UNMASKED_VENDOR_WEBGL : gl.VENDOR) + ', Texturen bis ' + gl.getParameter(gl.MAX_TEXTURE_SIZE),
      'Prozessor: ' + (n.hardwareConcurrency || '?') + ' Kerne, Arbeitsspeicher: ' + (n.deviceMemory ? n.deviceMemory + ' GB (gerundet, vom Browser gedeckelt)' : 'keine Angabe'),
      `Anzeige: Bildschirm ${screen.width}x${screen.height}, Fenster ${innerWidth}x${innerHeight}, Pixelfaktor ${+devicePixelRatio.toFixed(2)}, Touch ${touch ? 'ja' : 'nein'}`, 'Akku: ' + (b ? Math.round(b.level * 100) + ' %, ' + (b.charging ? 'am Strom' : 'nicht am Strom') : 'keine Angabe')];
  }

  const report = (info, r) => ['Virtual Oberems Leistungsbericht 8, ' + new Date().toISOString().slice(0, 16).replace('T', ' ') + ' UTC, Version ' + VERSION + ', Spiel vom ' + document.lastModified, 'Gerät: ' + (st.dev || 'keine Angabe'), ...info, 'Im Spiel vor der Messung: ' + st.game, 'Gemessen: Grafik ' + (r.name || (r.look === 'lite' ? 'Sparmodus' : QN[st.q])) + ', Jahreszeit ' + ['Winter', 'Frühling', 'Sommer', 'Herbst'][SEA] + (LITE || !st.q ? '' : `, ${UPS ? `Szene mit Faktor ${PR[PI0]}, ${FINER.on ? 'hochgerechnet' : 'nicht hochgerechnet'}` : 'feinste Auflösung'} und größte Sichtweite`) + (CMP ? ', bei schneller Drehung ' + (BLUR.coarse ? 'gröber' : 'nicht gröber') + ', ohne Bildschirmtakt' : ''),
    ...(r.load ? [`Geladen in ${r.load} s, Bildschirm ${r.hz} Hz` + (r.mem ? `, JS-Speicher ${r.mem} MB` : '')] : []), ...(r.err ? ['ABGEBROCHEN: ' + r.err] : []),
    ...(r.cells.length ? ['', 'Szene | Uhrzeit | Bilder/s | ms Mittel | ms 95% | ms max | ms Logik | ms Zeichnen (CPU) | Zeichenaufrufe | Tsd. Dreiecke | Auflösung | m Sichtweite | ms Ruckler am Anfang | ms Grafikchip | % der Bilder über 20 ms | Szene innen', ...r.cells.map(c => c.join(' | '))] : []),
    ...((r.cmp || []).length ? ['', 'Was bremst? Stehendes Bild, ohne Bildschirmtakt, nur die Unterschiede zählen', 'Szene | Änderung | ms Bild | ms Zeichnen (CPU) | ms Grafikchip | Zeichenaufrufe | Tsd. Dreiecke | Szene innen | m Sichtweite', ...r.cmp.map(c => c.join(' | '))] : [])].join('\n');
  const finish = () => { $('beT').value = st.text; $('beT').classList.remove('off'); $('beI').classList.remove('off'); $('bench').classList.remove('run'); show(tr('Messung fertig'), tr('Bericht kopieren und einfügen, wo du ihn brauchst, oder direkt melden. Bei GitHub ist er öffentlich, und du brauchst dort ein Konto.'), tr('Kopieren'), tr('Zurück zum Spiel')); };

  async function run() {
    window.__hold = 1; addEventListener('keydown', e => e.stopImmediatePropagation(), true); addEventListener('webglcontextlost', e => e.stopPropagation(), true); /* game.js would save the borrowed stamps; cell() notes the loss */ $('start').classList.add('off'); if (st.text) return finish();
    const next = async r => { clear(); delete st.at; st.todo = []; st.text = report(await device(), r); put(); finish(); };
    const look = st.todo[0]; if (st.at) return next(Object.assign(st.at, { err: 'Seite neu geladen oder abgestürzt bei ' + st.at.now })); // the page died while measuring: note it
    if ((look === 'lite') !== LITE) return next({ look, cells: [], err: 'Der Modus startet auf diesem Gerät nicht' });
    const r = st.at = { look, cells: [], now: 'Vorbereitung', load: +(now() / 1000).toFixed(1) }; put(); $('bench').classList.add('run'); show(tr('Messung läuft'), tr('Vorbereitung …'), '', tr('Abbrechen'));
    try { await navigator.wakeLock.request('screen'); } catch (e) {}
    try {
      let hid = false; document.addEventListener('visibilitychange', () => { hid = true; }); const w = now(); while (now() - w < 1000 || !PHOTO.ok && now() - w < 15000) await frame(); // shaders and the ground picture come a little later
      const G = []; let a = await frame(); for (let i = 0; i < 30; i++) { const t = await frame(); G.push(t - a); a = t; } G.sort((x, y) => x - y); r.hz = Math.round(1000 / G[15]);
      endTitle(); playing = true; paused = false; live = false; $('ui').classList.remove('off'); $('ui').style.visibility = $('msg').style.visibility = 'hidden'; R.info.autoReset = false; S = { ...S, st: Object.fromEntries(STAMPS.map(s => [s.n, 1])), tips: TIPS.length, blur: 1 }; delete S.vd; // only in memory: no stamps are collected on the way and no tips shown, both would save this copy, the page reloads afterwards
      const q = LITE ? 0 : st.q, names = CMP ? ['Dorf', 'Schwenk'] : Object.keys(SCENE); pi = UPS ? PI0 : PR.length - 1; vi = VD.length - 1; let ready = await shaders(q), n = 0; quality(q); // the finest resolution and widest view that the automatic can reach, always the same, so that reports can be compared
      const label = t => LITE ? t('Sparmodus') : t(QN[q]) + (q === 2 && !fxOn ? t(' (ohne Effekte)') : ''); r.name = label(s => s); // the report stays German
      for (const p of names) { r.now = p; put(); $('beP').textContent = tr('{0} von {1}: Grafik {2}, {3}', ++n, names.length, label(tr), tr(p)); let c; do { hid = false; c = await cell(p); } while (hid); c[12] = Math.max(c[12], Math.round(ready)); ready = 0; r.cells.push(c); }
      if (!CMP) { r.cmp = []; for (const p of ['Dorf', 'Nacht']) { r.now = 'Vergleich ' + p; put(); $('beF').textContent = ''; /* it does not follow the display here, so this would not be the rate of the game */ $('beP').textContent = tr('Vergleich: was bremst? {0}', tr(p)); await compare(p, c => { r.cmp.push(c); put(); }); } }
      if (performance.memory) r.mem = Math.round(performance.memory.usedJSHeapSize / 1048576);
    } catch (e) { r.err = e.message + ' bei ' + r.now; }
    return next(r);
  }
  if (st) run();
}
