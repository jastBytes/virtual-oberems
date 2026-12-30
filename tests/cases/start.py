# Loading, credits, mouse capture and pause, sound, animals, light and levels on a desktop. Phones, the Xbox and the published page: devices.py
pg = page(1000, 600)
E = pg.evaluate
pg.click("#bCred")
check("credits open", E("!$('credits').classList.contains('off')"))
text = E("$('credits').textContent")
for source in ("Hessische Verwaltung", "GeoBasis-DE", "OpenStreetMap", "Copernicus", "Poly Haven", "ambientCG", "Three.js", "d3-celestial", "Konrad Gutkowski", "Jeuwre", "iNaturalist", "Baloo 2"):
    check("credits name " + source, source in text)
pg.screenshot(path=str(OUT / "credits.png"))
pg.keyboard.press("Escape")
check("credits close", E("$('credits').classList.contains('off') && !playing"))
# Installable as an app: the browser reads the manifest, and the icons have the size it names
man = pg.context.new_cdp_session(pg).send("Page.getAppManifest")
check("app manifest is read", man["url"].endswith("/manifest.webmanifest") and not man["errors"], man["errors"])
check("app has the name of the page", E("fetch('manifest.webmanifest').then(r => r.json()).then(m => m.name === document.title && document.title.startsWith($('start').querySelector('h1').textContent))"))
check("app icons", E("""fetch('manifest.webmanifest').then(r => r.json()).then(m => Promise.all(m.icons.map(async i => { const b = await createImageBitmap(await (await fetch(i.src)).blob()); return i.sizes === b.width + 'x' + b.height; }))).then(a => a.length > 1 && a.every(Boolean))"""))
# The settings are on the start screen too, without the other pages of the menu. What is picked there holds when the game begins
SOLO = "!$('menu').classList.contains('off') && [...document.querySelectorAll('.pane:not(.off)')].map(e => e.id).join() === 'mSet' && !$('mTabs').offsetWidth && $('mTit').textContent === 'Einstellungen' && $('bGo').textContent === 'Fertig' && !playing && !paused"
pg.click("#bSet"); check("start screen: settings open", E(SOLO)); pg.screenshot(path=str(OUT / "start_settings.png"))
was = E("[zi, tod]"); pg.keyboard.press("t"); pg.keyboard.press("m"); check("start screen: keys do not play while the settings are open", E("[zi, tod]") == was and E(SOLO))
pg.keyboard.press("Escape"); check("start screen: Escape closes the settings", E("$('menu').classList.contains('off') && !playing"))
pg.click("#bSet"); pg.select_option("#selT", "4"); pg.select_option("#selW", "schnee"); pg.click("#bGo"); check("start screen: the button closes the settings", E("$('menu').classList.contains('off') && !playing"))
pg.click("#go")
pg.wait_for_timeout(500)
check("mouse is captured", E("locked() && !paused"))
check("time and weather from the start screen hold", E("!live && zi === 4 && Math.abs(tod - .94) < .01 && snow && !WX.auto"), E("[live, tod, snow]")); E("setTime(0); live = false; setWx(''); WX.auto = false")
pg.mouse.move(500, 300); pg.mouse.move(520, 300)
yaw = E("yaw")
pg.mouse.move(700, 350, steps=5); pg.wait_for_timeout(100)
check("mouse looks around", E("yaw") < yaw - .1)
E("document.exitPointerLock()"); pg.wait_for_timeout(200)
check("freed mouse pauses", E("paused"))
check("the pause has all pages and begins with the map", E("$('mTit').textContent === 'Pause' && $('bGo').textContent === 'Weiterspielen' && $('mTabs').offsetWidth > 0 && !$('mMap').classList.contains('off') && $('mSet').classList.contains('off')"))
check("wide menu: the map fills the height, what is picked stands beside it", E("$('mBox').clientHeight > 300 && $('mInfo').clientHeight > 120 && $('mInfo').getBoundingClientRect().left >= $('mBox').getBoundingClientRect().right && $('mMap').scrollHeight <= $('mMap').clientHeight"), E("[$('mBox').clientHeight, $('mInfo').clientHeight]"))
NAMES = "(() => { const L = [...$('mIn').querySelectorAll('.pin span')].filter(e => e.offsetWidth && e.style.visibility !== 'hidden').map(e => e.getBoundingClientRect()); return [L.length, L.some((a, i) => L.some((b, k) => k < i && a.left < b.right && b.left < a.right && a.top < b.bottom - 3 && b.top < a.bottom - 3))]; })()"
names = E(NAMES); check("map: names do not lie on each other", names[0] > 3 and not names[1], names)
shown = E("['Feueralarm', 'Pakettour', 'Gipfelwanderung'].map(n => { const b = [...$('mIn').querySelectorAll('.mis')].find(e => e.textContent.includes(n)); b.click(); return b.lastChild.offsetWidth > 0 && b.lastChild.style.visibility !== 'hidden'; })"); check("map: the picked point shows its name", all(shown) and not E(NAMES)[1], shown)
pg.wait_for_timeout(500); pg.click("#bGo"); pg.wait_for_timeout(1700)
check("goes on and captures again", E("!paused && locked()"))
check("shortcuts of the browser do not play", E("""(() => { const k = (t, o) => dispatchEvent(new KeyboardEvent(t, o)); k('keydown', { code: 'KeyA', metaKey: true }); k('keydown', { code: 'KeyF', ctrlKey: true }); const a = !key.KeyA && !key.KeyF && !free && !paused;
  k('keydown', { code: 'KeyW' }); const b = key.KeyW === 1; k('keyup', { code: 'MetaLeft', key: 'Meta' }); return a && b && !key.KeyW; })()"""))

