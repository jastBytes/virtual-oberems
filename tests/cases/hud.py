# What the game tells the player: messages one after the other, ways out of a mission, and the tips of the first game. The mouse is not captured here: its events come late and would open the menu in between
pg = page(1000, 600); E = pg.evaluate; MSG = "$('msg').style.opacity === '1' ? $('msg').textContent : ''"; TIP = "$('tip').classList.contains('off') ? '' : $('tip').textContent"
# hudNow() = only the display, which is all that most checks read. picNow() = a picture, and waits until it is done: without a graphics card that can take longer than a screenshot may
NEW = "window.hudNow = () => { hudT = 0; hud(1); }; window.picNow = () => { draw(); const g = R.getContext(); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array(4)); };"
E(NEW + "$('gl').requestPointerLock = null; $('go').click(); sim(9)"); check("the greeting goes away", E(MSG) == "", E(MSG)); check("no tips for who knows the game", E(TIP) == "")

# Messages: an answer shows at once, what happens by itself waits and is not lost
E("say('Erstes', 3, true); say('Zweites', 3, true)"); check("events wait for each other", E(MSG) == "Erstes")
E("say('Antwort', 1)"); check("an answer shows at once", E(MSG) == "Antwort")
E("sim(1.5)"); check("the covered message comes back", E(MSG) == "Erstes"); E("sim(3.2)"); check("then the next one", E(MSG) == "Zweites"); E("sim(3.2)"); check("then none", E(MSG) == "")
E("say('x'.repeat(120), 5); sim(6)"); check("long texts stay longer", E(MSG) != ""); E("sim(2)"); check("but not for ever", E(MSG) == "")
E("say('Erstes', 3, true); say('Zweites', 3, true); begin(MIS[4])"); check("the text of a mission shows at once", E(MSG).startswith("Schafe hüten: "), E(MSG))
E("nextCam(); sim(2.5)"); check("and survives a change of the camera", E(MSG).startswith("Schafe hüten: "), E(MSG)); E("finish(false, 'Schluss'); sim(5)"); check("nothing is left behind a mission", E(MSG) == "" and E("msgQ.length") == 0, E(MSG))

E("begin(MIS[6]); say('Antwort', 1); sim(1.5)"); check("the alarm does not come back after an answer", E(MSG) == "", E(MSG)); E("finish(false); msgEnd()")

# Missions: cancel, start again, once more after the time is up, and no way out by mistake
AT = "m => Math.hypot(P.x - m.at[0], P.z - m.at[1]) < 12"; HINT = "$('hint').classList.contains('off') ? '' : $('hint').textContent"
E("go(MIS[4]); begin(MIS[4]); tl = 65.5; menu(); showTab('mMis')"); check("menu: the running mission", E("[$('ruN').textContent, $('ruT').textContent, $('ruD').textContent === MIS[4].d, $('mList').children.length]") == ["Schafe hüten", "läuft, noch 1:05", True, 8]); pg.screenshot(path=str(OUT / "hud_mission.png"))
E("$('mList').querySelector('button').click()"); check("menu: travelling asks first", E("!!cur && paused && $('mList').querySelector('button').textContent === 'Mission abbrechen?'")); E("$('bHome').click()"); check("menu: one question at a time", E("!!cur && $('mList').querySelector('button').textContent === 'Hinreisen' && $('bHome').textContent === 'Mission abbrechen?'")); E("$('bHome').click()"); check("menu: the second click travels", E("!cur && !paused && $('bHome').textContent === 'Zurück zum Dorfplatz' && Math.hypot(P.x - START[0], P.z - START[1]) < 1"))
E("sim(.1); hudNow()"); check("cancelled: not offered again", E("!lost") and "Nochmal" not in E(HINT)); E("menu(); $('mList').querySelector('button').click()"); check("menu: without a mission nothing asks", E("!paused"))
E("go(MIS[4]); begin(MIS[4]); P.x += 60; menu(); $('ruA').click()"); check("menu: start again", E(f"!cur && !paused && ({AT})(MIS[4])")); E("begin(MIS[4]); menu(); $('ruX').click()"); check("menu: cancel", E("!cur && !paused && $('msg').textContent") == "Schafe hüten abgebrochen."); E("menu()"); check("menu: no mission, no row", E("$('mRun').classList.contains('off') && $('mList').children.length === 9")); E("menu()")
E("begin(MIS[4]); [P.x, P.z] = spot([300, 350], .6, .3); tl = .01; sim(.2); hudNow()"); check("time is up: once more", E(HINT) == "E · Nochmal: Schafe hüten", E(HINT)); E("act(); sim(.1); hudNow()"); check("back at the start of the mission", E(f"({AT})(MIS[4])") and "Nochmal" not in E(HINT) and E("want === MIS[4]"), E(HINT))
E("begin(MIS[4]); [P.x, P.z] = spot([300, 350], .6, .3); tl = .01; sim(31); hudNow()"); check("the offer ends", "Nochmal" not in E(HINT), E(HINT))
E("go(MIS[2]); ride = GL; begin(MIS[2]); Object.assign(GL, { air: 1, v: 20, y: H(GL.x, GL.z) + 90 }); tl = .01; sim(.2)"); check("once more from the air", E("!!near.again && ride === GL")); E("act(); sim(.1)"); check("the glider is back on the field", E(f"!ride && !GL.air && GL.x === GL.hx && ({AT})(MIS[2])"))
E("go(MIS[0]); ride = VEH[1]; P.g.visible = false; begin(MIS[0]); sim(.1); act()"); check("getting out warns", E("ride === VEH[1] && cur === MIS[0]") and "noch einmal" in E(MSG), E(MSG)); E("sim(5); act()"); check("and warns again later", E("!!ride && !!cur")); E("act()"); check("the second press gets out", E("!ride && !cur && P.g.visible")); E("msgEnd()")

