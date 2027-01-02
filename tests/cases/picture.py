# The picture by day on a desktop: far shadows, averaging, brightness, weather, mirrors, walls
pg = page(480, 300)  # the picture counts here, a small one will do
E = pg.evaluate
pg.click("#go"); E("live = false; tod = .4; [P.x, P.z] = [CHURCH.x + 5, CHURCH.z]; P.y = surf(P.x, P.z); sim(.2); quality(2)")

# Far shadows: the coarse map is drawn, stays while the player is near and follows when they are far away, at most three pictures later (never together with the fine map)
E("window.M1 = () => GU.uFM.value.elements.join(); window.DRAW4 = () => { for (let i = 0; i < 4; i++) { sim(.1); draw(); } }; DRAW4(); window.A1 = M1(); P.x += 5; DRAW4()")
check("far shadows stay for small steps", E("A1 === M1() && !GU.uFM.value.equals(new THREE.Matrix4())"))
E("P.x += 300; DRAW4()"); check("far shadows follow the player", E("A1 !== M1()"))

# Fine shadows: when the player moves on, the map moves by whole pixels, otherwise the edges of all shadows jump
got = E("""(() => { const at = () => { light(); sun.updateMatrixWorld(); sun.target.updateMatrixWorld(); sun.shadow.updateMatrices(sun); const v = new THREE.Vector3(P.x0, H(P.x0, P.z0), P.z0).project(sun.shadow.camera), n = sun.shadow.mapSize.x / 2; return [v.x * n, v.y * n]; };
  P.x0 = P.x; P.z0 = P.z; const x = P.x, z = P.z, y = P.y, a = (SH.stale = true, at()) /* with the sun of this moment, like those after it */, L = []; for (const [i, j, k] of [[5, 0, 0], [0, 9, 0], [-13, 7, 0], [21, -17, 9]]) { P.x = x + i; P.z = z + j; P.y = y + k; const b = at(); L.push(Math.hypot(b[0] - a[0], b[1] - a[1]) > 9, ...b.map((v, n) => Math.abs(v - a[n] - Math.round(v - a[n])) < .02)); } P.x = x; P.z = z; P.y = y; light(); return L; })()""")
check("fine shadows move by whole pixels", all(got), got)

# Calm picture: on at normal quality, off when saving power, the camera matrix is left as it was, all triangles are still counted
E("sim(.1); window.PM = cam.projectionMatrix.elements.join(); draw(); draw(); draw()")
check("averaging is on", E("calm && !!fx && cam.projectionMatrix.elements.join() === PM && R.info.render.triangles > 10000"), E("R.info.render.triangles"))
E("window.Q0 = S.q; quality(0); draw()"); check("averaging is off when saving power", E("fx === null && !fxOn")); E("quality(Q0); draw()"); check("averaging is back", E("!!fx"))

# Nothing moves: then the finished picture stays the same, also along edges, where the occlusion comes from a depth that is shifted in every picture
E("for (let i = 0; i < 32; i++) paint()")
got = E("""(() => { const g = R.getContext(), w = g.drawingBufferWidth, h = g.drawingBufferHeight, L = []; for (let i = 0; i < 8; i++) { paint(); const b = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, b); L.push(b); }
  let n = 0; for (let i = 1; i < w * h * 4; i += 4) { let a = 255, b = 0; for (const p of L) { a = Math.min(a, p[i]); b = Math.max(b, p[i]); } if (b - a > 8) n++; } return +(100 * n / w / h).toFixed(3); })()""")
check("a still picture does not tremble at the highest level", E("fxOn") and got < 3, got)

# The eye gets used to the light: measured from the picture, dark places come up slowly, bright ones go down
E("quality(1)")  # the finest shadows and effects are not needed any more
E("window.T0 = performance.now(); EYE.l = 0; for (let i = 0; i < 12; i++) paint()"); pg.wait_for_function("EYE.l > 0", timeout=120000)  # a busy machine without a graphics card needs long for 12 pictures
check("brightness is measured", E("EYE.l > .001 && EYE.l < 1"), E("[EYE.l, Math.round(performance.now() - T0) + ' ms']"))
E("EYE.cut = false; EYE.v = 1; EYE.night = 0; EYE.seen(.03); EYE.step(.1, 0)"); check("dark: slowly brighter", E("EYE.to > 1.3 && EYE.v > 1 && EYE.v < 1.1"), E("[EYE.to, EYE.v]"))
E("EYE.seen(.6); for (let i = 0; i < 50; i++) EYE.step(.1, 0)"); check("bright: darker, within limits", E("EYE.v < .9 && EYE.v > .8"), E("EYE.v")); E("EYE.cut = true")

# Smoke over the chimneys in winter, none in summer
check("chimneys smoke in the cold", E("(() => { const s = SEA; smoke.update(9); return CHIM.length > 200 && CHIM.flat().every(Number.isFinite) && CHIM.every(c => c[1] > H(c[0], c[2]) + 2) && (s === 2 || smoke.geometry.instanceCount > 0); })()"), E("[SEA, CHIM.length, smoke.geometry.instanceCount]"))