# Black discs once lay at the stamp boxes: distances below -4 m wrapped round in the bytes of the field map
check("field map fits into its bytes", E("FDI.every(d => d >= -4 && d <= 12)"))

# Photo: a postcard that can be saved, the game waits meanwhile
E("document.exitPointerLock()"); E("paused && menu()"); E("navigator.canShare = () => true; navigator.share = async d => { window.SHARED = d.files[0].name; }; freeze(); photo()"); pg.wait_for_selector("#photo:not(.off)", timeout=30000)
check("photo pauses the game", E("paused && $('menu').classList.contains('off')")); pg.wait_for_function("$('phI').naturalWidth > 0", timeout=30000); check("postcard has a picture", E("$('phI').naturalWidth === card.w && card.w >= 1080 && card.file.size > 40000 && /^oberems-[a-z0-9-]+\\.jpg$/.test(card.file.name)"), E("[card.w, card.h, card.file.size, card.file.name]"))
pg.click("#phT"); check("photo can be shared", E("SHARED === card.file.name"))
with pg.expect_download() as dl: pg.click("#phS")
check("photo can be saved", dl.value.suggested_filename.endswith(".jpg")); pg.keyboard.press("KeyM"); check("back to the photo mode", E("!card && !!free")); pg.keyboard.press("KeyM"); check("game goes on after the photo", E("!paused && !card && $('photo').classList.contains('off') && $('menu').classList.contains('off')"))
pg.wait_for_timeout(2000); check("no menu after the photo", E("!paused")); check("resolution is as before", E("Math.abs($('gl').width - innerWidth * PR[pi]) < 2"), E("[$('gl').width, innerWidth, PR[pi]]"))

# Sound: quiet while paused; vehicles close by are heard
E("menu()"); pg.wait_for_timeout(400)
check("sound stops in the pause", E("paused && AC.state === 'suspended'"))
E("menu()"); pg.wait_for_timeout(400)
check("sound goes on", E("!paused && AC.state === 'running'"))
E("NPC[0].idle = 0; for (const c of CARS) c.of = null; sim(.2); { const n = NPC[0]; P.x = n.x + 4; P.z = n.z; } sim(.3)")
check("vehicle close by is heard", E("CARS.some(c => c.of === NPC[0])"))

# Loudness of what really comes out, in dB: it once was far below hearing while every sound was "running"
E("""window.AN = AC.createAnalyser(); AN.fftSize = 32768; LIM.connect(AN); window.dB = () => { const b = new Float32Array(AN.fftSize); AN.getFloatTimeDomainData(b); return 10 * Math.log10(b.reduce((s, v) => s + v * v, 0) / b.length + 1e-12); }""")
def loud(js, n=9):
    E(js)
    for _ in range(n): E("sim(.1)"); pg.wait_for_timeout(100)
    return E("dB()")
