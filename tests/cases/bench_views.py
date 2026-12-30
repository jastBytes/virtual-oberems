# Pictures of the benchmark: start, middle and end of every camera flight, on desktop and phone: tests/out/bench_desktop.jpg and bench_phone.jpg. Optional: SCENE = only these, with commas
import io, os
from PIL import Image

for name, w, h, phone in (("desktop", 640, 360, False), ("phone", 270, 540, True)):
    pg = page(w, h, phone=phone, full=True)
    pg.click("#go"); pg.evaluate("$('ui').style.visibility = $('msg').style.visibility = 'hidden'; quality(1)")
    scenes = [s for s in pg.evaluate("Object.keys(BENCH.SCENE)") if s in os.environ.get("SCENE", s).split(",")]
    sheet = Image.new("RGB", (w * 3 * (3 if phone else 1), h * (-(-len(scenes) // 3) if phone else len(scenes))))
    for i, s in enumerate(scenes):
        pg.evaluate("s => BENCH.set(s)", s)
        for k, f in enumerate((0, .5, 1)):
            pg.evaluate("f => { for (let i = 0; i < 12; i++) { BENCH.go(f); step(.05); } for (let i = 0; i < 4; i++) { BENCH.go(f); step(.01); draw(); } }", f)
            at = ((i % 3 * 3 + k) * w, i // 3 * h) if phone else (k * w, i * h)
            sheet.paste(Image.open(io.BytesIO(pg.screenshot(scale="css", timeout=120000))).convert("RGB"), at)
    sheet.save(OUT / f"bench_{name}.jpg", quality=88)
    check(f"tests/out/bench_{name}.jpg", bool(scenes))