# The list of stamps: missing ones first, the nearest on top, found ones last. Guide, no travel
E("[P.x, P.z] = START; S.st = { Kirche: 1 }; menu(); showTab('mMis')"); L = E("[...$('stList').children].map(e => e.querySelector('b').textContent)"); near = E("STAMPS.filter(s => s.n !== 'Kirche').sort((a, b) => Math.hypot(P.x - a.x, P.z - a.z) - Math.hypot(P.x - b.x, P.z - b.z)).map(s => tr(s.n))")
check("stamps: order", L == near + ["Kirche"], L); check("stamps: found or how far", E("[$('stList').firstChild, $('stList').lastChild].map(e => e.querySelector('small').textContent).join()").endswith(" m entfernt,Stempel gefunden")); E("$('stList').scrollIntoView()"); pg.screenshot(path=str(OUT / "hud_stamps.png"))
E("$('stList').querySelector('button').click()"); check("stamps: the list guides", E("!paused && !!dest.s && dest.n") == near[0], near[0]); E("guide(null); msgEnd()")
E("begin(MIS[4]); if (!cur) { go(MIS[4]); begin(MIS[4]); } menu(); $('stList').querySelector('button').click()"); check("stamps: asks before it ends a mission", E("!!cur && paused")); E("$('stList').querySelector('button').click()"); check("stamps: second click", E("!cur && !!dest.s")); E("guide(null); msgEnd()")

# Tips: from the start, each until it was done, never twice
E("[P.x, P.z] = START; [...VEH].forEach(resetV); lost = null; S.st = Object.fromEntries(STAMPS.map(q => [q.n, 1])); /* the message of a stamp on the way would hold up the next tip */ S.tips = camMode = 0; sim(.1); picNow()"); check("tip: look around", "Maus" in E(TIP), E(TIP)); pg.wait_for_timeout(400); pg.screenshot(path=str(OUT / "hud_tip.png"))
E("dragT = 2; sim(2)"); check("tip: walk", "W A S D" in E(TIP), E(TIP))
E("key.KeyW = 1; sim(2)"); check("tip: run", "rennen" in E(TIP), E(TIP)); E("key.ShiftLeft = 1; sim(2); key.KeyW = key.ShiftLeft = 0"); check("tip: action", E(TIP).startswith("E "), E(TIP))
E("begin(MIS[4]); sim(.1)"); check("a mission hides the tip", E(TIP) == ""); E("finish(false); sim(.1)"); check("afterwards it is there again", E(TIP).startswith("E "), E(TIP))
E("sim(13)"); check("tip: map, after a while without the one before", E(TIP).startswith("M "), E(TIP)); E("sim(2); menu(); menu(); sim(.1)")
check("tips are over and stay so", E(TIP) == "" and E("JSON.parse(localStorage.getItem('emsbachtal')).tips === TIPS.length"))
pg.wait_for_timeout(500); E("paused || menu()"); pg.click("[data-t=mHelp]"); pg.click("#bTip"); E("sim(.1)"); check("tips again from the help", "Maus" in E(TIP) and E("!paused"), E(TIP))