v = [loud(js) for js in ("P.x = 300; P.z = 200; 0", "ride = VEH[0]; ride.v = 8; 0", "ride = LF10; horn(); 0")]; E("FIRE.toggle(); FIRE.toggle(); for (const q of VEH) resetV(q); ride = null; P.g.visible = true; 0")
check("on foot, van and siren can be heard", v[0] > -44 and v[1] > -30 and v[2] > -26 and max(v) < -12, v)
E("$('selVol').value = '0'; $('selVol').onchange({ target: $('selVol') })"); q = loud("0", 13); check("sound can be switched off", q < -80 and E("S.vol") == 0, q); E("$('selVol').value = ''; $('selVol').onchange({ target: $('selVol') })"); check("and on again", loud("0") > -50 and E("!('vol' in S)"))

# Surroundings: the fountain is heard close by only, the bell strikes the hour, an owl calls in the forest at night
E("[P.x, P.z] = [START[0], START[1]]; P.y = surf(P.x, P.z); sim(.6)"); pg.wait_for_function("AMB.L.fountain.g.value > .0075", timeout=30000); check("fountain is heard", True, E("AMB.L.fountain.g.value"))
E("""window.SND = { x: 0, z: 0, yaw: 0, up: 0, shut: 0, sun: .5, sea: 1, rain: 0, snow: false, trees: [], wood: 0, hour: 8.999, fountain: [500, 0], church: [20, 0], sheep: [], stream: 99 }; window.AMT = AC.currentTime;
  window.amb = (n, o) => { Object.assign(SND, o); for (let i = 0; i < n; i++) AMB.update(AMT += .5, SND); return AMB.log; }; AMB.log = {}; amb(1); amb(1, { hour: 9.001 })""")
check("bell strikes nine", E("AMB.log.bell") == 9); check("bell is quiet when the clock is moved", E("amb(1, { hour: 14.5 }).bell") == 9)
check("owl at night in the forest", E("amb(300, { sun: -.6, wood: 1, trees: [[9, 9]] }).owl > 0 && !AMB.log.blackbird && !AMB.log.sparrow"), E("AMB.log"))
E("ambT = 0; P.x += 200; sim(.6)"); pg.wait_for_function("AMB.L.fountain.g.value < .00375", timeout=30000); check("fountain fades away", True)
E("window.UP = []; window.AU = AMB.update; AMB.update = (n, s) => { UP.push([s.x, s.z, s.yaw, s.up, s.sun, s.hour, s.stream, ...s.church, s.fountain[0], s.fountain[1], ...s.sheep.flat()]); AU(n, s); }; for (const v of VEH) { ride = v; ambT = 0; sim(.1); } ride = null; P.g.visible = true; AMB.update = AU; sim(.1)")
check("sounds know every vehicle", E("UP.length >= VEH.length && UP.flat().every(Number.isFinite)"), E("UP.length"))
E("P.x = CHURCH.x + 5; P.z = CHURCH.z; window.TD = tod; window.LV = live; live = false; AMB.log = {}; tod = 9.999 / 24; ambT = 0; sim(.05); tod = 10.001 / 24; ambT = 0; sim(.05); tod = TD; live = LV")
check("the church strikes ten in the game", E("AMB.log.bell") == 10, E("AMB.log"))

