# Cars and people: loaded, standing on their wheels and feet, moving; small pictures in the economy mode
pg = page(480, 300)
check("people have a skeleton", pg.evaluate("FOLK.every(f => f.g.children[0].isSkinnedMesh)"))
check("only the pictures of the player and of people nearby are loaded", pg.evaluate("!!RM.manT[PLAYER].image && RM.manT.filter(t => t.image).length < 9"))
walker = pg.evaluate("(() => { const q = FOLK.find(q => !RM.manT[q.n].image); [P.x, P.z] = q.p[Math.floor(q.i)]; sim(.1); return [q.n, q.g.visible]; })()")
pg.wait_for_function("n => RM.manT[n].image", arg=walker[0], timeout=30000); pg.evaluate("sim(.1)")
check("a person is hidden until the picture is there, then visible", not walker[1] and pg.evaluate("n => FOLK.find(q => q.n === n).g.visible", walker[0]), walker)
pg.evaluate("n => { const q = FOLK.find(q => q.n === n); P.x = q.x + 400; sim(.1); }", walker[0]); check("far away the picture is thrown away, but never the player's", pg.evaluate("n => !RM.manT[n].image && !FOLK.find(q => q.n === n).g.visible && (RM.drop(PLAYER), !!RM.manT[PLAYER].image)", walker[0]))
pg.evaluate("n => { const q = FOLK.find(q => q.n === n); P.x = q.x; P.z = q.z; sim(.1); }", walker[0]); pg.wait_for_function("n => RM.manT[n].image", arg=walker[0], timeout=30000); pg.evaluate("sim(.1); draw()"); check("back again it is loaded again", pg.evaluate("n => FOLK.find(q => q.n === n).g.visible", walker[0]))
check("player and pilot use the randomly picked person", pg.evaluate("P.g.children[0].material.map === RM.manT[PLAYER] && GL.g.pilot.children[0].material.map === RM.manT[PLAYER]"))
selection = pg.evaluate("""(() => { const random = Math.random, A = []; try { for (const r of [0, 1 / 9, .999999]) { Math.random = () => r; A.push(randomPerson()); } } finally { Math.random = random; } return A; })()""")
check("random player selection includes women and reaches the last person", selection == [0, 1, 8], selection)
who = pg.evaluate("sessionStorage.setItem('emsbachtal-who', (PLAYER + 4) % 9); (PLAYER + 4) % 9")
pg.reload(); pg.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000); pg.evaluate(HELPERS); pg.evaluate("live = false; WX.auto = false; quality(0)")
check("the same person after loading again", pg.evaluate("PLAYER") == who, who)
# Picked in the menu: walker, pilot and turnout gear change at once, the choice outlives the tab, "zufällig" draws somebody else
pg.click("#go"); pg.evaluate("document.exitPointerLock(); paused || menu()"); pg.click("[data-t=mSet]")
check("the menu offers everybody but the uniforms", pg.evaluate("[...$('selWho').options].map(o => o.value).filter(v => v).sort().join() === RM.P.h.who.filter(w => !w.suit).map(w => w.id).sort().join()"))
IS = "n => PLAYER === n && [P.g, GL.g.pilot].every(g => g.children[0].material.map === RM.manT[n]) && !!RM.manT[n].image && P.g.parent === scene && P.g.visible && !GL.g.pilot.visible && scene.children.filter(o => o === P.g).length === 1"
new = pg.evaluate("RM.P.h.who.findIndex((w, i) => !w.suit && w.sex !== RM.P.h.who[PLAYER].sex)"); mask = pg.evaluate("[P.g, GL.g.pilot].map(g => g.children[0].layers.mask)")
pg.select_option("#selWho", pg.evaluate("n => RM.P.h.who[n].id", new)); pg.wait_for_function("n => PLAYER === n", arg=new, timeout=30000)
check("another figure from the menu", pg.evaluate(IS, new) and pg.evaluate("[P.g, GL.g.pilot].map(g => g.children[0].layers.mask)") == mask, new); pg.screenshot(path=str(OUT / "menu_figure.png"))
worn = pg.evaluate("""async () => { menu(); const w = RM.P.h.who, on = () => w[RM.manT.indexOf(P.g.children[0].material.map)], wait = async f => { for (let i = 0; i < 200 && !f(); i++) { await new Promise(q => setTimeout(q, 50)); sim(.1); } return f(); }, o = []; go(MIS[6]); begin(MIS[6]); o.push(await wait(() => on().suit && on().sex === w[PLAYER].sex));
  const n = w.findIndex(q => !q.suit && q.sex !== w[PLAYER].sex); o.push(await playAs(n), on().suit === 1, await wait(() => on().suit && on().sex === w[n].sex), RM.manT.filter((t, i) => w[i].suit && t.image).length === 1); finish(false); sim(.1); o.push(on() === w[n]); resetV(LF10); await Promise.all([playAs(0), playAs(1), playAs(2)]); o.push(PLAYER === 2 && on() === w[2]); return o; }""")
