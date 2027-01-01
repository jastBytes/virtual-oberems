# Loading, credits, mouse capture and pause, sound and animals on a desktop. The picture: picture.py, night.py. Phones and the Xbox: devices.py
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
# The call for photos: a mail to the right address, and nothing starts behind the window
pg.click("#bSend"); check("call for photos: open, with a mail and its template", E("!$('send').classList.contains('off') && $('seA').href.startsWith('mailto:virtual-oberems@jast-bytes.de?subject=Fotos%20aus%20Oberems&body=Genaue%20Adresse') && $('seA').textContent") == "virtual-oberems@jast-bytes.de", E("$('seA').href")); pg.screenshot(path=str(OUT / "send.png"))
E("navigator.clipboard.writeText = async t => { window.COPIED = t; }; 0"); pg.click("#seC"); pg.wait_for_function("$('seC').textContent === 'Kopiert'"); check("call for photos: the address is copied", E("COPIED") == "virtual-oberems@jast-bytes.de")
pg.keyboard.press("Escape"); check("call for photos: Escape closes it", E("$('send').classList.contains('off') && !playing")); pg.click("#bSend"); pg.click("#seX"); check("call for photos: so does the button", E("$('send').classList.contains('off') && !playing"))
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
v = [loud(js) for js in ("P.x = 300; P.z = 200; 0", "ride = VEH[1]; ride.v = 8; 0", "ride = LF10; horn(); 0")]; E("FIRE.toggle(); FIRE.toggle(); for (const q of VEH) resetV(q); ride = null; P.g.visible = true; 0")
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
check("a shy cat between walls, without a long way out, runs away, too", E("""(() => { const q = WILD.C[5], p = { x: -140.634, z: 84.003 }; q.x = -142.134; q.z = 84.003; q.s = 'sit'; q.t = 9; for (let i = 0; i < 150; i++) WILD.update(1 / 30, CS(p)); const d = Math.hypot(q.x - p.x, q.z - p.z); [q.x, q.z] = q.home; q.s = 'sit'; return d > 4; })()"""))
check("a shy cat runs away, a tame one stays and can be stroked", E("""(() => { const shy = WILD.C.filter(q => !q.name), c = WILD.C.find(q => q.name), go = (q, s) => { q.s = 'sit'; q.t = 9; const p = { x: q.x + 1.5, z: q.z }; for (let i = 0; i < 150; i++) WILD.update(1 / 30, CS({ ...p, ...s })); return Math.hypot(q.x - p.x, q.z - p.z); }, a = shy.map(q => go(q)), b = go(c), t = WILD.tame({ x: c.x + 1, z: c.z }) === c, w = WILD.pet(c); return a.every(d => d > 4) && b < 1.6 && t && w.includes(c.name) && c.s === 'pet' && !WILD.tame({ x: shy[0].x, z: shy[0].z }); })()"""))
check("no cats in the rain", E("(() => { const c = WILD.C[0]; WILD.update(.03, CS({ x: c.x + 30, z: c.z, rain: 1 })); const r = c.g.visible; WILD.update(.03, CS({ x: c.x + 30, z: c.z })); return !r && c.g.visible; })()"))
check("every voice has sightings", E("Object.values(SIGHT).every(c => c.length === 12 && c.some(Boolean)) && [0, 1, 2, 3].every(s => sighted('tit', s) > 0)"))

# Gamepad: stick walks, start pauses
E("""window.G0 = { connected: true, mapping: 'standard', axes: [0, -1, 0, 0], buttons: Array.from({ length: 17 }, () => ({ value: 0 })) }; navigator.getGamepads = () => [G0]; pad(.03); sim(.5)""")
check("gamepad walks", E("padY > .9 && P.v > 2"), E("P.v"))
E("G0.axes[1] = 0; G0.buttons[9].value = 1; pad(.03)"); check("gamepad pauses", E("paused"))
E("G0.buttons[9].value = 0; pad(.03); G0.connected = false; pad(.03)")

# Lost graphics: the page loads again and the player stands where they were
E("menu(); [P.x, P.z] = spot([60, -200], .6, .3); window.R0 = 1; R.getContext().getExtension('WEBGL_lose_context').loseContext()")
pg.wait_for_function("window.R0 === undefined && !document.getElementById('go').disabled && typeof P !== 'undefined'", timeout=180000)
E("endTitle()"); check("lost graphics: back at the same place", E("Math.hypot(P.x - 60, P.z + 200) < 25"), E("[P.x, P.z]"))
