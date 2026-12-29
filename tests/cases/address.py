# Travel to an address (menu and link) and a start position of one's own
import json
pg = page(960, 600); E = pg.evaluate
got = E("""ADDR.map(a => { const v = atHouse(a), [x, z, nx, nz] = world.front[a.b] || [], p = { x: v.x, z: v.z }; let e = .6; while (e < 4 && collide({ x: x + nx * e, z: z + nz * e }, .1)) e += .4; return { e, n: a.n, d: Math.hypot(v.x - x, v.z - z), ok: Number.isFinite(v.x + v.z + v.a) && !collide(p, .45) && !hidden(v.x, v.z, x + nx * e, z + nz * e), front: (v.x - x) * nx + (v.z - z) * nz > 1 }; })""")
bad = [(g["n"], g["e"], g["d"], g["ok"], g["front"]) for g in got if not (g["ok"] and g["front"] and g["d"] and g["d"] < 20)]
BUILT = {"Brunnenplatz 3a", "Erlenblick 29", "Friedhofstraße 7a"}  # a garage or the next house stands right before the door: one stands beside it, the pictures were looked at
check("one stands in front of every house and sees it", len(got) >= 360 and {b[0] for b in bad} <= BUILT and all(b[2] < 9 and b[4] for b in bad), [len(got), bad])
check("every address has a link of its own", E("new Set(ADDR.map(a => addrKey(a.n))).size === ADDR.length && ADDR.every(a => { linkTo(a.n); return linked() === a; })"))
check("other spellings", E("['hauptstrasse-27C', 'Hauptstr._27c', 'HAUPTSTRAßE%2027c'].every(t => { linkTo(t); return linked().n === 'Hauptstraße 27c'; })"))
check("wrong links", E("['Hauptstra%C3%9Fe-999', '%E0%A4', '<b>'].every(t => { linkTo(t); return linked() === null; })")); E("linkTo('')")

AT = "(t => { const v = atHouse(ADDR.find(a => a.n === t)); return playing && !ride && Math.hypot(P.x - v.x, P.z - v.z) < 1; })"
ph = page(390, 780, phone=True); ph.tap("#go"); ph.tap("#bM"); ph.select_option("#selStr", "Mühlweg"); ph.select_option("#selNo", label="16b"); ph.tap("#bAdr"); ph.evaluate("sim(.5)")
check("phone: travel from the menu", ph.evaluate(f"!paused && {AT}('Mühlweg 16b') && decodeURIComponent(location.hash) === '#Mühlweg-16b' && $('msg').textContent === 'Mühlweg 16b'"), ph.evaluate("[location.hash, $('msg').textContent]"))
ph.tap("#bM"); ph.tap("#bSt")  # with the second button
for w, h in ((390, 780), (320, 568), (780, 360)):
    ph.set_viewport_size({"width": w, "height": h}); ph.evaluate("$('mMap').scrollTop = 1e4"); ph.screenshot(path=str(OUT / f"address_menu_{w}.jpg"), type="jpeg")
    check(f"menu {w}x{h}: address and start position fit", ph.evaluate("(() => { const c = $('mMap').getBoundingClientRect(); return ['selStr', 'selNo', 'bAdr', 'bStX', 'bSt', 'bHome'].every(i => { const r = $(i).getBoundingClientRect(); return r.width > 40 && r.height >= 40 && r.left >= c.left && r.right <= c.right + 1 && r.top >= c.top && r.bottom <= c.bottom + 1; }) && $('mMap').scrollWidth <= $('mMap').clientWidth; })()"))

# Link: at the start, while playing, wrong
li = page(480, 300, link="#hauptstrasse-27C"); li.click("#go"); check("link: the game begins at the house", li.evaluate(f"{AT}('Hauptstraße 27c') && $('msg').textContent.startsWith('Hauptstraße 27c. ')"))
li.evaluate("document.exitPointerLock(); paused || menu(); location.hash = '#Brunnenplatz-4'"); li.wait_for_timeout(300); check("link: changed while the menu is open", li.evaluate(f"!paused && {AT}('Brunnenplatz 4')"))
li.evaluate("freeze(); location.hash = '#Mühlweg-5'"); li.wait_for_timeout(300); check("link: changed in the photo mode", li.evaluate(f"!free && {AT}('Mühlweg 5')"))
li.evaluate("menu(); report()"); li.wait_for_selector("#rep:not(.off)", timeout=60000); li.evaluate("location.hash = '#Heuweg-7'"); li.wait_for_timeout(300); check("link: changed while a bug is reported", li.evaluate(f"!rep && !paused && {AT}('Heuweg 7')"))
at = li.evaluate("[P.x, P.z]"); li.evaluate("location.hash = '#Nirgendwo-1'"); li.wait_for_timeout(300); check("link: no such address", li.evaluate("[P.x, P.z]") == at and "gibt es" in li.inner_text("#msg"))

