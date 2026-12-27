# Pictures of README.md: tests/out/readme_*.jpg. Look at them, then copy them to docs/images without the prefix
import io
from PIL import Image

LOOK = """([x, y, z, lx, ly, lz, fov]) => { P.g.visible = false; $('ui').style.display = $('msg').style.display = 'none'; MARKS.forEach(m => m.g.visible = false); STAMPS.forEach(s => s.r.visible = false); cam.fov = fov || 58; cam.updateProjectionMatrix();
  cam.position.set(x, y, z); cam.lookAt(lx, ly, lz); GU.uCam.value.copy(cam.position); sky.position.copy(cam.position); world.forest.update(x, y, z, 1); world.near.forEach(q => q.m.visible = Math.hypot(q.x - x, q.z - z) - q.r < 170); light(); }"""
DRAW = "fades(9); for (let i = 0; i < 10; i++) { R.shadowMap.needsUpdate = true; paint(); }"  # things that are fading in are finished first


def save(pg, name):
    pg.evaluate(DRAW)
    Image.open(io.BytesIO(pg.screenshot(timeout=120000))).convert("RGB").save(OUT / f"readme_{name}.jpg", quality=86)


def look(pg, name, x, z, h, lx, lz, lh, fov=58, before=""):
    """Eye h metres above the ground at x, z, looking at the point lh metres above the ground at lx, lz"""
    pg.evaluate(f"[P.x, P.z] = [{x}, {z}]; P.y = surf(P.x, P.z); {before}; sim(.4)")
    y, ly = pg.evaluate(f"[surf({x}, {z}) + {h}, surf({lx}, {lz}) + {lh}]")
    pg.evaluate(LOOK, [x, y, z, lx, ly, lz, fov])
    save(pg, name)


pg = page(1200, 640, season=0, full=True); pg.evaluate("quality(2)")
title = pg.context.new_page(); title.set_viewport_size({"width": 1280, "height": 720}); title.add_init_script("window.__hold = 1;"); title.goto(pg.url)
title.wait_for_function("!document.getElementById('go').disabled && PHOTO.ok", timeout=180000); title.evaluate("quality(2); for (let i = 0; i < 9; i++) step(1 / 30)"); save(title, "title"); title.close()
pg.click("#go"); pg.evaluate("tod = .5")
look(pg, "main_street", -203, -1, 1.75, -196, -7, 2.4, 60)
look(pg, "winter", -60, 40, 45, -20, -150, 0)
look(pg, "house", *pg.evaluate("(() => { const s = STAMPS.find(s => /Deutsches Haus/.test(s.n)), x = -292 - s.x, z = 8 - s.z, l = Math.hypot(x, z); return [s.x - x / l * 11, s.z - z / l * 11]; })()"), 2.4, -296, 8, 3, 60, "tod = .56")
# the player stands aside, sheep run away from people
pg.evaluate("SHEEP.slice(0, 4).forEach((s, i) => Object.assign(s, { x: PEN[0] - 60 + [0, 1.9, 3.4, -1.7][i], z: PEN[1] + 40 + [0, -1.5, .8, -2.6][i], a: [1.2, -.9, 2.4, .4][i], v: 0 }))")
look(pg, "sheep", *pg.evaluate("[PEN[0] - 58.6, PEN[1] + 44.2]"), 1.15, *pg.evaluate("[PEN[0] - 59, PEN[1] + 39]"), .6, 50, "P.x += 14; P.z += 14")
look(pg, "night", -8.7, -173.5, 1.5, -10, -153, 3, 62, "tod = .8; GU.uWet.value = 1; NPC[0].i = main.reduce((b, p, i) => Math.hypot(p[0] + 10, p[1] + 150) < Math.hypot(main[b][0] + 10, main[b][1] + 150) ? i : b, 0); NPC[0].d = -1")
pg.evaluate("""ride = GL; tod = .55; GU.uWet.value = 0; Object.assign(GL, { x: -250, z: 330, a: 2.6, v: 25, p: 0, b: .25, air: 1, w: 0, y: H(-250, 330) + 120 }); yaw = 2.75; pitch = .24; camMode = 0; dragT = 9; sim(.3); MARKS.forEach(m => m.g.visible = false)""")
save(pg, "glider")
pg = page(1200, 640, season=3, full=True); pg.evaluate("quality(2)"); pg.click("#go"); pg.evaluate("tod = .55")
look(pg, "autumn", -60, 40, 45, -20, -150, 0)
pg = page(390, 780, phone=True, season=0, full=True); pg.evaluate("quality(2)"); pg.click("#go"); pg.evaluate("tod = .5; sim(8); hud(1)"); save(pg, "phone")