# A save from before the tips
E("localStorage.setItem('emsbachtal', JSON.stringify({ st: { Kirche: 1 } }))"); pg.reload(); pg.wait_for_function("!document.getElementById('go').disabled", timeout=180000); check("old save: no tips", E("S.tips === TIPS.length"))
E("localStorage.removeItem('emsbachtal')"); pg.reload(); pg.wait_for_function("!document.getElementById('go').disabled", timeout=180000); check("first game: tips", E("!S.tips && !!tipNow()"))

# Phone: other words, and room for them
SIDE = "(() => { menu(); showTab('mMis'); $('mList').querySelector('button').click(); const a = [...document.querySelectorAll('#mMis button, #mMis .row')].filter(e => e.offsetParent && (e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > $('mMis').getBoundingClientRect().right + 1)).map(e => e.textContent); return a; })()"
for lang, word in (("de-DE", "wischen"), ("en-US", "Swipe")):
    ph = page(360, 640, phone=True, lang=lang); ph.evaluate(NEW + "$('go').click(); S.tips = 0; sim(9); hudNow()"); check("phone tip " + lang, word in ph.evaluate(TIP), ph.evaluate(TIP))
    ph.evaluate("say(tr(MIS[8].d), 5); picNow()"); ph.screenshot(path=str(OUT / f"hud_phone_{lang[:2]}.png"))
    for w, h in ((360, 640), (568, 320), (640, 360), (780, 360)):
        ph.set_viewport_size({"width": w, "height": h}); ph.evaluate("near = { t: tr('Mission starten: {0}', tr(MIS[7].n)) }; picNow()")
        bad = ph.evaluate("""(() => { const R = i => $(i).getBoundingClientRect(), hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom, m = R('msg'), o = []; if (m.bottom > innerHeight) o.push('msg is cut off'); if (hit(m, R('hint'))) o.push('msg, hint');
          for (const q of TIPS) { $('tip').textContent = tr(q[1]); for (const i of ['msg', 'mini', 'place', 'clock', 'bM', 'score', 'bF', 'hint', 'stick', 'pad']) if (hit(R('tip'), R(i))) o.push('tip ' + q[0] + ', ' + i); } return o; })()""")
        check(f"tips and messages have room, {w}x{h} {lang}", bad == [], bad); ph.screenshot(path=str(OUT / f"hud_phone_{lang[:2]}_{w}.png"))
    ph.set_viewport_size({"width": 320, "height": 568}); ph.evaluate("begin(MIS[4])"); bad = ph.evaluate(SIDE); check("running mission fits into the menu, 320 " + lang, bad == [], bad); ph.screenshot(path=str(OUT / f"hud_phone_{lang[:2]}_mission.png"))
ph.set_viewport_size({"width": 390, "height": 780}); MAIN = "$('pE').classList.contains('main')"
ph.evaluate("if (cur) finish(false, 'x'); lost = null; if (paused) menu(); msgEnd(); [P.x, P.z] = spot([300, 350], .6, .3); P.y = H(P.x, P.z); sim(.4); hudT = 0; hud(1)"); check("phone: action is quiet with nothing to do", not ph.evaluate(MAIN) and ph.evaluate("!near"), ph.evaluate("$('hint').textContent"))
ph.evaluate("P.x = VEH[0].x + 2; P.z = VEH[0].z; P.y = H(P.x, P.z); sim(.4); hudT = 0; hud(1)"); check("phone: action is yellow beside a car", ph.evaluate(MAIN)); ph.evaluate("picNow()"); ph.screenshot(path=str(OUT / "hud_phone_action.png"))

FACE = "['pC', 'pR', 'pJ', 'pE', 'bM', 'bF'].map(i => [$(i).querySelector('use').getAttribute('href').slice(3), $(i).getAttribute('aria-label')].join(' ')).join()"
faces = [ph.evaluate(f"(r => {{ ride = r; hudT = 0; hud(1); const f = {FACE}; ride = null; return f; }})({r})") for r in ("null", "VEH[0]", "LF10")]
check("phone: icons with names, and what they do in a car and in the fire engine", faces == ["eye Camera,call Call,jump Jump,hand Action,menu Menu,photo Photo", "eye Camera,horn Horn,brake Brake,hand Action,menu Menu,photo Photo", "eye Camera,siren Siren,brake Brake,hand Action,menu Menu,photo Photo"], faces)
check("every icon is there", ph.evaluate("[...document.querySelectorAll('use')].every(u => document.querySelector(u.getAttribute('href')))"))
ph.evaluate("menu()"); ph.tap("#mTabs [data-t=mSet] span"); check("phone: the name in a tab opens the page", ph.evaluate("tab === 'mSet' && !$('mSet').classList.contains('off')")); ph.evaluate("menu()")

