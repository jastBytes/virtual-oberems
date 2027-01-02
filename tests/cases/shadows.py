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
  window.SAME = (n, L) => { const pic = () => { R.shadowMap.needsUpdate = true; paint(); }, run = () => { P.x += .05; step(1 / 30); pic(); }; for (let i = 0; i < 3; i++) run(); let area = 0; const size = L.map(l => l.shadow.map.width * l.shadow.map.height).reduce((a, b) => a + b); SH.tod = tod;
    const b = g.blitFramebuffer; for (let i = 0; i < n; i++) { P.x += .02; step(1 / 30); SH.stale = false; g.blitFramebuffer = function (...a) { if (a[8] === g.DEPTH_BUFFER_BIT) area += (a[2] - a[0]) * (a[3] - a[1]); return b.apply(g, a); }; pic(); delete g.blitFramebuffer; }
    const now = L.map(l => MAP(l.shadow)); SH.stale = true; pic(); const anew = L.map(l => MAP(l.shadow));
    return { area: +(area / n / size).toFixed(3), wrong: now.map((a, i) => a && anew[i] ? a.reduce((s, v, k) => s + (v !== anew[i][k]), 0) : 'no map'), some: now.map(a => new Set(a).size > 20) }; }; }""")
E("""live = false; tod = .5; quality(2); [P.x, P.z] = [-14, -60]; P.y = surf(P.x, P.z); sim(.5);
  NPC.slice(0, 6).forEach((n, i) => { n.x = P.x + 3 + i * 2; n.z = P.z + 4; }); VEH[0].x = P.x + 6; VEH[0].z = P.z - 5; 0""")
day = E("SAME(12, [sun])")
check("by day: the map is the same as drawn anew", day["wrong"] == [0] and all(day["some"]), day)
check("by day: only a part is copied", 0 < day["area"] < .6, day["area"])
E("tod = .96; { const l = world.lamps.find(q => inVill(q.x, q.z)); P.x = l.x + 2; P.z = l.z + 2; P.y = surf(P.x, P.z); } sim(.5); 0")
night = E("SAME(12, [sun, lampCast.light])")
check("at night: the maps are the same as drawn anew", night["wrong"] == [0, 0] and all(night["some"]), night)
check("at night: only a part is copied", night["area"] < .7, night["area"])
