# Upscaling over time (phones): the scene is drawn coarser than the canvas, and many pictures make it fine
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

# Phones have it by themselves, the address switches it off, desktops go without
pg = phone(""); got = pg.evaluate(SIZE); check("on by itself on phones", got == [.5, 2, 2], got); pg.context.close()
pg = phone("?upscale=0"); got = pg.evaluate(SIZE); check("off with the address", got == [1, 1, 1], got); pg.context.close()
pg = page(240, 120); check("not on desktops", pg.evaluate("!FINER.on && FINER.k === 1"))
