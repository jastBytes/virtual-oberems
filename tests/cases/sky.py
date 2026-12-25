# Sun, moon, planets and stars against PyEphem (pip install ephem)
import ephem, math

pg = page(640, 380)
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
