# Pictures of everybody for looking at: tests/out/people_body.jpg, people_face.jpg, people_walk.jpg. make people-look, WHO="0 6" only shows these
import io, os
from PIL import Image

pg = page(300, 480, full=True)
pg.click("#go"); pg.evaluate("tod = .55; quality(1)")
who = [int(i) for i in os.environ.get("WHO", "").split()] or range(pg.evaluate("RM.P.h.who.length")); n = len(who)
pg.evaluate("""() => { P.x = -203; P.z = -1; dragT = 9; sim(.4); P.g.visible = false; FOLK.forEach(f => f.g.visible = false); window.floor_ = new THREE.Mesh(new THREE.CircleGeometry(30, 32).rotateX(-Math.PI / 2), LMat({ color: 0x77756e })); floor_.position.set(P.x, surf(P.x, P.z), P.z); floor_.receiveShadow = true; scene.add(floor_); $('ui').style.display = $('msg').style.display = 'none';
  window.portrait = async (i, a, speed, dist, top, fov) => { await RM.man(i); if (window.shown) scene.remove(shown); const g = window.shown = realPerson(i), y = surf(P.x, P.z), v = new THREE.Vector3(); g.position.set(P.x, y, P.z); g.rotation.y = Math.PI; for (let k = 0; k < 40; k++) g.walk(speed, .021); scene.add(g); g.updateMatrixWorld(true);
    g.children[0].skeleton.bones.find(b => b.name === 'Bip01_Head').getWorldPosition(v); const h = top ? v.y + .06 : y + .92, X = top ? v.x : P.x, Z = top ? v.z : P.z;
    cam.fov = fov; cam.updateProjectionMatrix(); cam.position.set(X + Math.sin(Math.PI + a) * dist, h, Z + Math.cos(Math.PI + a) * dist); cam.lookAt(X, h, Z); GU.uCam.value.copy(cam.position); sky.position.copy(cam.position); light(); scene.children.forEach(o => { if (!o.isLight && o !== sky && o !== sun.target) o.visible = o === g || o === floor_; }); /* the village would only cost time */ for (let k = 0; k < 3; k++) { SH.stale = true; R.shadowMap.needsUpdate = true; paint(); } }; }""")
for name, views in (("body", ((.35, 0, 3.6, 0, 32), (2.8, 0, 3.6, 0, 32))), ("face", ((.45, 0, .8, 1, 32), (1.5, 0, .8, 1, 32))), ("walk", ((.9, 1.3, 3.6, 0, 32), (.9, 5, 3.6, 0, 32)))):
    sheet = Image.new("RGB", (300 * n, 480 * len(views)))
    for j, v in enumerate(views):
        for i, w in enumerate(who):
            pg.evaluate("a => portrait(...a)", [w, *v]); sheet.paste(Image.open(io.BytesIO(pg.screenshot(scale="css", timeout=120000))).convert("RGB"), (i * 300, j * 480))
    sheet.save(OUT / f"people_{name}.jpg", quality=90)
    check(f"tests/out/people_{name}.jpg", True)