# Own start position: saved with the view, kept after loading again, a link goes first
def again(link=""):
    li.goto("about:blank"); li.goto(home + link); li.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000); li.click("#go")
home = li.evaluate("location.origin + location.pathname")
SQUARE = "Math.hypot(P.x - START[0], P.z - START[1]) < .5"
again("#Nirgendwo-1"); check("link: begins on the square without the address", li.evaluate(SQUARE) and li.inner_text("#msg").startswith("Diese Adresse"))
li.evaluate("document.exitPointerLock(); jump(atHouse(ADDR[200])); yaw = 2.1; camMode = 2; pitch = -.4; paused || menu(); linkTo(ADDR[5].n); $('bSt').click()"); at = li.evaluate("[P.x, P.z]")
check("start position: shown, link taken away", li.evaluate("location.hash === '' && !$('bStX').classList.contains('off')"))
again(); check("start position: place and view are back", li.evaluate("([x, z]) => Math.hypot(P.x - x, P.z - z) < .1 && Math.abs(yaw - 2.1) < .01 && Math.abs(pitch + .4) < .01 && camMode === 2", at), li.evaluate("[P.x, P.z, yaw, pitch, camMode]"))
again("#Heuweg-7"); check("start position: a link goes first", li.evaluate(f"{AT}('Heuweg 7') && camMode === 0"))
li.evaluate("document.exitPointerLock(); paused || menu(); $('bStX').click()"); again(); check("start position: taken back", li.evaluate(f"{SQUARE} && !('start' in S)"))
check("start position: beside the car, not from the air", li.evaluate("(() => { document.exitPointerLock(); if (paused) menu(); ride = VEH[0]; menu(); $('bSt').click(); const d = Math.hypot(S.start[0] - ride.x, S.start[1] - ride.z); menu(); ride = GL; GL.air = 1; menu(); const o = $('bSt').disabled; GL.air = 0; ride = null; return d > 1.5 && d < 3.5 && o; })()"))
for broken in ("x", [1, 2], [1, None, 0, 0, 0], [1, 2, 3, 0, 7]):
    li.evaluate("v => localStorage.setItem('emsbachtal', JSON.stringify({ start: v }))", broken); again(); check(f"start position: broken save {json.dumps(broken)}", li.evaluate(SQUARE))

# Guide: arrows to an address, a stamp or a mission, picked in the menu
gd = page(390, 780, phone=True); G = gd.evaluate; gd.tap("#go"); gd.tap("#bM"); gd.select_option("#selStr", "Mühlweg"); gd.select_option("#selNo", label="16b"); at = G("[P.x, P.z]"); gd.tap("#bLead"); G("sim(.5); hudT = 0; hud(1)")
check("guide: arrows, name and sign, nobody is moved", G("([x, z]) => !paused && dest.n === 'Mühlweg 16b' && NAV.mesh.visible && NAV.way.length > 5 && GOAL.g.visible && $('gT').textContent === 'Mühlweg 16b' && / k?m$/.test($('gD').textContent) && !$('goal').classList.contains('off') && Math.hypot(P.x - x, P.z - z) < 2", at), G("[dest, $('gT').textContent, $('gD').textContent, $('gN').textContent]"))
gd.tap("#bM"); check("guide: shown in the menu", gd.inner_text("#deT") == "Ziel: Mühlweg 16b")
for w, h in ((390, 780), (320, 568), (780, 360)):
    gd.set_viewport_size({"width": w, "height": h}); G("$('mMap').scrollTop = 0"); G("$('mIn').querySelector('[aria-label=Weitblick]').click()"); gd.screenshot(path=str(OUT / f"guide_menu_{w}.jpg"), type="jpeg")
    check(f"menu {w}x{h}: guide buttons fit", G("(() => { const c = $('mMap').getBoundingClientRect(); return [$('bLead'), $('bDest'), ...document.querySelectorAll('#mInfo button')].every(b => { const r = b.getBoundingClientRect(); return r.width > 40 && r.left >= c.left - 1 && r.right <= c.right + 1; }); })()"))