# Looking around: speed and direction, for mouse, finger and stick alike
E(NEW + "$('gl').requestPointerLock = null; $('go').click(); msgEnd()"); LOOK = "((lk, inv) => { $('selLk').value = lk; $('selLk').onchange({ target: $('selLk') }); $('selInv').value = inv; $('selInv').onchange({ target: $('selInv') }); yaw = 0; pitch = .3; lookBy(.1, .1); return [-yaw, pitch - .3].map(v => +v.toFixed(3)); })"
v = [E(LOOK + a) for a in ("('', '')", "('0', '')", "('2', '1')")]; check("looking: normal, slow, fast and inverted", v == [[.1, .1], [.055, .055], [.17, -.17]], v); check("looking: kept in the save", E("(q => q.lk === 2 && q.inv === 1)(JSON.parse(localStorage.emsbachtal))"))
v = E("(() => { yaw = 0; pitch = .3; window.G0 = { connected: true, mapping: 'standard', axes: [0, 0, 1, 1], buttons: Array.from({ length: 17 }, () => ({ value: 0 })) }; const old = navigator.getGamepads; navigator.getGamepads = () => [G0]; pad(.05); G0.connected = false; pad(.05); return [yaw, pitch]; })()"); check("looking: the stick too", v[0] < -.2 and v[1] < .2, v); E(LOOK + "('', '')"); check("looking: normal leaves nothing in the save", E("S.lk === undefined && S.inv === undefined"))
E("$('mini').focus(); $('mini').dispatchEvent(new KeyboardEvent('keydown', { code: 'Enter', bubbles: true }))"); check("small map: opens with the keyboard", E("paused && tab === 'mMap'"))

# The next game can go on where this one ended
E("menu(); jump(atHouse(ADDR.find(a => a.n === 'Mühlweg 16b'))); yaw = 1; localStorage.setItem('emsbachtal', JSON.stringify({ ...S, st: { Kirche: 1 } })); window.dispatchEvent(new Event('pagehide'))"); at = E("S.last"); check("last place: leaves the progress of another tab alone", E("(q => q.st.Kirche === 1 && q.last.length === 5)(JSON.parse(localStorage.emsbachtal))")); pg.reload(); pg.wait_for_function("!document.getElementById('go').disabled", timeout=180000)
check("start screen offers the last place", E("!$('bLast').classList.contains('off') && $('bLast').textContent").startswith("Weiter: ") and E("Math.hypot(TI.at[0] - START[0], TI.at[1] - START[1])") < 1, E("$('bLast').textContent")); pg.screenshot(path=str(OUT / "hud_last.png"), timeout=180000)
for w, h in ((320, 568), (568, 320), (780, 360)): pg.set_viewport_size({"width": w, "height": h}); low = E("[...$('start').querySelectorAll('button,small')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect()).filter(r => r.bottom > innerHeight || r.right > innerWidth).length"); check(f"start screen {w}x{h} has room for it", low == 0, low); pg.screenshot(path=str(OUT / f"hud_last_{w}.png"), timeout=180000)
E("$('gl').requestPointerLock = null; $('bLast').click()"); got = E("[P.x, P.z, yaw]"); check("and goes on there, with the same view", E("playing") and abs(got[0] - at[0]) + abs(got[1] - at[1]) < 1.5 and abs(got[2] - 1) < .01, [at, got])
E("ride = GL; GL.air = 1; GL.x += 300; keepPlace()"); check("last place: not from the air", E("S.last") == at); E("ride = null; GL.air = 0; resetV(GL); $('bench').classList.remove('off'); P.x += 50; keepPlace(); $('bench').classList.add('off')"); check("last place: not from the benchmark", E("S.last") == at)
E("S.last = [1, 'x']; lastLabel()"); check("last place: a broken one is left out", E("$('bLast').classList.contains('off')")); E("S.last = [P.x + 3, P.z, 0, 0, 0]; lastLabel()"); check("last place: not offered where the game begins anyway", E("$('bLast').classList.contains('off')"))