# Birds: they sit, fly up when somebody comes, land somewhere else, and are away at night
E("""window.BS = (o) => ({ x: 9e3, y: 0, z: 9e3, fast: false, air: false, sun: .5, rain: 0, ...o }); window.CF = birds.F.find(f => f.kind === 'crow'); window.CA = CF.at; for (let i = 0; i < 2400; i++) birds.update(1 / 30, BS())""")
check("birds sit on the ground", E("birds.F.length === 3 && birds.F.every(f => f.B.every(b => !b.s && Math.abs(b.y - surf(b.x, b.z)) < .3))"))
E("{ const b = CF.B[0], s = BS({ x: b.x + 4, y: b.y, z: b.z }); for (let i = 0; i < 60; i++) birds.update(1 / 30, s); }"); check("crows fly up", E("CF.at !== CA && CF.B.every(b => b.s && b.y > surf(b.x, b.z) + 2)"))
E("for (let i = 0; i < 2400; i++) birds.update(1 / 30, BS({ x: CF.at[0] + 60, z: CF.at[1] }))"); check("crows land on another field", E("CF.B.every(b => !b.s && Math.hypot(b.x - CF.at[0], b.z - CF.at[1]) < 25)"), E("CF.B.map(b => [b.s, Math.round(Math.hypot(b.x - CF.at[0], b.z - CF.at[1])), Math.round(b.y - surf(b.x, b.z))])"))
E("GLB = TH[1]; for (let i = 0; i < 900; i++) birds.update(1 / 30, BS({ x: GLB[0], y: H(...GLB) + 200, z: GLB[1], fast: true, air: true }))"); check("buzzards circle in the thermal of the glider", E("(b => Math.hypot(b.x - GLB[0], b.z - GLB[1]) < 60 && Math.abs(b.y - H(...GLB) - 214) < 25)(birds.soar[1])"))
E("birds.update(.03, BS({ sun: -.5 }))"); check("no birds at night", E("Array.from(birds.at.iC).every((v, i) => i % 4 < 3 || v === 0) && Array.from(birds.at.iP).every(Number.isFinite)"))

# Animals: cranes cross in a wedge, the woodpecker sits on a trunk, squirrels flee up a tree, the fox comes in the dark only
E("Object.assign(birds.crane, { on: 0, wait: 0, n: 99 }); window.CC = []; for (let i = 0; i < 4500; i++) { birds.update(1 / 30, BS({ x: 0, y: H(0, 0), z: 0 })); if (birds.crane.on) CC.push(birds.crane.B.filter(b => !b.off).every(b => Number.isFinite(b.y) && b.y > H(b.x, b.z) + 20)); }")
check("cranes pass over", E("CC.length > 1000 && CC.every(Boolean) && birds.crane.c > 9"), E("[CC.length, birds.crane.c]"))
E("window.WP = spot([700, 200], 1, 1); window.WS = o => ({ x: WP[0], y: H(...WP), z: WP[1], yaw: 0, fast: false, air: false, sun: .5, rain: 0, ...o }); for (let i = 0; i < 3000 && birds.pecker.off; i++) birds.update(1 / 30, WS())")
check("woodpecker sits on a trunk", E("(q => !q.off && world.TL.some(t => !t[5] && Math.hypot(t[0] - q.x, t[1] - q.z) < 1) && q.y > H(q.x, q.z) + 2)(birds.pecker)"))
E("for (let i = 0; i < 9000 && !WILD.A.some(q => q.s === 'sit'); i++) WILD.update(1 / 30, WS()); window.SQ = WILD.A.find(q => q.s === 'sit')")
check("squirrel sits in the wood", E("!!SQ && Math.abs(SQ.y - H(SQ.x, SQ.z)) < .3 && SQ.g.visible"))
E("{ window.SU = 0; const p = WS({ x: SQ.x + 2, z: SQ.z }); for (let i = 0; i < 300; i++) { WILD.update(1 / 30, p); SU = Math.max(SU, SQ.y - H(SQ.x, SQ.z)); } }"); check("squirrel runs up its tree", E("SU > 6 && !SQ.g.visible"), E("SU"))
check("no fox by day", E("WILD.F.s === 'off'")); E("for (let i = 0; i < 3000 && WILD.F.s === 'off'; i++) WILD.update(1 / 30, WS({ x: -300, z: -560, sun: -.3 })); for (let i = 0; i < 60; i++) WILD.update(1 / 30, WS({ x: -300, z: -560, sun: -.3 }))")
check("fox trots in the dark", E("WILD.F.s === 'on' && Math.abs(WILD.F.y - surf(WILD.F.x, WILD.F.z)) < .2 && WILD.F.g.visible"))
# Dogs on the lead and cats in the gardens
E("""{ window.PET = { far: 0, near: 9, sniff: 0, turn: 0, nan: 0, hand: 0 }; for (const q of FOLK) if (q.dog) q.i = q.d > 0 ? q.p.length - 14 : 14; const D0_ = WILD.D.map(q => q.o.d), me = { x: 0, z: 0 }, s = [P.x, P.z]; P.x = P.z = 900;
  sim(60, () => { for (const q of WILD.D) { const d = Math.hypot(q.x - q.o.x, q.z - q.o.z); if (T < 1 || q.h === null) continue; PET.far = Math.max(PET.far, d); PET.nan += !Number.isFinite(q.y + q.a); PET.sniff += q.o.dog.stop > 0; } }); PET.turn = WILD.D.filter((q, i) => q.o.d !== D0_[i]).length; [P.x, P.z] = s; }""")
