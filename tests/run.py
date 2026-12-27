#!/usr/bin/env python3
"""Browser tests. Usage: python3 tests/run.py [case ...]   (no case = all)

Needs: pip install playwright && playwright install chromium  (or set CHROME=/path/to/chrome)
Each file in tests/cases runs with: page(width, height, phone=False, season=None, lite=False, full=False) -> loaded game page, check(name, ok, info), OUT (picture folder).
The page runs with the saver graphics (no shadows, effects, grass), which is much faster without a graphics card. full=True keeps what the game picks; use it, or quality(1 or 2), where the picture itself is tested.
The render loop is held (window.__hold); sim(seconds) advances the game, draw() renders one frame.
"""
import functools, http.server, json, os, pathlib, sys, threading, time

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "out"
ARGS = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]
HELPERS = """
window.sim = (s, f) => { for (let i = 0; i < s * 30; i++) { f && f(); step(1 / 30); } };
window.draw = () => { hudT = 0; playing && hud(1); R.shadowMap.needsUpdate = true; paint(); };
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    names = sys.argv[1:] or sorted(p.stem for p in (ROOT / "tests" / "cases").glob("*.py"))
    OUT.mkdir(exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "game")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/index.html"
    failed = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=ARGS)
        for name in names:
            start, pages = time.time(), []

            def check(what, ok, info=""):
                print(("  ok    " if ok else "  FAIL  ") + what, info, flush=True)
                if not ok:
                    failed.append(f"{name}: {what}")

            def page(width=960, height=600, phone=False, season=None, lite=False, full=False):
                ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=phone, is_mobile=phone)
                pg = ctx.new_page()
                pages.append(ctx)
                pg.on("pageerror", lambda e: check("no script error", False, str(e)[:300]))
                pg.on("console", lambda m: m.type == "error" and "favicon" not in m.location.get("url", "") and check("no console error", False, m.text[:300]))
                ctx.route("https://api.brightsky.dev/**", lambda r: r.fulfill(json={}, headers={"Access-Control-Allow-Origin": "*"}))  # the only other host the game may ask. No answer: tests do not depend on the weather
                pg.on("request", lambda r: r.url.startswith(("http://127.0.0.1", "data:", "blob:", "https://api.brightsky.dev/")) or check("no request to other hosts", False, r.url))
                pg.add_init_script("window.__hold = 1;")
                if season is not None:
                    pg.add_init_script(f"localStorage.setItem('emsbachtal', JSON.stringify({{sea: {json.dumps(season)}}}));")
                if lite:
                    pg.add_init_script("localStorage.setItem('emsbachtal', JSON.stringify({lite: 1}));")
                pg.goto(url, timeout=120000)
                pg.wait_for_function("!document.getElementById('go').disabled || /fehl/.test(document.getElementById('go').textContent)", timeout=180000)
                check("game loads", pg.evaluate("!document.getElementById('go').disabled"))
                pg.wait_for_function("PHOTO.ok")
                pg.evaluate(HELPERS)
                pg.evaluate("endTitle(); live = false; WX.auto = false")  # the real time and the weather of the day would make every run different
                full or pg.evaluate("quality(0)")
                return pg

            print(name, flush=True)
            code = (ROOT / "tests" / "cases" / f"{name}.py").read_text()
            try:
                exec(compile(code, name, "exec"), {"page": page, "check": check, "OUT": OUT, "ROOT": ROOT, "HELPERS": HELPERS})
            except Exception as e:  # a broken case must not hide the others
                check("case runs", False, f"{type(e).__name__}: {str(e)[:400]}")
            for ctx in pages:
                ctx.close()
            print(f"  {time.time() - start:.0f} s", flush=True)
        browser.close()
    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all passed")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
