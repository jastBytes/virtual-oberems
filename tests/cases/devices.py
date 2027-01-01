# Menu, levels and economy mode on a phone and the Xbox
ph = page(390, 780, phone=True, full=True)
IN = "(i => { const r = $(i).getBoundingClientRect(); return r.width > 0 && r.height >= 40 && r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; })"
for w, h in ((320, 568), (780, 360), (390, 780)):
    ph.set_viewport_size({"width": w, "height": h}); ph.screenshot(path=str(OUT / f"start_{w}.png")); check(f"start screen {w}x{h}: buttons in sight", ph.evaluate(f"['go', 'bSet', 'bSend', 'bCred'].every({IN})"))
    ph.tap("#bSet"); ph.screenshot(path=str(OUT / f"start_settings_{w}.png")); check(f"start screen {w}x{h}: settings fit", ph.evaluate(f"{IN}('bGo') && $('mSet').scrollWidth <= $('mSet').clientWidth && $('mSet').clientHeight > 200")); ph.tap("#bGo")
    ph.tap("#bSend"); ph.screenshot(path=str(OUT / f"send_{w}.png")); ph.evaluate("$('seX').scrollIntoView()"); check(f"start screen {w}x{h}: call for photos fits", ph.evaluate(f"['seX', 'seC', 'seG'].every({IN}) && $('send').firstElementChild.scrollWidth <= $('send').firstElementChild.clientWidth")); ph.tap("#seX")
for new in (True, False):
    ph.set_viewport_size({"width": 568, "height": 320}); low = ph.evaluate("n => { $('sNew').classList.toggle('off', !n); return [$('start').querySelector('small').getBoundingClientRect().bottom, innerHeight]; }", new); check(f"phone 568x320: the sources are in sight, new version: {new}", low[0] <= low[1], low)
ph.set_viewport_size({"width": 390, "height": 780})
ph.tap("#go"); ph.evaluate("tod=.42;sim(1);draw()")
stick = ph.evaluate("(() => { const r = $('stick').getBoundingClientRect(), x = r.left + r.width / 2; return [...[[x, r.top - 12], [r.right + 12, r.top + r.height / 2]].map(p => document.elementFromPoint(...p).id), dead(.12, .12), dead(.13, .12) < .02, dead(-1, .12)]; })()")
check("phone: a thumb just beside the stick still steers, steering starts at 0", stick == ["stick", "stick", 0, True, -1], stick)
# A second finger gets no click from the browser: the buttons have to work with a thumb on the stick, once for each touch
cdp = ph.context.new_cdp_session(ph); mid = lambda i: ph.evaluate("i => { const r = $(i).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }", i)
fingers = lambda t, **q: cdp.send("Input.dispatchTouchEvent", {"type": "touch" + t, "touchPoints": [{"x": q[k][0], "y": q[k][1], "id": "ab".index(k)} for k in q]})  # a = thumb, b = second finger. End wants those that are lifted
def second(i, to=None): at = mid(i); fingers("Start", a=thumb, b=at); to and fingers("Move", a=thumb, b=to); fingers("End", b=to or at); ph.wait_for_timeout(60)
x, y = mid("stick"); thumb = (x, y - 40); ph.evaluate("window.__n = {}; for (const i of ['pC', 'pR', 'pE', 'bF']) $(i).addEventListener('click', () => { __n[i] = (__n[i] || 0) + 1; }); window.__cam = camMode"); fingers("Start", a=thumb)
for i in ("pC", "pR", "pE"): second(i)
second("pR", (200, 300)); two = ph.evaluate("[__n, (camMode - __cam + 3) % 3, jy > .8]"); check("phone: camera, horn and action work while walking, not when the finger slides off", two == [{"pC": 1, "pR": 1, "pE": 1}, 1, True], two)
second("bM"); check("phone: the menu opens while walking", ph.evaluate("paused && !$('menu').classList.contains('off')")); fingers("End", a=thumb); check("phone: letting go in the menu stops", ph.evaluate("jx === 0 && jy === 0")); ph.evaluate("menu()")
ph.tap("#pC"); ph.tap("#pC"); one = ph.evaluate("[__n.pC, camMode === __cam]"); check("phone: a single finger still counts once", one == [3, True], one)
ph.wait_for_function("!document.getElementById('pre')"); check("phone: the loading model was there and is gone, no evening before the start", ph.evaluate("!TI && PRE.n > 5000"), ph.evaluate("PRE.n"))
check("phone: the loading model is drawn by the graphics chip, otherwise PowerVR loses the graphics", ph.evaluate("PRE.soft") is False, ph.evaluate("PRE.soft"))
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
ph.evaluate("while (R.getContext().getError()); yaw += .05; dragT = 9; step(1 / 60); draw()"); check("phone: blur on the highest level", ph.evaluate("BLUR.on && BLUR.dt > 0 && R.getContext().getError() === 0"))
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
ph.evaluate(HELPERS); ph.evaluate("endTitle();live=false;tod=.42;sim(1);draw()")
check("phone: triangle budget in winter", ph.evaluate("R.info.render.triangles") < 900000, round(ph.evaluate("R.info.render.triangles")))

# Phone: switch to the economy mode in the menu, and by itself after a failed start
ph.tap("#go"); ph.tap("#bM"); ph.tap("[data-t=mSet]"); reload(lambda: ph.select_option("#selQ", "lite"))
ph.evaluate(HELPERS); ph.evaluate("live=false"); ph.tap("#go"); ph.evaluate("tod=.42;sim(1);draw()")
check("phone: economy mode", ph.evaluate("touch && LITE"))
check("phone: triangle budget in economy mode", ph.evaluate("R.info.render.triangles") < 600000, round(ph.evaluate("R.info.render.triangles")))
ph.screenshot(path=str(OUT / "phone.png"))
reload(lambda: ph.reload()); check("phone: mode is kept, without the loading model", ph.evaluate("LITE && PRE.n === 0"))
ph.evaluate("S.lite = 0; save()"); reload(lambda: ph.reload())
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
