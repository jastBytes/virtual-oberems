# English: by the language of the browser, by the choice in the menu, and nothing German is left
READY = "!document.getElementById('go').disabled && PHOTO.ok"
LEFT = """(() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), L = []; for (let n; n = w.nextNode();) { const t = n.data.trim(); if (!n.parentNode.closest('script') && EN[t] !== undefined && EN[t] !== t && !Object.values(EN).includes(t)) L.push(t); }
  for (const a of ['aria-label', 'placeholder', 'alt']) for (const e of document.querySelectorAll(`[${a}]`)) { const t = e.getAttribute(a); if (EN[t] !== undefined && EN[t] !== t) L.push(t); } return L; })()"""


def pick(pg, value):
    """Picks a language in the open menu, the game loads again"""
    with pg.expect_navigation(timeout=60000):
        pg.select_option("#selLang", value)
    pg.wait_for_function(READY, timeout=180000); pg.evaluate(HELPERS)


pg = page(1000, 640, lang="en-US"); E = pg.evaluate
check("English browser: English page", E("[LANG, document.documentElement.lang, $('go').textContent, $('selLang').value]") == ["en", "en", "Play", ""], E("[LANG, document.documentElement.lang, $('go').textContent]"))
check("title is English", "open world" in pg.title(), pg.title()); check("nothing hidden", E("getComputedStyle($('go')).visibility === 'visible'"))
pg.screenshot(path=str(OUT / "lang_start.png")); pg.click("#bCred"); text = pg.inner_text("#credits"); pg.screenshot(path=str(OUT / "lang_credits.png"))
check("sources and privacy are English", all(t in text for t in ("Privacy", "IP address", "Hessische Verwaltung", "GeoBasis-DE", "OpenStreetMap contributors", "Copernicus")) and "Datenschutz" not in text); pg.click("#bCredX")
names = E("[...MIS.flatMap(m => [m.n, m.d, m.word, ...(m.pts || []).map(p => p.say)]), ...SHOTS.flatMap(f => [f.n, f.d]), ...STAMPS.map(s => s.n), ...VIEWS.map(v => v.n), ...VEH.map(v => v.n), ...SAY].filter(t => t && EN[t] === undefined)")
check("missions, photo commissions, stamps, views, vehicles and talk have a translation", names == [], names)
check("things to read are English", E("READ.length > 20 && READ.every(r => !/ansehen|lesen|Umsehen/.test(r.t) && !/ (der|die|das|und|ist) /.test(r.s))"), E("READ.filter(r => / (der|die|das|und|ist) /.test(r.s)).map(r => r.s)"))
pg.click("#bSet"); left = E(LEFT); check("settings on the start screen are English", left == [] and pg.inner_text("#mTit") == "Settings" and pg.inner_text("#bGo") == "Done", left); pg.screenshot(path=str(OUT / "lang_start_settings.png")); pg.click("#bGo")
pg.click("#go"); check("greeting", "Welcome" in pg.inner_text("#msg"), pg.inner_text("#msg"))
E("[P.x, P.z] = [MIS[4].at[0], MIS[4].at[1]]; P.y = H(P.x, P.z); sim(.2); draw()"); check("mission is offered", pg.inner_text("#hint") == "E · Start mission: Herding sheep", pg.inner_text("#hint"))
E("act(); sim(.2); draw()"); check("mission is running", "sheep in the pen" in pg.inner_text("#goal"), pg.inner_text("#goal")); pg.screenshot(path=str(OUT / "lang_mission.png")); E("finish(false)")
bus = E("busInfo(Date.UTC(2027, 0, 19, 6), 420)"); check("timetable", bus.startswith("From Am Pol: 07:0") and " line " in bus, bus)
guide = E("(() => { FIRE.stop(); cur = MIS[6]; FIRE.begin(FIRE.homes[0]); sim(.1); draw(); const t = FIRE.text(50); finish(false); return [t, $('msg').textContent]; })()"); check("fire alarm", guide[0].endswith(" 50 m") and "Time is up" in guide[1], guide)
E("setWx('regen'); menu()")
for t in ("mMap", "mMis", "mSet", "mHelp"):
    pg.click(f"[data-t={t}]"); left = E(LEFT); check(f"no German text left: {t}", left == [], left); pg.screenshot(path=str(OUT / f"lang_{t}.png"))
