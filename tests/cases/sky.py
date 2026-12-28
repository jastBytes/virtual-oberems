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
E("WX.pick(true, false); sim(.1); tod = .5; sim(6)"); check("picked fog burns off too", E("!WX.fog && GU.uFogA.value === 0 && $('selW').value === 'klar'")); E("WX.pick(true, false); sim(6)"); check("fog picked at noon stays", E("WX.fog && GU.uFogA.value === 1"))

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

# Real weather: a made-up answer of the service. The valley and the Feldberg, which is in the clouds, must not be mixed up
E("""window.WR = (o = {}, h = {}) => { const now = Date.now(), iso = t => new Date(t).toISOString(); return WX.read({ weather: { timestamp: iso(now - 6e5), temperature: 6, precipitation_10: 0, precipitation_30: 0, cloud_cover: 100, condition: 'fog', ...o }, sources: [] },
  { sources: [{ id: 1, height: 380 }, { id: 2, height: 822 }], weather: Array.from({ length: 52 }, (_, i) => ({ timestamp: iso(now + (i - 48) * 36e5), source_id: i < 48 ? 2 : 1, temperature: 6, precipitation: 0, visibility: i < 48 ? 200 : 9000, cloud_cover: 20, wind_speed: 15, ...h })) }, now); }""")
check("fog on the Feldberg is no fog in the valley", E("(r => r && !r.fog && !r.rain && !r.snow && r.cloud === .2)(WR())"), E("WR()"))
check("real weather: fog, rain, thunderstorm, snow", E("WR({}, { visibility: 300 }).fog && WR({ precipitation_10: .3 }).rain && WR({ condition: 'thunderstorm' }).storm && (r => r.flakes && r.snow && !r.rain)(WR({ precipitation_10: .3, temperature: -1 }))"))
check("snow stays in the frost and melts", E("(r => r.snow && !r.flakes)(WR({ temperature: -2 }, { temperature: -2, precipitation: .2 })) && !WR({}, { temperature: 5, precipitation: .2 }).snow"))
check("the answer of the weather service has the wind direction", E("WR({}, { wind_direction: 80 }).dir") == 80)
check("no use for old or broken answers", E("[WX.read({}, {}, Date.now()), WX.read(null, null, 0), WR({ timestamp: '2020-01-01T00:00:00Z' }), WR({ temperature: null })].every(r => r === null)"))
E("WX.pick(false, false); setWx(''); WX.set(null); sim(.1)"); check("without an answer the weather is invented", E("WX.auto && !rain && !snow && WX.text() === 'erfunden'"), E("WX.text()"))
pg = page(640, 380); E = pg.evaluate; pg.click("#go")
E("window.RW = o => ({ t: Date.now(), T: 3.2, storm: false, rain: false, flakes: false, snow: false, fog: false, cloud: 0, wind: 10, ...o }); live = false; tod = .5; setWx(''); WX.set(RW({ rain: true, cloud: 1 })); sim(.2)")
check("real rain is there at once", E("rain && drops.visible && GU.uRain.value > .9 && WX.dull === 1 && $('selW').value === '' && $('wNow').textContent.startsWith('Regen, 3 °C')"), E("$('wNow').textContent"))
E("WX.set(RW({ cloud: 1 })); sim(8)"); check("grey and dry after the rain", E("!rain && GU.uRain.value === 0 && WX.dull === 1"))
E("WX.set(RW({ snow: true })); sim(22)"); check("snow lies under a clear sky", E("snow && !flakes.visible && world.uSnow.value === 1 && WX.dull === 0"))
E("setWx('klar'); sim(.2)"); check("the choice in the menu wins", E("!snow && world.uSnow.value === 0 && $('wNow').textContent === ''")); E("setWx(''); sim(.2)"); check("and the real weather comes back", E("snow && world.uSnow.value === 1"))
E("WX.set(RW({ snow: true, t: Date.now() - 4 * 36e5 })); sim(.2)"); check("four hours later it counts no more", E("!snow && WX.text() === 'erfunden'"))

