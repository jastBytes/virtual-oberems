# Benchmark: the level picked before the start on all camera flights, report can be copied, the save stays as it was
SAVE = "localStorage.getItem('emsbachtal')"


def report(pg):
    pg.wait_for_function("document.getElementById('beT') && document.getElementById('beT').value", timeout=600000)
    return pg.input_value("#beT")


pg = page(320, 300, full=True)
RAMP = "async ([fps, first]) => { let n = 0; const r = await BENCH.ramp(async f => { n++; const v = fps[f]; return Array.isArray(v) ? v.shift() : v; }, first, 55); return [r.f, r.end || 0, n]; }"
for what, fps, first, want in (("drop", {1.5: 60, 2: 60, 3: 41}, 60, [2, 0, 4]), ("hiccup", {1.5: [50, 60], 2: 30}, 60, [1.5, 0, 4]), ("limit", {1.5: 60, 2: 60, 3: 0}, 60, [2, 1, 3]), ("too slow before", {}, 40, [0, 0, 0])):
    got = pg.evaluate(RAMP, [fps, first]); check("load test: " + what, got == want, got)
FLIGHT = """n => { const q = BENCH.SCENE[n]; BENCH.set(n); let low = 99, hit = 0, far = 0, was = null; for (let f = 0; f <= 1.001; f += .05) { BENCH.go(f); const { x, y, z } = camP; low = Math.min(low, y - Math.max(H(x, z), surf(x, z))); hit += !q.air && collide({ x, z }, .3); if (was) far += Math.hypot(x - was[0], z - was[1]); was = [x, z]; } BENCH.go(.5); step(.01);
  return { low, hit, far, air: !!q.air, sun: SKY.sun.y, t: q.t, wx: wxNow(), w: q.w, state: [GU.uRain, GU.uWet, GU.uGust, GU.uFogA, world.uSnow].map(u => Math.round(u.value)), hidden: !P.g.visible }; }"""
WX = {"klar": [0, 0, 0, 0, 0], "regen": [1, 1, 0, 0, 0], "gewitter": [1, 1, 1, 0, 0], "nebel": [0, 0, 0, 1, 0], "schnee": [0, 0, 0, 0, 1]}
SCENES = pg.evaluate("Object.keys(BENCH.SCENE)"); check("nine scenes", len(SCENES) == 9, SCENES)
pg.evaluate("playing = true")
for n in SCENES:
    g = pg.evaluate(FLIGHT, n); sun = g["sun"]
    check(f"{n}: way is free and slow", g["low"] > (20 if g["air"] else 1) and not g["hit"] and (50 if g["air"] else 10) < g["far"] < (130 if g["air"] else 30), g)
    check(f"{n}: time and weather", g["wx"] == g["w"] and g["state"] == WX[g["w"]] and g["hidden"] and (sun < -.2 if g["t"] == 4 else sun > .2 if g["t"] == 2 else abs(sun) < .1), g)
pg.evaluate("shot = null; playing = false; P.g.visible = true; setWx('klar')")
pg.add_init_script("window.__bench = .01")
pg.click("#go"); pg.evaluate("document.exitPointerLock(); paused || menu(); S.tips = 0; save()")  # with the tips of the first game still to come
pg.click("[data-t=mSet]"); pg.click("#bBench"); check("level in use is picked", pg.input_value("#beQ") == "2", pg.input_value("#beQ")); pg.select_option("#beQ", "1"); pg.locator("#beDev").press_sequentially("Testgerät m")
before = pg.evaluate(SAVE)
pg.click("#beGo")
pg.wait_for_function("(document.getElementById('beP') || {}).textContent?.includes('Wald')", timeout=300000)
check("no tips while measuring", pg.evaluate("$('tip').classList.contains('off') && !tipNow()"))
pg.screenshot(path=str(OUT / "bench_run.png"), timeout=180000)  # a frame takes seconds here without a graphics card
text = report(pg); print(text)
check("report names the version", ", Version lokal, " in text.split("\n")[0], text.split("\n")[0])
rows = [l.split(" | ") for l in text.split("\n") if l.count(" | ") == 12 and not l.startswith("Szene")]
check("report has every scene, only the level picked", [r[0] for r in rows if "Last" not in r[0]] == SCENES and "Gemessen: Grafik schön," in text and "ABGEBROCHEN" not in text, rows)
check("numbers are plausible", all(float(v) > 0 for r in rows for v in r[2:6] + r[8:10]))
check("load test is in the report", text.count("Belastungstest: ") == 1)
check("device name is in the report", "Gerät: Testgerät m\n" in text)
check("save is untouched", pg.evaluate(SAVE) == before)
pg.screenshot(path=str(OUT / "bench_report.png"), timeout=180000)  # waits for the frames of the last flight, which are still being drawn
pg.reload(); check("report survives a reload", report(pg) == text)
pg.context.grant_permissions(["clipboard-read", "clipboard-write"]); pg.click("#beGo")
pg.wait_for_function("document.getElementById('beGo').textContent === 'Kopiert'")
check("report is copied", pg.evaluate("navigator.clipboard.readText()") == text)
pg.evaluate("window.open = u => { window.OPENED = u; }; 0"); pg.click("#beI"); OPENED = "[...new URL(OPENED).searchParams]"
form = dict(pg.evaluate(OPENED)); print("address, encoded twice:", pg.evaluate("encodeURIComponent(OPENED).length"))
check("report goes into the form", form["template"] == "2_absturz.yml" and form["device"] == "Testgerät m" and (form["report"] == text or "Zwischenablage" in form["report"]), form["report"][:80])
for n, fits in ((3000, True), (9000, False)):
    pg.evaluate("n => issue('2_absturz.yml', { report: 'a'.repeat(n) })", n); form = dict(pg.evaluate(OPENED)); check(f"report of {n} letters", (len(form["report"]) == n) == fits and pg.evaluate("encodeURIComponent(OPENED).length < 7000"), len(form["report"]))
pg.click("#beX")
pg.wait_for_function("document.getElementById('go') && !document.getElementById('go').disabled && document.getElementById('bench').classList.contains('off')", timeout=180000)
check("back in the game", pg.evaluate("sessionStorage.getItem('emsbachtal-bench') === null && !LITE"))