FIT = "p => { const c = $(p).getBoundingClientRect(), L = [...$(p).querySelectorAll('.row button')].filter(b => b.offsetWidth).map(b => b.getBoundingClientRect()); return L.length > 1 && L.every((r, i) => r.width > 40 && r.left >= c.left - 1 && r.right <= c.right + 1 && L.every((q, k) => k <= i || r.right <= q.left + 1 || q.right <= r.left + 1 || r.bottom <= q.top + 1 || q.bottom <= r.top + 1)); }"
for w, h in ((390, 780), (320, 568), (780, 360), (1000, 620), (1200, 760)):
    gd.set_viewport_size({"width": w, "height": h}); G("showTab('mMap'); $('mIn').querySelector('.mis').click()"); a = G(FIT, "mMap"); gd.screenshot(path=str(OUT / f"guide_mission_{w}.jpg"), type="jpeg"); G("showTab('mMis')"); b = G(FIT, "mMis"); gd.screenshot(path=str(OUT / f"guide_list_{w}.jpg"), type="jpeg")
    check(f"menu {w}x{h}: buttons of the missions fit, on the map and in the list", a and b, [a, b])
G("showTab('mMap')"); gd.set_viewport_size({"width": 390, "height": 780}); G("$('bDest').click()"); check("guide: ended in the menu", G("!dest && !GOAL.g.visible && $('mDest').classList.contains('off')"))
G("menu(); guide(leadTo('s3')); sim(6); [P.x, P.z] = [dest.x + 1, dest.z]; sim(.2)"); check("guide: arriving ends it, the stamp has the last word", G("!dest && !GOAL.g.visible && !!S.st[STAMPS[3].n] && $('msg').textContent.startsWith('Stempel')"), G("$('msg').textContent"))
G("msgEnd(); guide(leadTo('v0')); sim(6); [P.x, P.z] = [dest.x + 1, dest.z]; sim(.2); hudT = 0; hud(1)"); check("guide: arriving at a view", G("!dest && !NAV.mesh.visible && $('goal').classList.contains('off') && $('msg').textContent.startsWith('Ziel erreicht')"), G("$('msg').textContent"))
check("guide: every place can be a goal", G("[...MIS.map((m, i) => 'm' + i), ...STAMPS.map((s, i) => 's' + i), ...VIEWS.map((v, i) => 'v' + i), ...ROUTES.map((r, i) => 'w' + i)].every(k => { const d = leadTo(k); return Number.isFinite(d.x + d.z) && d.n && d.r && d.car; })"))
check("guide: a mission goes before, and picking a guide ends it", G("(() => { guide(leadTo('v0')); go(MIS[3]); begin(MIS[3]); const a = !dest && !!cur; menu(); const b = $('mList').querySelector('[data-g=m4]'); b.click(); const asks = !!cur && paused; b.click(); return a && asks && !cur && dest.m === MIS[4] && !paused && !GOAL.g.visible; })()"))
G("ride = GL; hudT = 0; hud(1)"); check("guide: no arrows on the road for the glider", G("!NAV.mesh.visible && !!dest && !$('goal').classList.contains('off')"))
G("ride = null; guide({ x: START[0] + 90, z: START[1] - 160, n: 'Test', r: 5, car: 12 }); [P.x, P.z] = START; P.y = surf(...START); sim(3); yaw = P.a = NAV.update(1, P, dest).a; dragT = 9; sim(.5); draw()"); gd.screenshot(path=str(OUT / "guide_phone.jpg"), type="jpeg")
G("ride = null; guide(leadTo('m0'))"); check("guide: a mission by car says that one is needed", G("$('msg').textContent.includes(NEED.car)"), G("$('msg').textContent")); G("sim(6); [P.x, P.z] = MIS[0].at; sim(.1)"); check("guide: said again on arrival", G("!dest && $('msg').textContent.startsWith('Ziel erreicht') && $('msg').textContent.includes(NEED.car)"), G("$('msg').textContent"))
far = G("""ADDR.map((a, i) => { const v = atHouse(a), n = NET.N[NET.near(v.x, v.z)].p; $('selStr').value = a.s; $('selStr').onchange(); $('selNo').value = i; paused = true; $('bLead').onclick(); return Math.hypot(n[0] - v.x, n[1] - v.z) < dest.car - 5 ? '' : a.n; }).filter(Boolean)""")
check("guide: a driver arrives at every address from the road", far == [], far)
