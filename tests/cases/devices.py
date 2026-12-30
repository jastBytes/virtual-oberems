# Menu, levels and economy mode on a phone and the Xbox, the picture while loading, the published page and a new version
ph = page(390, 780, phone=True, full=True)
IN = "(i => { const r = $(i).getBoundingClientRect(); return r.width > 0 && r.height >= 40 && r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; })"
for w, h in ((320, 568), (780, 360), (390, 780)):
    ph.set_viewport_size({"width": w, "height": h}); ph.screenshot(path=str(OUT / f"start_{w}.png")); check(f"start screen {w}x{h}: buttons in sight", ph.evaluate(f"['go', 'bSet', 'bCred'].every({IN})"))
    ph.tap("#bSet"); ph.screenshot(path=str(OUT / f"start_settings_{w}.png")); check(f"start screen {w}x{h}: settings fit", ph.evaluate(f"{IN}('bGo') && $('mSet').scrollWidth <= $('mSet').clientWidth && $('mSet').clientHeight > 200")); ph.tap("#bGo")
for new in (True, False):
    ph.set_viewport_size({"width": 568, "height": 320}); low = ph.evaluate("n => { $('sNew').classList.toggle('off', !n); return [$('start').querySelector('small').getBoundingClientRect().bottom, innerHeight]; }", new); check(f"phone 568x320: the sources are in sight, new version: {new}", low[0] <= low[1], low)
ph.set_viewport_size({"width": 390, "height": 780})
ph.tap("#go"); ph.evaluate("tod=.42;sim(1);draw()")
stick = ph.evaluate("(() => { const r = $('stick').getBoundingClientRect(), x = r.left + r.width / 2; return [...[[x, r.top - 12], [r.right + 12, r.top + r.height / 2]].map(p => document.elementFromPoint(...p).id), dead(.12, .12), dead(.13, .12) < .02, dead(-1, .12)]; })()")
check("phone: a thumb just beside the stick still steers, steering starts at 0", stick == ["stick", "stick", 0, True, -1], stick)
check("phone: neither loading model nor evening before the start", ph.evaluate("!TI && !document.getElementById('pre') || !TI && PRE.n === 0"))
check("phone: normal mode, no capture", ph.evaluate("touch && !LITE && !locked()"))
PACE = """(() => { const k = [pad, requestAnimationFrame, last, __hold, paused]; let D; pad = d => D.push(Math.round(d * 1e4) / 10); window.requestAnimationFrame = () => 0; window.__hold = 0; paused = true; // pad is asked in every picture, and paused saves drawing them
  const o = [60, 90, 120].map(hz => { D = []; last = 0; for (let i = 1; i <= hz; i++) loop(i * 1000 / hz); return [D.length, ...new Set(D)]; }); [pad, window.requestAnimationFrame, last, window.__hold, paused] = k; return o; })()"""
pace = ph.evaluate(PACE); check("phone: even pictures when a touch raises the display to 120 Hz", pace == [[60, 16.7], [90, 11.1], [60, 16.7]], pace)
check("phone: realistic triangle budget", ph.evaluate("R.info.render.triangles") < 900000, round(ph.evaluate("R.info.render.triangles")))
ph.screenshot(path=str(OUT / "phone_real.png"))

