# Pictures of the benchmark: start, middle and end of every camera flight, on desktop and phone: tests/out/bench_desktop.jpg and bench_phone.jpg. Optional: SCENE = only these, with commas, Q = quality, ONLY = desktop or phone
import io, os
from PIL import Image

for name, w, h, phone in (("desktop", 640, 360, False), ("phone", 270, 540, True)):
    if os.environ.get("ONLY", name) != name:
        continue
    pg = page(w, h, phone=phone, full=True)
    pg.click("#go"); pg.evaluate(f"$('ui').style.visibility = $('msg').style.visibility = 'hidden'; quality({os.environ.get('Q', 2 if not phone else 1)})")
    scenes = [s for s in pg.evaluate("Object.keys(FLIGHT.SCENE)") if s in os.environ.get("SCENE", s).split(",")]
    sheet = Image.new("RGB", (w * 3 * (3 if phone else 1), h * (-(-len(scenes) // 3) if phone else len(scenes))))
    for i, s in enumerate(scenes):
        pg.evaluate("s => FLIGHT.set(s)", s); was = 0
        for k, f in enumerate((.1, .5, 1)):
            pg.evaluate("([a, b]) => { const n = Math.ceil((b - a) * 160); for (let i = 1; i <= n; i++) { FLIGHT.go(a + (b - a) * i / n); step(.05); } for (let i = 0; i < 4; i++) { FLIGHT.go(b); step(.001); draw(); } }", [was, f]); was = f  # 160 steps of .05 s: the whole way in real time
            at = ((i % 3 * 3 + k) * w, i // 3 * h) if phone else (k * w, i * h)
            sheet.paste(Image.open(io.BytesIO(pg.screenshot(scale="css", timeout=120000))).convert("RGB"), at)
    sheet.save(OUT / f"bench_{name}.jpg", quality=88)
    check(f"tests/out/bench_{name}.jpg", bool(scenes))