pg.click("#bSend2"); left = E(LEFT); check("no German text left: call for photos", left == [] and "subject=Photos%20of%20Oberems&body=Exact%20address" in E("$('seA').href"), left); pg.screenshot(path=str(OUT / "lang_send.png")); pg.click("#seX")

# Report of a bug: the page is English, what goes into the German form is German
E("window.open = u => { window.OPENED = u; }; 0"); pg.click("#bRep"); pg.wait_for_selector("#rep:not(.off)", timeout=30000); left = E(LEFT); check("no German text left: report", left == [], left); pg.screenshot(path=str(OUT / "lang_report.png")); pg.click("#reG")
form = E("Object.fromEntries(new URL(OPENED).searchParams)"); check("the form gets German details", "Wetter: Regen (selbst" in form["world"] and "Blick nach " in form["where"] and "Sprache: en" in form["more"] and E("LANG") == "en", form); pg.click("#reX")

# The choice in the menu wins over the browser. Stamps are kept under their German names, whatever the language is
E("S.st = { Kirche: 1, 'Altes Rathaus': 1 }; S.best = { shp: 77 }; save(); [P.x, P.z] = spot([-119, 6], .6, .3)"); pg.click("[data-t=mSet]"); pick(pg, "de")
check("picked German", E("LANG === 'de' && document.documentElement.lang === 'de' && typeof EN === 'undefined' && $('go').textContent === 'Losspielen' && $('selLang').value === 'de'"))
E("endTitle()"); check("same place, stamps and best times are kept", E("Math.hypot(P.x + 119, P.z - 6) < 3 && Object.keys(S.st).join() === 'Kirche,Altes Rathaus' && S.best.shp === 77"), E("[P.x, P.z, S.st, S.best]"))
pg.click("#go"); E("menu()"); pg.click("[data-t=mSet]"); pick(pg, ""); check("automatic again: the browser decides", E("LANG === 'en' && S.lang === undefined"))
pg.click("#go"); E("menu(); [...$('mIn').querySelectorAll('.pin.got')][0].click()"); check("stamp found in German counts in English", E("$('mIn').querySelectorAll('.pin.got').length") == 2 and "Stamp found" in pg.inner_text("#mInfo"), pg.inner_text("#mInfo"))

# Phone, another language. Labels must fit
ph = page(360, 740, phone=True, lang="fr-FR"); check("other language: English", ph.evaluate("LANG") == "en"); ph.screenshot(path=str(OUT / "lang_phone_start.png")); ph.evaluate("$('go').click(); sim(.2); draw()"); ph.screenshot(path=str(OUT / "lang_phone.png")); ph.evaluate("freeze(); draw()"); ph.screenshot(path=str(OUT / "lang_phone_photo.png")); ph.evaluate("photo()"); ph.wait_for_function("card && card.url && $('phI').complete"); ph.screenshot(path=str(OUT / "lang_phone_card.png")); ph.tap("#phR"); ph.wait_for_selector("#rep:not(.off)", timeout=30000); ph.screenshot(path=str(OUT / "lang_phone_report.png")); ph.evaluate("repEnd(); photoEnd(); freeEnd(); menu()")
for w, h in ((360, 740), (320, 568)):
    ph.set_viewport_size({"width": w, "height": h})
    for t in ("mMap", "mMis", "mSet", "mHelp"):
        ph.tap(f"[data-t={t}]"); wide = ph.evaluate("[...document.querySelectorAll('#menu button, #menu .row, .pane')].filter(e => e.offsetParent && !e.closest('#mScr') && e.scrollWidth > e.clientWidth + 1).map(e => e.id || e.textContent.slice(0, 40))"); check(f"{t} fits at {w}", wide == [], wide); ph.screenshot(path=str(OUT / f"lang_phone_{w}_{t}.png"))

# German variants, and a file that does not arrive
at = page(480, 300, lang="de-AT"); check("Austrian browser: German", at.evaluate("LANG === 'de' && document.documentElement.lang === 'de'"))
at.route("**/en.js*", lambda r: r.fulfill(body="", content_type="text/javascript")); at.evaluate("S.lang = 'en'; save()"); at.reload(); at.wait_for_function(READY, timeout=180000)
check("English does not arrive: German game", at.evaluate("LANG === 'de' && $('go').textContent === 'Losspielen' && document.querySelectorAll('#credits p').length > 30 && !document.documentElement.classList.contains('wait')"))
