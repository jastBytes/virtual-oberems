# Benchmark: the level picked before the start on all camera flights, report can be copied, the save stays as it was
SAVE = "localStorage.getItem('emsbachtal')"


def report(pg):
    pg.wait_for_function("document.getElementById('beT') && document.getElementById('beT').value", timeout=600000)
    return pg.input_value("#beT")


pg = page(320, 300, full=True)
FLIGHT = """n => { const q = FLIGHT.SCENE[n]; FLIGHT.set(n); let low = 99, lane = 99, hit = 0, far = 0, was = null; for (let f = 0; f <= 1.001; f += .05) { FLIGHT.go(f); const { x, y, z } = camP; low = Math.min(low, y - Math.max(H(x, z), surf(x, z))); if (!q.air) for (let i = 1; i < main.length; i++) lane = Math.min(lane, segDist(x, z, main[i - 1], main[i]) - main.off[i] - 1.5); /* 1.5 = half a bus with its mirror */ hit += !q.air && collide({ x, z }, .3); if (was) far += Math.hypot(x - was[0], z - was[1]); was = [x, z]; } FLIGHT.go(.5); step(.01);
  return { low, lane, hit, far, air: !!q.air, sun: SKY.sun.y, t: q.t, wx: wxNow(), w: q.w, state: [GU.uRain, GU.uWet, GU.uGust, GU.uFogA, world.uSnow].map(u => Math.round(u.value)), hidden: !P.g.visible }; }"""
WX = {"klar": [0, 0, 0, 0, 0], "regen": [1, 1, 0, 0, 0], "gewitter": [1, 1, 1, 0, 0], "nebel": [0, 0, 0, 1, 0], "schnee": [0, 0, 0, 0, 1]}
SCENES = pg.evaluate("Object.keys(FLIGHT.SCENE)"); check("ten scenes", len(SCENES) == 10, SCENES)
pg.evaluate("playing = true")
for n in SCENES:
    g = pg.evaluate(FLIGHT, n); sun = g["sun"]
    check(f"{n}: way is free and slow", g["low"] > (20 if g["air"] else 1) and not g["hit"] and (50 if g["air"] else 10) < g["far"] < (130 if g["air"] else 30), g)
    check(f"{n}: no vehicle can drive through the camera", g["lane"] > .7, g["lane"])
    check(f"{n}: time and weather", g["wx"] == g["w"] and g["state"] == WX[g["w"]] and g["hidden"] and (sun < -.2 if g["t"] == 4 else sun > .2 if g["t"] == 2 else abs(sun) < .1), g)
# The cast: what comes into the picture on the way, in front of the camera, not behind a house, and near enough to be seen
CAST = """async n => { await FLIGHT.set(n); const seen = {}, V = new THREE.Vector3(), all = [...NPC.map(o => [o.bus ? 'bus' : 'car', o]), ...FOLK.map(o => ['folk', o]), ...SHEEP.map(o => ['animal', o]), ...WILD.all.map(o => ['animal', o])];
  for (let i = 1; i <= 190; i++) { FLIGHT.go(Math.max(0, i - 30) / 160); step(.05); if (i % 10) continue; cam.updateMatrixWorld(); for (const [k, o] of all) { const p = o.g.position; V.copy(p).setY(p.y + .5); const d = V.distanceTo(cam.position); V.project(cam); if (o.g.visible && d < 160 && V.z < 1 && Math.abs(V.x) < .95 && Math.abs(V.y) < .95 && (shot.air || !hidden(camP.x, camP.z, p.x, p.z))) (seen[k] = seen[k] || new Set()).add(o); } }
  return Object.fromEntries(Object.entries(seen).map(([k, v]) => [k, v.size])); }"""
pg.set_viewport_size({"width": 960, "height": 540}); pg.evaluate("size()")
for n in SCENES:
    got = pg.evaluate(CAST, n); want = pg.evaluate("n => { const q = FLIGHT.SCENE[n], k = v => (v || []).length; return { car: Math.min(2, k(q.cars)), bus: k(q.bus), folk: k(q.folk), animal: n === 'Abendrot' ? 2 : +(n === 'Wald') }; }", n)
    check(f"{n}: is lively, not crowded", all(got.get(k, 0) >= v for k, v in want.items()) and got.get("car", 0) + got.get("bus", 0) <= 4 and got.get("folk", 0) <= 4, got)
pg.set_viewport_size({"width": 320, "height": 300})
pg.evaluate("shot = null; playing = false; P.g.visible = true; setWx('klar')")
pg.add_init_script("window.__bench = .01")
# There is no graphics chip here that tells its time, so one is played: 7 ms for each picture, known two questions later, or when a whole picture of steps has been asked for since. A second question at once, or an answer read too early, stops the run
pg.add_init_script("""(() => { const G = WebGL2RenderingContext.prototype, X = { TIME_ELAPSED_EXT: 0x88BF, GPU_DISJOINT_EXT: 0x8FBB }, { getExtension, getParameter } = G; let run = null, made = 0;
  G.getExtension = function (n) { return n === 'EXT_disjoint_timer_query_webgl2' ? X : getExtension.call(this, n); }; G.getParameter = function (n) { return n === X.GPU_DISJOINT_EXT ? false : getParameter.call(this, n); };
  G.createQuery = () => ({ left: 1, n: ++made }); G.deleteQuery = q => { if (q === run) throw new Error('query deleted while it runs'); }; G.beginQuery = (t, q) => { if (run) throw new Error('two queries at once'); run = q; }; G.endQuery = () => { if (!run) throw new Error('no query to end'); run = null; };
  G.getQueryParameter = function (q, n) { if (n === this.QUERY_RESULT_AVAILABLE) return q.left-- <= 0 || (q.old = made > q.n + 8); if (q.left >= 0 && !q.old) throw new Error('read too early'); return 7e6; }; })()""")
