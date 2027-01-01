# Diagnosis (?diagnose): adds one step per load and names what loses the graphics
ph = page(320, 480, phone=True)
ph.evaluate("save()"); before = ph.evaluate("localStorage.getItem('emsbachtal')"); url = ph.url.split("?")[0]
ph.add_init_script("window.__diagSteps = ['lite', 'norm', 'dusk', 'wet']; window.__diagSec = (JSON.parse(sessionStorage.getItem('emsbachtal-diag')) || {}).i === 2 ? 600 : 1;")  # dusk waits for the loss below, otherwise a slow machine is already at the next step
ph.goto(url + "?diagnose")
ph.wait_for_function("window.DIAG && DIAG.has('dusk') && document.getElementById('go').textContent === 'Losspielen'", timeout=180000)
ph.wait_for_function("(step(.01), NIGHT_ > .9)", timeout=180000); check("the step has what went well before", ph.evaluate("!LITE && NIGHT_ > .9 && ql === 1 && GU.uWet.value < .1"), ph.evaluate("[LITE, NIGHT_, ql, GU.uWet.value]"))
ph.screenshot(path=str(OUT / "diag_run.png"), timeout=180000)
ph.evaluate("R.getContext().getExtension('WEBGL_lose_context').loseContext()")
ph.wait_for_function("window.DIAG && DIAG.has('wet') && document.getElementById('go').textContent === 'Losspielen'", timeout=180000)
check("what lost the graphics is left out", ph.evaluate("!LITE && FLIGHT.list[0] === 'Regennacht' && ql === 1"), ph.evaluate("[LITE, FLIGHT.list, ql]"))
ph.wait_for_function("window.DIAG && DIAG.done", timeout=180000)
text = ph.input_value("textarea[readonly]:not(#beT)"); check("the report names the step", text.count("geht:") == 3 and text.count("ABSTURZ:") == 1 and "ABSTURZ:  Abend mit Laternen" in text, text)
ph.screenshot(path=str(OUT / "diag_report.png"), timeout=180000)
ph.evaluate("window.open = u => { window.OPENED = [...new URL(u).searchParams]; }; 0"); ph.click(".sheet:last-of-type button >> text=An GitHub melden"); form = dict(ph.evaluate("OPENED")); check("the report goes into the form", form["template"] == "2_absturz.yml" and form["report"] == text and form["device"], form)
check("the save is untouched", ph.evaluate("localStorage.getItem('emsbachtal')") == before)
ph.click(".sheet:last-of-type button >> text=Beenden"); ph.wait_for_function("document.getElementById('go') && !document.getElementById('go').disabled", timeout=180000)
check("back in the game", ph.evaluate("!LITE && !window.DIAG && sessionStorage.getItem('emsbachtal-diag') === null && !location.search"))
