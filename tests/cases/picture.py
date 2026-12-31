# The picture by day on a desktop: far shadows, averaging, brightness, weather, mirrors, walls
pg = page(480, 300)  # the picture counts here, a small one will do
E = pg.evaluate
pg.click("#go"); E("live = false; tod = .4; [P.x, P.z] = [CHURCH.x + 5, CHURCH.z]; P.y = surf(P.x, P.z); sim(.2); quality(2)")

# Far shadows: the coarse map is drawn, stays while the player is near and follows when they are far away
E("window.M1 = () => GU.uFM.value.elements.join(); sim(.1); draw(); window.A1 = M1(); P.x += 5; sim(.1); draw()")
check("far shadows stay for small steps", E("A1 === M1() && !GU.uFM.value.equals(new THREE.Matrix4())"))
E("P.x += 300; sim(.1); draw()"); check("far shadows follow the player", E("A1 !== M1()"))

# Calm picture: on at normal quality, off when saving power, the camera matrix is left as it was, all triangles are still counted
E("sim(.1); window.PM = cam.projectionMatrix.elements.join(); draw(); draw(); draw()")
check("averaging is on", E("calm && !!fx && cam.projectionMatrix.elements.join() === PM && R.info.render.triangles > 10000"), E("R.info.render.triangles"))
E("window.Q0 = S.q; quality(0); draw()"); check("averaging is off when saving power", E("fx === null && !fxOn")); E("quality(Q0); draw()"); check("averaging is back", E("!!fx"))

# Blur: a turning camera blurs what stands around the player, not the player, and a picture that stands still stays sharp near by. Edges = mean difference of neighbours in a part of the picture (left, right, bottom, top)
E("""window.EDGE = (l, r, b, t) => { const g = R.getContext(), W = g.drawingBufferWidth, H = g.drawingBufferHeight, x = Math.round(l * W), y = Math.round(b * H), w = Math.round((r - l) * W), h = Math.round((t - b) * H), a = new Uint8Array(w * h * 4); g.readPixels(x, y, w, h, g.RGBA, g.UNSIGNED_BYTE, a); let s = 0; for (let j = 0; j < h; j++) for (let i = 1; i < w; i++) { const k = (j * w + i) * 4; s += Math.abs(a[k] - a[k - 4]) + Math.abs(a[k + 1] - a[k - 3]) + Math.abs(a[k + 2] - a[k - 2]); } return s / w / h; };
window.TURN = (on, by, n = 8) => { S.blur = on; [P.x, P.z] = [-14, -60]; P.y = surf(P.x, P.z); yaw = -n * by; pitch = .28; for (let i = 0; i < n; i++) { yaw += by; dragT = 9; step(1 / 60); R.shadowMap.needsUpdate = true; paint(); } return [EDGE(0, .4, .3, .9), EDGE(.47, .53, .25, .5)]; }; for (let i = 0; i < 4; i++) TURN(1, 0); 0""")  # the first pictures at a new place still change
still, off, again, turn, turn_off = E("[TURN(1, 0), TURN(0, 0), TURN(1, 0), TURN(1, .05), TURN(0, .05)]"); still = [(p + q) / 2 for p, q in zip(still, again)]  # the picture still gets brighter from one to the next, so with blur is measured before and after without
info = [[round(v, 2) for v in q] for q in (still, off, turn, turn_off)]
check("blur: turning blurs the surroundings", turn[0] < turn_off[0] * .8, info); check("blur: the player stays sharp", turn[1] > turn_off[1] * .85, info); check("blur: standing still is sharp", still[0] > off[0] * .95, info)
check("blur: only what is right in front of the camera is soft, however far away the player is", E("(() => { const y = cam.position.y; cam.position.y += 60; lens(); const n = BLUR.near; cam.position.y = y; lens(); return n === 2 && BLUR.near > 0 && BLUR.near < 2; })()"))
# Turning fast: the picture is drawn coarser, the blur hides it. Not when standing still, driving straight on, in the photo mode or without the blur, and it is back to full size at once
low = E("""(() => { const L = [], t = (on, by) => { TURN(on, by, 3); L.push(BLUR.low); }; t(1, .05); t(1, 0); t(1, .05); step(1 / 60); paint(); L.push(BLUR.low); t(0, .05); delete S.blur; BLUR.coarse = false; t(1, .05); BLUR.coarse = true;
  L.push(...[[0, 0, .3], [.3, 0, 0]].map(([x, y, z]) => { for (let i = 0; i < 3; i++) { cam.position.x += x * Math.cos(yaw) + z * Math.sin(yaw); cam.position.z += z * Math.cos(yaw) - x * Math.sin(yaw); paint(); } return BLUR.low; })); TURN(1, .05, 3); const n = fn; adapt(16); L.push(fn === n); freeze(); free.blur = 1; yaw += .1; freeStep(1 / 60); paint(); L.push(BLUR.low); freeEnd(); return L; })()""")
check("coarser only while turning fast", low == [True, False, True, False, False, False, False, True, True, False], low)
check("blur: switched off in the menu", E("$('selBl').value = '0', $('selBl').onchange({ target: $('selBl') }), paint(), !BLUR.on && JSON.parse(localStorage.getItem('emsbachtal')).blur === 0")); check("blur: on by itself", E("delete S.blur, save(), paint(), !!BLUR.on && R.getContext().getError() === 0"))

cmp = page(320, 200, link="?coarse=0"); check("address for comparing: never coarser, a scene that turns, not behind the start screen", cmp.evaluate("!BLUR.coarse && !!FLIGHT.SCENE.Schwenk && !FLIGHT.list.includes('Schwenk')") and E("BLUR.coarse && !FLIGHT.SCENE.Schwenk")); cmp.context.close()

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