# Strong phones: the highest level has effects, finer shadows and a thicker meadow. It is only picked by hand
GRASS = "scene.children.filter(m => m.isInstancedMesh && m.visible && /^grass/.test(m.material.customProgramCacheKey())).reduce((n, m) => n + m.count, 0)"
ph.evaluate("window.AT = [P.x, P.z]; P.x = 60; P.z = 330; P.y = H(P.x, P.z); sim(1); draw()"); g = ph.evaluate(GRASS)
check("phone: starts without the highest level", ph.evaluate("S.q === 1 && !fxOn && sun.shadow.mapSize.x === 1024"))
ph.evaluate("quality(2); sim(1); draw(); draw()"); g2 = ph.evaluate(GRASS)
check("phone: highest level", ph.evaluate("fxOn && !!fx && sun.shadow.mapSize.x === 2048 && GU.uMir.value === 0") and g2 > g * 2, (g, g2))
check("phone: triangle budget on the highest level", ph.evaluate("R.info.render.triangles") < 1200000, round(ph.evaluate("R.info.render.triangles")))
ph.screenshot(path=str(OUT / "phone_max.png"))
ph.evaluate("quality(1); sim(.1); draw()"); check("phone: back to the thin meadow", 0 < ph.evaluate(GRASS) <= g + 50, ph.evaluate(GRASS))
# The occlusion must be the same on graphics cards that take max(x,y) = "y if x < y, otherwise x" from the GLSL text literally: there an invalid normal stays invalid and turns black (stripes on a real phone). The software renderer hides it.
LITERAL = r"float mx(float x,float y){return x<y?y:x;}vec4 mx(vec4 x,float y){return max(x,y);}\\n#define max mx\\n"
shots = []
ph.evaluate("window.FX0 = makeFx; P.x = 3; P.z = -356; P.y = H(3, -356); yaw = 0; pitch = .6; dragT = 9; tod = .556; $('ui').style.display = $('msg').style.display = 'none'; sim(1)")
for lit in (0, 1):
    ph.evaluate(f"""fxs[1] = null; makeFx = eval('(' + FX0.toString().replace("const Z = '", "const Z = '" + ({lit} ? '{LITERAL}' : '')) + ')'); quality(2); for (let i = 0; i < 40; i++) draw()""")  # the cars have to finish the picture they mirror
    for w, h in ((360, 680), (388, 728)):  # both even: a pixel of the occlusion lies exactly between four of the depth
        ph.set_viewport_size({"width": w, "height": h}); shots.append(ph.evaluate("(() => { size(); for (let i = 0; i < 8; i++) draw(); const g = R.getContext(), w = g.drawingBufferWidth, h = g.drawingBufferHeight, a = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, a); return Array.from({ length: h }, (_, y) => { let s = 0; for (let i = y * w * 4; i < (y + 1) * w * 4; i++) s += a[i]; return s / w / 4; }); })()"))
        ph.screenshot(path=str(OUT / f"stripes_{lit}_{h}.png"))
off = [max(abs(x - y) for x, y in zip(shots[i], shots[i + 2])) for i in (0, 1)]
check("phone: no stripes from the occlusion", ph.evaluate("makeFx.toString().includes('define max mx') && fxOn && !!fx") and max(off) < 1.5, [round(v, 2) for v in off])
ph.evaluate("makeFx = FX0; fxs[1] = null; quality(1); tod = .42; $('ui').style.display = $('msg').style.display = ''"); ph.set_viewport_size({"width": 390, "height": 780})
ph.evaluate("[P.x, P.z] = AT; P.y = H(P.x, P.z); sim(1); draw()")
for w, h, n in ((390, 780, 4), (320, 568, 4), (780, 360, 4), (667, 375, 7)):  # 7 has a long title and a direction
    ph.set_viewport_size({"width": w, "height": h}); over = ph.evaluate(f"begin(MIS[{n}]); cur === MIS[{n}]") and ph.evaluate("(() => { hudT = 0; hud(1); const q = ['mini', 'place', 'goal', 'inf', 'bM', 'bF', 'msg', 'pad'].map(i => [i, $(i).getBoundingClientRect()]), o = []; q.forEach(([i, a], n) => q.slice(n + 1).forEach(([k, b]) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom && o.push(i + '/' + k))); finish(false); return o; })()"); check(f"phone {w}x{h}: nothing on the screen lies on something else", over == [], over)
ph.set_viewport_size({"width": 390, "height": 780})
ph.tap("#bM"); check("phone: menu pauses", ph.evaluate("paused"))
# Menu: one page at a time, the way back always in sight, points on the map can be tapped, time and weather are picked directly
for w, h in ((390, 780), (320, 568), (780, 360)):
    ph.set_viewport_size({"width": w, "height": h})
    for t in ("mMis", "mSet", "mHelp", "mMap"):
        ph.tap(f"[data-t={t}]"); check(f"menu {w}x{h}: {t}", ph.evaluate(f"[...document.querySelectorAll('.pane:not(.off)')].map(e => e.id).join() === '{t}' && $('{t}').scrollWidth <= $('{t}').clientWidth && {IN}('bGo') && [...$('mTabs').children].every(b => b.scrollWidth <= b.clientWidth && b.getBoundingClientRect().right <= innerWidth && b.getBoundingClientRect().bottom <= innerHeight)"))
    check(f"menu {w}x{h}: map has room", ph.evaluate("$('mBox').clientHeight >= 120 && $('mIn').offsetWidth >= $('mScr').clientWidth && $('big').offsetWidth === $('mIn').offsetWidth"), ph.evaluate("[$('mBox').clientWidth, $('mBox').clientHeight]"))
