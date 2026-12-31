# Fireworks on New Year's Eve: only then, most at midnight, seen, lit softly, heard late. Pictures: tests/out/fireworks_*.jpg
import io
from PIL import Image, ImageChops

pg = page(640, 400, season=0); E = pg.evaluate; pg.click("#go"); pg.wait_for_function("SOUND", timeout=30000)
r = E("""(() => { const f = (iso, h) => FW.rate(Date.parse(iso), h); return { noon: f('2026-12-31T11:00:00Z', 12), eve: f('2026-12-31T21:30:00Z', 22.5), mid: f('2026-12-31T23:05:00Z', .08), one: f('2027-01-01T00:00:00Z', 1), two: f('2027-01-01T01:00:00Z', 2), next: f('2027-01-01T22:30:00Z', 23.5), june: f('2027-06-30T22:05:00Z', .08) }; })()""")
check("only on New Year's Eve, most at midnight", r["noon"] == r["two"] == r["next"] == r["june"] == 0 and .2 < r["eve"] < .5 and r["mid"] > 3 and 0 < r["one"] < 1, r)
E("live = false; WX.pick(false, false); FW.on = false; t0 = Date.parse('2026-12-31T20:00:00Z'); tod0 = 21 / 24; tod = 1 - .5 / 86400; sim(.4)")
check("still the old year", E("BUSD(simMs()).getUTCDate()") == 31)
E("sim(1)"); check("a clock set by hand goes on to the next day at midnight", E("tod < .001 && BUSD(simMs()).getUTCDate() === 1 && BUSD(simMs()).getUTCMonth() === 0"), E("tod"))
check("switched off: none", E("!FW.log.length && !FW.flying"))
E("window.VAL = []; window.SAID = 0; let old = ''; FW.on = true; sim(20, () => { VAL.push(FW.light); const t = $('msg').textContent; if (t !== old && t.includes('Feuerwerk')) SAID++; old = t; }); FW.on = false")
L = E("FW.log"); check("many rockets at midnight", 50 < len(L) < 140, len(L))
check("one hint to look up", E("SAID") == 1, E("SAID"))
check("from streets of the village, not beside the player", E("FW.log.every(q => inVill(q.x, q.z) && Math.hypot(q.x - P.x, q.z - P.z) > 25 && q.Y > surf(q.x, q.z) + 30 && Number.isFinite(q.X + q.Y + q.Z))"))
rises = E("VAL.flatMap((v, i) => i && v > VAL[i - 1] + .02 && !(i > 1 && VAL[i - 1] > VAL[i - 2] + .02) ? [i / 30] : [])")
check("never more than three flashes a second", rises and all(sum(t <= q < t + 1 for q in rises) <= 3 for t in rises), len(rises))
check("whoever looks up sees them in any direction", min(E("[0, 1.6, 1.6, 1.6].map(a => { yaw += a; pitch = -.2; dragT = 99; sim(1); let n = 0; for (let i = 0; i < 60; i++) { FW.launch(); const q = FW.log[FW.log.length - 1]; n += FW.seen(q.X, q.Y, q.Z); } return n; })")) >= 12)
check("whistle, bang and crackle", E("['rocket', 'burst', 'crackle'].every(k => SOUND.log[k] > 0)"), E("['rocket', 'burst', 'crackle'].map(k => SOUND.log[k])"))
E("sim(9)"); check("all gone after the last one", E("!FW.flying && FW.light === 0"))
E("SOUND.log.burst = 0; FW.launch([camP.x + 340, camP.z], 0); window.Q = FW.log[FW.log.length - 1]; sim(Q.rise + .8)"); check("the bang waits for the sound", E("SOUND.log.burst") == 0); E("sim(.6)"); check("bang after a second for 343 m", E("SOUND.log.burst") == 1)
E("sim(5)"); pg.emulate_media(reduced_motion="reduce"); E("window.VAL = []; FW.launch([camP.x + 60, camP.z], 3); sim(5, () => VAL.push(FW.light))"); check("reduced motion: no light on the ground", E("VAL.every(v => v === 0)"))

# It can be seen: the same picture with and without, each kind on desktop and phone
AIM = """k => { WX.pick(false, false); live = false; t0 = Date.parse('2026-12-31T20:00:00Z'); tod0 = 21 / 24; tod = 1.01; sim(1); $('ui').style.display = $('msg').style.display = 'none'; const a = yaw, s = Math.sin(a), c = Math.cos(a); pitch = -.3; dragT = 99;
  if (k !== null) for (let i = 0; i < (k < 0 ? 9 : 1); i++) { FW.launch([P.x + s * (k < 0 ? 90 + i * 25 : 95) + c * (k < 0 ? (i * 37 % 100 - 50) : 0), P.z + c * (k < 0 ? 90 + i * 25 : 95) - s * (k < 0 ? (i * 37 % 100 - 50) : 0)], k < 0 ? i % 4 : k); if (k < 0) sim(.25); }
  sim(k < 0 ? 1.1 : FW.log[FW.log.length - 1].rise + .55); for (let i = 0; i < 4; i++) draw(); }"""
for name, w, h, phone in (("desktop", 640, 400, False), ("phone", 260, 480, True)):
    q = page(w, h, phone=phone, season=0, full=True); q.click("#go"); q.evaluate("quality(1)")
    shot = lambda k: (q.evaluate(AIM, k), Image.open(io.BytesIO(q.screenshot(scale="css", timeout=120000))).convert("RGB"))[1]
    q.evaluate("FW.log.push({ rise: 1 })"); tiles = [shot(k) for k in (None, 0, 1, 2, 3, -1)]
    for k in range(4):
        n = sum(1 for v in ImageChops.difference(tiles[0], tiles[k + 1]).convert("L").getdata() if v > 60)
        check(f"{name}: kind {k} is seen", n > 60, n); q.evaluate("sim(5)")
    sheet = Image.new("RGB", (w * 3, h * 2))
    for i, t in enumerate(tiles): sheet.paste(t, (i % 3 * w, i // 3 * h))
    sheet.save(OUT / f"fireworks_{name}.jpg", quality=90)