check("dogs stay within the length of the lead, sniff and turn round", E("WILD.D.length === 3 && PET.far < 3.2 && !PET.nan && PET.sniff > 60 && PET.turn > 0"), E("PET"))
E("window.CS = o => WS({ x: 1200, z: -900, ...o }); window.CBAD = 0; for (const c of WILD.C) for (let i = 0; i < 3000; i++) { WILD.update(1 / 30, CS({ x: c.x + 20, z: c.z })); if (!(i % 10)) CBAD += WILD.C.some(q => collide({ x: q.x, z: q.z }, .2) || roadAt(q.x, q.z).d < .3 || Math.hypot(q.x - q.home[0], q.z - q.home[1]) > 40 || Math.abs(q.y - surf(q.x, q.z)) > .1); }")
check("cats stay in the gardens, off the roads and out of walls", E("WILD.C.length === 8 && !CBAD"), E("[WILD.C.length, CBAD, WILD.C.map(q => [q.name, q.x | 0, q.z | 0])]"))
check("a shy cat far from home runs away, too", E("""(() => { const q = WILD.C[7], p = { x: -393, z: -7.3 }; q.x = -394.6; q.z = -7.3; q.s = 'sit'; q.t = 9; for (let i = 0; i < 150; i++) WILD.update(1 / 30, CS(p)); const d = Math.hypot(q.x - p.x, q.z - p.z); [q.x, q.z] = q.home; q.s = 'sit'; return d > 4; })()"""))  # it once sat still at the edge of the village
check("a shy cat runs away, a tame one stays and can be stroked", E("""(() => { const shy = WILD.C.filter(q => !q.name), c = WILD.C.find(q => q.name), go = (q, s) => { q.s = 'sit'; q.t = 9; const p = { x: q.x + 1.5, z: q.z }; for (let i = 0; i < 150; i++) WILD.update(1 / 30, CS({ ...p, ...s })); return Math.hypot(q.x - p.x, q.z - p.z); }, a = shy.map(q => go(q)), b = go(c), t = WILD.tame({ x: c.x + 1, z: c.z }) === c, w = WILD.pet(c); return a.every(d => d > 4) && b < 1.6 && t && w.includes(c.name) && c.s === 'pet' && !WILD.tame({ x: shy[0].x, z: shy[0].z }); })()"""))
check("no cats in the rain", E("(() => { const c = WILD.C[0]; WILD.update(.03, CS({ x: c.x + 30, z: c.z, rain: 1 })); const r = c.g.visible; WILD.update(.03, CS({ x: c.x + 30, z: c.z })); return !r && c.g.visible; })()"))
check("every voice has sightings", E("Object.values(SIGHT).every(c => c.length === 12 && c.some(Boolean)) && [0, 1, 2, 3].every(s => sighted('tit', s) > 0)"))

# Far shadows: the coarse map is drawn, stays while the player is near and follows when they are far away
pg.set_viewport_size({"width": 480, "height": 300}); E("quality(2)")  # from here on the picture counts, a small one will do
E("window.M1 = () => GU.uFM.value.elements.join(); sim(.1); draw(); window.A1 = M1(); P.x += 5; sim(.1); draw()")
check("far shadows stay for small steps", E("A1 === M1() && !GU.uFM.value.equals(new THREE.Matrix4())"))
E("P.x += 300; sim(.1); draw()"); check("far shadows follow the player", E("A1 !== M1()"))

