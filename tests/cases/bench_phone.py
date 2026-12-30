# Benchmark on a phone: the page dies, the report notes it and keeps the scenes before, then a run in the economy mode, then lost graphics
import json

BACK = "document.getElementById('go') && !document.getElementById('go').disabled && document.getElementById('bench').classList.contains('off')"
ph = page(320, 480, phone=True, full=True)
ph.add_init_script("window.__bench = .01")


def start(level=None):
    ph.tap("#go"); ph.tap("#bM"); save = ph.evaluate("localStorage.getItem('emsbachtal')"); ph.tap("[data-t=mSet]"); ph.tap("#bBench"); picked = ph.input_value("#beQ")
    if level: ph.select_option("#beQ", level)
    ph.screenshot(path=str(OUT / "bench_start.png")); ph.tap("#beGo")
    return save, picked


def at(text):
    ph.wait_for_function("t => (document.getElementById('beP') || {}).textContent?.includes(t)", arg=text, timeout=600000)


def report():
    ph.wait_for_function("document.getElementById('beT') && document.getElementById('beT').value", timeout=600000)
    return ph.input_value("#beT")


before, picked = start(); check("phone: level in use is picked", picked == "1", picked)
at("Grafik schön, Wald")
ph.evaluate("removeEventListener('pagehide', LOOKOK); localStorage.setItem('emsbachtal-try', '1')")
ph.reload()  # as if the page had died
text = report(); check("phone: crash is noted, scene before is kept", "ABGEBROCHEN: Seite neu geladen" in text and "\nDorf | " in text and "Gemessen: Grafik schön" in text, text[-300:])
ph.screenshot(path=str(OUT / "bench_phone.png"))

# The start after a crash is in the economy mode, so this is the level in use now
ph.tap("#beX"); ph.wait_for_function(BACK, timeout=180000)
picked = start()[1]; text = report()
check("phone: economy mode", picked == "lite" and "Gemessen: Grafik Sparmodus" in text and "ABGEBROCHEN" not in text and all(f"\n{n} | " in text for n in ("Dorf", "Nebelmeer", "Luft Regennacht")), text)

# Lost graphics, with another mode than the one in use: noted, and the borrowed stamps never reach the save
ph.tap("#beX"); ph.wait_for_function(BACK, timeout=180000)
start("1"); at("Grafik schön")
ph.evaluate("R.getContext().getExtension('WEBGL_lose_context').loseContext()")
text = report(); check("phone: lost graphics are noted", text.count("ABGEBROCHEN") == 1, text[-300:])
after = json.loads(ph.evaluate("localStorage.getItem('emsbachtal')"))
check("phone: save only notes the economy mode", after == {**json.loads(before), "lite": 1}, after)  # from the first crash, see index.html
