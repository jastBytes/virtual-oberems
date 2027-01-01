# Loading: the size it counts with, the picture meanwhile, the published page and a new version

# Progress while loading: the size it counts with fits the files, otherwise the bar stands still or jumps
import re
real = lambda s: sum((ROOT / "game" / f).stat().st_size for f in ["data.json", *(n + ".webp" for n in ["mat_d" + s, "mat_n" + s, "leaf", "sky"]), "cars.bin", f"people{s}.bin", "animals.bin", "street.bin", "props.bin"])
said = [float(v) for v in re.findall(r"TOTAL = ([\d.e]+)", (ROOT / "game" / "index.html").read_text())]; check("progress knows the size of the files, full and with half materials", len(said) == 2 and all(abs(a / real(s) - 1) < .03 for a, s in zip(said, ("", "_s"))), [said, real(""), real("_s")])

# Title picture while loading: the plan and then the model of the village appears before the materials are there, stands where the game shows the village, and goes away
pg = page(480, 300); home, ctx = pg.evaluate("location.href"), pg.context; pg.close(); pg = ctx.new_page(); pg.set_viewport_size({"width": 320, "height": 200}); bad, held = [], []
pg.on("pageerror", lambda e: bad.append(str(e))); pg.on("console", lambda m: m.text.startswith("preview") and bad.append(m.text)); pg.route("**/mat_d.webp", lambda r: held.append(r))
lost = []  # the first request for these files fails, as with a short gap in the mobile network
def gap(f): pg.route("**/" + f, lambda r: r.continue_() if f in lost else (lost.append(f), r.abort()))
for f in ("data.json", "osm.json", "wild.js"): gap(f)
pg.goto(home)
pg.wait_for_function("window.PRE && PRE.n > 5000 && document.getElementById('pre').style.opacity === '1'", timeout=30000); check("model of the village is there before the materials", pg.evaluate("document.getElementById('go').disabled && !window.TEXI"))
import io; from PIL import Image, ImageStat
light = lambda: ImageStat.Stat(Image.open(io.BytesIO(pg.screenshot())).convert("L").crop((0, 130, 320, 200))).mean[0]  # the front, which is built last
pg.evaluate("document.getElementById('start').style.opacity = 0"); pg.wait_for_timeout(1500); plan = light(); pg.evaluate("PRE.go(1)"); pg.wait_for_timeout(7000); built = light(); pg.evaluate("document.getElementById('start').style.opacity = ''"); check("first the dark plan, then the village on it", built > plan + 15, [plan, built])
# Smooth only as long as each piece is painted for good once, and the worker rests when all lights are on
once = pg.evaluate('''async () => { const src = await (await fetch('preview.js')).text() + ";{ const p = piece, f = frame; let n = 0; piece = (q, o, k, kept) => { n += kept ? 1 : 0; p(q, o, k, kept); }; frame = () => { const more = f(); if (!more) postMessage({ n, all: V.length, lit: panes.length }); return more; }; }";
  const c = document.createElement('canvas'); [c.width, c.height] = [320, 200]; const o = c.transferControlToOffscreen(), w = new Worker(URL.createObjectURL(new Blob([src]))), O = OBEREMS;
  const r = await new Promise((ok, no) => { w.onerror = e => no(e.message); w.onmessage = e => e.data.all && ok(e.data); setTimeout(no, 60000, 'never done'); w.postMessage({ canvas: o, start: PRE.at, data: { h: O.h, r: O.r, w: O.w, B: O.B, t: O.t, S: O.S } }, [o]); w.postMessage({ goal: 1 }); }); w.terminate(); return r; }''')
check("village: every piece is painted for good once, then the worker rests", once["n"] == once["all"] > 5000 and not once["lit"], once); held[0].continue_()
pg.wait_for_function("!document.getElementById('go').disabled", timeout=180000); check("loading goes on after a short gap in the network", len(lost) == 3, lost); check("model stands where the game looks", pg.evaluate("Math.hypot(PRE.at[0] - START[0], PRE.at[1] - START[1]) < .2"), pg.evaluate("START"))
pg.wait_for_function("TI && NIGHT_ > .3", timeout=60000); check("behind the start screen: the first flight, a wet night", pg.evaluate("GU.uWet.value > .9 && !live && FLIGHT.name === 'Regennacht'"))
pg.click("#go", timeout=180000)  # may fall into the first picture, which takes over 30 s without a graphics card
pg.wait_for_function("!document.getElementById('pre')", timeout=180000); check("model gives way to the game", pg.evaluate("playing") and not bad, bad); check("the game begins at the real time, dry, with the car back in its place", pg.evaluate("live && Math.abs(tod - berlin(Date.now())) < .01 && GU.uWet.value < .1 && VEH.every(v => Math.hypot(v.x - v.hx, v.z - v.hz) < 1)"), pg.evaluate("[live, tod, GU.uWet.value]"))