ph.set_viewport_size({"width": 320, "height": 568}); ph.tap(".mis[aria-label^=Segelflug]"); check("menu 320x568: long list pushes the button down", ph.evaluate("$('mInfo').children.length === 3 && $('mInfo').lastChild.getBoundingClientRect().bottom <= $('bHome').getBoundingClientRect().top + 1"))
ph.set_viewport_size({"width": 390, "height": 780}); ph.tap("#bZi"); ph.tap("#bZi"); check("map zooms around the player", ph.evaluate("(() => { const a = $('mMe').getBoundingClientRect(), b = $('mScr').getBoundingClientRect(); return $('mIn').offsetWidth > 1600 && a.left > b.left && a.right < b.right && a.top > b.top && a.bottom < b.bottom; })()"), ph.evaluate("[$('mIn').offsetWidth, $('mScr').clientHeight]"))
for n in ("Weitblick", "Himmelsliege"): # the loungers are on the map, one can go there and looks into the view
    ph.tap("[aria-label=Weitblick]" if n == "Weitblick" else ".mis[aria-label^=Segelflug]"); ph.tap("#mInfo [data-v]"); ph.evaluate("sim(.5)")
    check(f"map leads to the lounger {n}", ph.evaluate(f"(() => {{ const v = VIEWS.find(v => v.n === '{n}'); return !paused && !ride && Math.hypot(P.x - v.x, P.z - v.z) < 1 && P.a === v.a && READ.some(q => q.t === 'Liege ansehen' && Math.hypot(P.x - q.x, P.z - q.z) < q.r); }})()")); ph.tap("#bM")
ph.tap("[data-m='4']"); check("tapped mission is shown", "Schafe hüten" in ph.inner_text("#mInfo")); ph.tap("#mInfo button"); check("travel from the map", ph.evaluate("!paused && Math.hypot(P.x - MIS[4].at[0], P.z - MIS[4].at[1]) < 12"))
ph.tap("#bM"); ph.tap("[data-t=mSet]"); ph.select_option("#selW", "schnee"); check("weather picked in the menu", ph.evaluate("snow && !rain && !WX.auto && flakes.visible"))
ph.select_option("#selW", ""); check("weather by itself again", ph.evaluate("!snow && !rain && !WX.fog && !WX.storm && WX.auto && !flakes.visible")); ph.evaluate("WX.auto = false")
ph.select_option("#selT", "4"); check("time picked in the menu", ph.evaluate("!live && Math.abs(tod - .94) < .001 && $('tNow').textContent === 'jetzt 22:33 Uhr'"), ph.inner_text("#tNow")); ph.select_option("#selT", "0"); check("real time again", ph.evaluate("live")); ph.evaluate("live = false; tod = .42; [P.x, P.z] = AT; P.y = H(P.x, P.z)"); ph.tap("[data-t=mMap]")

# View distance: automatic follows the frame rate, a picked level stays, further from the air
slow, fast = "for(let i=0;i<4000;i++)adapt(40)", "for(let i=0;i<4000;i++)adapt(12)"
d = [ph.evaluate(f"(()=>{{{c};return viewDist()}})()") for c in ("vi=2;vc=VD.length-1;S.eco=0;" + fast, slow, fast)]
check("view distance follows the frame rate", d[0] > 200 and d[1] == 60 and 60 < d[2] <= 170, d)
ph.evaluate("$('selVd').value='weit';$('selVd').onchange({target:$('selVd')})")
check("picked view distance stays", ph.evaluate(f"(()=>{{{slow};return viewDist()===320&&JSON.parse(localStorage.getItem('emsbachtal')).vd==='weit'}})()"))
ph.evaluate("$('selVd').value='';$('selVd').onchange({target:$('selVd')});vi=2")
check("view distance grows with height", ph.evaluate("S.vd===undefined&&viewDist(110)>=350&&viewDist(5)===90"))

# Edge of the view distance: things dissolve for half a second, then wear their own material again. In the middle of the village, where many things stand
far = "world.near.filter(q=>q.m.visible).length"
ph.evaluate("window.BACK=[P.x,P.z];[P.x,P.z]=[-60,-14];P.y=surf(P.x,P.z);sim(1.5);S.vd='nah';step(1/30)")
check("things dissolve instead of popping", ph.evaluate("FADE.on.size > 5 && [...FADE.on].every(q => q.m.visible && q.m.material !== q.m0)"), ph.evaluate("FADE.on.size"))
ph.evaluate("draw()"); a = ph.evaluate(far); ph.evaluate("sim(1)"); b = ph.evaluate(far)
check("dissolved things are gone", b < a and ph.evaluate("FADE.on.size === 0 && world.near.every(q => !q.f)"), (a, b))
ph.evaluate("delete S.vd;[P.x,P.z]=BACK;P.y=surf(P.x,P.z);sim(.1)")