# Weather button: clear, rain, snow, fog, thunderstorm, clear. The ground gets wet, dries slowly and is dry at once in snow
E("nextWx(); for (let i = 0; i < 25; i++) weather(1)"); check("rain wets the ground", E("rain && !snow && drops.visible && GU.uRain.value === 1 && GU.uWet.value === 1 && $('selW').value === 'regen'"))
E("sim(.1); draw()"); E("rain = false; for (let i = 0; i < 10; i++) weather(1)"); check("rain stops, ground still wet", E("!drops.visible && GU.uWet.value > .5"))
E("rain = true; nextWx()"); check("snow follows rain", E("snow && !rain && flakes.visible && GU.uSnow.value === 1 && GU.uWet.value === 0"))
FLAKES = """() => { const gl = R.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, get = () => { paint(); const a = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, a); return a; };
  const a = get(); flakes.visible = false; const b = get(); flakes.visible = true; let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 60) n++; return n / (w * h); }"""
E("sim(.1); draw(); draw()"); share = E(FLAKES); check("snow flakes can be seen", share > .001, round(share, 5))
E("nextWx()"); check("fog follows snow", E("WX.fog && !snow && !rain && !flakes.visible && $('selW').value === 'nebel'"))
E("nextWx(); for (let i = 0; i < 25; i++) weather(1)"); check("thunderstorm follows fog", E("WX.storm && !WX.fog && GU.uRain.value === 1 && GU.uGust.value === 1 && GU.uFogA.value === 0 && $('selW').value === 'gewitter'"))
E("nextWx(); for (let i = 0; i < 9; i++) weather(1)"); check("clear follows the storm", E("!snow && !rain && !WX.fog && !WX.storm && GU.uGust.value === 0 && $('selW').value === 'klar'"))

# Cars mirror their surroundings: a cube picture is taken around the player, not at the saver level, and drawn without errors
got = E("""(() => { const q0 = S.q, gl = R.getContext(); quality(0); draw(); const off = GU.uCx.value.w; quality(1); while (gl.getError()); sim(.1); for (let i = 0; i < 9; i++) paint(); const on = GU.uCx.value.w, d = Math.hypot(GU.uCx.value.x - P.x, GU.uCx.value.z - P.z), e = gl.getError(); quality(0); draw(); const again = GU.uCx.value.w; quality(q0 || 0); return [off, on, d, e, again]; })()""")
check("cars mirror their surroundings", got[0] == 0 and got[1] == 1 and got[2] < 5 and got[3] == 0 and got[4] == 0, got)

# Walls: the openings of windows and doors are cut out, the rest is closed and nothing lies twice (a gable 10 m wide, 4 m at the eaves, 7 m at the top)
got = E("""(() => { const G = new Geo(), H = [[1, 2, 1, 2.2, .3], [1, 2, 3, 4, .3], [4, 5, -1, 2, 0], [4.8, 6, 3, 4.5, .2]], top = s => 7 - Math.abs(s - 5) * .6; wallFace(G, (s, y) => [s, y, 0], 0, 10, -1, top, [5], H, '#ffffff');
  let area = 0; const v = G.v, hit = (x, y) => { let n = 0; for (let i = 0; i < v.length; i += 9) { const c = (a, b) => (v[b] - v[a]) * (y - v[a + 1]) - (v[b + 1] - v[a + 1]) * (x - v[a]); if (c(i, i + 3) > 0 && c(i + 3, i + 6) > 0 && c(i + 6, i) > 0) n++; } return n; };
  for (let i = 0; i < v.length; i += 9) area += ((v[i + 3] - v[i]) * (v[i + 7] - v[i + 1]) - (v[i + 4] - v[i + 1]) * (v[i + 6] - v[i])) / 2; return [area, hit(1.51, 1.63), hit(4.52, .13), hit(5.51, 3.71), hit(1.53, 2.57), hit(8.03, 2.01)]; })()""")
check("walls have openings and no gaps", abs(got[0] - (65 - 1.2 - 1 - 3 - 1.8)) < .01 and got[1:] == [0, 0, 0, 1, 1], got)
# The occlusion is multiplied into the picture of the scene, whose texture is a new one after each change of size or samples. Without it (own = false) the picture has to be brighter every time
got = E("""(() => { [P.x, P.z] = [CHURCH.x + 5, CHURCH.z]; P.y = surf(P.x, P.z); live = false; tod = .4; quality(2); sim(.2); const g = R.getContext(), own = R.render, k0 = FINER.k, ratio = R.getPixelRatio(), out = []; while (g.getError()); BLUR.coarse = false;
  const sum = () => { fx.reset(); for (let i = 0; i < 3; i++) { R.shadowMap.needsUpdate = true; paint(); } const w = g.drawingBufferWidth, h = g.drawingBufferHeight, b = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, b); let s = 0; for (let i = 0; i < b.length; i += 4) s += b[i + 1]; return s / w / h; };
  for (const [k, r] of [[1, 1], [.7, 1], [.7, .8], [1, .8], [1, 1]]) { FINER.k = k; R.setPixelRatio(r); size(); const a = sum(); R.render = function (s, c) { if (s.children.length === 1 && s.children[0].material.blending === THREE.MultiplyBlending) return; own.call(R, s, c); }; const b = sum(); R.render = own; out.push([a, b]); }
  FINER.k = k0; R.setPixelRatio(ratio); size(); BLUR.coarse = true; return [out, g.getError()]; })()""")
check("occlusion darkens the picture at every size", got[1] == 0 and all(30 < a < b * .99 for a, b in got[0]) and max(a for a, _ in got[0]) < min(a for a, _ in got[0]) * 1.06, got)
