# Photo mode: the world stands still, the camera flies, time and weather are picked, and everything is as before afterwards
SHOT = """window.free30 = (s) => { for (let i = 0; i < s * 30; i++) freeStep(1 / 30); };
window.WORLD = () => JSON.stringify([T, P.x, P.z, P.a, NPC.map(n => [n.x, n.z, n.i]), FOLK.map(q => [q.x, q.z, q.i]), SHEEP.map(s => [s.x, s.z, s.a]), GU.uBlow.value, tl, clouds.map(c => c.position.x)]);
window.SKYN = () => JSON.stringify([tod, live, zi, rain, snow, flakes.visible, GU.uRain.value, GU.uWet.value, world.uSnow.value, GU.uFogA.value, GU.uGust.value, WX.auto, WX.fog, WX.storm, WX.dull, yaw, pitch, cam.fov]);"""
pg = page(1000, 600)
E = pg.evaluate
E(SHOT); pg.click("#go"); E("[P.x, P.z] = [-14, -60]; P.y = H(P.x, P.z); tod = .5; setWx('regen'); sim(3); draw()")
E("document.exitPointerLock()"); E("paused && menu()"); before = E("[WORLD(), SKYN()]"); signs = E("MARKS.filter(m => m.g.visible).length + STAMPS.filter(s => s.r.visible).length")
eye = E("camP.toArray()"); pg.keyboard.press("KeyF")
check("F opens the photo mode", E("!!free && paused && !card && $('menu').classList.contains('off') && !$('free').classList.contains('off') && getComputedStyle($('mini')).display === 'none'"))
E("free30(1)"); check("camera starts where it was", E("(e) => Math.hypot(...camP.toArray().map((v, i) => v - e[i])) < .3", eye))
check("no signs in the picture", signs > 10 and E("!MARKS.some(m => m.g.visible) && !STAMPS.some(s => s.r.visible)"), signs)
check("half begun rain stays half begun", E("GU.uRain.value > .5 && GU.uRain.value < .9"), E("GU.uRain.value"))

# camera: forward is where it looks, up and down, never into the ground, never out of the map
a = E("[camP.x, camP.y, camP.z, yaw]"); pg.keyboard.down("KeyW"); E("free30(2)"); pg.keyboard.up("KeyW"); b = E("[camP.x, camP.y, camP.z]")
check("camera flies forward", E("([a, b]) => { const dx = b[0] - a[0], dz = b[2] - a[2]; return dx * Math.sin(a[3]) + dz * Math.cos(a[3]) > 8; }", [a, b]), [a, b])
pg.keyboard.down("KeyE"); E("free30(3)"); pg.keyboard.up("KeyE"); check("camera rises", E("camP.y") > b[1] + 15); pg.keyboard.down("KeyQ"); E("free30(20)"); pg.keyboard.up("KeyQ"); check("camera stops at the ground", E("Math.abs(camP.y - surf(camP.x, camP.z) - .25) < .05"), E("camP.y - surf(camP.x, camP.z)"))
E("key.KeyD = key.ShiftLeft = 1; key.KeyE = 1; free30(120); key.KeyD = key.ShiftLeft = key.KeyE = 0"); check("camera stays over the map", E("camP.x >= BX0 && camP.x <= BX1 && camP.z >= BZ0 && camP.z <= BZ1 && camP.y <= 900"), E("camP.toArray()"))
y = E("yaw"); pg.mouse.move(400, 300); pg.mouse.down(); pg.mouse.move(520, 300, steps=4); pg.mouse.up(); check("dragging looks around, the mouse stays free", E("yaw") < y - .3 and not E("locked()")); pg.mouse.wheel(0, -400)
try: pg.wait_for_function("cam.fov < 60", timeout=15000)  # the browser delivers the wheel with a frame, and those are slow without a graphics card
except Exception: pass
check("wheel zooms", E("cam.fov") < 60, E("cam.fov"))

# time and weather are there at once, the rest stands still
E("$('frH').value = 1320; $('frH').oninput({ target: $('frH') }); free30(.1)"); check("time is picked", E("hhmm() === '22:00' && $('frN').textContent === '22:00' && NIGHT_ > .9"), E("[hhmm(), NIGHT_]"))
for w, t in (("schnee", "snow && flakes.visible && world.uSnow.value === 1 && !GU.uRain.value"), ("nebel", "GU.uFogA.value === 1 && !flakes.visible"), ("gewitter", "GU.uGust.value === 1 && GU.uRain.value === 1 && GU.uWet.value === 1 && !WX.flash"), ("klar", "!GU.uRain.value && !GU.uFogA.value && !GU.uGust.value"), ("", "WX.auto")):
    pg.select_option("#frW", w); E("free30(.1)"); check("weather is there at once: " + (w or "by itself"), E(t))