READY = "window.R0 === undefined && !document.getElementById('go').disabled && typeof SEA !== 'undefined'"
def reload(act):
    ph.evaluate("window.R0 = 1"); act(); ph.wait_for_function(READY, timeout=180000); ph.wait_for_function("PHOTO.ok")


# Phone: the level that held is the start of the next visit, lost graphics forget it
ph.evaluate(f"(()=>{{{fast};{slow}}})()")
check("phone: level is kept", ph.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('emsbachtal')).lv)") == '{"r":[0.7,60]}', ph.evaluate("S.lv"))
reload(lambda: ph.reload()); check("phone: starts with the kept level", ph.evaluate("!LITE && R.getPixelRatio() === .7 && viewDist() === 60"), ph.evaluate("[R.getPixelRatio(), viewDist()]"))
ph.evaluate("S.sea = 0; S.q = 2; save()")
reload(lambda: ph.evaluate("R.getContext().getExtension('WEBGL_lose_context').loseContext()"))
check("phone: lost graphics forget the level", ph.evaluate("!LITE && !S.lv && S.q === 1 && viewDist() === 90"))
ph.evaluate(HELPERS); ph.evaluate("live=false;tod=.42;sim(1);draw()")
check("phone: triangle budget in winter", ph.evaluate("R.info.render.triangles") < 900000, round(ph.evaluate("R.info.render.triangles")))

# Phone: switch to the economy mode in the menu, and by itself after a failed start
ph.tap("#go"); ph.tap("#bM"); ph.tap("[data-t=mSet]"); reload(lambda: ph.select_option("#selQ", "lite"))
ph.evaluate(HELPERS); ph.evaluate("live=false"); ph.tap("#go"); ph.evaluate("tod=.42;sim(1);draw()")
check("phone: economy mode", ph.evaluate("touch && LITE"))
check("phone: triangle budget in economy mode", ph.evaluate("R.info.render.triangles") < 600000, round(ph.evaluate("R.info.render.triangles")))
ph.screenshot(path=str(OUT / "phone.png"))
reload(lambda: ph.reload()); check("phone: mode is kept", ph.evaluate("LITE"))
ph.evaluate("S.lite = 0; save()"); reload(lambda: ph.reload())
check("phone: a car stands in the title picture, at the real time", ph.evaluate("step(1 / 30); !TI && live && !!TC && TC.g.visible && Math.hypot(TC.g.position.x - TITLE.car[0], TC.g.position.z - TITLE.car[1]) < .1"))
ph.evaluate("removeEventListener('pagehide', LOOKOK); localStorage.setItem('emsbachtal-try', '1')")
reload(lambda: ph.reload()); check("phone: economy mode after a failed start", ph.evaluate("LITE && S.lite === 1 && localStorage.getItem('emsbachtal-try') === null"), ph.evaluate("$('qT').textContent"))

# Saves of the painted look that is gone: on phones it was the way out for weak devices, so they get the economy mode; a save that said "realistic" stays normal
for old in (1, 0):
    ph.evaluate(f"S.painted = {old}; delete S.lite; save()"); reload(lambda: ph.reload())
    check(f"phone: old save with painted = {old}", ph.evaluate("LITE && S.painted === undefined ? 1 : S.painted === undefined ? 0 : -1") == old, ph.evaluate("[LITE, S.lite, S.painted]"))

# Xbox: looks like a desktop but has little memory, so it starts in economy mode. Another choice counts, until the start fails with it
xb = page(480, 300); xb.context.new_cdp_session(xb).send("Network.setUserAgentOverride", {"userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; Xbox; Xbox Series X) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36 Edg/140.0.0.0"})
def again():
    xb.reload(); xb.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000)
xb.evaluate("localStorage.removeItem('emsbachtal')"); again(); check("xbox: starts in economy mode", xb.evaluate("LITE && !touch && $('selQ').value === 'lite'"))
xb.evaluate("S.lite = 0; S.q = 1; save()"); again(); check("xbox: another quality can be picked", xb.evaluate("!LITE && S.q === 1 && localStorage.getItem('emsbachtal-try') === '1'"))
xb.evaluate("removeEventListener('pagehide', LOOKOK)"); again(); check("xbox: economy mode after a failed start", xb.evaluate("LITE && S.lite === 1"))
xb.evaluate("quality(0); endTitle(); step(1 / 30); paint()"); xb.screenshot(path=str(OUT / "xbox.png")); xb.context.close()

