# The glider: hands, rudders, wheel and instruments follow the flight. Pictures on the ground, in the air and from the seat: tests/out/glider_*.jpg
import io
from PIL import Image

VIEW = """([x, y, z, lx, ly, lz, fov]) => { const v = new THREE.Vector3(), w = new THREE.Vector3(), put = () => { GL.g.updateMatrixWorld(true); camP.copy(v.set(x, y, z).applyMatrix4(GL.g.matrixWorld)); look.copy(w.set(lx, ly, lz).applyMatrix4(GL.g.matrixWorld)); }; shot = put; shot.air = true; sim(.1); cam.fov = fov; cam.updateProjectionMatrix(); light(); fades(9); for (let i = 0; i < 2; i++) { R.shadowMap.needsUpdate = true; paint(); } shot = null; }"""
FLY = "ride = GL; GL.g.visible = true; Object.assign(GL, { x: -250, z: 330, a: 2.6, v: 27, p: .02, b: 0, air: 1, w: 0, y: H(-250, 330) + 120 }); camMode = 0; dragT = -1;"


def save(pg, name):
    Image.open(io.BytesIO(pg.screenshot(scale="css", timeout=120000))).convert("RGB").save(OUT / f"glider_{name}.jpg", quality=88)


for dev, w, h, phone in (("", 1000, 600, False), ("phone_", 390, 780, True)):
    pg = page(w, h, phone=phone, season=2, full=True); pg.click("#go"); pg.evaluate("tod = .5; quality(1); $('ui').style.display = $('msg').style.display = 'none'; MARKS.forEach(m => m.g.visible = false); P.x = GL.x + 6; P.z = GL.z + 6; sim(.5)")
    pg.wait_for_function("sim(.1), !GL.g.lv")
    for n, v in (("ground", (5, 1.9, 6, 0, .6, .6, 50)), ("nose", (1.7, 1.5, 3.6, 0, .6, 1.5, 50)), ("tail", (-3.2, 1.9, -7, 0, .9, -2.5, 50))) if not phone else (("ground", (5, 1.9, 6, 0, .6, .6, 50)),):
        pg.evaluate(VIEW, v); save(pg, dev + n)
    pg.evaluate(FLY + "sim(.2)")
    for n, v in (("air", (6, 3.5, 8, 0, .6, 0, 50)), ("below", (-5, -4, 5, 0, .6, 0, 55)), ("pilot", (1.5, 1.5, 2.6, 0, .7, 1.3, 50))) if not phone else ():
        pg.evaluate(VIEW, v); save(pg, dev + n)
    pg.evaluate(FLY + "camMode = 2; sim(.5); hudT = 0; hud(1); sim(.2)"); pg.evaluate("sim(.5); for (let i = 0; i < 3; i++) { R.shadowMap.needsUpdate = true; paint(); }"); save(pg, dev + "seat")
    pg.evaluate("dragT = 9; pitch = .75; sim(.1); paint(); paint()"); save(pg, dev + "panel")
    if not phone: pg.evaluate("dragT = 9; pitch = .6; yaw = GL.a + 1.1; sim(.1); paint(); paint()"); save(pg, "side")
    if not phone:
        pg.evaluate("quality(0); dragT = -1; sim(3)"); up = pg.evaluate("[GL.g.gear.visible, GL.g.down, Math.max(...GL.g.pilot.miss), GL.g.pilot.visible, GL.up < 0, GL.g.pilot.head.scale.x < .01]"); check("in flight: wheel drawn in, both hands hold on, sinking, no head in the picture", up[:2] == [False, 0] and up[2] < .03 and up[3:] == [True] * 3, up)
        turn = pg.evaluate("(() => { key.KeyD = 1; sim(1); const g = GL.g, o = [g.stick.rotation.z, g.part.rud.quaternion.y, g.part.ail.quaternion.x, -g.part.ail2.quaternion.x, GL.b]; key.KeyD = 0; return o; })()"); check("steering to the right: stick and rudder to the right, ailerons against each other", turn[0] > .1 and turn[1] > .1 and turn[2] < -.1 and turn[3] < -.1 and turn[4] > .2, turn)
        pg.evaluate("camMode = 0; sim(.2)"); check("from outside the pilot has a head", pg.evaluate("GL.g.pilot.head.scale.x === 1"))
        pg.evaluate("GL.y = H(GL.x, GL.z) + 15; GL.p = -.03; sim(1.2)"); check("low above the ground the wheel comes out", pg.evaluate("GL.g.gear.visible && GL.g.down > .5"))
    pg.evaluate("GL.air = 0; ride = null; resetV(GL)")