check("turnout gear follows the figure, the last of several choices counts", all(worn), worn)
pg.evaluate("sessionStorage.removeItem('emsbachtal-who')"); pg.reload(); pg.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000); pg.evaluate(HELPERS); pg.evaluate("live = false; WX.auto = false; quality(0)")
check("the picked figure is kept in the save", pg.evaluate("n => PLAYER === n && $('selWho').value === RM.P.h.who[n].id", new), new)
pg.evaluate("$('selWho').value = ''; $('selWho').onchange({ target: $('selWho') })"); pg.wait_for_function("n => PLAYER !== n", arg=new, timeout=30000); check("by lot again: somebody else, no longer in the save", pg.evaluate("!('who' in S) && !RM.P.h.who[PLAYER].suit && +sessionStorage.getItem('emsbachtal-who') === PLAYER"))
low = pg.evaluate("""['hatch', 'estate', 'hybrid', 'van', 'bus'].map(k => new THREE.Box3().setFromObject(realCar(k, '#5d6b78')).min.y)""")
check("cars touch the ground with their tyres", all(abs(y) < .03 for y in low), low)
feet = pg.evaluate("""RM.P.h.who.map((w, i) => { const g = realPerson(i), m = g.children[0], v = new THREE.Vector3(), o = []; for (const s of [0, 1.3, 5]) { let lo = 9, hi = -9; for (let t = 0; t < 60; t++) { g.walk(s, 1 / 30); if (t < 40 || t % 3) continue; g.updateMatrixWorld(true); const P = m.geometry.attributes.position; for (let k = 0; k < P.count; k += 5) { v.fromBufferAttribute(P, k); m.applyBoneTransform(k, v); lo = Math.min(lo, v.y); hi = Math.max(hi, v.y); } } o.push([+lo.toFixed(2), +hi.toFixed(2)]); } return o; })""")
check("feet on the ground, size of a grown-up", all(abs(lo) < .07 and 1.5 < hi < 2.05 for w in feet for lo, hi in w), feet)
# The glow sits on the painted lamps: g.lights lies on the surface of each model, moves with the car on a slope, and the light itself starts in front of the bumper
off = pg.evaluate("""(() => { const rc = new THREE.Raycaster(), O = new THREE.Vector3(), D = new THREE.Vector3(), o = []; for (const n of [...NPC, ...VEH.filter(v => v.t !== 'glider')]) { const g = n.g.clone(); g.position.set(0, 0, 0); g.rotation.set(0, 0, 0); g.traverse(q => { if (q.isSprite) q.raycast = () => {}; }); g.updateMatrixWorld(true); const hit = (x, y, d) => (rc.set(O.set(x, y, d * 9), D.set(0, 0, -d)), rc.intersectObject(g, true).filter(h => h.object.visible)[0]);
  n.g.lights.forEach(([x, y, z], i) => { for (const s of [-1, 1]) { const h = hit(s * x, y, i ? -1 : 1); if (!h || Math.abs(h.point.z - z) > .06) o.push([n.n || n.g.uuid.slice(0, 4), i, s, z, h && h.point.z]); } }); for (const y of [.35, .5, .65]) { const h = hit(0, y, 1); if (h && h.point.z > n.g.lights[0][2] + .25) o.push(['nose', y, h.point.z]); } } return o; })()""")
check("lamps of all cars glow where they are on the model", not off, off)
hoof = pg.evaluate("""SHEEP.map(s => { const m = s.g.children[0], P = m.geometry.attributes.position, v = new THREE.Vector3(), lo = [0, 1.2, 4.5].map(q => { let y = 9; for (let t = 0; t < 40; t++) { s.g.walk(q, 1 / 30); if (t < 20 || t % 4) continue; s.g.updateMatrixWorld(true); for (let k = 0; k < P.count; k += 3) { m.applyBoneTransform(k, v.fromBufferAttribute(P, k)); y = Math.min(y, v.y * m.scale.y); } } return +y.toFixed(3); }); return lo; })""")
check("sheep stand on their hooves", all(-.06 < y < .05 for s in hoof for y in s), hoof)
fox = pg.evaluate("""(() => { const f = realFox(), m = f.g.children[0], v = new THREE.Vector3(), low = () => { f.g.updateMatrixWorld(true); let y = 9, z = 0; for (let i = 0; i < RM.A.h.fox.n; i++) { m.getVertexPosition(i, v).applyMatrix4(m.matrixWorld); if (v.y < y) { y = v.y; z = v.z; } } return [y, z]; }, o = [];
  for (const s of [0, 1.3, 7]) for (let k = 0; k < 8; k++) { for (let i = 0; i < 40; i++) f.walk(s, .021); o.push(low()); } return o; })()""")
