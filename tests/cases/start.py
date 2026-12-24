# Loading, credits, mouse capture and pause on a desktop; menu on a phone
pg = page(1000, 600)
E = pg.evaluate
pg.click("#bCred")
check("credits open", E("!$('credits').classList.contains('off')"))
text = E("$('credits').textContent")
for source in ("Hessische Verwaltung", "GeoBasis-DE", "OpenStreetMap", "Copernicus", "Poly Haven", "ambientCG", "KayKit", "Three.js", "d3-celestial", "Baloo 2"):
    check("credits name " + source, source in text)
pg.screenshot(path=str(OUT / "credits.png"))
pg.keyboard.press("Escape")
check("credits close", E("$('credits').classList.contains('off') && !playing"))
pg.click("#go")
pg.wait_for_timeout(500)
check("mouse is captured", E("locked() && !paused"))
pg.mouse.move(500, 300); pg.mouse.move(520, 300)
yaw = E("yaw")
pg.mouse.move(700, 350, steps=5); pg.wait_for_timeout(100)
check("mouse looks around", E("yaw") < yaw - .1)
E("document.exitPointerLock()"); pg.wait_for_timeout(200)
check("freed mouse pauses", E("paused"))
pg.wait_for_timeout(500); pg.click("#bGo"); pg.wait_for_timeout(1700)
check("goes on and captures again", E("!paused && locked()"))

# Sound: quiet while paused; vehicles close by are heard
E("menu()"); pg.wait_for_timeout(400)
check("sound stops in the pause", E("paused && AC.state === 'suspended'"))
E("menu()"); pg.wait_for_timeout(400)
check("sound goes on", E("!paused && AC.state === 'running'"))
E("NPC[0].idle = 0; for (const c of CARS) c.of = null; sim(.2); { const n = NPC[0]; P.x = n.x + 4; P.z = n.z; } sim(.3)")
check("vehicle close by is heard", E("CARS.some(c => c.of === NPC[0])"))

# Far shadows: the coarse map is drawn, stays while the player is near and follows when they are far away
E("window.M1 = () => GU.uFM.value.elements.join(); sim(.1); draw(); window.A1 = M1(); P.x += 5; sim(.1); draw()")
check("far shadows stay for small steps", E("A1 === M1() && !GU.uFM.value.equals(new THREE.Matrix4())"))
E("P.x += 300; sim(.1); draw()"); check("far shadows follow the player", E("A1 !== M1()"))

# Calm picture: on at normal quality, off when saving power, the camera matrix is left as it was, all triangles are still counted
E("sim(.1); window.PM = cam.projectionMatrix.elements.join(); draw(); draw(); draw()")
check("averaging is on", E("calm && !!fx && cam.projectionMatrix.elements.join() === PM && R.info.render.triangles > 10000"), E("R.info.render.triangles"))
E("window.Q0 = S.q; quality(0); draw()"); check("averaging is off when saving power", E("fx === null && !fxOn")); E("quality(Q0); draw()"); check("averaging is back", E("!!fx"))

# The eye gets used to the light: measured from the picture, dark places come up slowly, bright ones go down
E("window.T0 = performance.now(); EYE.l = 0; for (let i = 0; i < 12; i++) paint()"); pg.wait_for_function("EYE.l > 0", timeout=120000)  # a busy machine without a graphics card needs long for 12 pictures
check("brightness is measured", E("EYE.l > .001 && EYE.l < 1"), E("[EYE.l, Math.round(performance.now() - T0) + ' ms']"))
E("EYE.cut = false; EYE.v = 1; EYE.night = 0; EYE.seen(.03); EYE.step(.1, 0)"); check("dark: slowly brighter", E("EYE.to > 1.3 && EYE.v > 1 && EYE.v < 1.1"), E("[EYE.to, EYE.v]"))
E("EYE.seen(.6); for (let i = 0; i < 50; i++) EYE.step(.1, 0)"); check("bright: darker, within limits", E("EYE.v < .9 && EYE.v > .8"), E("EYE.v")); E("EYE.cut = true")

# Weather button: clear, rain, snow, clear. The ground gets wet, dries slowly and is dry at once in snow
E("$('bS').onclick(); for (let i = 0; i < 25; i++) weather(1)"); check("rain wets the ground", E("rain && !snow && drops.visible && GU.uRain.value === 1 && GU.uWet.value === 1 && $('bS').textContent === 'Schnee'"))
E("sim(.1); draw()"); E("rain = false; for (let i = 0; i < 10; i++) weather(1)"); check("rain stops, ground still wet", E("!drops.visible && GU.uWet.value > .5"))
E("rain = true; $('bS').onclick()"); check("snow follows rain", E("snow && !rain && flakes.visible && GU.uSnow.value === 1 && GU.uWet.value === 0"))
FLAKES = """() => { const gl = R.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, get = () => { paint(); const a = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, a); return a; };
  const a = get(); flakes.visible = false; const b = get(); flakes.visible = true; let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 60) n++; return n / (w * h); }"""
