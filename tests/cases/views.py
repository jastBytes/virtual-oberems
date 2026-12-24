# Pictures for looking at: tests/out/walk_*.jpg (every ~38 m of street, 15 views per sheet) and one view per season
import io
from PIL import Image

VIEW = """([cx, cz, h, lx, lz, lh]) => { P.x = cx; P.z = cz; P.y = H(cx, cz); dragT = 9; sim(.4); P.g.visible = false; $('ui').style.display = 'none'; $('msg').style.opacity = 0; cam.fov = 58; cam.updateProjectionMatrix();
  cam.position.set(cx, H(cx, cz) + h, cz); cam.lookAt(lx, H(lx, lz) + lh, lz); GU.uCam.value.copy(cam.position); world.forest.update(cam.position.x, cam.position.y, cam.position.z, 1); sky.position.copy(cam.position);
  world.near.forEach(q => q.m.visible = Math.hypot(q.x - cx, q.z - cz) - q.r < 170); R.shadowMap.needsUpdate = true; paint(); }"""


def shot(pg, *view):
    pg.evaluate(VIEW, list(view))
    return Image.open(io.BytesIO(pg.screenshot())).convert("RGB")


for season, name in enumerate(("winter", "spring", "summer", "autumn")):
    pg = page(960, 540, season=season, full=True)
    pg.click("#go"); pg.evaluate("tod=.55;quality(1)")
    shot(pg, -60, 40, 45, -20, -150, 0).save(OUT / f"season_{name}.jpg")
pg = page(640, 380, full=True)
pg.click("#go"); pg.evaluate("tod=.55")
stops = pg.evaluate("""(()=>{quality(1);const o=[];for(const r of ROADS){if(!r.n||r.k==='p')continue;const p=resample(r.p,4);let first=1;for(let i=3;i<p.length-6;i+=1){const [x,z]=p[i];if(Math.hypot(x+20,z+120)>560)continue;if(o.some(q=>Math.hypot(q[0]-x,q[1]-z)<38))continue;const q=p[Math.min(p.length-1,i+5)];o.push([x,z,q[0],q[1],r.n])}}return o})()""")
tiles = [shot(pg, x, z, 2.1, a, b, 3.2) for x, z, a, b, _ in stops]
for k in range(0, len(tiles), 15):
    sheet = Image.new("RGB", (1920, 1900))
    for i, t in enumerate(tiles[k:k + 15]):
        sheet.paste(t, (i % 3 * 640, i // 3 * 380))
    sheet.save(OUT / f"walk_{k // 15}.jpg", quality=85)
check("street walk", len(tiles) > 100, f"{len(tiles)} views")
