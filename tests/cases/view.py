# Pictures of one place: tests/out/view_desktop.jpg and view_phone.jpg. make view X=-203 Z=-1; without LX, LZ in all four directions
# Optional: LX, LZ = point to look at, EYE = metres above the ground, TOD = time of day 0..1, SEASON = 0 winter .. 3 autumn
import io, math, os
from PIL import Image

num = lambda k, d: float(os.environ.get(k) or d)
X, Z, EYE, TOD = num("X", -203), num("Z", -1), num("EYE", 1.75), num("TOD", .55)
season = int(os.environ["SEASON"]) if os.environ.get("SEASON") else None
aim = [(num("LX", X), num("LZ", Z))] if os.environ.get("LX") and os.environ.get("LZ") else [(X + dx, Z + dz) for dx, dz in ((0, -20), (20, 0), (0, 20), (-20, 0))]  # north, east, south, west
LOOK = """([x, z, eye, lx, lz]) => { P.x = x; P.z = z; P.y = surf(x, z); dragT = 9; sim(.4); P.g.visible = false; $('ui').style.display = $('msg').style.display = 'none'; const y = surf(x, z) + eye;
  cam.fov = 58; cam.updateProjectionMatrix(); cam.position.set(x, y, z); cam.lookAt(lx, surf(lx, lz) + 1.75, lz); GU.uCam.value.copy(cam.position); sky.position.copy(cam.position); world.forest.update(x, y, z, 1);
  world.near.forEach(q => q.m.visible = Math.hypot(q.x - x, q.z - z) - q.r < 170); light(); fades(9); for (let i = 0; i < 3; i++) { R.shadowMap.needsUpdate = true; paint(); } }"""

for name, w, h, phone in (("desktop", 960, 540, False), ("phone", 390, 780, True)):
    pg = page(w, h, phone=phone, season=season, full=True)
    if not pg.evaluate("([x, z]) => x > BX0 && x < BX1 && z > BZ0 && z < BZ1", [X, Z]):
        check("place is on the map", False, [X, Z])
        break
    pg.click("#go"); pg.evaluate(f"tod = {TOD}; quality(1)")
    tiles = []
    for lx, lz in aim:
        pg.evaluate(LOOK, [X, Z, EYE, lx, lz]); tiles.append(Image.open(io.BytesIO(pg.screenshot(scale="css", timeout=120000))).convert("RGB"))
    cols = min(len(tiles), 4 if phone else 2)
    sheet = Image.new("RGB", (w * cols, h * math.ceil(len(tiles) / cols)))
    for i, t in enumerate(tiles):
        sheet.paste(t, (i % cols * w, i // cols * h))
    sheet.save(OUT / f"view_{name}.jpg", quality=88)
    check(f"tests/out/view_{name}.jpg", True)