E("sim(.1); draw(); draw()"); share = E(FLAKES); check("snow flakes can be seen", share > .001, round(share, 5))
E("$('bS').onclick()"); check("clear follows snow", E("!snow && !rain && !flakes.visible && $('bS').textContent === 'Regen'"))

# Gamepad: stick walks, start pauses
E("""window.G0 = { connected: true, mapping: 'standard', axes: [0, -1, 0, 0], buttons: Array.from({ length: 17 }, () => ({ value: 0 })) }; navigator.getGamepads = () => [G0]; pad(.03); sim(.5)""")
check("gamepad walks", E("padY > .9 && P.v > 2"), E("P.v"))
E("G0.axes[1] = 0; G0.buttons[9].value = 1; pad(.03)"); check("gamepad pauses", E("paused"))
E("G0.buttons[9].value = 0; pad(.03); G0.connected = false; pad(.03)")

# Lost graphics: the page loads again and the player stands where they were
E("menu(); [P.x, P.z] = spot([60, -200], .6, .3); window.R0 = 1; R.getContext().getExtension('WEBGL_lose_context').loseContext()")
pg.wait_for_function("window.R0 === undefined && !document.getElementById('go').disabled && typeof P !== 'undefined'", timeout=180000)
check("lost graphics: back at the same place", E("Math.hypot(P.x - 60, P.z + 200) < 25"), E("[P.x, P.z]"))

ph = page(390, 780, phone=True)
ph.tap("#go"); ph.evaluate("tod=.42;sim(1);draw()")
check("phone: painted look, no capture", ph.evaluate("touch && !REAL && !locked()"))
check("phone: triangle budget", ph.evaluate("R.info.render.triangles") < 600000, round(ph.evaluate("R.info.render.triangles")))
ph.screenshot(path=str(OUT / "phone.png"))
ph.tap("#bM"); check("phone: menu pauses", ph.evaluate("paused"))

# View distance: automatic follows the frame rate, a picked level stays, further from the air
slow, fast = "for(let i=0;i<4000;i++)adapt(40)", "for(let i=0;i<4000;i++)adapt(12)"
d = [ph.evaluate(f"(()=>{{{c};return viewDist()}})()") for c in ("vi=2;vc=VD.length-1;S.eco=0;" + fast, slow, fast)]
check("view distance follows the frame rate", d[0] > 200 and d[1] == 60 and 60 < d[2] <= 170, d)
ph.evaluate("$('selVd').value='weit';$('selVd').onchange({target:$('selVd')})")
check("picked view distance stays", ph.evaluate(f"(()=>{{{slow};return viewDist()===320&&JSON.parse(localStorage.getItem('emsbachtal')).vd==='weit'}})()"))
ph.evaluate("$('selVd').value='';$('selVd').onchange({target:$('selVd')});vi=2")
check("view distance grows with height", ph.evaluate("S.vd===undefined&&viewDist(110)>=350&&viewDist(5)===90"))

# Edge of the view distance: things dissolve for half a second, then wear their own material again
far = "world.near.filter(q=>q.m.visible).length"
ph.evaluate("sim(1.5);S.vd='nah';step(1/30)")
check("things dissolve instead of popping", ph.evaluate("FADE.on.size > 5 && [...FADE.on].every(q => q.m.visible && q.m.material !== q.m0)"), ph.evaluate("FADE.on.size"))
ph.evaluate("draw()"); a = ph.evaluate(far); ph.evaluate("sim(1)"); b = ph.evaluate(far)
check("dissolved things are gone", b < a and ph.evaluate("FADE.on.size === 0 && world.near.every(q => !q.f)"), (a, b))
ph.evaluate("delete S.vd")

# Phone: switch to the realistic look in the menu and back again after a failed start
READY = "window.R0 === undefined && !document.getElementById('go').disabled && typeof REAL !== 'undefined'"
def reload(act):
    ph.evaluate("window.R0 = 1"); act(); ph.wait_for_function(READY, timeout=180000); ph.wait_for_function("PHOTO.ok")
reload(lambda: ph.tap("#bSt"))
check("phone: realistic look", ph.evaluate("touch && REAL"))
ph.evaluate(HELPERS); ph.evaluate("live=false"); ph.tap("#go"); ph.evaluate("tod=.42;sim(1);draw()")
check("phone: realistic triangle budget", ph.evaluate("R.info.render.triangles") < 900000, round(ph.evaluate("R.info.render.triangles")))
ph.screenshot(path=str(OUT / "phone_real.png"))
reload(lambda: ph.reload()); check("phone: look is kept", ph.evaluate("REAL"))
ph.evaluate("removeEventListener('pagehide', LOOKOK); localStorage.setItem('emsbachtal-try', '1')")
reload(lambda: ph.reload()); check("phone: painted again after a failed start", ph.evaluate("!REAL && S.painted === 1 && localStorage.getItem('emsbachtal-try') === null"), ph.evaluate("$('stT').textContent"))
