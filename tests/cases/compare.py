# The scenes of the benchmark in this version and in another one (BASE, origin/main if not given), for changes that should make the game faster without changing the picture
# tests/out/compare.jpg: before, after, difference x 8. Time: of the software renderer, so it only says how much there is to compute per picture, not how fast a graphics chip is. Optional: SCENE = only these, with commas, PHONE=1 = the version for phones
import functools, http.server, io, os, subprocess, tempfile, threading
from PIL import Image, ImageChops, ImageStat

W, H, BASE = 480, 270, os.environ.get("BASE") or "origin/main"
names = (os.environ.get("SCENE") or "Dorf,Wald,Luft,Regennacht,Abendrot").split(",")
# the same numbers from Math.random in both versions, in every scene again
SET = """([s, c]) => { let r = 7; Math.random = () => (r = r * 16807 % 2147483647) / 2147483647; FLIGHT.set(s); for (let i = 1; i <= 20; i++) { FLIGHT.go(c * i / 20); step(.05); } fx.reset(); for (let i = 0; i < 8; i++) { FLIGHT.go(c); step(.001); draw(); } }"""
TIME = """() => { const gl = R.getContext(), b = new Uint8Array(4), t = performance.now(); for (let i = 0; i < 2; i++) { R.shadowMap.needsUpdate = true; paint(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, b); } return (performance.now() - t) / 2; }"""

with tempfile.TemporaryDirectory() as tmp:
    tar = subprocess.run(["git", "archive", BASE, "game"], cwd=ROOT, stdout=subprocess.PIPE, check=True).stdout
    subprocess.run(["tar", "x", "-C", tmp], input=tar, check=True)
    quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=tmp + "/game"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    both = [page(W, H, phone=bool(os.environ.get("PHONE")), full=True, season=1, root=root) for root in (f"http://127.0.0.1:{server.server_port}/index.html", None)]
    for pg in both:
        pg.click("#go"); pg.evaluate("$('ui').style.visibility = $('msg').style.visibility = 'hidden'; quality(2)")
    sheet = Image.new("RGB", (W * 3, H * len(names)))
    for i, s in enumerate(names):
        pics, ms = [], [[], []]
        for pg in both:
            pg.evaluate(SET, [s, .5]); pics.append(Image.open(io.BytesIO(pg.screenshot(scale="css", timeout=120000))).convert("RGB"))
        for _ in range(3):
            for pg, L in zip(both, ms):
                L.append(pg.evaluate(TIME))
        d = ImageChops.difference(*pics); a, b = (min(L) for L in ms)
        for k, im in enumerate((*pics, d.point(lambda v: min(255, v * 8)))):
            sheet.paste(im, (k * W, i * H))
        mean = sum(ImageStat.Stat(d).mean) / 3; far = sum(d.convert("L").histogram()[13:]) / (W * H) * 100
        check(f"{s}: same picture", mean < 1.5, f"mean difference {mean:.2f} of 255, {far:.1f} % of the pixels by more than 12; {a:.0f} -> {b:.0f} ms, {100 * (b / a - 1):+.0f} %")
    sheet.save(OUT / "compare.jpg", quality=90)
    server.shutdown()