# Airliners: direction of operation by the wind, quiet nights, sound from behind, and they really are in the picture
E("WX.pick(false, false); WX.set(null); sim(.1)")
two = E("Array.from({ length: 1000 }, (_, d) => WX.runway(20000 + d)).filter(v => v === 25).length"); check("without wind data two days in three to the west", 580 < two < 760, two)
E("WX.auto = true; window.RD = (dir, wind) => { WX.set(RW({ dir, wind })); return WX.runway(); }")
check("wind sets the direction", E("[RD(250, 30), RD(70, 30), RD(70, 8), RD(160, 40), RD(undefined, 30) === (WX.set(null), WX.runway())]") == [25, 7, 25, 25, True])
E("""WX.pick(false, false); window.PS = o => ({ x: 0, y: H(0, 0) + 2, z: 0, yaw: 0, hour: 12, night: 0, hide: 0, shut: 0, ...o }); window.HOURS = (n, hour) => { const seen = [], bad = [], old = PLANES.start; PLANES.start = (...a) => { const p = old(...a); if (p) seen.push({ ...p }); return p; };
  for (let i = 0; i < n * 7200; i++) { PLANES.update(.5, PS({ hour })); for (const p of PLANES.L) if (p.on) { if (![p.x, p.y, p.z].every(Number.isFinite) || p.y < 1500) bad.push(p.kind + p.y); } } PLANES.start = old; return { bad, seen }; }; PLANES.L.forEach(p => p.on = 0)""")
r = E("(({ bad, seen }) => ({ bad: bad.length, low: seen.filter(p => p.kind !== 'high').length, high: seen.filter(p => p.kind === 'high').length, kinds: new Set(seen.map(p => p.kind)).size, dir: seen.every(p => { const e = Math.sin(p.a), n = -Math.cos(p.a); return p.kind === 'arrival' ? e * (p.west ? 1 : -1) > .85 : p.kind === 'high' || n > .7 && e < 0; }) }))(HOURS(10, 12))")
check("airliners by day", r["bad"] == 0 and 150 < r["low"] < 260 and r["high"] > 60 and r["kinds"] == 3 and r["dir"], r)
check("no arrivals and departures from 23 to 5 o'clock", E("[23.2, 2, 4.9].every(h => HOURS(2, h).seen.every(p => p.kind === 'high')) && HOURS(1, 5.1).seen.some(p => p.kind !== 'high')"))
lag = E("(() => { PLANES.L.forEach(p => p.on = 0); const p = PLANES.start('departure'), s = PS(); p.t = p.R / p.v; PLANES.pos(p, p.t, p); const h = PLANES.heard(p, s), back = (p.x - h.x) * Math.sin(p.a) + (p.z - h.z) * Math.cos(p.a); return [back, h.d / 343 * p.v, Math.hypot(h.x - s.x, h.y - s.y, h.z - s.z) - h.d]; })()")
check("sound comes late, from behind", lag[0] > 700 and abs(lag[0] - lag[1]) < 5 and abs(lag[2]) < 5, lag)
E("""window.PIC = (kind, t, hide) => { PLANES.L.forEach(p => p.on = 0); const s = PS(), p = PLANES.start(kind); p.ox = Math.cos(p.a) * 600; p.oz = -Math.sin(p.a) * 600; p.size = 37; if (kind === 'high') p.trail = 9000; p.t = p.R / p.v; tod = t; light(); s.night = NIGHT_; s.hide = hide; PLANES.update(1e-3, s);
  cam.fov = 40; cam.updateProjectionMatrix(); cam.position.set(s.x, s.y + 60, s.z); cam.lookAt(p.x, p.y, p.z); GU.uCam.value.copy(cam.position); sky.position.copy(cam.position); PLANES.uHide.value = hide; const O = [PLANES.body, PLANES.lights, PLANES.trail], on = O.map(o => o.visible), gl = R.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight;
  const get = () => { paint(); const b = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, b); return b; }, a = get(); O.forEach(o => o.visible = false); const b = get(); O.forEach((o, i) => o.visible = on[i]); let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 24) n++; return n; };
  { const t = new THREE.DataTexture(new Uint8Array(4), 1, 1); t.needsUpdate = true; for (const o of [PLANES.body, PLANES.lights, PLANES.trail]) o.material.uniforms.uSk = { value: t }; }""")  # without clouds, they could stand in front
n = E("[PIC('arrival', .5, 0), PIC('departure', .5, 0), PIC('high', .5, 0), PIC('arrival', .95, 0), PIC('arrival', .5, 1)]")
check("airliners are in the picture, by day and night, but not above a grey sky", all(v > 8 for v in n[:3]) and n[3] > 2 and n[4] == 0, n)
E("PLANES.L.forEach(p => p.on = 0); { const p = PLANES.start('departure'); p.ox = p.oz = 0; p.t = p.R / p.v + 8; } PLANES.update(.01, PS())")
check("airliner is heard", E("PLANES.voices().filter(v => v.of).length === 1"))