# As published: tools/stamp.py gives every file an address with its checksum. Not the icon of the page, an old one does no harm
import hashlib, sys
sys.path.insert(0, str(ROOT / "tools")); from stamp import stamp
ctx.close()  # the game is running there in full quality, on a machine without a graphics card nothing else gets its turn
pub = page(480, 300); seen = []; pub.on("request", lambda r: seen.append(r.url)); html = stamp(ROOT / "game", "0123456789abcdef", "v1.2.3"); pub.route("**/index.html", lambda r: r.fulfill(body=html, content_type="text/html; charset=utf-8"))
pub.reload(); pub.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000)
seen = [u.rsplit("/", 1)[1].partition("?v=") for u in seen if u.startswith("http://127.0.0.1")]; bad = [n for n, _, v in seen if (ROOT / "game" / n).suffix not in (".html", ".woff2", ".ico") and n not in ("three-r188.js", "icon-192.png") and v != hashlib.sha256((ROOT / "game" / n).read_bytes()).hexdigest()[:8]]
check("published page: names its release and commit, with a link", pub.evaluate("[VERSION, ...[...document.querySelectorAll('.build')].map(e => e.textContent)]") == ["v1.2.3 (0123456)"] * 3 and pub.evaluate("document.querySelector('a.build').href").endswith("/releases/tag/v1.2.3"))
check("published page: every file has its checksum in the address", len(seen) > 50 and not bad, [len(seen), bad])

# A new version while the game is open: only another checksum counts, a new commit alone does not. Then the player is asked and comes back to the same place
off = "['mNew', 'sNew'].map(i => $(i).classList.contains('off'))"; ask = lambda: pub.evaluate("(newT = -1e9, newer())")
html = stamp(ROOT / "game", "fedcba9876543210"); ask(); check("new version: nothing to load after a commit without changes to the game", pub.evaluate(off) == [True, True])
html = html.replace('"index.html":"', '"index.html":"x'); pub.evaluate("newer()"); check("new version: not asked again within 5 minutes", pub.evaluate(off) == [True, True])
pub.evaluate("$('go').click()"); ask(); check("new version: buttons, the message waits for the greeting", pub.evaluate(off) == [False, False] and "Willkommen" in pub.inner_text("#msg"), pub.inner_text("#msg"))
pub.evaluate("for (let i = 0; i < 240; i++) step(1 / 30)"); check("new version: then the message", "neue Version" in pub.inner_text("#msg"), pub.inner_text("#msg"))
pub.evaluate("[P.x, P.z] = spot([-119, 6], .6, .3); menu()")
for name, w, h in (("desktop", 960, 600), ("tall", 360, 740), ("small", 320, 568), ("low", 568, 320)):
    pub.set_viewport_size({"width": w, "height": h}); pub.screenshot(path=str(OUT / f"new_{name}.jpg"), type="jpeg")
    check(f"new version: head and tabs of the menu fit, {name}", pub.evaluate("(() => { const c = $('menu').firstElementChild.getBoundingClientRect(); return [...document.querySelectorAll('#mHead button, #mTabs button')].every(b => { const r = b.getBoundingClientRect(); return r.left >= c.left && r.right <= c.right && r.bottom <= c.bottom && b.scrollWidth <= b.clientWidth + 1; }); })()"))
at = pub.evaluate("[P.x, P.z]")
with pub.expect_navigation(timeout=60000): pub.evaluate("$('mNew').click()")
pub.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000)
pub.evaluate("endTitle()"); check("new version: loaded, at the same place", pub.evaluate("[BUILD, Math.hypot(P.x - %f, P.z - %f) < 2]" % tuple(at)) == ["fedcba9", True] and pub.evaluate("VERSION === BUILD && document.querySelector('a.build').href.endsWith('/commit/fedcba9')"), [at, pub.evaluate("[P.x, P.z]")])
