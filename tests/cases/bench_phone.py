# Benchmark on a phone: the page dies in the realistic look, the report notes it and keeps the painted results
ph = page(320, 480, phone=True)
ph.add_init_script("window.__bench = .01")
ph.tap("#go"); ph.tap("#bM"); ph.tap("#bBench"); ph.screenshot(path=str(OUT / "bench_start.png")); ph.tap("#beGo")
ph.wait_for_function("(document.getElementById('beP') || {}).textContent?.includes('Stil realistisch')", timeout=600000)
ph.evaluate("removeEventListener('pagehide', LOOKOK); localStorage.setItem('emsbachtal-try', '1')")
ph.reload()  # as if the page had died in the realistic look
ph.wait_for_function("document.getElementById('beT') && document.getElementById('beT').value", timeout=600000)
text = ph.input_value("#beT")
check("phone: crash is noted, painted result kept", "ABGEBROCHEN: Seite neu geladen" in text and text.count("sparsam | ") == 3, text[-200:])
ph.screenshot(path=str(OUT / "bench_phone.png"))
