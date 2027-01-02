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

# blur: the sliders are there with all effects only, start at 0, and set what is sharp
check("no blur sliders without the effects", E("[...document.querySelectorAll('#frT .blur')].every(e => !e.offsetWidth) && !free.blur"))
E("setWx('klar'); quality(2); freeLabel(); camP.set(main[60][0], surf(...main[60]) + 3, main[60][1]); yaw = Math.atan2(main[61][0] - main[60][0], main[61][1] - main[60][1]); pitch = .1; free30(.1)"); check("blur sliders with all effects", E("[...document.querySelectorAll('#frT .blur')].every(e => e.offsetWidth > 0)"))
E("""window.SHARP = (b, f) => { for (const [i, v] of [['frB', b], ['frF', f]]) { $(i).value = v; $(i).oninput({ target: $(i) }); } let s = 0; for (let i = 0; i < 9; i++) { freeStep(1 / 30); R.shadowMap.needsUpdate = true; paint(); } const g = R.getContext(), w = g.drawingBufferWidth, h = g.drawingBufferHeight, a = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, a); for (let i = w * (h >> 1) * 4 + 4; i < w * Math.round(h * .7) * 4; i += 4) s += Math.abs(a[i] - a[i - 4]); return s / w / h / .2; }; 0""")
none, near, far = E("[SHARP(0, 0), SHARP(30, 0), SHARP(30, 130)]"); check("sharp close by blurs what is far away, sharp at 45 m does not", near < none * .5 and far > near * 1.3, [round(v, 2) for v in (none, near, far)])
check("distance is shown", E("$('frM').textContent === '45 m' && free.blur === .3 && R.getContext().getError() === 0"), E("$('frM').textContent")); E("free.blur = 0; quality(0); freeLabel(); setWx('regen'); free30(2)")

# a postcard, back to the photo mode, back to the game
pg.keyboard.press("KeyF"); pg.wait_for_selector("#photo:not(.off)", timeout=30000); check("second F takes the photo", E("card.file.size > 40000"), E("card.file.name")); pg.keyboard.press("Escape"); check("back to the photo mode", E("!card && !!free && paused"))
pg.keyboard.press("Escape"); check("time, weather and view are as before", E("SKYN()") == before[1], [E("SKYN()"), before[1]]); check("game goes on", E("!free && !paused && $('free').classList.contains('off') && $('menu').classList.contains('off')")); E("sim(.1)"); check("signs are back", E("MARKS.filter(m => m.g.visible).length + STAMPS.filter(s => s.r.visible).length") == signs)
pg.wait_for_timeout(300); E("paused && menu(); camMode = 2; sim(.2); freeze()"); check("the player is seen from outside", E("P.g.visible")); E("freeEnd(); sim(.1)"); check("and hidden again in first person", E("!P.g.visible")); E("camMode = 0; sim(.1)")

