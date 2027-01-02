# How cars behave in bends: grip, drift, weather, lean. They are held in one place on a flat piece of road (flat), only speed and heading run on
pg = page(480, 300)
pg.evaluate("""() => { playing = true; window.flat = [1e9]; for (const r of ROADS) if (r.k !== 'p') for (const p of resample(r.p, 4)) { const a = [...Array(8).keys()].map(i => surf(p[0] + Math.sin(i * .785) * 2, p[1] + Math.cos(i * .785) * 2)), d = Math.max(...a) - Math.min(...a); if (d < flat[0] && !collide({ x: p[0], z: p[1] }, 4) && ![...VEH, ...NPC].some(n => Math.hypot(n.x - p[0], n.z - p[1]) < 15)) flat = [d, ...p]; }
  // parts = [seconds, throttle, steering, space bar]; gives for each part the speed, angle of the drift in degrees (most, at the end), turned by, and the most sideways pull
  window.test = (k, v0, parts, dt = 1 / 60) => { const big = k === 'fire' || k === 'truck' || k === 'tractor' || k === 'van', c = { t: big ? k : 'car', k: big ? undefined : k, ...(k === 'fire' ? { max: 28, acc: 6 } : k === 'tractor' ? { max: 14, acc: 5 } : evOf(...CARV[k], 0)), v: v0, st: 0, a: 0 }, o = [];
    for (const [s, th, st, b] of parts) { let m = 0, a = c.a, g = 0; for (let t = 0; t < s - 1e-6; t += dt) { [, c.x, c.z] = flat; const a0 = c.a; drive(c, th, st, b, dt); m = Math.max(m, Math.abs(c.sl)); g = Math.max(g, Math.abs(c.a - a0) / dt * c.v); } o.push({ v: Math.hypot(c.v, c.s), most: m * 57.3, sl: c.sl * 57.3, a: (a - c.a) * 57.3, g, lean: c.lt }); } return o; }; }""")
T = lambda *a: pg.evaluate("a => test(...a)", list(a))
CARS = ["hatch", "estate", "hybrid", "sport", "suv", "van", "truck", "fire", "tractor"]
DRIFT = [[.8, 1, 1, 1], [1.5, 1, 1, 0], [1.2, 1, 0, 0]]  # pull the hand brake in the bend, keep it up with throttle, let go of the steering

r = {k: T(k, 14, [[1.5, .6, 1, 0], [1, -1, 1, 0]]) for k in CARS}
check("dry road, no hand brake: no car slides", all(p["most"] < 6 for q in r.values() for p in q), {k: [round(p["most"], 1) for p in q] for k, q in r.items()})
check("right is right, and the body leans out of the bend", all(q[0]["a"] > 30 and q[0]["lean"] <= 0 for q in r.values()) and r["hatch"][0]["lean"] < -.02, {k: round(q[0]["a"]) for k, q in r.items()})
r = {k: T(k, 15, DRIFT) for k in CARS}
info = {k: [[round(p[n]) for n in ("most", "sl", "v", "a")] for p in q] for k, q in r.items()}
check("hand brake: cars drift, and the throttle holds it", all(r[k][0]["most"] > 20 and 15 < r[k][1]["sl"] < 60 and r[k][1]["v"] > 5 for k in ("hatch", "estate", "hybrid", "sport")), info)
check("letting go of the steering ends the drift", all(abs(q[2]["sl"]) < 3 for q in r.values()))
check("truck, fire engine and tractor do not drift", all(r[k][i]["most"] < 12 for k in ("truck", "fire", "tractor") for i in (0, 1)))
q = T("hatch", 15, [[.8, 1, -1, 1], [1.5, 1, -1, 0]])
check("a drift to the left is the same", abs(q[1]["sl"] + r["hatch"][1]["sl"]) < 1 and abs(q[1]["a"] + r["hatch"][1]["a"]) < 2, q)
q = [T("hatch", 15, DRIFT[:2], d)[1] for d in (1 / 120, 1 / 20)]
check("a drift does not depend on the frame rate", abs(q[0]["sl"] - q[1]["sl"]) < 6 and abs(q[0]["v"] - q[1]["v"]) < 1.5, q)
q = T("hatch", 15, [[3, 0, 0, 1]])[0]
check("space bar straight ahead: stops, straight", q["v"] == 0 and q["a"] == 0 and q["most"] == 0, q)
q = T("hatch", 0, [[1.5, -1, 0, 0], [1.5, -1, 1, 0]])[1]
check("backwards: no drift, steers the other way round", q["most"] == 0 and q["a"] < -20 and 3 < q["v"] < 9, q)
WX = {"dry": "", "wet": "GU.uWet.value = 1", "snow": "snow = true"}
stop, bend = {}, {}
for w, js in WX.items():
    pg.evaluate("GU.uWet.value = 0; snow = false; " + js)
    stop[w] = 15 - T("hatch", 15, [[.5, -1, 0, 0]])[0]["v"]
    bend[w] = T("hatch", 12, [[2, 1, 1, 0]])[0]