# Calm picture: on at normal quality, off when saving power, the camera matrix is left as it was, all triangles are still counted
E("sim(.1); window.PM = cam.projectionMatrix.elements.join(); draw(); draw(); draw()")
check("averaging is on", E("calm && !!fx && cam.projectionMatrix.elements.join() === PM && R.info.render.triangles > 10000"), E("R.info.render.triangles"))
E("window.Q0 = S.q; quality(0); draw()"); check("averaging is off when saving power", E("fx === null && !fxOn")); E("quality(Q0); draw()"); check("averaging is back", E("!!fx"))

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
got = E("""(() => { const q0 = S.q, gl = R.getContext(); draw(); const off = GU.uCx.value.w; quality(1); while (gl.getError()); sim(.1); for (let i = 0; i < 9; i++) paint(); const on = GU.uCx.value.w, d = Math.hypot(GU.uCx.value.x - P.x, GU.uCx.value.z - P.z), e = gl.getError(); quality(0); draw(); const again = GU.uCx.value.w; quality(q0 || 0); return [off, on, d, e, again]; })()""")
check("cars mirror their surroundings", got[0] == 0 and got[1] == 1 and got[2] < 5 and got[3] == 0 and got[4] == 0, got)

# Walls: the openings of windows and doors are cut out, the rest is closed and nothing lies twice (a gable 10 m wide, 4 m at the eaves, 7 m at the top)
got = E("""(() => { const G = new Geo(), H = [[1, 2, 1, 2.2, .3], [1, 2, 3, 4, .3], [4, 5, -1, 2, 0], [4.8, 6, 3, 4.5, .2]], top = s => 7 - Math.abs(s - 5) * .6; wallFace(G, (s, y) => [s, y, 0], 0, 10, -1, top, [5], H, '#ffffff');
  let area = 0; const v = G.v, hit = (x, y) => { let n = 0; for (let i = 0; i < v.length; i += 9) { const c = (a, b) => (v[b] - v[a]) * (y - v[a + 1]) - (v[b + 1] - v[a + 1]) * (x - v[a]); if (c(i, i + 3) > 0 && c(i + 3, i + 6) > 0 && c(i + 6, i) > 0) n++; } return n; };
  for (let i = 0; i < v.length; i += 9) area += ((v[i + 3] - v[i]) * (v[i + 7] - v[i + 1]) - (v[i + 4] - v[i + 1]) * (v[i + 6] - v[i])) / 2; return [area, hit(1.51, 1.63), hit(4.52, .13), hit(5.51, 3.71), hit(1.53, 2.57), hit(8.03, 2.01)]; })()""")
check("walls have openings and no gaps", abs(got[0] - (65 - 1.2 - 1 - 3 - 1.8)) < .01 and got[1:] == [0, 0, 0, 1, 1], got)

# Lights at night: lamps and headlights light the road, a wet street mirrors them, houses hide them, by day all is off
E("""window.nightAt = tod; live = false; tod = .5; sim(.1); draw(); window.dayOff = GU.uLg.value.w === 0; tod = .94; sim(.1);
  window.lum = (x, z) => { cam.position.set(x + 6, surf(x, z) + 5, z + 6); cam.lookAt(x, surf(x, z), z); GU.uCam.value.copy(cam.position); draw(); const gl = R.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, a = new Uint8Array(4 * 400); gl.readPixels((w >> 1) - 10, (h >> 1) - 10, 20, 20, gl.RGBA, gl.UNSIGNED_BYTE, a); return a.reduce((s, v, i) => i % 4 < 3 ? s + v : s, 0) / 1200; };
  window.lampOff = f => { const t = GU.uLt.value, d = t.image.data, o = d.slice(); d.fill(-99); t.needsUpdate = true; const v = f(); d.set(o); t.needsUpdate = true; return v; }; 0""")
