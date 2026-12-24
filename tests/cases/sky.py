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