# Progress while loading: the size it counts with fits the files, otherwise the bar stands still or jumps
import re
real = lambda s: sum((ROOT / "game" / f).stat().st_size for f in ["data.json", *(n + ".webp" for n in ["mat_d" + s, "mat_n" + s, "leaf", "sky"]), "cars.bin", "people.bin", "animals.bin", "street.bin", "props.bin"])
said = [float(v) for v in re.findall(r"TOTAL = ([\d.e]+)", (ROOT / "game" / "index.html").read_text())]; check("progress knows the size of the files, full and with half materials", len(said) == 2 and all(abs(a / real(s) - 1) < .03 for a, s in zip(said, ("", "_s"))), [said, real(""), real("_s")])

# Title picture while loading: the model of the village appears before the materials are there, stands where the game shows the village, and goes away
pg = page(480, 300); home, ctx = pg.evaluate("location.href"), pg.context; pg.close(); pg = ctx.new_page(); pg.set_viewport_size({"width": 320, "height": 200}); bad, held = [], []
pg.on("pageerror", lambda e: bad.append(str(e))); pg.on("console", lambda m: m.text.startswith("preview") and bad.append(m.text)); pg.route("**/mat_d.webp", lambda r: held.append(r))
lost = []  # the first request for these files fails, as with a short gap in the mobile network
def gap(f): pg.route("**/" + f, lambda r: r.continue_() if f in lost else (lost.append(f), r.abort()))
for f in ("data.json", "osm.json", "wild.js"): gap(f)
pg.goto(home)
pg.wait_for_function("window.PRE && PRE.n > 5000 && document.getElementById('pre').style.opacity === '1'", timeout=30000); check("model of the village is there before the materials", pg.evaluate("document.getElementById('go').disabled && !window.TEXI")); held[0].continue_()
pg.wait_for_function("!document.getElementById('go').disabled", timeout=180000); check("loading goes on after a short gap in the network", len(lost) == 3, lost); check("model stands where the game looks", pg.evaluate("Math.hypot(PRE.at[0] - START[0], PRE.at[1] - START[1]) < .2"), pg.evaluate("START"))
pg.wait_for_function("TI && NIGHT_ > .3", timeout=60000); check("title picture: wet evening, a car with its lights on, camera beside the road", pg.evaluate("GU.uWet.value > .9 && !live && Math.hypot(TC.x - TITLE.car[0], TC.z - TITLE.car[1]) < .1 && roadAt(TITLE.x, TITLE.z).d > .3"))
got = pg.evaluate("""(() => { const t = T, as = cam.aspect, M = [], ray = new THREE.Raycaster(), d = new THREE.Vector3(); let min = 9; scene.updateMatrixWorld(true); scene.traverse(m => m.isMesh && !m.isInstancedMesh && m.castShadow && M.push(m)); ray.far = 3;
  for (const q of [as, .5]) for (let i = 0; i < 12; i++) { cam.aspect = q; T = i / 12 * 2 * Math.PI / .12; step(1e-4); for (let k = 0; k < 16; k++) { ray.set(camP, d.set(Math.sin(k * Math.PI / 8), 0, Math.cos(k * Math.PI / 8))); const h = ray.intersectObjects(M, false)[0]; if (h) min = Math.min(min, h.distance); } if (camP.x > -4.55) min = -1; } T = t; cam.aspect = as; step(1e-4); return min; })()""")
check("title picture: the camera keeps away from the garden wall", .35 < got < 3, got)  # the wall stands at x = -4.53; the drift once went through it
pg.evaluate("$('bSet').click()"); check("title picture: the settings name the real time, not the evening shown", pg.evaluate("$('selT').value === '0' && !$('tNow').textContent")); pg.evaluate("$('bGo').click()")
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
check("new version: loaded, at the same place", pub.evaluate("[BUILD, Math.hypot(P.x - %f, P.z - %f) < 2]" % tuple(at)) == ["fedcba9", True] and pub.evaluate("VERSION === BUILD && document.querySelector('a.build').href.endsWith('/commit/fedcba9')"), [at, pub.evaluate("[P.x, P.z]")])
