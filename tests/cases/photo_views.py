# Pictures from the photo mode, far from the player, in other weather and at night
SHOT = "window.free30 = (s) => { for (let i = 0; i < s * 30; i++) freeStep(1 / 30); }"

# pictures for looking at. A small window, and readPixels waits until the pictures are drawn: without a graphics card a queue of them makes the screenshot time out
DONE = "R.getContext().readPixels(0, 0, 1, 1, 6408, 5121, new Uint8Array(4));"
pg = page(800, 460, full=True); pg.evaluate(SHOT); pg.click("#go"); pg.evaluate("[P.x, P.z] = [-14, -60]; P.y = H(P.x, P.z); tod = .5; quality(1); sim(2); document.exitPointerLock()"); pg.evaluate("paused && menu(); freeze(); msgT = .01")
# somebody far from the player: people and cars there are drawn, too, once their picture is loaded
pg.evaluate("window.SOME = FOLK.reduce((a, q) => { const d = q => Math.hypot(q.x - P.x, q.z - P.z); return d(q) > d(a) ? q : a; }); window.WAS = SOME.g.visible; setWx('klar'); tod = .5; yaw = SOME.a + 2.6; camP.set(SOME.x - Math.sin(yaw) * 4, surf(SOME.x, SOME.z) + 1.6, SOME.z - Math.cos(yaw) * 4); pitch = .1; free30(.1)")
far = pg.evaluate("[Math.hypot(SOME.x - P.x, SOME.z - P.z), WAS]"); pg.wait_for_function("RM.manT[SOME.n].image", timeout=30000); pg.evaluate("free30(.2); for (let i = 0; i < 5; i++) { R.shadowMap.needsUpdate = true; paint(); " + DONE + "}"); check("people far from the player are seen", pg.evaluate("SOME.g.visible") and far[0] > 150 and not far[1], far); pg.screenshot(path=str(OUT / "photo_far_away.jpg"))
for n, w, t, x, y, z, a, p in (("above", "schnee", .5, 20, 60, 60, 3.5, .5), ("night", "gewitter", .93, -12, 2, -150, 0, 0), ("far", "nebel", .4, 300, 30, 350, 3.9, .2)):
    pg.evaluate("([w, t, x, y, z, a, p]) => { setWx(w); tod = t; camP.set(x, H(x, z) + y, z); yaw = a; pitch = p; free30(1); freeLabel(); for (let i = 0; i < 5; i++) { freeStep(.03); R.shadowMap.needsUpdate = true; paint(); " + DONE + "} }", [w, t, x, y, z, a, p]); pg.screenshot(path=str(OUT / f"photo_{n}.jpg"))
