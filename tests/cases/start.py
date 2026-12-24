# Loading, credits, mouse capture and pause on a desktop; menu on a phone
pg = page(1000, 600)
E = pg.evaluate
pg.click("#bCred")
check("credits open", E("!$('credits').classList.contains('off')"))
text = E("$('credits').textContent")
for source in ("Hessische Verwaltung", "GeoBasis-DE", "OpenStreetMap", "Copernicus", "Poly Haven", "ambientCG", "KayKit", "Three.js", "d3-celestial", "Baloo 2"):
    check("credits name " + source, source in text)
pg.screenshot(path=str(OUT / "credits.png"))
pg.keyboard.press("Escape")
check("credits close", E("$('credits').classList.contains('off') && !playing"))
pg.click("#go")
pg.wait_for_timeout(500)
check("mouse is captured", E("locked() && !paused"))
pg.mouse.move(500, 300); pg.mouse.move(520, 300)
yaw = E("yaw")
pg.mouse.move(700, 350, steps=5); pg.wait_for_timeout(100)
check("mouse looks around", E("yaw") < yaw - .1)
E("document.exitPointerLock()"); pg.wait_for_timeout(200)
check("freed mouse pauses", E("paused"))
pg.wait_for_timeout(500); pg.click("#bGo"); pg.wait_for_timeout(1700)
check("goes on and captures again", E("!paused && locked()"))

ph = page(390, 780, phone=True)
ph.tap("#go"); ph.evaluate("tod=.42;sim(1);draw()")
check("phone: painted look, no capture", ph.evaluate("touch && !REAL && !locked()"))
check("phone: triangle budget", ph.evaluate("R.info.render.triangles") < 600000, round(ph.evaluate("R.info.render.triangles")))
ph.screenshot(path=str(OUT / "phone.png"))
ph.tap("#bM"); check("phone: menu pauses", ph.evaluate("paused"))

# View distance: automatic follows the frame rate, a picked level stays, further from the air
slow, fast = "for(let i=0;i<4000;i++)adapt(40)", "for(let i=0;i<4000;i++)adapt(12)"
d = [ph.evaluate(f"(()=>{{{c};return viewDist()}})()") for c in ("vi=2;vc=VD.length-1;S.eco=0;" + fast, slow, fast)]
check("view distance follows the frame rate", d[0] > 200 and d[1] == 60 and 60 < d[2] <= 170, d)
ph.evaluate("$('selVd').value='weit';$('selVd').onchange({target:$('selVd')})")
check("picked view distance stays", ph.evaluate(f"(()=>{{{slow};return viewDist()===320&&JSON.parse(localStorage.getItem('emsbachtal')).vd==='weit'}})()"))
ph.evaluate("$('selVd').value='';$('selVd').onchange({target:$('selVd')});vi=2")
check("view distance grows with height", ph.evaluate("S.vd===undefined&&viewDist(110)>=350&&viewDist(5)===90"))

# Phone: switch to the realistic look in the menu and back again after a failed start
READY = "window.R0 === undefined && !document.getElementById('go').disabled && typeof REAL !== 'undefined'"
def reload(act):
    ph.evaluate("window.R0 = 1"); act(); ph.wait_for_function(READY, timeout=180000); ph.wait_for_function("PHOTO.ok")
reload(lambda: ph.tap("#bSt"))
check("phone: realistic look", ph.evaluate("touch && REAL"))
ph.evaluate(HELPERS); ph.evaluate("live=false"); ph.tap("#go"); ph.evaluate("tod=.42;sim(1);draw()")
check("phone: realistic triangle budget", ph.evaluate("R.info.render.triangles") < 900000, round(ph.evaluate("R.info.render.triangles")))
ph.screenshot(path=str(OUT / "phone_real.png"))
reload(lambda: ph.reload()); check("phone: look is kept", ph.evaluate("REAL"))
ph.evaluate("removeEventListener('pagehide', LOOKOK); localStorage.setItem('emsbachtal-try', '1')")
reload(lambda: ph.reload()); check("phone: painted again after a failed start", ph.evaluate("!REAL && S.painted === 1 && localStorage.getItem('emsbachtal-try') === null"), ph.evaluate("$('stT').textContent"))