# report of a bug, from the menu and from the postcard: form with place, time and version, picture to paste
OPEN = "window.open = u => { window.OPENED = u; }; 0"; FORM = "[...new URL(OPENED).searchParams]"
pg.context.grant_permissions(["clipboard-read", "clipboard-write"]); E(OPEN); E("[P.x, P.z] = [-14, -60]; P.y = H(P.x, P.z); tod = .5; setWx('klar'); sim(1); document.exitPointerLock()"); E("paused || menu()"); state = E("[WORLD(), SKYN()]")
pg.click("[data-t=mHelp]"); pg.click("#bRep"); pg.wait_for_selector("#rep:not(.off)", timeout=30000); pg.wait_for_function("$('reI').naturalWidth > 0", timeout=30000)
check("the picture shows the game", E("""(() => { const i = $('reI'), c = document.createElement('canvas'), g = c.getContext('2d'); c.width = 64; c.height = 48; g.drawImage(i, 0, 0, i.naturalWidth, $('gl').height, 0, 0, 64, 48); const d = g.getImageData(0, 0, 64, 48).data, s = new Set(); for (let k = 0; k < d.length; k += 4) s.add(d[k] >> 4 << 8 | d[k + 1] >> 4 << 4 | d[k + 2] >> 4); return i.naturalHeight > $('gl').height && s.size > 40; })()"""))
pg.screenshot(path=str(OUT / "report_menu.png")); pg.click("#reG"); form = dict(E(FORM)); print(form)
check("form knows place, device and world", E("OPENED.startsWith('https://github.com/jastBytes/virtual-oberems/issues/new?')") and form["template"] == "1_fehler.yml" and form["where"].startswith(E("placeAt(camP.x, camP.z)") + ", x ") and "Spiel lokal, Grafik " in form["device"] and form["world"].startswith("12:00 Uhr, Wetter: klar (selbst gewählt), ") and "zu Fuß" in form["more"], form)
check("fields of the form exist", all(f"id: {k}\n" in (ROOT / ".github/ISSUE_TEMPLATE/1_fehler.yml").read_text() for k in form if k != "template"))
pg.click("#reC"); pg.wait_for_function("$('reC').textContent === 'Kopiert'"); check("picture is copied", E("navigator.clipboard.read().then(c => c[0].types.includes('image/png'))"))
E("navigator.clipboard.write = () => Promise.reject(new Error('no')); 0")
with pg.expect_download() as dl: pg.click("#reC")
check("without a clipboard it is saved", dl.value.suggested_filename == "oberems-fehler.png")
pg.keyboard.press("Escape"); check("back to the menu, nothing changed", E("!rep && paused && !$('menu').classList.contains('off') && $('rep').classList.contains('off')") and E("[WORLD(), SKYN()]") == state)
E("menu(); document.exitPointerLock()"); E("paused && menu(); freeze(); setWx('regen'); tod = .75; camP.set(300, H(300, 350) + 3, 350); yaw = Math.PI / 2; pitch = 0; free30(.1); photo()"); pg.wait_for_selector("#photo:not(.off)", timeout=30000); pg.click("#phR"); pg.wait_for_selector("#rep:not(.off)", timeout=30000); pg.click("#reG"); form = dict(E(FORM))
check("form knows the camera, time and weather of the photo mode", "x 300, z 350, Kamera 3,0 m" in form["where"] and "Blick nach Osten (90°)" in form["where"] and form["world"].startswith("18:00 Uhr, Wetter: Regen"), form)
pg.keyboard.press("Escape"); check("back to the postcard", E("!rep && !!card && !!free")); pg.keyboard.press("Escape"); pg.keyboard.press("Escape"); check("and to the game", E("!card && !free && !paused"))

# phone: everything fits, buttons lift the camera
ph = page(390, 780, phone=True); ph.evaluate(SHOT); ph.tap("#go"); ph.evaluate("sim(.2)"); ph.tap("#bF"); ph.evaluate("free30(.1)")
for w, h in ((390, 780), (320, 568), (780, 360)):
    ph.set_viewport_size({"width": w, "height": h}); ph.evaluate("document.querySelectorAll('#frT .blur').forEach(e => e.classList.remove('off'))"); ph.wait_for_timeout(100)  # with the sliders of the highest level there is the least room
    check(f"photo mode fits {w}x{h}", ph.evaluate("""(() => { const L = ['frT', 'frS', 'frV', 'stick'].map(i => $(i).getBoundingClientRect()); return L.every(r => r.width && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight) && L.every((a, i) => L.every((b, k) => i >= k || a.right <= b.left || b.right <= a.left || a.bottom <= b.top || b.bottom <= a.top)); })()"""))
    ph.evaluate("R.shadowMap.needsUpdate = true; paint()"); ph.screenshot(path=str(OUT / f"photo_{w}.png"))
    ph.evaluate("document.querySelectorAll('#frT .blur').forEach(e => e.classList.add('off'))")
y = ph.evaluate("camP.y"); ph.evaluate("$('frU').onpointerdown(); free30(1); $('frU').onpointerup()"); check("button lifts the camera", ph.evaluate("camP.y") > y + 3); ph.tap("#frX"); check("phone: game goes on", ph.evaluate("!free && !paused"))
ph.evaluate("freeze(); free30(.1); photo()"); ph.wait_for_selector("#photo:not(.off)", timeout=30000)
for sheet in ("photo", "rep"):
    if sheet == "rep": ph.tap("#phR"); ph.wait_for_selector("#rep:not(.off)", timeout=30000)
    for w, h in ((390, 780), (320, 568), (780, 360)):
        ph.set_viewport_size({"width": w, "height": h}); ph.wait_for_timeout(100); ph.screenshot(path=str(OUT / f"{sheet}_card_{w}.png"))
        check(f"buttons of {sheet} fit {w}x{h}", ph.evaluate("""s => [...$(s).querySelectorAll('button:not(.off)')].every(b => { b.scrollIntoView(); const r = b.getBoundingClientRect(); return r.width && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight + 1 && document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === b; })""", sheet))
