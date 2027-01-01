# Upscaling over time: the scene is drawn coarser than the canvas, and many pictures make it fine
SIZE = "[FINER.k, $('gl').width / innerWidth, R.getPixelRatio()]"


def phone(link):
    pg = page(240, 120, phone=True, full=True, link=link, scale=3)
    pg.evaluate("tod = .42; [P.x, P.z] = [-48.5, 17.2]; P.y = surf(P.x, P.z); yaw = .5; sim(.3); quality(1); 0")
    return pg


pg = phone("?upscale=1"); E = pg.evaluate
got = E(SIZE); check("canvas twice as fine as the scene", got == [.5, 2, 2], got)
# A picture that stands still: closer to the one in full resolution than the coarse one, and it does not flicker
got = E("""(() => { const g = R.getContext(), W = 480, H = 240, shot = (o, k, n) => { FINER.k = k; R.setPixelRatio(o); size(); fx.reset(); for (let i = 0; i < n; i++) { R.shadowMap.needsUpdate = true; paint(); } return read(); },
  read = () => { const w = g.drawingBufferWidth, h = g.drawingBufferHeight, a = new Uint8Array(w * h * 4), o = new Float32Array(W * H); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, a); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) o[y * W + x] = a[(Math.floor(y * h / H) * w + Math.floor(x * w / W)) * 4 + 1]; return o; },
  off = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += (a[i] - b[i]) ** 2; return Math.sqrt(s / a.length); };
  const full = shot(2, 1, 24), coarse = shot(1, 1, 24), fine = shot(2, .5, 32); paint(); const next = read(), e = g.getError(); res(); return [off(coarse, full), off(fine, full), off(next, fine), e]; })()""")
info = [round(v, 2) for v in got]
check("upscaled: closer to the full resolution", got[1] < got[0] * .92, info); check("upscaled: calm", got[2] < got[1] * .5, info); check("no error of the graphics", got[3] == 0, got[3])
# The automatic changes the scene, not the canvas, as long as that is at most twice as fine
got = E(f"(() => {{ const L = [], o = pi; for (const v of [1.5, .7]) {{ pi = PR.indexOf(v); res(); draw(); L.push({SIZE}); }} pi = o; res(); draw(); return L; }})()")
check("finer scene, same canvas; very coarse scene, smaller canvas", got[0][:2] == [.75, 2] and got[1][0] == .5 and abs(got[1][2] - 1.4) < .01, got)
got = E(f"(() => {{ const L = []; quality(2); draw(); L.push({SIZE}, R.getContext().getError()); quality(0); draw(); L.push({SIZE}, GU.uBi.value); quality(1); return L; }})()")
check("highest level upscales, too", got[0] == [.5, 2, 2] and got[1] == 0, got); check("not without the averaging", got[2] == [1, 1, 1] and got[3] == 0, got)
# The postcard is drawn in full resolution, afterwards it goes on as before
got = E(f"(async () => {{ playing = true; freeze(); const L = []; await photo(); L.push(!!card && card.w > 1080); photoEnd(); freeEnd(); L.push({SIZE}); return L; }})()"); check("photo, then upscaling again", got == [True, [.5, 2, 2]], got)

# A phone that is too slow gives up the upscaling first, everything else stays as it was
got = E(f"(() => {{ pi = PI0; res(); const v = vi; fn = 0; let n = 0; while (FINER.on && n++ < 400) adapt(40); return [{SIZE}, vi === v, ql, calm]; }})()"); check("too slow: without upscaling first", got == [[1, 1, 1], True, 1, True], got)
pg.context.close()

# Phones have it by themselves, the address switches it off
pg = phone(""); got = pg.evaluate(SIZE); check("on by itself on phones", got == [.5, 2, 2], got); pg.context.close()
pg = phone("?upscale=0"); got = pg.evaluate(SIZE); check("off with the address", got == [1, 1, 1], got); pg.context.close()

