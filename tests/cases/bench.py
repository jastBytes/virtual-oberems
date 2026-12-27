# Benchmark: all levels and the economy mode, report can be copied, the save stays as it was
SAVE = "localStorage.getItem('emsbachtal')"


def report(pg):
    pg.wait_for_function("document.getElementById('beT') && document.getElementById('beT').value", timeout=600000)
    return pg.input_value("#beT")


pg = page(320, 300, full=True)
RAMP = "async ([fps, first]) => { let n = 0; const r = await BENCH.ramp(async f => { n++; const v = fps[f]; return Array.isArray(v) ? v.shift() : v; }, first, 55); return [r.f, r.end || 0, n]; }"
for what, fps, first, want in (("drop", {1.5: 60, 2: 60, 3: 41}, 60, [2, 0, 4]), ("hiccup", {1.5: [50, 60], 2: 30}, 60, [1.5, 0, 4]), ("limit", {1.5: 60, 2: 60, 3: 0}, 60, [2, 1, 3]), ("too slow before", {}, 40, [0, 0, 0])):
    got = pg.evaluate(RAMP, [fps, first]); check("load test: " + what, got == want, got)
pg.add_init_script("window.__bench = .01")
pg.click("#go"); pg.evaluate("document.exitPointerLock(); paused || menu(); save()")
pg.click("[data-t=mSet]"); pg.click("#bBench"); pg.locator("#beDev").press_sequentially("Testgerät m")
before = pg.evaluate(SAVE)
pg.click("#beGo")
pg.wait_for_function("(document.getElementById('beP') || {}).textContent?.includes('Luft')", timeout=300000)
pg.screenshot(path=str(OUT / "bench_run.png"), timeout=180000)  # a frame takes seconds here without a graphics card
text = report(pg); print(text)
check("report names the version", ", Version lokal, " in text.split("\n")[0], text.split("\n")[0])
rows = [l.split(" | ") for l in text.split("\n") if l.count(" | ") == 12 and not l.startswith("Grafik")]
check("report has every level, place and mode", len(rows) == 20 and "Modus normal" in text and "Modus Sparmodus" in text and "ABGEBROCHEN" not in text, len(rows))
check("numbers are plausible", all(float(v) > 0 for r in rows for v in r[2:6] + r[8:10]))
check("full level has the widest view", all((r[0].startswith("maximal voll")) == (r[11] == "320") for r in rows))
check("load test is in the report", text.count("Belastungstest: ") == 2)
check("device name is in the report", "Gerät: Testgerät m\n" in text)
check("save is untouched", pg.evaluate(SAVE) == before)
pg.screenshot(path=str(OUT / "bench_report.png"))
pg.reload(); check("report survives a reload", report(pg) == text)
pg.context.grant_permissions(["clipboard-read", "clipboard-write"]); pg.click("#beGo")
pg.wait_for_function("document.getElementById('beGo').textContent === 'Kopiert'")
check("report is copied", pg.evaluate("navigator.clipboard.readText()") == text)
pg.click("#beX")
pg.wait_for_function("document.getElementById('go') && !document.getElementById('go').disabled && document.getElementById('bench').classList.contains('off')", timeout=180000)
check("back in the game", pg.evaluate("sessionStorage.getItem('emsbachtal-bench') === null && !LITE"))
