# Sun, moon, planets and stars against PyEphem (pip install ephem)
import ephem, math

pg = page(640, 380, season=2)
for iso, ut in (("2026-12-24T18:00:00Z", "2026/12/24 18:00:00"), ("2027-06-21T01:30:00Z", "2027/6/21 01:30:00")):
    got = pg.evaluate("""iso => { const ms = Date.parse(iso), o = {}, g = Math.PI / 180, f = (ra, de) => horizon([Math.cos(de * g) * Math.cos(ra * g), Math.cos(de * g) * Math.sin(ra * g), Math.sin(de * g)], ms);
      for (const k in ORB) o[k] = horizon(planet(ORB[k], ms), ms); o.Vega = f(279.234, 38.784); astro(ms); o.Sonne = SKY.sun.toArray(); o.Mond = SKY.moon.toArray(); return o; }""", iso)
    ob = ephem.Observer(); ob.lat, ob.lon, ob.pressure, ob.date = "50.237", "8.404", 0, ut
    for name, body in {"Merkur": ephem.Mercury(), "Venus": ephem.Venus(), "Mars": ephem.Mars(), "Jupiter": ephem.Jupiter(), "Saturn": ephem.Saturn(), "Vega": ephem.star("Vega"), "Sonne": ephem.Sun(), "Mond": ephem.Moon()}.items():
        body.compute(ob)
        alt, az = float(body.alt), float(body.az)
        want = (math.sin(az) * math.cos(alt), math.sin(alt), -math.cos(az) * math.cos(alt))
        err = math.degrees(math.acos(min(1, sum(a * b for a, b in zip(got[name], want)))))
        check(f"{iso[:10]} {name}", err < 1, f"{err:.2f} deg off")

# Weather by weather.js. Valley fog: thick in the village, clear on the hill, a white sea from above, gone at noon
E = pg.evaluate
pg.click("#go")
E("""window.px = (x, y, z, lx, ly, lz) => { cam.position.set(x, y, z); cam.lookAt(lx, ly, lz); GU.uCam.value.copy(cam.position); sky.position.copy(cam.position); world.forest.update(x, y, z, 1); const get = f => { GU.uFogA.value = f; WX.step(0); light(); paint(); const gl = R.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, a = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, a); return a; };
  const a = get(0), b = get(1); let s = 0; for (let i = 0; i < a.length; i += 4) s += Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]); return s / a.length / .75; }; WX.pick(true, false); tod = .36; sim(.1)""")
low = E("px(START[0], H(...START) + 12, START[1], START[0] - 300, H(...START) + 8, START[1] - 300)")
up = E("px(1000, H(1000, -480) + 14, -480, 1400, H(1000, -480) + 60, -300)")
sea = E("px(250, H(250, 200) + 200, 200, -300, 400, -200)")
check("fog is thick in the village", low > 25, round(low, 1)); check("clear air on the Hühnerberg", up < 3 and up < low / 8, round(up, 1)); check("white sea seen from above", sea > 25, round(sea, 1))
E("sim(.1)"); check("near things stay visible in the fog", E("GU.uFog.value.x * (30 - GU.uFog.value.w) < .7"), E("GU.uFog.value.toArray()"))
check("fog comes before sunrise and is gone at noon", E("WX.morning(.12) === 0 && Math.max(...Array.from({ length: 200 }, (_, i) => WX.morning(.12 + i / 600))) > .99 && [.46, .5, .7, .95].every(t => WX.morning(t) === 0)"))
days = E("Array.from({ length: 1000 }, (_, d) => [WX.foggy(20000 + d), WX.stormy(20000 + d)])")
check("not every day has fog or a thunderstorm", 100 < sum(s > 0 for _, s in days) < 350 and 50 < sum(f for f, _ in days) < 750 and all(s == 0 or .6 < s < .8 for _, s in days), [sum(f for f, _ in days), sum(s > 0 for _, s in days)])
E("WX.auto = true; WX.fog = false; WX.foggy = () => true; tod = .5; sim(6)"); check("no fog of its own at noon", E("GU.uFogA.value === 0 && GU.uFog.value.x === 0"))
E("{ let t = .12; while (WX.morning(t) < 1) t += .002; tod = t; } sim(6)"); check("fog of its own in the morning", E("GU.uFogA.value > .7"), E("GU.uFogA.value"))
E("WX.pick(true, false); sim(.1); tod = .5; sim(6)"); check("picked fog burns off too", E("!WX.fog && GU.uFogA.value === 0 && $('bS').textContent === 'Regen'")); E("WX.pick(true, false); sim(6)"); check("fog picked at noon stays", E("WX.fog && GU.uFogA.value === 1"))