check("fox walks on the ground", all(-.06 < y < .12 for y, _ in fox) and all(abs(y) < .03 for y, _ in fox[:16]) and max(z for _, z in fox[8:16]) - min(z for _, z in fox[8:16]) > .1, [[round(v, 3) for v in q] for q in fox])
check("squirrel sits on the ground", abs(pg.evaluate("(() => { const s = realSquirrel(); return new THREE.Box3().setFromObject(s.g).min.y; })()")) < .02)
gl = pg.evaluate("""(() => { const low = q => { GL.g.updateMatrixWorld(true); const v = new THREE.Vector3(); let lo = 9; q.traverse(m => { if (!m.isMesh || m.isSkinnedMesh) return; const P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld); lo = Math.min(lo, v.y - H(v.x, v.z)); } }); return lo; }; sim(.1); const a = [low(GL.g.gear), low(GL.g), GL.g.pilot.visible]; ride = GL; Object.assign(GL, { air: 1, w: 0, v: 25, y: H(GL.x, GL.z) + 90 }); fly(GL, 0, 0, .01); a.push(GL.g.pilot.visible, GL.g.gear.visible); GL.air = 0; ride = null; resetV(GL); return a; })()""")
check("glider stands on its wheel, pilot and drawn-in wheel only in flight", abs(gl[0]) < .08 and gl[1] > -.15 and gl[2:] == [False, True, False], gl)
# First person: the third camera of key C. Eyes at the height of a person, in front of the seats of every vehicle, own body hidden, and back again
fp = pg.evaluate("""(() => { const o = {}; playing = true; endTitle(); ride = null; camMode = 1; nextCam(); sim(.2); o.foot = [camP.y - P.y, P.g.visible]; pitch = tilt(-2); o.up = pitch; sim(.1); o.sky = cam.getWorldDirection(new THREE.Vector3()).y;
  o.eyes = VEH.map(v => { const q = EYES[v.k || v.t]; if (!q) return [v.n, 'missing']; if (v.t === 'glider') return 0; ride = v; v.v = 0; dragT = -1; sim(1); const d = cam.getWorldDirection(new THREE.Vector3()); return [v.n, camP.distanceTo(v.g.localToWorld(new THREE.Vector3(...q))), d.x * Math.sin(v.a) + d.z * Math.cos(v.a)]; }).filter(q => q && !(q[1] < .01 && q[2] > .95));
  ride = null; nextCam(); sim(.1); o.back = [camMode, P.g.visible, tilt(-2)]; return o; })()""")
check("first person: eyes in every vehicle and on foot, looks up, own figure hidden only then", abs(fp["foot"][0] - 1.62) < .01 and not fp["foot"][1] and fp["sky"] > .8 and not fp["eyes"] and fp["back"] == [0, True, -.25], fp)
lite = page(480, 300, lite=True, full=True)
small = lite.evaluate("[LITE && LOWEND, RM.carT.image.width, RM.manT[PLAYER].image.width, RTEX.uDa.value.image.width, RTEX.uNa.value.image.width]")
check("economy mode has small pictures", small == [True, 512, 256, 256, 128], small)
lite.evaluate("quality(2)")
check("economy mode stays at the lowest quality", lite.evaluate("S.q === 2 && S.eco === 1 && !fxOn && !fx && !sun.castShadow && $('selQ').value === 'lite'"))

# Street lamps and crossing lights keep to the measures of the rules: heads at least 2.10 m above the pavement and 0.5 m clear of the kerb, push button at 0.85 m, the glow sits on the lit part of each lamp
got = pg.evaluate("""(() => { const box = k => { const g = streetGeo(k); g.computeBoundingBox(); return g.boundingBox; }, mid = k => box(k).getCenter(new THREE.Vector3()), P = streetGeo('signal').attributes.position, C = streetGeo('signal').attributes.color; let head = 9, button = 9, front = 0;
  for (let i = 0; i < P.count; i++) { const x = P.getX(i), y = P.getY(i), z = P.getZ(i); if (C.getX(i) > .5 && C.getZ(i) < .05) button = Math.min(button, y); if (y > 1.2 && Math.hypot(x, z) > .1) head = Math.min(head, y); if (y > 1.2) front = Math.max(front, z); }
  const kerb = []; scene.traverse(o => { if (o.isMesh && o.castShadow && o.geometry.attributes.position.count === P.count && o.geometry.attributes.color) { const r = roadAt(o.position.x, o.position.z); kerb.push(r.d - front); } });
  const a = mid('light'), b = mid('oldBulb'), q = lampHead({ x: 0, y: 0, z: 0, r: 0, h: 1 }), p = lampHead({ x: 0, y: 0, z: 0, r: 0, h: 1, old: true }); return { head, button, kerb, light: Math.hypot(q[1] - 5 - a.y, q[2] - a.z), bulb: Math.hypot(p[1] - b.y, p[2] - b.z) }; })()""")
check("crossing lights: heights and distance to the kerb", got["head"] >= 2.1 and abs(got["button"] - .85) < .01 and len(got["kerb"]) == 2 and min(got["kerb"]) >= .5, got)
check("the glow of the street lamps sits on the lit part", got["light"] < .05 and got["bulb"] < .02, got)