got = E("(() => { const l = world.lamps.find(l => !l.old), x = l.x + Math.sin(l.r) * 2, z = l.z + Math.cos(l.r) * 2; return [lum(x, z), lampOff(() => lum(x, z))]; })()"); check("street lamps light the ground at night only", E("dayOff") and got[0] > got[1] * 1.25 + 3, got)
E("quality(2)")  # only this level has shadows at night
got = E("""(() => { const l = world.lamps.find(l => !l.old), v = VEH[0], keep = [v.x, v.z, v.y, v.a, P.x, P.z], s = Math.sin(l.r), c = Math.cos(l.r), pick = lampCast.pick, put = d => { v.x = l.x + s * 5 + d; v.z = l.z + c * 5; v.a = l.r + 1.57; v.y = surf(v.x, v.z); v.g.position.set(v.x, v.y, v.z); v.g.rotation.y = v.a; v.g.updateMatrixWorld(true); }, at = () => { const x = l.x + s * 6.5, z = l.z + c * 6.5, look = cam.lookAt; cam.lookAt = (...q) => { cam.position.set(x + s * 4, surf(x, z) + 8, z + c * 4); GU.uCam.value.copy(cam.position); look.apply(cam, q); }; lum(x, z); const r = lum(x, z); cam.lookAt = look; return r; };
  P.x = l.x + s * 6; P.z = l.z + c * 6; v.g.visible = true; put(0); const a = at(); lampCast.pick = () => (GU.uLs.value[0].w = -1, false); const b = at(); lampCast.pick = pick; put(60); const d = at(); [v.x, v.z, v.y, v.a, P.x, P.z] = keep; v.g.position.set(v.x, v.y, v.z); v.g.rotation.y = v.a; return [a, b, d]; })()"""); check("a car throws a shadow in the light of a street lamp", got[0] < min(got[1], got[2]) * .75, got)
got = E("(() => { const v = VEH[0], r = ride; ride = v; const x = v.x + Math.sin(v.a) * 9, z = v.z + Math.cos(v.a) * 9, a = lum(x, z), on = GU.uHp.value[0].w; ride = null; return [a, lum(x, z), on, (ride = r, 0)]; })()"); check("the car in use lights the ground ahead", got[2] >= 1 and got[0] > got[1] + 5, got)
got = E("(() => { const v = VEH[0], r = ride; ride = v; const s = Math.sin(v.a), c = Math.cos(v.a), k = v.g.lights[0][0] + .35, f = v.g.lights[0][2] + 4, at = q => lum(v.x + s * f + c * q, v.z + c * f - s * q), o = [at(k), at(0), at(-k)]; ride = r; return o; })()"); check("headlights throw two cones", min(got[0], got[2]) > got[1] * 1.1, got)
got = E("""(() => { const v = VEH[0], w = VEH[1], r = ride, keep = [w.x, w.z, w.y, w.a, w.g.visible], s = Math.sin(v.a), c = Math.cos(v.a), aim = headCast.aim, put = d => { w.x = v.x + s * d; w.z = v.z + c * d; w.y = surf(w.x, w.z); w.g.position.set(w.x, w.y, w.z); w.g.rotation.y = w.a; w.g.updateMatrixWorld(true); }, at = () => { lum(v.x + s * 15, v.z + c * 15); return lum(v.x + s * 15, v.z + c * 15); };
  ride = v; w.a = v.a + 1.57; w.g.visible = true; put(9); const a = at(); headCast.aim = () => (GU.uHs.value = 0, false); const b = at(); headCast.aim = aim; ride = r; [w.x, w.z, w.y, w.a, w.g.visible] = keep; w.g.position.set(w.x, w.y, w.z); w.g.rotation.y = w.a; return [a, b]; })()"""); check("headlights do not shine through a car", got[0] < got[1] * .85, got)