# Desktops: full resolution first. When it is too slow only the scene gets coarser, in the same canvas and the same memory, so the change does not stop the game
pg = page(480, 240, full=True); E = pg.evaluate; E("tod = .42; [P.x, P.z] = [-48.5, 17.2]; P.y = surf(P.x, P.z); yaw = .5; sim(.3); quality(2); BLUR.coarse = false; 0")
got = E(SIZE + ".concat(GU.uMs.value)"); E("draw()"); check("desktop: starts in full resolution", got[:3] == [1, 1, 1], got)
got = E("""(() => { const g = R.getContext(), W = 480, H = 240, read = () => { const a = new Uint8Array(W * H * 4), o = new Float32Array(W * H); g.readPixels(0, 0, W, H, g.RGBA, g.UNSIGNED_BYTE, a); for (let i = 0; i < W * H; i++) o[i] = a[i * 4 + 1]; return o; }, one = () => { R.shadowMap.needsUpdate = true; paint(); },
  shot = (i, n) => { pi = i; res(); fx.reset(); while (n--) one(); return read(); }, off = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += (a[i] - b[i]) ** 2; return Math.sqrt(s / a.length); };
  const full = shot(PI0, 16), ms = [GU.uMs.value], fine = shot(0, 32); ms.push(GU.uMs.value); one(); const next = read(), raw = (() => { fx.reset(); one(); return read(); })(); let n = 0; const P = WebGL2RenderingContext.prototype, F = ['texStorage2D', 'texImage2D', 'renderbufferStorage', 'renderbufferStorageMultisample'], O = F.map(f => P[f]); F.forEach((f, i) => { P[f] = function (...a) { n++; return O[i].apply(this, a); }; });
  for (const i of [1, 2, 0]) { pi = i; res(); one(); } F.forEach((f, i) => { P[f] = O[i]; }); const e = g.getError(); pi = PI0; res(); one(); return { raw: off(raw, full), fine: off(fine, full), calm: off(next, fine), ms, n, e }; })()""")
check("desktop: many coarse pictures come closer to the full resolution than one", got["fine"] < got["raw"] * .85 and got["calm"] < got["fine"] * .5, got); check("desktop: no new memory at a change of the level while upscaling", got["n"] == 0 and got["ms"] == [1, 0] and got["e"] == 0, got)
# A graphics chip that needs a fixed time and some for each pixel of the scene, shown at 60 Hz: the automatic finds a level that holds and stays there
RUN = """([fix, px, ms, told, frames]) => { quality(2); pi = pc = PI0; vi = vc = VD.length - 1; fn = 0; fa = 16; res(); GT.forget(); const L = [], n0 = GT.L; let last = pi; for (let i = 0; i < frames; i++) { const k = FINER.k, g = fix + px * k * k; if (told && i % 10 === 0) GT.L.push(g); adapt(Math.max(ms, g > 30 ? 33 : g > 20 ? 25 : g > 15.5 ? 20 : 16.7)); if (pi !== last) L.push([i, PR[last = pi]]); } return { L, k: FINER.k, ql, view: vi - VD.length + 1 }; }"""
for told in (1, 0):
    n = "with" if told else "without"
    got = E(RUN, [6, 18, 0, told, 6000]); check(f"{n} chip time: laptop finds its resolution and stays there", .6 <= got["k"] <= .85 and got["ql"] == 2 and got["view"] == 0 and len(got["L"]) <= (3 if told else 9), got)
    got = E(RUN, [3, 6, 0, told, 3000]); check(f"{n} chip time: a fast one keeps everything", got["k"] == 1 and got["ql"] == 2 and got["view"] == 0 and not got["L"], got)
got = E(RUN, [12, 18, 0, 1, 3000]); check("chip too slow for the coarsest scene, but not by much: factor .6, effects and view stay", got["k"] == .6 and got["ql"] == 2 and got["view"] == 0, got)
got = E(RUN, [3, 4, 23, 1, 3000]); check("processor too slow: shorter view, not coarser", got["k"] == 1 and got["view"] < 0 and got["ql"] == 2, got)
got = E("(() => { quality(2); fa = 16; fn = 100; const o = pi; adapt(150); adapt(150); for (let i = 0; i < 60; i++) adapt(16.7); return pi === o; })()"); check("two long pictures change nothing", got)
pg.context.close()
pg = page(480, 240, link="?upscale=0"); got = pg.evaluate(f"(() => {{ quality(1); pi = PR.indexOf(.7); res(); return {SIZE}; }})()"); check("desktop: off with the address, the canvas gets coarser", got[0] == 1 and abs(got[2] - .7) < .01, got)
