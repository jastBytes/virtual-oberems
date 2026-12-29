# What the game tells the player: messages one after the other, and the tips of the first game
pg = page(1000, 600); E = pg.evaluate; MSG = "$('msg').style.opacity === '1' ? $('msg').textContent : ''"; TIP = "$('tip').classList.contains('off') ? '' : $('tip').textContent"
E("$('go').click(); sim(9)"); check("the greeting goes away", E(MSG) == "", E(MSG)); check("no tips for who knows the game", E(TIP) == "")

# Messages: an answer shows at once, what happens by itself waits and is not lost
E("say('Erstes', 3, true); say('Zweites', 3, true)"); check("events wait for each other", E(MSG) == "Erstes")
E("say('Antwort', 1)"); check("an answer shows at once", E(MSG) == "Antwort")
E("sim(1.5)"); check("the covered message comes back", E(MSG) == "Erstes"); E("sim(3.2)"); check("then the next one", E(MSG) == "Zweites"); E("sim(3.2)"); check("then none", E(MSG) == "")
E("say('x'.repeat(120), 5); sim(6)"); check("long texts stay longer", E(MSG) != ""); E("sim(2)"); check("but not for ever", E(MSG) == "")
E("say('Erstes', 3, true); say('Zweites', 3, true); begin(MIS[4])"); check("the text of a mission shows at once", E(MSG).startswith("Schafe hüten: "), E(MSG))
E("nextCam(); sim(2.5)"); check("and survives a change of the camera", E(MSG).startswith("Schafe hüten: "), E(MSG)); E("finish(false, 'Schluss'); sim(5)"); check("nothing is left behind a mission", E(MSG) == "" and E("msgQ.length") == 0, E(MSG))

# Tips: from the start, each until it was done, never twice
E("S.tips = camMode = 0; sim(.1); draw()"); check("tip: look around", "Maus" in E(TIP), E(TIP)); pg.wait_for_timeout(400); pg.screenshot(path=str(OUT / "hud_tip.png"))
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
for lang, word in (("de-DE", "wischen"), ("en-US", "Swipe")):
    ph = page(360, 640, phone=True, lang=lang); ph.evaluate("$('go').click(); S.tips = 0; sim(9); draw()"); check("phone tip " + lang, word in ph.evaluate(TIP), ph.evaluate(TIP))
    ph.evaluate("say(tr(MIS[8].d), 5); draw()"); ph.screenshot(path=str(OUT / f"hud_phone_{lang[:2]}.png"))
    check("tip and message side by side " + lang, ph.evaluate("(() => { const T = $('tip'), m = $('msg').getBoundingClientRect(); return TIPS.every(q => { T.textContent = tr(q[1]); return T.getBoundingClientRect().bottom <= m.top; }); })()"))