got = E("""(() => { const g = R.getContext(), S = [g.SAMPLER_2D, g.SAMPLER_CUBE, g.SAMPLER_2D_SHADOW, g.SAMPLER_2D_ARRAY, g.SAMPLER_3D]; return Math.max(...R.info.programs.map(p => { let k = 0; for (let i = g.getProgramParameter(p.program, g.ACTIVE_UNIFORMS); i--;) { const u = g.getActiveUniform(p.program, i); if (S.includes(u.type)) k += u.size; } return k; })); })()"""); check("no material needs more than 16 textures", 8 < got <= 16, got)  # what every graphics chip has; one more and it draws nothing
E("quality(1)")
check("a wet street mirrors lamps", E("(() => { GU.uWet.value = 1; const l = world.lamps[0]; lum(l.x, l.z); const n = GU.uLp.value.filter(v => v.w > 0).length; GU.uWet.value = 0; return n > 0 && GU.uLp.value.every(v => v.toArray().every(Number.isFinite)); })()"))
got = E("""(() => { GU.uWet.value = 1; const n = CARL.find(q => q.n.g.parent && !VEH.includes(q.n) && q.n !== LOANL).n, vis = n.g.visible, y = H(n.x, n.z), s = Math.sin(n.a), k = Math.cos(n.a), pair = d => { n.g.visible = true; n.g.position.set(n.x, y, n.z); n.g.rotatioy = n.a; cam.position.set(n.x + s * d, y + 12, n.z + k * d); cam.lookAt(n.x, y, n.z); cam.updateMatrixWorld(); shine(); const L = GU.uLp.value.filter((v, i) => v.w > 0 && Math.abs(GU.uLc.value[i].y - HEADC[1]) < .01 && Math.hypot(v.x - n.x, v.z - n.z) < 7); return L.length === 2 ? +L[0].sub(L[1]).length().toFixed(2) : L.length; }, r = [pair(12), 2 * n.g.lights[0][0], pair(80)]; n.g.visible = vis; GU.uWet.value = 0; return r; })()"""); check("a wet street mirrors both headlights, far away as one", abs(got[0] - got[1]) < .1 and got[2] == 1, got)
check("houses hide lights", E("(() => { const b = D0.b.find(b => b[2] > 6 && b[3] > 6 && hidden(b[0] - 30, b[1], b[0] + 30, b[1])); return !!b && !hidden(START[0], START[1], START[0] + .5, START[1]); })()"))
E("tod = nightAt; sim(.1)")

# Too slow at the lowest resolution: a desktop ends at the saver level in full resolution, the picked level stays in the save, the list shows the level in use
AUTO = "[ql, S.q, R.getPixelRatio(), sun.castShadow, $('selQ').value, $('qT').textContent]"
E("quality(2); for (let i = 0; i < 4000; i++) adapt(23)"); check("fast enough: no saver level", E("ql === 2 && !S.eco"), E(AUTO))
E("for (let i = 0; i < 45; i++) adapt(40)"); check("slow: first without effects", E("ql === 1 && S.q === 2 && $('selQ').value === '1' && $('qT').textContent === 'automatisch gesenkt'"), E(AUTO))
E("for (let i = 0; i < 4000 && PR[pi] > .7; i++) adapt(40); for (let i = 0; i < 149; i++) adapt(20)"); check("lowest resolution is enough: no saver level", E("ql === 1 && pi === 0 && !S.eco"), E(AUTO))
E("window.SHD = () => new Set(R.info.programs); for (let i = 0; i < 4000; i++) adapt(40)"); check("the change waits for its shaders", E("busy && ql === 1")); pg.wait_for_function("!busy", timeout=60000)
E("window.P0 = SHD(); draw()"); got = E("R.info.programs.filter(p => !P0.has(p)).length"); check("the first picture after it needs hardly any new shader", got <= 2, got)
check("still slow: saver level", E(AUTO) == [0, 2, 1, False, "0", "automatisch gesenkt"], E(AUTO))
E("$('selQ').value = 2; $('selQ').onchange({ target: $('selQ') })"); pg.wait_for_function("!busy", timeout=60000); check("picking a level leaves the automatic saver level", E("ql === 2 && S.q === 2 && !S.eco && !$('qT').textContent"), E(AUTO))

E("quality(0)")

# Gamepad: stick walks, start pauses
E("""window.G0 = { connected: true, mapping: 'standard', axes: [0, -1, 0, 0], buttons: Array.from({ length: 17 }, () => ({ value: 0 })) }; navigator.getGamepads = () => [G0]; pad(.03); sim(.5)""")
check("gamepad walks", E("padY > .9 && P.v > 2"), E("P.v"))
E("G0.axes[1] = 0; G0.buttons[9].value = 1; pad(.03)"); check("gamepad pauses", E("paused"))
E("G0.buttons[9].value = 0; pad(.03); G0.connected = false; pad(.03)")

# Lost graphics: the page loads again and the player stands where they were
E("menu(); [P.x, P.z] = spot([60, -200], .6, .3); window.R0 = 1; R.getContext().getExtension('WEBGL_lose_context').loseContext()")
pg.wait_for_function("window.R0 === undefined && !document.getElementById('go').disabled && typeof P !== 'undefined'", timeout=180000)
E("endTitle()"); check("lost graphics: back at the same place", E("Math.hypot(P.x - 60, P.z + 200) < 25"), E("[P.x, P.z]"))
