# Benchmark on a phone: the page dies in the normal mode, the report notes it and keeps the results of the economy mode
import json

ph = page(320, 480, phone=True, full=True)
ph.add_init_script("window.__bench = .01")
ph.tap("#go"); ph.evaluate("save()"); before = ph.evaluate("localStorage.getItem('emsbachtal')"); ph.tap("#bM"); ph.tap("[data-t=mSet]"); ph.tap("#bBench"); ph.screenshot(path=str(OUT / "bench_start.png")); ph.tap("#beGo")
ph.wait_for_function("(document.getElementById('beP') || {}).textContent?.includes('Modus normal')", timeout=600000)
ph.evaluate("removeEventListener('pagehide', LOOKOK); localStorage.setItem('emsbachtal-try', '1')")
ph.reload()  # as if the page had died in the normal mode
ph.wait_for_function("document.getElementById('beT') && document.getElementById('beT').value", timeout=600000)
text = ph.input_value("#beT")
check("phone: crash is noted, economy result kept", "ABGEBROCHEN: Seite neu geladen" in text and text.count("sparsam | ") == 4, text[-200:])
ph.screenshot(path=str(OUT / "bench_phone.png"))

# Lost graphics in both modes: noted, and the borrowed stamps never reach the save
ph.tap("#beX"); ph.wait_for_function("document.getElementById('go') && !document.getElementById('go').disabled && document.getElementById('bench').classList.contains('off')", timeout=180000)
ph.tap("#go"); ph.tap("#bM"); ph.tap("[data-t=mSet]"); ph.tap("#bBench"); ph.tap("#beGo")
for look in ("normal", "Sparmodus"):
    ph.wait_for_function(f"(document.getElementById('beP') || {{}}).textContent?.includes('Modus {look}')", timeout=600000)
    ph.evaluate("R.getContext().getExtension('WEBGL_lose_context').loseContext()")
ph.wait_for_function("document.getElementById('beT') && document.getElementById('beT').value", timeout=600000)
text = ph.input_value("#beT")
check("phone: lost graphics are noted", text.count("ABGEBROCHEN") == 2, [l for l in text.split("\n") if "ABGEBROCHEN" in l])
after = json.loads(ph.evaluate("localStorage.getItem('emsbachtal')"))
check("phone: save only notes the economy mode", after == {**json.loads(before), "lite": 1}, after)  # from the first crash, see index.html
