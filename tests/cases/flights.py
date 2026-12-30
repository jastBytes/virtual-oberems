# The camera flights behind the start screen: they go round with a dissolve, take what is picked in the settings, and leave the world as it was
def fresh(**k):
    """A page that is still on the start screen: page() has ended the flights"""
    pg = page(**k); pg.reload(); pg.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000); pg.evaluate(HELPERS); pg.evaluate("quality(0)")
    return pg


pg = fresh(width=480, height=300)
check("a flight is on, without the player", pg.evaluate("!!TI && !!shot && !P.g.visible && !playing && !live"))
pg.wait_for_function("(step(.05), FLIGHT.next(100), FLIGHT.part > 0)", timeout=60000, polling=50)
a = pg.evaluate("camP.toArray()"); pg.evaluate("for (let i = 0; i < 20; i++) { FLIGHT.next(100); step(.05); }"); b = pg.evaluate("camP.toArray()")
check("the camera moves slowly", 1 < sum((x - y) ** 2 for x, y in zip(a, b)) ** .5 < 8, [a, b])

# all scenes in turn. The old picture stands on top at the change and melts away
seen = []
for i in range(11):
    name = pg.evaluate("FLIGHT.name"); seen.append(name)
    pg.wait_for_function("n => { for (let i = 0; i < 20 && FLIGHT.name === n; i++) { step(.01); FLIGHT.next(100); } return FLIGHT.name !== n; }", arg=name, timeout=60000, polling=50)
    if i == 0:
        check("at the change the last picture stays on top", pg.evaluate("$('veil').style.opacity === '1' && $('veil').width === $('gl').width && FLIGHT.part === 0"))
        pg.wait_for_function("(step(.01), FLIGHT.next(100), $('veil').style.opacity === '0')", timeout=60000, polling=50)
        check("it melts away", pg.evaluate("$('veil').style.transition.includes('1.8s') && FLIGHT.part < .1"))
check("ten scenes in turn, and round again", len(set(seen)) == 10 and seen[10] == seen[0], seen)

# settings on the start screen: they name what is picked, not what the flight shows; the game begins with it
pg.evaluate("$('bSet').click()"); check("the settings do not name the time and weather of the flight", pg.evaluate("$('selT').value === '0' && $('selW').value === '' && !$('tNow').textContent && !$('wNow').textContent"))
pg.select_option("#selT", "4"); pg.select_option("#selW", "nebel"); pg.evaluate("step(.05)")
check("the flights show what is picked", pg.evaluate("NIGHT_ > .9 && WX.fog && $('selT').value === '4' && $('selW').value === 'nebel'"))
pg.evaluate("$('bGo').click(); $('go').click(); step(.05)"); check("the game begins with it", pg.evaluate("playing && !TI && NIGHT_ > .9 && WX.fog && !shot"))

# the world is as before: taken from a page whose flights ended at once, compared with one that flew
WORLD = "(() => { const r = v => +v.toFixed(3); return { P: [P.x, P.z, P.a].map(r), folk: FOLK.map(q => [r(q.i), q.d, r(q.w), q.p.length]), sheep: SHEEP.map(s => [s.x, s.z, s.hx, s.hz].map(r)), cars: NPC.map(n => [r(n.i), n.d, n.way.length, !!n.idle]), cats: WILD.C.map(c => c.home.map(r)), gone: GONE.length, wx: [WX.auto, WX.fog, WX.storm, rain, snow, flakes.visible, GU.uRain.value, GU.uWet.value, GU.uGust.value, GU.uFogA.value], live, rest: [!!shot, P.g.visible, $('veil').style.opacity, zi] }; })()"
pg = fresh(width=480, height=300); pg.evaluate("endTitle()"); one = pg.evaluate(WORLD)
pg.reload(); pg.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000); pg.evaluate("quality(0)")
for i in range(5):
    name = pg.evaluate("FLIGHT.name"); pg.wait_for_function("n => { for (let i = 0; i < 20 && FLIGHT.name === n; i++) { step(.05); FLIGHT.next(100); } return FLIGHT.name !== n; }", arg=name, timeout=60000, polling=50)
pg.evaluate("$('go').click()"); two = pg.evaluate(WORLD)
check("the flights leave nothing behind", one == two, {k: [one[k], two[k]] for k in one if one[k] != two[k]})
pg.evaluate("for (let i = 0; i < 40; i++) step(.05)"); check("the game runs on", pg.evaluate("NPC.every(n => n.idle || Number.isFinite(n.g.position.y)) && FLIGHT.next(1e5) === undefined && !shot"))

# "Weiter" goes to the last place, not to where the camera was
pg.evaluate("S.last = [-200, -1, 1, .2, 0]; localStorage.setItem('emsbachtal', JSON.stringify(S)); removeEventListener('pagehide', keepPlace); playing = false"); pg.reload(); pg.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000)
pg.evaluate("quality(0); step(.05); $('bLast').click()"); check("going on at the last place", pg.evaluate("playing && Math.hypot(P.x + 200, P.z + 1) < 3"), pg.evaluate("[P.x, P.z]"))

ph = fresh(width=320, height=480, phone=True)
N = "FLIGHT.list.filter(n => FLIGHT.SCENE[n].t === 4).length"; M = "localStorage.getItem('emsbachtal-night')"
check("the night comes first, on phones too", ph.evaluate(f"FLIGHT.list.length === 10 && {N} === 4 && FLIGHT.list.slice(0, 4).every(n => FLIGHT.SCENE[n].t === 4)"), ph.evaluate("FLIGHT.list"))
check("phone: a night flight leaves a mark", ph.evaluate(f"{M} === '1'"))
def again():
    ph.reload(); ph.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000); ph.evaluate("quality(0)")
again(); check("phone: leaving the page takes the mark away", ph.evaluate(f"{N} === 4"))
ph.evaluate("window.R0 = 1; R.getContext().getExtension('WEBGL_lose_context').loseContext()")
ph.wait_for_function("window.R0 === undefined && !document.getElementById('go').disabled && typeof FLIGHT !== 'undefined'", timeout=180000)
check("phone: no more night after it cost the graphics", ph.evaluate(f"{N} === 0 && FLIGHT.list.length === 6 && !!{M} && !LITE && S.q !== undefined && sessionStorage.getItem('emsbachtal-lost') === null")); again()
check("phone: and it stays like that", ph.evaluate(f"{N} === 0"))
# the whole page died in a night flight, within the first seconds: that is no reason for the economy mode
ph.evaluate("removeEventListener('pagehide', LOOKOK); localStorage.setItem('emsbachtal-try', '1'); localStorage.setItem('emsbachtal-night', '1')"); again()
check("phone: dead page in the night: no more night, but not the economy mode", ph.evaluate(f"{N} === 0 && !LITE && localStorage.getItem('emsbachtal-night') === '2'"))
ph.evaluate("removeEventListener('pagehide', LOOKOK); localStorage.setItem('emsbachtal-try', '1')"); again(); check("phone: dead again without night: economy mode", ph.evaluate("LITE"))
