#!/usr/bin/env python3
"""Browser tests. Usage: python3 tests/run.py [-j N] [case ...]   (no case = all, -j = so many cases at the same time)

Needs: pip install playwright && playwright install chromium  (or set CHROME=/path/to/chrome)
Each file in tests/cases runs with: page(width, height, phone=False, season=None, lite=False, full=False, link="", lang="de-DE", scale=None, root=None) -> loaded game page, check(name, ok, info), OUT (picture folder).
The page runs with the saver graphics (no shadows, effects, grass), which is much faster without a graphics card. link is added to the address, for example #Mühlweg-5. scale = pixels of the screen per CSS pixel. root = address of another version of the game. full=True keeps what the game picks; use it, or quality(1 or 2), where the picture itself is tested.
The render loop is held (window.__hold); sim(seconds) advances the game, draw() renders one frame.
"""
import argparse, concurrent.futures, functools, http.server, json, os, pathlib, subprocess, sys, threading, time

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "out"
ARGS = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]
SLOW = ("devices", "photo_views", "loading", "photo", "picture", "blur", "night", "bench", "views", "readme")  # they begin, so that none of them runs alone at the end
HELPERS = """
window.sim = (s, f) => { for (let i = 0; i < s * 30; i++) { f && f(); step(1 / 30); } };
window.draw = () => { hudT = 0; playing && hud(1); R.shadowMap.needsUpdate = true; paint(); };
"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def side_by_side(names, jobs):
    """Each case in a process of its own, its output in one piece when it is done"""
    failed = []
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        runs = {pool.submit(subprocess.run, [sys.executable, __file__, n], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True): n for n in names}
        for r in concurrent.futures.as_completed(runs):
            print(r.result().stdout, flush=True)
            if r.result().returncode:
                failed.append(runs[r])
    print("FAILED: " + " ".join(failed) if failed else f"all {len(names)} cases passed")
    sys.exit(bool(failed))


def main():
    args = argparse.ArgumentParser()
    args.add_argument("-j", type=int, default=1)
    args.add_argument("case", nargs="*")
    args = args.parse_args()
    names = args.case or sorted((p.stem for p in (ROOT / "tests" / "cases").glob("*.py")), key=lambda n: (n not in SLOW, n))
    OUT.mkdir(exist_ok=True)
    if args.j > 1 and len(names) > 1:
        side_by_side(names, args.j)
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

            def page(width=960, height=600, phone=False, season=None, lite=False, full=False, link="", lang="de-DE", scale=None, root=None):
                ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=phone, is_mobile=phone, locale=lang, device_scale_factor=scale)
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
                pg.goto((root or url) + link, timeout=120000)
                pg.wait_for_function("!document.getElementById('go').disabled || /fehl|failed/.test(document.getElementById('go').textContent)", timeout=180000)
                check("game loads", pg.evaluate("!document.getElementById('go').disabled"))
                pg.wait_for_function("PHOTO.ok")
                pg.evaluate(HELPERS)
                pg.evaluate("endTitle(); live = false; WX.auto = FW.on = false; S.tips = TIPS.length")  # the real time, the weather and the fireworks of the day would make every run different, and the tips of the first game (hud.py) would stand in the pictures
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