check("rain and snow: longer way to stop, and in snow the throttle alone breaks the tail loose", stop["dry"] > stop["wet"] * 1.15 > stop["snow"] * 1.5 and bend["snow"]["most"] > 10 > bend["dry"]["most"], [stop, bend])
pg.evaluate("snow = false; GU.uWet.value = 0")
# In the game: the picture follows, and a car that is left behind stands still and level
q = pg.evaluate("""() => { const v = VEH[0]; ride = v; P.g.visible = false; camMode = 0; [, v.x, v.z] = flat; v.v = 13; dragT = -1; key.KeyW = key.KeyD = key.Space = 1; let m = 0, lean = 0, bad = 0; for (let i = 0; i < 40; i++) { step(1 / 60); m = Math.max(m, v.sl); lean = Math.min(lean, v.lean); if (![v.x, v.y, v.z, v.a, v.s, v.g.rotation.x, v.g.rotation.z, yaw].every(Number.isFinite)) bad++; }
  key.KeyW = key.KeyD = key.Space = 0; ride = null; sim(3); const o = [m, lean, bad, v.v, v.s, v.lean, v.nod]; resetV(v); return o; }""")
check("drift in the game, and nothing of it is left afterwards", q[0] > .15 and q[1] < -.01 and not q[2] and all(abs(x) < 1e-3 for x in q[3:]), q)
# Marks and puffs: made while sliding, lie on the road behind the wheels, and go by themselves
q = pg.evaluate("""() => { const v = VEH[4 + 0]; ride = v; P.g.visible = false; [, v.x, v.z] = flat; v.a = 0; v.v = 12; v.y = surf(v.x, v.z); const n = () => [SKID.made, SKID.blown], o = { start: n() }; sim(.5); o.rolls = n(); [, v.x, v.z] = flat; v.v = 13; key.KeyW = key.KeyD = key.Space = 1; sim(1); key.KeyW = key.KeyD = key.Space = 0; o.slides = n(); draw(); o.seen = [SKID.marks.visible, SKID.puffs.visible];
  const A = SKID.marks.geometry.attributes.position; let off = 0, far = 0; for (let i = 0; i < SKID.made * 4; i++) { off = Math.max(off, Math.abs(A.getY(i) - surf(A.getX(i), A.getZ(i)))); far = Math.max(far, Math.hypot(A.getX(i) - v.x, A.getZ(i) - v.z)); } o.off = off; o.far = far; ride = null; resetV(v); sim(2); o.later = [SKID.marks.visible, SKID.puffs.visible]; sim(45); o.end = [SKID.marks.visible, SKID.puffs.visible]; return o; }""")
check("sliding leaves marks on the road and smoke, rolling does not", q["rolls"][0] == q["start"][0] and q["slides"][0] - q["rolls"][0] > 12 and q["slides"][1] > q["rolls"][1] + 6 and q["seen"] == [True, True] and q["off"] < .03 and q["far"] < 25, q)
check("smoke goes first, the marks later", q["later"] == [True, False] and q["end"] == [False, False], q)
# The edge of the map: on foot, in a car and in the glider the way out ends softly, the way back is free at once
q = pg.evaluate("""() => { const o = { foot: [], car: [], glide: [] }, D = [[1, 0], [-1, 0], [0, 1], [0, -1]], K = () => { key.KeyW = key.ShiftLeft = 0; }, start = (a, b, m) => [a ? a > 0 ? BX1 - m : BX0 + m : -300, b ? b > 0 ? BZ1 - m : BZ0 + m : -500]; window.collide0 = collide; collide = () => false; /* only the edge counts here, no tree */
  for (const [a, b] of D) { const A = Math.atan2(a, b);
    ride = null; [P.x, P.z] = start(a, b, 45); yaw = P.a = A; dragT = 99; P.y = surf(P.x, P.z); key.KeyW = key.ShiftLeft = 1; let px = P.x, pz = P.z, v = 0, jerk = 0; sim(12, () => { const q = Math.hypot(P.x - px, P.z - pz) * 30; if (v) jerk = Math.max(jerk, v - q); v = q; px = P.x; pz = P.z; }); const e = edgeIn(P.x, P.z); yaw = P.a = A + Math.PI; sim(2); K(); o.foot.push([e, jerk, edgeIn(P.x, P.z) - e]);
    const c = VEH[0]; ride = c; [c.x, c.z] = start(a, b, 130); c.a = A; c.v = 30; c.s = 0; c.y = surf(c.x, c.z); key.KeyW = 1; v = 0; jerk = 0; sim(14, () => { if (v) jerk = Math.max(jerk, v - c.v); v = c.v; }); const f = edgeIn(c.x, c.z), w = c.v; key.KeyW = 0; key.KeyS = 1; sim(4); key.KeyS = 0; o.car.push([f, jerk, w, edgeIn(c.x, c.z) - f]); ride = null; resetV(c);
    const g = VEH.find(v => v.t === 'glider'); ride = g; [g.x, g.z] = start(a, b, 420); g.a = A; g.v = 30; g.air = 1; g.w = 0; g.y = H(g.x, g.z) + 350; let m = 1e9, spin = 0, la = g.a; sim(40, () => { m = Math.min(m, edgeIn(g.x, g.z)); spin = Math.max(spin, Math.abs(Math.atan2(Math.sin(g.a - la), Math.cos(g.a - la))) * 30); la = g.a; }); o.glide.push([m, spin, Math.sin(g.a) * a + Math.cos(g.a) * b]); ride = null; resetV(g); }
  collide = collide0; return o; }""")
check("edge of the map: on foot", all(11.9 < e < 14 and j < 1 and back > 5 for e, j, back in q["foot"]), q["foot"])
check("edge of the map: a fast car stops in time, without a jolt", all(23.9 < e < 27 and j < 1.2 and abs(v) < .6 and back > 5 for e, j, v, back in q["car"]), q["car"])
check("edge of the map: the glider turns back in a wide curve", all(m > 40 and s < 1.2 for m, s, _ in q["glide"]), q["glide"])