pg.select_option("#frW", "nebel"); E("tod = .3; free30(.1); tod = .55; free30(.1)"); check("picked fog stays at noon", E("GU.uFogA.value === 1"))
check("the world stands still", E("WORLD()") == before[0])
E("camP.set(-10, H(-10, -60) + 4, -60); setWx('regen'); free30(2)")
check("the picture stands still", E("""(() => { const gl = R.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, get = () => { freeStep(1 / 30); R.shadowMap.needsUpdate = true; paint(); const a = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, a); return a; }; get(); const a = get(); for (let i = 0; i < 20; i++) freeStep(1 / 30); const b = get(); let n = 0; for (let i = 0; i < a.length; i++) if (Math.abs(a[i] - b[i]) > 2) n++; return n / a.length; })()""") < .001)

# a postcard, back to the photo mode, back to the game
pg.keyboard.press("KeyF"); pg.wait_for_selector("#photo:not(.off)", timeout=30000); check("second F takes the photo", E("card.file.size > 40000"), E("card.file.name")); pg.keyboard.press("Escape"); check("back to the photo mode", E("!card && !!free && paused"))
pg.keyboard.press("Escape"); check("time, weather and view are as before", E("SKYN()") == before[1], [E("SKYN()"), before[1]]); check("game goes on", E("!free && !paused && $('free').classList.contains('off') && $('menu').classList.contains('off')")); E("sim(.1)"); check("signs are back", E("MARKS.filter(m => m.g.visible).length + STAMPS.filter(s => s.r.visible).length") == signs)
pg.wait_for_timeout(300); E("paused && menu(); camMode = 2; sim(.2); freeze()"); check("the player is seen from outside", E("P.g.visible")); E("freeEnd(); sim(.1)"); check("and hidden again in first person", E("!P.g.visible")); E("camMode = 0; sim(.1)")

# phone: everything fits, buttons lift the camera
ph = page(390, 780, phone=True); ph.evaluate(SHOT); ph.tap("#go"); ph.evaluate("sim(.2)"); ph.tap("#bF"); ph.evaluate("free30(.1)")
for w, h in ((390, 780), (320, 568), (780, 360)):
    ph.set_viewport_size({"width": w, "height": h}); ph.wait_for_timeout(100)
    check(f"photo mode fits {w}x{h}", ph.evaluate("""(() => { const L = ['frT', 'frS', 'frV', 'stick'].map(i => $(i).getBoundingClientRect()); return L.every(r => r.width && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight) && L.every((a, i) => L.every((b, k) => i >= k || a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top)); })()"""))
    ph.evaluate("R.shadowMap.needsUpdate = true; paint()"); ph.screenshot(path=str(OUT / f"photo_{w}.png"))
y = ph.evaluate("camP.y"); ph.evaluate("$('frU').onpointerdown(); free30(1); $('frU').onpointerup()"); check("button lifts the camera", ph.evaluate("camP.y") > y + 3); ph.tap("#frX"); check("phone: game goes on", ph.evaluate("!free && !paused"))

# pictures for looking at. A small window, and readPixels waits until the pictures are drawn: without a graphics card a queue of them makes the screenshot time out
DONE = "R.getContext().readPixels(0, 0, 1, 1, 6408, 5121, new Uint8Array(4));"
pg = page(800, 460, full=True); pg.evaluate(SHOT); pg.click("#go"); pg.evaluate("[P.x, P.z] = [-14, -60]; P.y = H(P.x, P.z); tod = .5; quality(1); sim(2); document.exitPointerLock()"); pg.evaluate("paused && menu(); freeze(); msgT = .01")
# somebody far from the player: people and cars there are drawn, too, once their picture is loaded
pg.evaluate("window.SOME = FOLK.reduce((a, q) => { const d = q => Math.hypot(q.x - P.x, q.z - P.z); return d(q) > d(a) ? q : a; }); window.WAS = SOME.g.visible; setWx('klar'); tod = .5; yaw = SOME.a + 2.6; camP.set(SOME.x - Math.sin(yaw) * 4, surf(SOME.x, SOME.z) + 1.6, SOME.z - Math.cos(yaw) * 4); pitch = .1; free30(.1)")
far = pg.evaluate("[Math.hypot(SOME.x - P.x, SOME.z - P.z), WAS]"); pg.wait_for_function("RM.manT[SOME.n].image", timeout=30000); pg.evaluate("free30(.2); for (let i = 0; i < 5; i++) { R.shadowMap.needsUpdate = true; paint(); " + DONE + "}"); check("people far from the player are seen", pg.evaluate("SOME.g.visible") and far[0] > 150 and not far[1], far); pg.screenshot(path=str(OUT / "photo_far_away.jpg"))
for n, w, t, x, y, z, a, p in (("above", "schnee", .5, 20, 60, 60, 3.5, .5), ("night", "gewitter", .93, -12, 2, -150, 0, 0), ("far", "nebel", .4, 300, 30, 350, 3.9, .2)):
    pg.evaluate("([w, t, x, y, z, a, p]) => { setWx(w); tod = t; camP.set(x, H(x, z) + y, z); yaw = a; pitch = p; free30(1); freeLabel(); for (let i = 0; i < 5; i++) { freeStep(.03); R.shadowMap.needsUpdate = true; paint(); " + DONE + "} }", [w, t, x, y, z, a, p]); pg.screenshot(path=str(OUT / f"photo_{n}.jpg"))
