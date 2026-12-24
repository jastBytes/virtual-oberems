# Benchmark: all levels in both looks, report can be copied, the save stays as it was
SAVE = "localStorage.getItem('emsbachtal')"


def report(pg):
    pg.wait_for_function("document.getElementById('beT') && document.getElementById('beT').value", timeout=600000)
    return pg.input_value("#beT")


pg = page(320, 300)
pg.add_init_script("window.__bench = .01")
pg.click("#go"); pg.evaluate("document.exitPointerLock(); paused || menu(); save()")
pg.click("#bBench"); pg.locator("#beDev").press_sequentially("Testgerät m")
before = pg.evaluate(SAVE)
pg.click("#beGo")
pg.wait_for_function("(document.getElementById('beP') || {}).textContent?.includes('Luft')", timeout=300000)
pg.screenshot(path=str(OUT / "bench_run.png"))
text = report(pg); print(text)
rows = [l.split(" | ") for l in text.split("\n") if l.count(" | ") == 13 and not l.startswith("Grafik")]
check("report has every level, place and look", len(rows) == 32 and "Stil realistisch" in text and "Stil gemalt" in text and "ABGEBROCHEN" not in text, len(rows))
check("numbers are plausible", all(float(v) > 0 for r in rows for v in r[2:7] + r[9:11]))
check("full level has the widest view", all((r[0].startswith("maximal voll")) == (r[12] == "320") for r in rows))
check("device name is in the report", "Gerät: Testgerät m\n" in text)
check("save is untouched", pg.evaluate(SAVE) == before)
pg.screenshot(path=str(OUT / "bench_report.png"))
pg.reload(); check("report survives a reload", report(pg) == text)
pg.context.grant_permissions(["clipboard-read", "clipboard-write"]); pg.click("#beGo")
pg.wait_for_function("document.getElementById('beGo').textContent === 'Kopiert'")
check("report is copied", pg.evaluate("navigator.clipboard.readText()") == text)
pg.click("#beX")
pg.wait_for_function("document.getElementById('go') && !document.getElementById('go').disabled && document.getElementById('bench').classList.contains('off')", timeout=180000)
check("back in the game", pg.evaluate("sessionStorage.getItem('emsbachtal-bench') === null && REAL"))