check("phone saves the picture", ph.evaluate("$('reC').classList.contains('off') && !$('reS').classList.contains('off')"))

# Photo commissions: a picture of the right thing at the right time of day and in the right weather. They are in the menu, on the map and can be guided to
E("S.pf = {}; save(); score(); document.exitPointerLock(); paused || menu()"); pg.click("[data-t=mMis]")
check("five photo commissions are listed", E("$('pfList').children.length") == 5 and E("[...$('pfList').querySelectorAll('b')].every(b => b.textContent.length > 8)"), E("$('pfList').textContent")[:80])
check("they stand on the map", E("$('mIn').querySelectorAll('.pin.ph').length") == 5, E("$('mIn').querySelectorAll('.pin.ph').length"))
check("and are counted", "Fotos 0/5" in E("$('mSum').textContent"), E("$('mSum').textContent"))
check("a commission leads there", E("(guide(leadTo('f0')), !!dest && dest.n === tr(SHOTS[0].n) && dest.r === 6)"), E("dest && dest.n"))
E("guide(null); menu()")

# the church in the evening light: the right place, the right time and the thing in the picture
E("[P.x, P.z] = [-120, 24]; P.y = H(P.x, P.z); P.a = -Math.PI / 2; tod = .79; live = false; setWx('klar'); sim(.3)")
E("document.exitPointerLock(); freeze(); camP.set(P.x + 1, P.y + 2, P.z); yaw = -Math.PI / 2; pitch = 0; free30(.1)")
check("the church in the evening light applies", E("(photoHit() || {}).id") == "kir", E("(photoHit() || {}).id"))
E("tod = .5; free30(.1)"); check("at noon it does not", E("photoHit()") is None)
E("tod = .79; yaw = Math.PI / 2; free30(.1)"); check("looking away does not", E("photoHit()") is None)
E("[P.x, P.z] = [300, 300]; P.y = H(P.x, P.z); sim(.1)"); check("the camera alone is not enough", E("photoHit()") is None)
E("[P.x, P.z] = [-120, 24]; P.y = H(P.x, P.z); camP.set(P.x + 1, P.y + 2, P.z); yaw = -Math.PI / 2; pitch = 0; free30(.1); photo()")
pg.wait_for_selector("#photo:not(.off)", timeout=30000)
check("the picture fulfils the commission", E("[S.pf.kir, $('score').textContent]")[0] == 1 and "Fotos 1/5" in E("$('score').textContent"), E("$('score').textContent"))
tall = E("card.h"); pg.screenshot(path=str(OUT / "photo_commission.png")); E("photoEnd(); photo()"); pg.wait_for_selector("#photo:not(.off)", timeout=30000)
check("the postcard names the commission once", E("card.h") < tall, [tall, E("card.h")])
E("photoEnd(); freeEnd()")

# the bridge in the rain: the weather is asked for as well
E("[P.x, P.z] = [-37.8, 42]; P.y = H(P.x, P.z); tod = .5; live = false; setWx('klar'); sim(.2); document.exitPointerLock(); freeze(); camP.set(P.x, P.y + 2, P.z); yaw = 0; pitch = 0; free30(.2)")
check("dry weather does not do for the bridge", E("photoHit()") is None)
E("setWx('regen'); free30(.3)"); check("in the rain it does", E("(photoHit() || {}).id") == "ems", E("(photoHit() || {}).id"))
E("setWx('schnee'); free30(.3)"); check("snow is not rain", E("photoHit()") is None)
E("freeEnd(); sim(.1); document.exitPointerLock(); paused || menu()"); pg.click("[data-t=mMis]")
check("the menu shows the commission as taken", "1/5" in E("$('mSum').textContent"), E("$('mSum').textContent"))
check("the map shows it too", E("!![...$('mIn').querySelectorAll('.pin.got')].find(p => p.getAttribute('aria-label') === tr(SHOTS[0].n))"), E("[...$('mIn').querySelectorAll('.pin.got')].map(p => p.getAttribute('aria-label'))"))
pg.screenshot(path=str(OUT / "photo_commissions.png"))
