# The recordings: all can be decoded, are used and sound where they should
import re
code = "".join((ROOT / "game" / f"{n}.js").read_text() for n in ("game", "ambient", "birds", "wild", "planes", "weather", "fire"))
check("nothing is synthesised", not re.search(r"createOscillator|createBuffer\(", code))
pg = page(400, 260)
E = pg.evaluate
pg.click("#go")
pg.wait_for_function("SOUND", timeout=30000)
R = E("""(async () => { const { T } = await SOUND.file, o = []; for (const k in T) for (let i = 0; i < T[k].length; i++) { const { b, len } = await SOUND.get(k, i), d = b.getChannelData(0); let s = 0, p = 0, bad = 0; for (const v of d) { s += v * v; p = Math.max(p, Math.abs(v)); bad += !Number.isFinite(v); }
  const at = t => { let s = 0; const a = Math.floor(t * b.sampleRate), n = Math.floor(.02 * b.sampleRate); for (let i = a; i < a + n; i++) s += d[i] * d[i + Math.round(len * b.sampleRate)]; let q = 0, r = 0; for (let i = a; i < a + n; i++) { q += d[i] ** 2; r += d[i + Math.round(len * b.sampleRate)] ** 2; } return s / Math.sqrt(q * r); };
  o.push({ k: k + i, name: k, sec: b.duration, len, db: 10 * Math.log10(s / d.length), p, bad, fit: len ? at(.1) : 1 }); } return o; })()""")
names = {r["name"] for r in R}
check("all recordings can be decoded", len(R) > 60 and all(r["sec"] > .3 and not r["bad"] for r in R), len(R))
check("none is silent or too loud", all(-32 < r["db"] < -14 and r["p"] < 1.2 for r in R), [(r["k"], round(r["db"]), round(r["p"], 2)) for r in R if not (-32 < r["db"] < -14 and r["p"] < 1.2)])
check("loops go on without a break", all(r["sec"] > r["len"] + .25 and r["fit"] > .9 for r in R if r["len"]), [(r["k"], round(r["fit"], 2)) for r in R if r["len"] and r["fit"] <= .9])
check("every recording is used", all(re.search(rf"\b{n}\b", code) for n in names), [n for n in names if not re.search(rf"\b{n}\b", code)])

# Driving: the own engine goes from one recording to the next, tractor and fire engine have their own, gravel beside the road
E("window.gains = () => Object.fromEntries([...Object.entries(ENG), ...Object.entries(ROLL)].map(([k, q]) => [k, q.g.gain.value]))")
def drive(js):
    E(js)
    for _ in range(9): E("sim(.1)"); pg.wait_for_timeout(60)
    return E("gains()")
g = drive("ride = VEH.find(v => v.t === 'van'); ride.v = 0; 0"); check("engine idles", g["idle"] > .1 and g["idle"] > g["high"] and not g["tractor"] > .01, g)
g = drive("ride = VEH.find(v => v.t === 'tractor'); 0"); check("tractor sounds like one", g["tractor"] > .06 and g["idle"] < .03, g)
g = drive("ride = VEH.find(v => v.t === 'truck'); 0"); check("tipper is a diesel", g["diesel"] > .05 and g["idle"] < .03, g)
g = drive("ride = LF10; 0"); check("fire engine is a diesel", g["diesel"] > .05 and g["tractor"] < .03, g)
E("ride = null; P.g.visible = true; for (const v of VEH) resetV(v)")
n = E("SOUND.log.hello || 0"); E("horn()"); check("on foot it is a hello", E("SOUND.log.hello") == n + 1); E("ride = VEH[0]; horn(); ride = null; P.g.visible = true"); check("in a car it is the horn", E("SOUND.log.horn") == 1)
E("thudT = -1; thud(8); thud(8); thud(8)"); check("a wall is one knock, not one per picture", E("SOUND.log.bump") == 1)

# Direction: what is on the right is louder in the right ear, and in the left one after turning round. Nothing else sounds meanwhile
E("""(() => { const s = AC.createChannelSplitter(2), p = SOUND.place(s), l = SOUND.loop('siren', p.n); l.g.gain.value = 1; window.EARS = [0, 1].map(i => { const a = AC.createAnalyser(); a.fftSize = 16384; s.connect(a, i); return a; }); window.PL = p;
  window.ears = () => EARS.map(a => { const b = new Float32Array(a.fftSize); a.getFloatTimeDomainData(b); return Math.round(100 * Math.log10(b.reduce((s, v) => s + v * v, 0) / b.length + 1e-12)) / 10; }); })()""")
def side(a):
    E(f"SOUND.ear(0, 100, 0, {a}); PL.at(-50, 100, 0); 0"); pg.wait_for_timeout(900); return E("ears()")
v = [side(0), side(3.1416)]; check("sounds come from where they are", v[0][1] > v[0][0] + 5 and v[1][0] > v[1][1] + 5 and min(map(max, v)) > -40, v)

# Without the recordings the game goes on, silently
E("""(() => { const f = window.fetch; window.fetch = (u, ...q) => String(u).includes('sounds.bin') ? Promise.reject(new Error('gone')) : f(u, ...q); window.LOST = makeSound(AC); LOST.loop('wind', MIX); LOST.play('horn', MIX); window.fetch = f; })()""")
check("no recordings, no error", E("(async () => { await sim(.2); return !paused && playing; })()"))

# Weak devices: the economy mode starts the sound too, with the plain direction
li = page(320, 200, phone=True, lite=True); li.tap("#go"); li.wait_for_function("SOUND", timeout=30000)
li.evaluate("sim(.3)"); check("economy mode has sound", li.evaluate("AC && AMB && CARS.length === 3 && SOUND.place(MIX).n.panningModel === 'equalpower'"))
