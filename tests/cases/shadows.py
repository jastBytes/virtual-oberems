# Shadows of things that move: only the parts of the maps where they were drawn get the shadows of the still things back. That has to give the same map as drawing everything again, by day and below the lamps
pg = page(320, 200, full=True)
E = pg.evaluate
pg.click("#go")
E("""() => { const g = R.getContext(), Q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { t: { value: null } }, depthTest: false, toneMapped: false, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: 'varying vec2 u;uniform highp sampler2D t;void main(){float d=texture2D(t,u).r;gl_FragColor=vec4(fract(d*vec3(1.,255.,65025.)),1.);}' })), C = new THREE.Camera(); Q.frustumCulled = false;
  // the depth of a shadow map as numbers, every second pixel in both directions
  window.MAP = sh => { const w = sh.map.width, h = sh.map.height, T = new THREE.WebGLRenderTarget(w, h, { depthTexture: new THREE.DepthTexture(w, h, THREE.UnsignedIntType), minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), O = new THREE.WebGLRenderTarget(w / 2, h / 2), a = new Uint8Array(w * h); R.initRenderTarget(T); R.initRenderTarget(O); const fb = t => R.properties.get(t).__webglFramebuffer;
    R.state.setScissorTest(false); R.state.bindFramebuffer(g.READ_FRAMEBUFFER, fb(sh.map)); R.state.bindFramebuffer(g.DRAW_FRAMEBUFFER, fb(T)); g.blitFramebuffer(0, 0, w, h, 0, 0, w, h, g.DEPTH_BUFFER_BIT, g.NEAREST); const e = g.getError();
    Q.material.uniforms.t.value = T.depthTexture; const s = R.shadowMap.needsUpdate; R.shadowMap.needsUpdate = false; R.setRenderTarget(O); R.render(Q, C); R.readRenderTargetPixels(O, 0, 0, w / 2, h / 2, a); R.setRenderTarget(null); R.shadowMap.needsUpdate = s; T.depthTexture.dispose(); T.dispose(); O.dispose(); return e ? null : a; };
  // n pictures in which people and cars move, then the maps as they are and drawn anew. area = share of the maps that was copied back, per picture
  window.SAME = (n, L, by = .02) => { const pic = () => { R.shadowMap.needsUpdate = true; paint(); }, run = () => { P.x += .05; step(1 / 30); pic(); }; for (let i = 0; i < 3; i++) run(); let area = 0; const size = L.map(l => l.shadow.map.width * l.shadow.map.height).reduce((a, b) => a + b); SH.tod = tod;
    const b = g.blitFramebuffer; for (let i = 0; i < n; i++) { P.x += by; P.y = surf(P.x, P.z); step(1 / 30); if (by < 1) SH.stale = false; g.blitFramebuffer = function (...a) { if (a[8] === g.DEPTH_BUFFER_BIT) area += (a[2] - a[0]) * (a[3] - a[1]); return b.apply(g, a); }; pic(); delete g.blitFramebuffer; }
    if (by >= 1) for (let i = 0; i < 5; i++) pic(); // lamps that are still waiting for their turn
    const now = L.map(l => MAP(l.shadow)); SH.stale = true; for (let i = 0; i < 5; i++) pic(); /* one lamp in each */ const anew = L.map(l => MAP(l.shadow));
    return { area: +(area / n / size).toFixed(3), wrong: now.map((a, i) => a && anew[i] ? a.reduce((s, v, k) => s + (v !== anew[i][k]), 0) : 'no map'), some: now.map(a => new Set(a).size > 20) }; }; }""")
E("""live = false; tod = .5; quality(2); [P.x, P.z] = [-14, -60]; P.y = surf(P.x, P.z); sim(.5);
  NPC.slice(0, 6).forEach((n, i) => { n.x = P.x + 3 + i * 2; n.z = P.z + 4; }); VEH[0].x = P.x + 6; VEH[0].z = P.z - 5; 0""")
day = E("SAME(12, [sun])")
check("by day: the map is the same as drawn anew", day["wrong"] == [0] and all(day["some"]), day)
check("by day: only a part is copied", 0 < day["area"] < .6, day["area"])
# Parked cars keep their shape from here on (carT): a finer one arrives at any time, and its shadow is not drawn anew for that, see cars.js
E("carT = 1e9; SH.stale = true; tod = .96; { const l = world.lamps.find(q => inVill(q.x, q.z)); P.x = l.x + 2; P.z = l.z + 2; P.y = surf(P.x, P.z); } sim(.5); 0")
night = E("SAME(12, [sun, lampCast.light])")
check("at night: the maps are the same as drawn anew", night["wrong"] == [0, 0] and all(night["some"]), night)
check("at night: only a part is copied", night["area"] < .7, night["area"])
# A lamp is drawn anew only when something around it has changed or when it gets its place in the map, and then one in each picture: each can have a million triangles
E("""() => { const own = THREE.Object3D.prototype.onBeforeShadow, sh = lampCast.light.shadow; window.LAMPS = f => { const S = new Set(); THREE.Object3D.prototype.onBeforeShadow = function (...a) { if (this.layers.mask & 4) for (let i = 0; i < SN; i++) if (sh.getCamera(i) === a[3]) S.add(a[3]); own.apply(this, a); }; f(); R.shadowMap.needsUpdate = true; paint(); THREE.Object3D.prototype.onBeforeShadow = own; return S.size; }; }""")
got = E("[LAMPS(() => {}), LAMPS(() => { SH.moved = true; }), LAMPS(() => { SH.stale = true; }), LAMPS(() => {}), LAMPS(() => {}), LAMPS(() => {}), LAMPS(() => {})]")
check("lamps: not with the map of the sun, one per picture", got == [0, 0, 1, 1, 1, 1, 0], got)
places = E("[...Array(SN).keys()].map(i => GU.uLs.value[i].toArray().slice(0, 3).join())"); walk = E("SAME(14, [sun, lampCast.light], 4)"); after = E("[...Array(SN).keys()].map(i => GU.uLs.value[i].toArray().slice(0, 3).join())")
check("walking from lamp to lamp: the maps are the same as drawn anew", walk["wrong"] == [0, 0] and places != after and len(set(after)) == len(after), walk)
# Shaders of things that are not in view yet are translated while playing, a few milliseconds at a time
got = E("(() => { const n = R.info.programs.length; for (let i = 0; i < 1500; i++) warm(); const m = R.info.programs.length; for (let i = 0; i < 300; i++) warm(); return [n, m, R.info.programs.length]; })()")
check("shaders are translated ahead", got[0] < got[1] == got[2], got)