pg.click("#go"); pg.evaluate("document.exitPointerLock(); paused || menu(); S.tips = 0; save()")  # with the tips of the first game still to come
pg.click("[data-t=mSet]"); pg.click("#bBench"); check("level in use is picked", pg.input_value("#beQ") == "2", pg.input_value("#beQ")); pg.select_option("#beQ", "1"); pg.locator("#beDev").press_sequentially("Testgerät m")
before = pg.evaluate(SAVE)
pg.click("#beGo")
pg.wait_for_function("(document.getElementById('beP') || {}).textContent?.includes('Wald')", timeout=300000)
check("no tips while measuring", pg.evaluate("$('tip').classList.contains('off') && !tipNow()"))
fps = pg.inner_text("#beF"); check("pictures per second are shown while measuring", fps.endswith(" Bilder/s") and float(fps.split()[0]) > 0, fps)
pg.screenshot(path=str(OUT / "bench_run.png"), timeout=180000)  # a frame takes seconds here without a graphics card
text = report(pg); print(text)
check("report names the version", ", Version lokal, " in text.split("\n")[0], text.split("\n")[0])
rows = [l.split(" | ") for l in text.split("\n") if l.count(" | ") == 15 and not l.startswith("Szene")]
check("report has every scene, only the level picked", [r[0] for r in rows] == SCENES and "Gemessen: Grafik schön," in text and "ABGEBROCHEN" not in text, rows)
check("measured with the widest view and the finest resolution", all(r[11] == "320" for r in rows) and pg.evaluate("pi === PR.length - 1") and "feinste Auflösung" in text, rows[0])
check("numbers are plausible", all(float(v) > 0 for r in rows for v in r[2:6] + r[8:10]))
check("chip time, slow pictures and inner size", all(r[13] in ("7", "keine Angabe") and 0 <= int(r[14]) <= 100 and r[15] == r[10] for r in rows), rows[0])
cmp = [l.split(" | ") for l in text.split("\n") if l.count(" | ") == 8 and not l.startswith("Szene")]; dorf = {r[1]: r for r in cmp if r[0] == "Dorf"}
check("what slows it down: every change in both scenes", len(cmp) == 18 and len(dorf) == 9 and all(float(r[2]) > 0 for r in cmp) and any(r[4] == "7" for r in cmp), cmp)
size = lambda n: int(dorf[n][7].split("x")[0]) * int(dorf[n][7].split("x")[1]); full = size("wie gemessen")
check("each change does what it says and is taken back", abs(size("halb so viele Pixel") / full - .5) < .02 and abs(size("Szene mit Faktor 0,5 hochgerechnet") / full - .25) < .01 and abs(size("ein Sechzehntel der Pixel") / full - 1 / 16) < .01 and int(dorf["Schatten in jedem Bild neu"][6]) > min(int(r[6]) for r in dorf.values() if r[8] == "320") and dorf["kurze Sicht"][8] == "130" and dorf["wie gemessen, noch einmal"][7:] == dorf["wie gemessen"][7:], dorf)
split = [l.split(" | ") for l in text.split("\n") if l.count(" | ") == 10 and not l.startswith("Szene")]
check("where the time goes: each step in three scenes, the forest also without its plants", [r[0] for r in split] == ["Dorf", "Nacht", "Wald", "Wald, ohne nahe Bäume", "Wald, ohne ferne Bäume", "Wald, ohne Gras"] and all(r[1] == "192x180" and r[2:7] == ["7", "7", "7", "0", "7"] and float(r[10]) >= 35 for r in split), split)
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

# Comparing with ?coarse=: only the village and the scene that turns, measured without waiting for the display
pg = page(320, 300, full=True, link="?coarse=1&upscale=1"); pg.add_init_script("window.__bench = .01"); pg.click("#go"); pg.evaluate("document.exitPointerLock(); paused || menu()"); pg.click("[data-t=mSet]"); pg.click("#bBench"); pg.select_option("#beQ", "2"); pg.click("#beGo"); text = report(pg)
check("comparing measures two scenes", [l.split(" | ")[0] for l in text.split("\n") if l.count(" | ") == 15][1:] == ["Dorf", "Schwenk"] and "bei schneller Drehung gröber, ohne Bildschirmtakt" in text and "Szene mit Faktor 0.6, hochgerechnet" in text and "192x180" in text and "ABGEBROCHEN" not in text, text)