# Thunderstorm: at most three flashes within any second, thunder after the light, nothing flashes if the system asks for less motion
E("WX.pick(false, true); sim(7); window.VAL = []; sim(60, () => VAL.push(WX.flash)); for (let i = 0; i < 150; i++) { WX.strike(); step(1 / 30); VAL.push(WX.flash); }")
rises = E("VAL.flatMap((v, i) => i && v > VAL[i - 1] + .02 && !(i > 1 && VAL[i - 1] > VAL[i - 2] + .02) ? [i / 30] : [])")
check("storm rains, darkens and flashes", E("GU.uGust.value === 1 && GU.uRain.value === 1") and len(rises) > 5, len(rises))
check("never more than three flashes a second", all(sum(t <= q < t + 1 for q in rises) <= 3 for t in rises) and E("WX.log.every((t, i) => !i || t - WX.log[i - 1] >= .499)"), [round(r, 1) for r in rises[-6:]])
E("WX.booms.length = 0; WX.pick(false, false); GU.uGust.value = 0; window.NS = 0; window.CB = AC.createBufferSource.bind(AC); AC.createBufferSource = () => { NS++; return CB(); }; WX.strike(1029); sim(2.9)")
check("thunder waits for the sound", E("WX.booms.length === 1 && NS === 0")); E("sim(.2)"); check("thunder after three seconds for a kilometre", E("WX.booms.length === 0 && NS === 1"), E("NS"))
pg.emulate_media(reduced_motion="reduce"); E("WX.log.length = 0; window.N0 = WX.strikes; window.VAL = []; WX.pick(false, true); sim(40, () => VAL.push(WX.flash, bolt0())); ".replace("bolt0()", "late.children.some(m => m.visible && m.material.uniforms.uF) ? 1 : 0"))
check("reduced motion: thunder, but no flash and no bolt", E("WX.strikes > N0 && !WX.log.length && VAL.every(v => v === 0)"), E("WX.strikes - N0"))
E("WX.pick(false, false); sim(7)"); check("clear again after the storm", E("GU.uGust.value === 0 && !WX.stormNow()"))

# The land beyond the map: closed seam, the Feldberg hidden from the village well and seen from the glider
E = pg.evaluate
n, step, beside, cut = E("""(() => { const p = world.land.mesh.geometry.attributes.position, S = new Set(); let step = 0, beside = 0, cut = 0;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), d = landEdge(x, z); if (!Number.isFinite(y)) step = 1e9; if (d === 0) { step = Math.max(step, Math.abs(y - H(x, z))); S.add(Math.round((x - BX0) / 4) + ',' + Math.round((z - BZ0) / 4)); } else if (d < 25) beside = Math.max(beside, Math.abs(y - H(x, z)) / d); }
  scene.traverse(m => { if (m.isMesh && m.renderOrder === 2 && m.geometry.attributes.uv && m !== world.land.mesh) { const q = m.geometry.attributes.position; for (let i = 0; i < q.count; i++) { const x = q.getX(i), z = q.getZ(i); if ((x === BX0 || x === BX1 || z === BZ0 || z === BZ1) && !S.has(Math.round((x - BX0) / 4) + ',' + Math.round((z - BZ0) / 4))) cut++; } } }); return [S.size, step, beside, cut]; })()""")
check("land: same heights at the map edge", n >= 1152 and step < .01, (n, round(step, 4)))
check("land: every corner of the edge has its partner", cut == 0, cut)
check("land: no cliff behind the edge", beside < 1, round(beside, 2))
E("""window.LOS = (x, y, z, X, Y, Z) => { const L = Math.hypot(X - x, Z - z); let m = 1e9; for (let s = 30; s < L - 150; s += 10) { const t = s / L, a = x + (X - x) * t, b = z + (Z - z) * t, wood = landEdge(a, b) ? 20 * LAND.wood(a, b) : inForest(a, b) ? 20 : 0; m = Math.min(m, y + (Y - y) * t - landH(a, b) - wood); } return Math.round(m); };
  window.PEAK = [3761, landH(3761, 601), 601]; window.WELL = [world.fountain[0], H(...world.fountain), world.fountain[1]]""")  # metres between the line of sight and the highest thing below it
check("Feldberg stands where it should", abs(E("PEAK[1]") - 878) < 8 and abs(E("landH(2982, 1724)") - 820) < 8, E("[PEAK[1], landH(2982, 1724)].map(Math.round)"))
check("Feldberg: hidden from the village well, even its mast", E("LOS(WELL[0], WELL[1] + 1.8, WELL[2], PEAK[0], PEAK[1] + 116, PEAK[2])") < -20, E("LOS(WELL[0], WELL[1] + 1.8, WELL[2], PEAK[0], PEAK[1] + 116, PEAK[2])"))
up = E("LOS(WELL[0], WELL[1] + 200, WELL[2], PEAK[0], PEAK[1] + 25, PEAK[2])")  # the towers from 25 m up; their feet hide behind the round of the summit itself
check("Feldberg: seen from the glider 200 m above the village", up > 0, up)
check("towers stand on the Feldberg", E("(b => b.max.y - PEAK[1] > 100 && b.max.y - PEAK[1] < 125)(new THREE.Box3().setFromObject(world.land.summit))"))
board = E("""(() => { const x = 936, z = -678, y = H(x, z) + 1.8, X = 3748, Z = 566, Y = landH(X, Z) + 25, L = Math.hypot(X - x, Z - z); let m = 1e9; for (let s = 10; s < L - 60; s += 10) { const t = s / L; m = Math.min(m, y + (Y - y) * t - landH(x + (X - x) * t, z + (Z - z) * t)); }
  const cut = world.TL.filter(q => { const s = ((q[0] - x) * (X - x) + (q[1] - z) * (Z - z)) / L; return s > 0 && Math.abs((q[0] - x) * (Z - z) - (q[1] - z) * (X - x)) / L < q[2] * 3 && q[4] + q[2] * 9 > y + (Y - y) * s / L; }).length; return [+m.toFixed(1), cut]; })()""")
check("Feldberg: towers seen from the view point on the Hühnerberg", board[0] > 0 and board[1] == 0, board)  # metres above the ground, trees in the way
