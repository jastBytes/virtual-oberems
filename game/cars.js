// Cars, vans, buses and the tractor, their cabins and who sits in them. Made with Blender by tools/models/blender: cars.bin has the shapes for a few metres away and beyond, car_*.bin each vehicle close up with its cabin, loaded when one is near or gets in.
// No pictures: every corner has a colour, and its fourth value says what it is made of: 1 paint (takes the colour of the car), .85 metal, .7 gloss, .55 glass, .4 lamp, .25 rear light, 0 matt
'use strict';
const CARH = RM.C.h.cars, CARM = {}, CARG = {}, CNEAR = {}, CARN = { hatch: 'Kleinwagen', estate: 'Kombi', hybrid: 'Limousine', sport: 'Sportwagen', suv: 'Geländewagen', van: 'Transporter', truck: 'Kipper' }, CARV = { hatch: [36, 9], estate: [38, 9], hybrid: [40, 10], sport: [46, 13], suv: [35, 9], van: [29, 7], truck: [25, 4] }, CARB = { truck: { L: 1.93, R: .53, K: [2.2, .5, -1.1, -2.3], cr: 1.05 } }; // names; top speed in m/s, acceleration; big ones: half the distance of the axles, radius of the wheels, circles along the middle that bump into things and their radius
// paint and glass mirror the surroundings: the cube picture near the player, elsewhere (and on weak devices) sky and dark ground. The pictures are finished ones, cM turns them back into light
const CARF = 'uniform samplerCube uCa,uCb;uniform float uCw;uniform vec4 uCx;vec3 cM(vec3 c){c=pow(clamp(c,0.,.98),vec3(2.2));return c/(1.12-c);}vec3 cE(vec3 r){vec3 e=mix(vec3(.05,.05,.045),skyR(r),smoothstep(-.06,.05,r.y))*max(uDay,.02);float k=uCx.w*smoothstep(70.,30.,distance(vWp,uCx.xyz));if(k>0.)e=mix(e,cM(mix(textureLod(uCa,r,0.).rgb,textureLod(uCb,r,0.).rgb,uCw)),k);return e;}';
// lit: 1 = lamps on, 2 = brakes
const carMat = (col, lit = 0) => { const k = col + lit; if (CARM[k]) return CARM[k]; const m = CARM[k] = shiny(patch(new THREE.MeshPhysicalMaterial({ color: LC(col), vertexColors: true, roughness: .4, metalness: .1, clearcoat: .9, clearcoatRoughness: .06 }), 'rcar', {
  fc: 'float ck=vColor.a,pm=step(.93,ck),me=step(.77,ck)-pm,gs=step(.62,ck)-pm-me,gl=step(.47,ck)-pm-me-gs,la=step(.32,ck)-pm-me-gs-gl,ta=step(.12,ck)-pm-me-gs-gl-la;vec3 vc=pow(max(vColor.rgb,vec3(0.)),vec3(2.2));diffuseColor=vec4(vc*mix(vec3(1.),diffuse*(.55+.45*diffuse),pm)*(1.-.55*me),1.);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8,.85,.93),uSnow*.55*max(pm,gl)*smoothstep(.75,.97,normalize(vWn).y));totalEmissiveRadiance=vc*(la*emissive.r*2.6+ta*emissive.g*step(vc.g*3.,vc.r));',
  fr: 'roughnessFactor=mix(.78,.4,pm);roughnessFactor=mix(roughnessFactor,.2,me+gs+la+ta);roughnessFactor=mix(roughnessFactor,.06,gl);', fl: 'float sh=max(pm,max(gs,max(la,ta))*.8+gl*.6+me*.5);material.clearcoat*=sh;float dl=mix(.3,1.,max(sh,me));material.specularColor*=dl;material.specularColorBlended*=dl;material.specularF90*=dl;', fh: CARF,
  fo: 'float mi=max(pm,max(gl,max(me,max(gs,la+ta)*.8)))*(1.-uSnow*.5*pm);if(mi>.02){vec3 V=normalize(vWp-uCam),N=normalize(vWn);if(dot(V,N)>0.)N=-N;vec3 r=reflect(V,N),e=cE(r);float F=(mix(mix(.055,.1,gl),.62,me)+.9*pow(1.-max(dot(-V,N),0.),4.5))*mi;e*=mix(vec3(1.),vc*1.25,me);gl_FragColor.rgb=mix(gl_FragColor.rgb,e,min(F,1.));if(uLg.w>0.)gl_FragColor.rgb+=lampS(vWp,r)*(.12+F)*mi;}' })); m.emissive.setRGB(lit & 1 ? 1 : 0, (lit & 1 ? .55 : 0) + (lit & 2 ? 2.2 : 0), 0); return m; };
// The blurred sky light no longer counts for the clear coat, the sharp mirror replaces it
function shiny(m) { const old = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { old(s, r); s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\nclearcoatRadiance*=0.;'); }; return m; }
// Panes one can look through, only drawn from outside
const paneMat = () => CARM.pane = CARM.pane || patch(new THREE.MeshStandardMaterial({ color: 0x0a0d0e, roughness: .08, transparent: true, depthWrite: false }), 'rpane', { fc: 'diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8,.85,.93),uSnow*.55*smoothstep(.75,.97,normalize(vWn).y));', fh: CARF,
  fo: 'vec3 V=normalize(vWp-uCam),N=normalize(vWn);vec3 r=reflect(V,N);float F=min(.07+.9*pow(1.-max(dot(-V,N),0.),4.5),1.),a=1.-.7*(1.-F);gl_FragColor=vec4((cE(r)*F+gl_FragColor.rgb*(a-F)+(uLg.w>0.?lampS(vWp,r)*(.12+F):vec3(0.)))/a,a);' });

// ---- shapes. l = 0 near, 1 medium, 2 far
const carGeo = (F, m) => { const g = new THREE.BufferGeometry(), P = F.get(Int16Array, m.pos), N = F.get(Int8Array, m.nrm), p = new Float32Array(m.n * 3), n = new Float32Array(m.n * 3); for (let i = 0; i < m.n; i++) for (let k = 0; k < 3; k++) { p[i * 3 + k] = P[i * 3 + k] * m.q; n[i * 3 + k] = N[i * 4 + k] / 127; } g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3)); g.setAttribute('color', new THREE.BufferAttribute(F.get(Uint8Array, m.col), 4, true)); g.setIndex(new THREE.BufferAttribute(F.get(m.n < 65536 ? Uint16Array : Uint32Array, m.i), 1)); return g; };
// Several shapes in one: L = [shape, place, turned round the y axis, round the x axis]
function carJoin(L) {
  let n = 0, k = 0; for (const [g] of L) { n += g.attributes.position.count; k += g.index.count; } const p = new Float32Array(n * 3), q = new Float32Array(n * 3), c = new Uint8Array(n * 4), I = new (n < 65536 ? Uint16Array : Uint32Array)(k), M = new THREE.Matrix4(), v = new THREE.Vector3(), E = new THREE.Euler(); let a = 0, b = 0;
  for (const [g, at = [0, 0, 0], ry = 0, rx = 0] of L) { const G = g.attributes, m = G.position.count; M.makeRotationFromEuler(E.set(rx, ry, 0)).setPosition(...at); for (let i = 0; i < m; i++) { v.fromBufferAttribute(G.position, i).applyMatrix4(M).toArray(p, (a + i) * 3); v.fromBufferAttribute(G.normal, i).transformDirection(M).toArray(q, (a + i) * 3); } c.set(G.color.array, a * 4); const J = g.index.array; for (let i = 0; i < J.length; i++) I[b + i] = J[i] + a; a += m; b += J.length; }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.BufferAttribute(p, 3)); o.setAttribute('normal', new THREE.BufferAttribute(q, 3)); o.setAttribute('color', new THREE.BufferAttribute(c, 4, true)); o.setIndex(new THREE.BufferAttribute(I, 1)); return o;
}
const carPart = (k, l, n) => l ? CARG[k + n + l] = CARG[k + n + l] || carGeo(RM.C, CARH[k][n + l]) : CNEAR[k][n];
// Car and wheels in one (parked cars)
const carWhole = (k, l) => CARG[k + 'all' + l] = CARG[k + 'all' + l] || carJoin([[carPart(k, l, 'b')], ...CARH[k].w.map(p => [carPart(k, l, 'w'), p, p[0] < 0 ? Math.PI : 0]), ...(l ? [] : [[CNEAR[k].s, CARH[k].in.wheel, 0, CARH[k].in.wheel[3]]])]);
// The shape with the cabin: null until it is there, asked for again after a failure
function carNear(k) {
  const q = CNEAR[k]; if (q) return q.b ? q : null; const w = CNEAR[k] = {}; REALM.car(k).then(buf => { const F = RM.open(buf), h = CARH[k].in, G = n => F.h[n] && carGeo(F, F.h[n]); w.g = G('g'); w.w = G('w'); w.s = G(h.big ? 'buswheel' : 'steering'); w.b = carJoin([[G('b')], ...h.put.map(([n, ...at]) => [G(n), at])]); }).catch(() => setTimeout(() => { delete CNEAR[k]; }, 2e4)); return null;
}
const realKind = col => ['hatch', 'estate', 'hybrid'][parseInt(col.slice(1), 16) % 3];
// g.W = wheels, g.lights = middle of the left head lamp and of the left rear light (the other side mirrors x, see shine() in game.js), g.lod(l) picks the shape
function realCar(kind, col) {
  const h = CARH[kind], g = new THREE.Group(), add = (q, to = g) => { const o = new THREE.Mesh(q, carMat(col)); o.castShadow = true; to.add(o); return o; }, body = g.body = add(carPart(kind, 1, 'b')); g.kind = kind; g.col = col; g.lights = h.lamps; g.lv = 1; g.lit = 0;
  g.W = h.w.map(([x, y, z]) => { const w = new THREE.Group(), o = add(carPart(kind, 1, 'w'), w); if (x < 0) o.rotation.y = Math.PI; w.position.set(x, y, z); w.rotation.order = 'YXZ'; g.add(w); return w; });
  g.lod = l => { if (l === g.lv || !l && !carNear(kind)) return g.lv; g.lv = l; body.geometry = carPart(kind, l, 'b'); for (const w of g.W) w.children[0].geometry = carPart(kind, l, 'w'); if (!l && !g.shade) { const m = g.shade = new THREE.Mesh(carPart(kind, 1, 'b'), body.material); m.layers.set(1); body.add(m); } /* only in the shadow maps: there the medium shape will do */ if (g.shade) body.castShadow = !(g.shade.castShadow = !l); if (!l && !g.pane) cabin(g, kind); if (g.pane) g.pane.visible = g.steer.visible = !l; if (g.wins && g.wins.lit !== undefined) g.wins.visible = g.wins.lit && l > 0; return l; };
  g.light = s => { if (s === g.lit) return; g.lit = s; const m = carMat(col, s); body.material = m; for (const w of g.W) w.children[0].material = m; if (g.steer) g.steer.material = m; }; return g;
}
// What only exists close up: panes and steering wheel
function cabin(g, kind) {
  const n = CNEAR[kind], h = CARH[kind].in, [x, y, z, r] = h.wheel; if (n.g) { g.pane = new THREE.Mesh(n.g, paneMat()); g.pane.renderOrder = 2; g.add(g.pane); }
  g.steer = new THREE.Mesh(n.s, carMat(g.col || '#ffffff')); g.steer.position.set(x, y, z); g.steer.rotation.set(r, 0, 0); g.add(g.steer);
}
// Line bus with everything bus.js moves: lamps, lit windows and destination displays
function realBus() {
  const g = realCar('bus', '#ffffff'), h = CARH.bus, lamps = new THREE.Group(), lg = new THREE.CircleGeometry(.06, 16); g.lamp = new THREE.MeshBasicMaterial({ color: 0xffffff }); for (const [x, y, z] of h.lens) for (const k of [-1, 1]) { const o = new THREE.Mesh(lg, g.lamp); o.position.set(x * k, y, z + .012); lamps.add(o); } g.add(lamps); g.lamps = lamps;
  // passenger room at night: ceiling lights, poles and seat backs; invented and empty
  const c = document.createElement('canvas'); c.width = 256; c.height = 192; const q = c.getContext('2d'), gr = q.createLinearGradient(0, 0, 0, 192); gr.addColorStop(0, '#fff3d2'); gr.addColorStop(.14, '#d9bf8d'); gr.addColorStop(.7, '#a58a60'); gr.addColorStop(1, '#5a4a36'); q.fillStyle = gr; q.fillRect(0, 0, 256, 192); q.fillStyle = '#fffbe9'; q.fillRect(0, 10, 256, 7); q.fillStyle = '#20414a'; for (const x of [18, 100, 182]) { q.beginPath(); q.roundRect(x, 108, 50, 100, 12); q.fill(); } q.fillStyle = '#e2aa3c'; q.fillRect(84, 14, 5, 178); q.fillRect(0, 34, 256, 4); q.fillStyle = 'rgba(20,18,14,.85)'; q.fillRect(0, 60, 256, 3);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; g.win = new THREE.MeshBasicMaterial({ map: t }); g.wins = new THREE.Group();
  for (const q of h.panes) { const p = new THREE.BufferGeometry(), L = Math.abs(q[1][2] - q[0][2]) / 1.45, k = q[0][0] > 0; p.setAttribute('position', new THREE.Float32BufferAttribute(q.flat(), 3)); p.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, L, 0, L, 1, 0, 1], 2)); p.setIndex(k !== q[1][2] > q[0][2] ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2]); g.wins.add(new THREE.Mesh(p, g.win)); }
  g.add(g.wins); g.at = h.at; return g;
}

// Our own tractor: bonnet, glass cab, tyres with lugs. Plain vertex colours in the PAINT material
const RTYRE = {};
function realTractor(col) {
  const g = new THREE.Group(), S = new Soft(), G = new Geo(), blk = '#17191b', dark = '#25282b', glass = '#0b0f12', rim = '#c9c6b4';
  S.hull([[.12, 1.27, .3, .37], [.2, 1.27, .33, .4], [1.2, 1.24, .31, .38], [1.72, 1.19, .28, .35], [1.86, 1.15, .22, .3], [1.92, 1.1, .14, .24]], 6, col, 28);
  S.hull([[-1.45, .84, .14, .3], [-1.4, .84, .22, .34], [.2, .84, .2, .3], [1.55, .82, .16, .2], [1.62, .82, .1, .16]], 5, dark); G.box(0, .5, 1.25, 1.2, .14, .16, dark); G.box(0, .68, -.9, 1.3, .24, .24, dark); // engine and axles
  G.box(0, .92, 1.88, .44, .3, .06, blk); for (let i = 0; i < 4; i++) G.box(0, .97 + i * .07, 1.915, .4, .015, .01, '#4a4e52'); G.box(0, .62, 1.78, .5, .28, .3, dark); for (const k of [-1, 1]) { G.box(k * .385, 1.12, .95, .012, .26, .8, blk); for (let i = 0; i < 6; i++) G.box(k * .392, 1.14, .6 + i * .13, .01, .22, .03, '#3c4043'); G.box(k * .19, 1.27, 1.885, .13, .08, .05, '#eef1f2'); }
  // cab: glass inside a slim frame, doors reach down to the step
  const Q = new Soft(); Q.hull([[-1.42, 1.76, .5, .56], [-1.38, 1.76, .54, .6], [.06, 1.74, .56, .6], [.1, 1.74, .52, .56]], 12, glass, 28); g.pane = new THREE.Mesh(Q.make(), paneMat()); g.pane.renderOrder = 2; g.add(g.pane); for (const k of [-1, 1]) { for (const z of [-1.42, -.62, .1]) G.box(k * .6, 1.16, z, .06, 1.16, .06, blk); G.box(k * .6, 1.14, -.66, .05, .06, 1.5, blk); G.box(k * .6, .52, -.02, .34, .05, .34, blk); G.box(k * .6, .74, -.02, .3, .04, .3, blk); G.box(k * .5, .8, -.05, .3, .38, .4, dark); G.box(k * .82, 1.72, .2, .16, .28, .05, blk); G.box(k * .7, 1.96, .16, .24, .03, .03, blk); }
  S.hull([[-1.56, 2.37, .05, .6], [-1.5, 2.38, .1, .68], [.18, 2.38, .1, .68], [.27, 2.36, .05, .6]], 7, col, 28); for (const k of [-1, 1]) { G.box(k * .5, 2.3, .26, .16, .08, .05, '#eef1f2'); G.box(k * .95, 1.55, -1.52, .16, .09, .04, '#a3160f'); }
  S.tube(.46, 1.3, 2.35, .62, .045, .04, '#33373a', 10); G.box(0, 1.1, -1.5, .5, .1, .05, '#e9e9e4');
  // mudguards
  for (const k of [-1, 1]) for (let i = 0; i < 12; i++) { const P = (t, x) => { const a = .25 + t / 12 * 2.3; return [k * x, .8 + Math.sin(a) * .9, -.9 + Math.cos(a) * .9]; }; G.quad(P(i, .62), P(i, 1.12), P(i + 1, 1.12), P(i + 1, .62), col); const q = [P(i, .62), P(i + 1, .62)]; G.quad(q[0], q[1], [k * .62, .85, -.9], [k * .62, .85, -.9], dark); }
  const tyre = (r, w) => { const T = new Geo(), n = 40, P = (i, x, q) => { const a = i / n * 6.28319; return [x, Math.sin(a) * q, Math.cos(a) * q]; }, pr = [[-.5, .62], [-.52, .72], [-.5, .88], [-.4, .95], [.4, .95], [.5, .88], [.52, .72], [.5, .62]]; for (let i = 0; i < n; i++) { for (let j = 0; j < 7; j++) T.quad(P(i, pr[j][0] * w, pr[j][1] * r), P(i, pr[j + 1][0] * w, pr[j + 1][1] * r), P(i + 1, pr[j + 1][0] * w, pr[j + 1][1] * r), P(i + 1, pr[j][0] * w, pr[j][1] * r), '#1b1c1d'); for (const s of [-1, 1]) for (const [x0, r0, x1, r1, c] of [[.5, .62, .42, .6, rim], [.42, .6, .2, .5, rim], [.2, .5, .16, .2, rim], [.16, .2, .3, .17, rim], [.3, .17, .3, .001, dark]]) T.quad(P(i, s * x0 * w, r0 * r), P(i + 1, s * x0 * w, r0 * r), P(i + 1, s * x1 * w, r1 * r), P(i, s * x1 * w, r1 * r), c); }
    for (let i = 0; i < 20; i++) for (const s of [-1, 1]) { const a = i * 2 + (s > 0 ? 1 : 0), L = [P(a, s * .5 * w, r * .93), P(a + .55, s * .5 * w, r * .93), P(a + 1.5, s * .02 * w, r), P(a + .95, s * .02 * w, r)], U = L.map((p, q) => { const f = (q < 2 ? .985 : 1) * r / Math.hypot(p[1], p[2]); return [p[0], p[1] * f, p[2] * f]; }), B = L.map(p => [p[0], p[1] * .92, p[2] * .92]); T.quad(...U, '#232425'); for (let q = 0; q < 4; q++) T.quad(B[q], B[(q + 1) % 4], U[(q + 1) % 4], U[q], '#151617'); } return T.make(); };
  g.lights = [[.19, 1.31, 1.91], [.95, 1.6, -1.54]]; g.W = []; for (const [k, z] of [[1, 1.25], [-1, 1.25], [1, -.9], [-1, -.9]]) { const r = z < 0 ? .8 : .52, w = new THREE.Mesh(RTYRE[r] = RTYRE[r] || tyre(r, z < 0 ? .46 : .32), RTYRE.m = RTYRE.m || LMat({ vertexColors: true, side: THREE.DoubleSide, roughness: .7 })); w.castShadow = true; w.rotation.order = 'YXZ'; w.position.set(k * (z < 0 ? .87 : .72), r, z); g.add(w); g.W.push(w); }
  S.add(G); const m = new THREE.Mesh(S.make(), PAINT); m.castShadow = true; g.add(m); return g;
}

// ---- who sits inside -------------------------------------------------------------
const SIT = { a: new THREE.Vector3(), b: new THREE.Vector3(), c: new THREE.Vector3(), d: new THREE.Vector3(), p: new THREE.Vector3(), t: new THREE.Vector3(), q: new THREE.Quaternion(), r: new THREE.Quaternion(), m: new THREE.Matrix4() };
// turns a bone so that what points along u (world) points along v
const aim = (o, u, v) => { SIT.r.setFromUnitVectors(u.normalize(), v.normalize()); o.parent.getWorldQuaternion(SIT.q); o.quaternion.premultiply(SIT.q.clone().invert().multiply(SIT.r).multiply(SIT.q)); o.updateWorldMatrix(false, true); };
// Arm or leg: three bones in a row, the last one comes to t (world), the joint between them bends towards pole (world direction)
function reach(A, B, C, t, pole) {
  const { a, b, c, d, p } = SIT; a.setFromMatrixPosition(A.matrixWorld); b.setFromMatrixPosition(B.matrixWorld); c.setFromMatrixPosition(C.matrixWorld); const u = a.distanceTo(b), w = b.distanceTo(c); d.copy(t).sub(a); const L = clamp(d.length(), .1, u + w - .004); d.normalize(); const k = clamp((u * u + L * L - w * w) / (2 * u * L), -1, 1);
  p.copy(pole).addScaledVector(d, -pole.dot(d)).normalize(); const e = d.clone().multiplyScalar(k).addScaledVector(p, Math.sqrt(1 - k * k)); aim(A, b.sub(a), e); b.setFromMatrixPosition(B.matrixWorld); c.setFromMatrixPosition(C.matrixWorld); aim(B, c.sub(b), d.copy(t).sub(b));
}
// Person n behind the wheel of g. hold(turn) puts the hands on the wheel
function driver(g, n, h) {
  const p = realPerson(n), B = Object.fromEntries(p.children[0].skeleton.bones.map(b => [b.name.slice(6) || 'root', b])), v = new THREE.Vector3(), w = new THREE.Vector3(), X = new THREE.Vector3(1, 0, 0), way = (x, y, z) => new THREE.Vector3(x, y, z).transformDirection(g.matrixWorld), turn = (b, r) => { const e = new THREE.Vector3(1, 0, 0).transformDirection(g.matrixWorld); b.parent.getWorldQuaternion(SIT.q); b.quaternion.premultiply(SIT.q.clone().invert().multiply(SIT.r.setFromAxisAngle(e, r)).multiply(SIT.q)); b.updateWorldMatrix(false, true); };
  g.add(p); g.updateWorldMatrix(true, true); const [sx, sy, sz] = h.seat; g.worldToLocal(B.Pelvis.getWorldPosition(v)); const put = () => { g.updateWorldMatrix(true, false); p.updateWorldMatrix(false, true); g.worldToLocal(B.Pelvis.getWorldPosition(v)); p.position.x += sx - v.x; p.position.y += sy + .05 - v.y; p.position.z += sz + .03 - v.z; p.updateWorldMatrix(true, true); };
  // lean back until the head is where the eyes of the driver are, tall people sit a little smaller
  put(); const top = () => g.worldToLocal(B.Head.getWorldPosition(w)).y - h.eye[1] + .06; let lean0 = 0; while (top() > 0 && lean0 < .4) { turn(B.Spine, -.04); lean0 += .04; } turn(B.Neck, lean0 * .8); for (let i = 0; i < 12 && top() > 0; i++) { p.scale.multiplyScalar(.985); put(); }
  for (const s of [1, -1]) { const k = s > 0 ? 'L_' : 'R_', t = g.localToWorld(v.set(sx + s * .11, h.foot[0], h.foot[1])); reach(B[k + 'Thigh'], B[k + 'Calf'], B[k + 'Foot'], t, way(s * .25, 1, .3)); }
  const [cx, cy, cz, lean, r = .185] = h.wheel, hand = [1, -1].map(s => { const k = s > 0 ? 'L_' : 'R_', H = B[k + 'Hand'], th = B[k + 'Finger0'].position.clone(); th.x = 0; th.normalize(); const pa = new THREE.Vector3().crossVectors(X, th); for (const f of [1, 2, 3, 4]) for (const [q, a] of [['', 1], ['1', 1.25]]) { const b = B[k + 'Finger' + f + q]; b.quaternion.identity().setFromAxisAngle(th, -s * a); } return { s, k, H, own: SIT.m.clone().makeBasis(X, th, pa).invert() }; });
  p.hold = a => { g.updateWorldMatrix(true, false); p.updateWorldMatrix(false, true); a = clamp(a, -1.1, 1.1); const cl = Math.cos(lean), sl = Math.sin(lean), at = (x, y, z) => v.set(cx + x, cy + y * cl - z * sl, cz + y * sl + z * cl); // place on the wheel, z = away from the driver
    for (const { s, k, H, own } of hand) { const t = (s > 0 ? .2 : Math.PI - .2) + a * s * s, c = Math.cos(t), e = Math.sin(t), x = way(-s * .3 , .42, 1), y = way(-s * .35, 1, -.25); g.localToWorld(at(c * r * 1.06, e * r * 1.06, -.035)); w.copy(v).addScaledVector(x, -.085); reach(B[k + 'UpperArm'], B[k + 'Forearm'], H, w, way(s * .55, -1, -.1)); (p.miss = p.miss || [])[s > 0 ? 0 : 1] = H.getWorldPosition(new THREE.Vector3()).distanceTo(w);
      y.addScaledVector(x, -y.dot(x)).normalize(); const z = new THREE.Vector3().crossVectors(x, y); SIT.m.makeBasis(x, y, z).multiply(own); SIT.r.setFromRotationMatrix(SIT.m); H.parent.getWorldQuaternion(SIT.q); H.quaternion.copy(SIT.q.invert().multiply(SIT.r)); H.updateWorldMatrix(false, true); } };
  p.hold(0); p.head = B.Head; p.n = n; p.children[0].layers.enable(1); return p;
}

// ---- cockpit: the vehicle the player sits in -------------------------------------------
const COCK = { v: null, who: null, dial: null, map: null, t: 0, V: -1 };
// Speedometer and rev counter. The revs are invented, they follow the speed through five gears
const DIAL = (() => {
  const c = document.createElement('canvas'), b = document.createElement('canvas'); c.width = b.width = 512; c.height = b.height = 160; const q = c.getContext('2d'), p = b.getContext('2d'); let top = 0;
  const face = (x, n, step, name) => { p.save(); p.translate(x, 84); p.strokeStyle = '#2b3036'; p.lineWidth = 3; p.beginPath(); p.arc(0, 0, 73, 0, 7); p.stroke(); p.fillStyle = '#dfe5ea'; p.font = '600 15px "Baloo 2",sans-serif'; p.textAlign = 'center'; p.textBaseline = 'middle'; for (let i = 0; i <= n * 2; i++) { const a = 2.36 + i / n / 2 * 4.71, s = Math.sin(a), k = Math.cos(a), r = i % 2 ? 63 : 58; p.strokeStyle = name && i > n * 1.6 ? '#ff4a3a' : '#dfe5ea'; p.lineWidth = i % 2 ? 1.5 : 3; p.beginPath(); p.moveTo(k * r, s * r); p.lineTo(k * 69, s * 69); p.stroke(); if (!(i % 2)) p.fillText(i / 2 * step, k * 44, s * 44 + 1); } p.font = '500 11px "Baloo 2",sans-serif'; p.fillStyle = '#8f99a3'; p.fillText(name || 'km/h', 0, 34); p.restore(); };
  const hand = (x, f) => { q.save(); q.translate(x, 84); q.rotate(2.36 + clamp(f, 0, 1) * 4.71); q.shadowColor = '#ff5a2a'; q.shadowBlur = 8; q.fillStyle = '#ff6a35'; q.beginPath(); q.moveTo(-12, -3); q.lineTo(62, -1); q.lineTo(62, 1); q.lineTo(-12, 3); q.fill(); q.shadowBlur = 0; q.fillStyle = '#15181b'; q.beginPath(); q.arc(0, 0, 9, 0, 7); q.fill(); q.restore(); };
  return { c, draw(v, max, brake, lights) { const T = max > 40 ? 240 : max > 30 ? 200 : max > 20 ? 160 : 60; if (T !== top) { top = T; p.clearRect(0, 0, 512, 160); face(92, 8, 1, '×1000/min'); face(420, T / 20 > 10 ? T / 40 : T === 60 ? 6 : T / 20, T / 20 > 10 ? 40 : T === 60 ? 10 : 20); }
    const k = Math.abs(v) * 3.6, G = [0, 22, 45, 75, 110, 400], g = G.findIndex((x, i) => k < G[i + 1]), n = .8 + (k - G[g]) / ((g > 3 ? 230 : G[g + 1]) - G[g]) * 2.6 + (g ? .9 : 0); q.clearRect(0, 0, 512, 160); q.drawImage(b, 0, 0); hand(92, n / 8); hand(420, k / T);
    q.textAlign = 'center'; q.textBaseline = 'middle'; q.fillStyle = '#eef3f6'; q.font = '700 58px "Baloo 2",sans-serif'; q.fillText(Math.round(k), 256, 76); q.font = '500 15px "Baloo 2",sans-serif'; q.fillStyle = '#8f99a3'; q.fillText('km/h', 256, 112); q.font = '700 20px "Baloo 2",sans-serif'; q.fillStyle = '#7fd0ff'; q.fillText(v < -.2 ? 'R' : k < 1 ? 'P' : 'D', 256, 26); if (lights) { q.fillStyle = '#4fdc6a'; q.fillRect(206, 138, 14, 9); q.beginPath(); q.arc(220, 142.5, 6, 0, 7); q.fill(); } if (brake) { q.fillStyle = '#ff4030'; q.beginPath(); q.arc(292, 142, 7, 0, 7); q.fill(); } } };
})();
const plate = (g, d, m) => { const o = new THREE.Mesh(new THREE.PlaneGeometry(d.w, d.h), m); o.position.set(...d.at); o.rotation.set(-d.tilt, Math.PI, 0, 'YXZ'); g.add(o); return o; };
// Gets in or out of the seat: figure, hands, displays. v = null: nobody
function sit(v) {
  const K = COCK; if (K.who) { K.who.parent.remove(K.who); K.who.traverse(m => { if (m.isMesh) { m.geometry.dispose(); m.material.dispose(); } }); K.who = null; } for (const o of [K.dial, K.map]) if (o) { o.parent.remove(o); o.geometry.dispose(); } K.dial = K.map = null; K.v = v; if (!v) return;
  const h = CARH[v.k || v.t].in, g = v.g; K.who = driver(g, RM.manT.indexOf(P.g.children[0].material.map), h); K.who.headless = false;
  K.dialM = K.dialM || new THREE.MeshBasicMaterial({ map: Object.assign(new THREE.CanvasTexture(DIAL.c), { colorSpace: THREE.SRGBColorSpace, anisotropy: 4 }), transparent: true }); if (h.dial) K.dial = plate(g, h.dial, K.dialM); if (h.screen) { if (!K.mapM) { const t = new THREE.CanvasTexture($('mini')); t.colorSpace = THREE.SRGBColorSpace; t.repeat.set(1, .54); t.offset.set(0, .23); K.mapM = new THREE.MeshBasicMaterial({ map: t }); } K.map = plate(g, h.screen, K.mapM); } K.V = -1;
}
// Eyes at the head of the driver; the glider keeps its own place
const eyeOf = v => v.t === 'glider' ? [0, 1.1, 1.2] : v.bus ? [-.86, 1.72, 1.3] /* window seat behind the front door */ : CARH[v.k || v.t].in.eye;
// Is there a cabin to look at? Until it is loaded, the vehicle stays hidden while looking through the eyes of the driver
function cockpit(v, fp, dt) {
  const K = COCK, car = v && v.t !== 'glider' && !v.bus ? v : null, n = car && carNear(car.k || car.t); if (K.v && K.v !== car) { shell(K.v, false, true); sit(null); } if (!car) return;
  if (n && K.v !== car) sit(car); if (n && !car.g.kind) inner(car); shell(car, fp, !!n); if (!n) return;
  const a = -(car.st || 0) * 1.7; car.g.steer.rotation.z = -a; K.who.hold(-a); K.who.visible = !fp || Math.cos(yaw - car.a) > -.1; /* looking back over the shoulder */ if (K.who.headless !== fp) { K.who.headless = fp; K.who.head.scale.setScalar(fp ? .001 : 1); }
  const night = NIGHT_ > .3, s = Math.round(Math.abs(car.v) * 7.2) + (night ? 1e3 : 0) + (car.v < -.2 ? 2e3 : 0) + (car.brake ? 4e3 : 0); if (s !== K.V && K.dial) { K.V = s; DIAL.draw(car.v, car.max, car.brake, night); K.dialM.map.needsUpdate = true; } K.dialM.color.setScalar(night ? .4 : 1); if (K.map) { K.mapM.color.setScalar(night ? .17 : .95); if ((K.t -= dt) < 0) { K.t = .1; K.mapM.map.needsUpdate = true; } }
}
// The tractor has a body of its own (realTractor), only the cabin comes from the file
function inner(v) { const g = v.g, k = v.t, n = CNEAR[k]; if (g.cab) return; g.cab = new THREE.Mesh(n.b, carMat(v.col)); g.cab.castShadow = false; const o = g.pane; cabin(g, k); if (o) g.pane = o; g.add(g.cab); }
// What is seen of the vehicle: fp = from the driver's seat
function shell(v, fp, there) { const g = v.g; if (g.kind) { g.body.visible = there || !fp; for (const w of g.W) w.visible = there || !fp; return; } const hide = fp && !there; g.children.forEach(o => { if (o === g.cab || o === g.steer || o === COCK.who || o === COCK.dial || o === COCK.map || o.isSprite || o === g.pool || o === g.pane) return; o.visible = !hide; }); }

// ---- every car can be driven ---------------------------------------------------------
// PARKED = cars beside the road and in the driveways: { m: mesh, k, col, c: what one bumps into, x, z }. One that is borrowed leaves this list and becomes one of VEH, with loan = where it goes back to
const PARKED = [], LOANS = [], MOVERS = [], LOANL = { g: Object.assign(new THREE.Group(), { lights: CARH.hatch.lamps }), x: 0, z: 0, a: 0 };
function park(scene, near, k, col, x, y, z, rot, c) { const m = new THREE.Mesh(carWhole(k, 2), carMat(col)); m.position.set(x, y, z); m.rotation.copy(rot); m.castShadow = true; scene.add(m); near(m, 110); PARKED.push({ m, k, col, c, x, y, z, l: 2 }); }
const dropCol = c => { for (const L of GRID.values()) { const i = L.indexOf(c); if (i >= 0) L.splice(i, 1); } };
function borrow(q) {
  const n = q.npc, k = n ? n.g.kind : q.k, col = n ? n.g.col : q.col, [max, acc] = CARV[k], g = realCar(k, col), v = { t: CARB[k] || k === 'van' ? k : 'car', ...CARB[k], k, n: CARN[k], col, max, acc, g, v: 0, st: 0, p: n ? n.p : q.m.rotation.x, b: n ? n.b : q.m.rotation.z, x: n ? n.x : q.x, z: n ? n.z : q.z, y: n ? n.y : q.y, a: n ? n.a : q.m.rotation.y, loan: q };
  Object.assign(v, { hx: v.x, hz: v.z, ha: v.a }); g.traverse(m => m.layers.enable(1)); scene.add(g); VEH.push(v); LOANS.push(v); MOVERS.push(v); g.lod(Math.min(1, q.l || 1));
  if (n) away(n); else { q.m.visible = false; scene.remove(q.m); q.near = world.near.find(o => o.m === q.m); world.near.splice(world.near.indexOf(q.near), 1); PARKED.splice(PARKED.indexOf(q), 1); dropCol(q.c); SH.stale = true; }
  if (LOANS.length > 5) { const o = LOANS.find(o => o !== v && Math.hypot(o.x - v.x, o.z - v.z) > 120); if (o) giveBack(o); } return v;
}
// back to its place, or gone if it came out of the traffic
function giveBack(v) { const q = v.loan; for (const L of [VEH, LOANS, MOVERS]) L.splice(L.indexOf(v), 1); if (COCK.v === v) sit(null); scene.remove(v.g); if (!q.m) return; scene.add(q.m); q.near.f = null; q.m.material = carMat(q.col); q.m.visible = false; world.near.push(q.near); PARKED.push(q); addCol(q.c); SH.stale = true; }
// The next car of the traffic comes from far away
function away(n) { const N = n.way.length, me = ride || P; let b = n.i, best = -1; for (let i = 4; i < N - 4; i += 6) { const p = n.way[i], d = Math.min(Math.hypot(p[0] - me.x, p[1] - me.z), 400), o = NPC.some(o => o !== n && Math.hypot(o.x - p[0], o.z - p[1]) < 40); if (!o && d > best) { best = d; b = i; } } n.i = b; n.v = n.max; n.g.visible = false; n.w = 0; [n.x, n.z] = n.way[Math.floor(b)]; }
// the car next to the player that nobody has got into yet
function carBeside() { let b = 3.4, q = null; for (const o of PARKED) { const d = Math.hypot(P.x - o.x, P.z - o.z); if (d < b) { b = d; q = o; } } b = q ? b : 5.2; for (const n of NPC) if (!n.bus && !n.idle && n.v < 1.6) { const d = Math.hypot(P.x - n.x, P.z - n.z); if (d < b) { b = d; q = { npc: n }; } } return q; }
// Shapes, lamps and drivers by distance. A car close up has eight times the triangles of the next shape, so only the nearest few get it (carN = how near that is, their files are loaded a little earlier), at the lowest quality only what the player drives.
// CARD = for level 0, 1, 2: how many close up, how near at most, and up to where the medium shape goes
const CARD = LOWEND ? [[0, 0, 26], [2, 14, 50], [4, 24, 100]] : [[0, 0, 45], [6, 18, 80], [10, 32, 160]];
let carT = 0, carN = 0; function carsStep(fp, dt) {
  const [most, close, far] = CARD[ql], tick = (carT -= dt) < 0; if (tick) { carT = .12; carN = 0; if (most) { const L = []; for (const l of [PARKED, VEH, NPC]) for (const o of l) { const k = o.g ? (l === VEH || o.g.visible) && o.g.kind : o.k, d = o === ride ? 0 : Math.hypot(o.x - camP.x, o.z - camP.z); if (k && d < close + 11) L.push([d, k]); } L.sort((a, b) => a[0] - b[0]); for (const q of L.slice(0, most)) carNear(q[1]); carN = Math.min(close, L[most] ? L[most][0] : close); } }
  const lvl = d => d < carN ? 0 : d < far ? 1 : 2, lit = NIGHT_ > .2 ? 1 : 0, at = o => Math.hypot(o.x - camP.x, o.z - camP.z);
  for (const v of VEH) if (v.g.kind) { v.g.lod(v === ride ? 0 : lvl(at(v))); v.g.light(v === ride ? lit + (v.brake ? 2 : 0) : 0); } else if (v.t === 'tractor' && at(v) < 40 && carNear('tractor')) inner(v);
  for (const n of NPC) if (n.g.visible) { const g = n.g, d = at(n), l = g.lod(n === ride ? 0 : lvl(d)); if (n.bus) { const on = !(l && fp && n === ride); /* false: the cabin is not there yet */ if (g.body.visible !== on) for (const o of [g.body, ...g.W]) o.visible = on; } g.light(lit + (n.v < n.max * .5 && !n.bus || n.bus && n.v < 1 ? 2 : 0)); if (!l) { if (!g.who) { const w = RM.manT[g.whoN = g.whoN === undefined ? FOLK[(NPC.indexOf(n) * 3 + 1) % FOLK.length].n : g.whoN]; if (w.image) { g.who = driver(g, g.whoN, CARH[g.kind].in); } else RM.man(g.whoN).catch(() => {}); } else { g.steer.rotation.z = -(n.st || 0); g.who.visible = !!RM.manT[g.whoN].image; } } else if (g.who) g.who.visible = false; }
  if (tick) for (const q of PARKED) { const d = at(q), l = lvl(d); if (l === q.l || !l && !carNear(q.k)) continue; q.l = l; q.m.geometry = carWhole(q.k, l); if (!l && !q.pane && CNEAR[q.k].g) { q.pane = new THREE.Mesh(CNEAR[q.k].g, paneMat()); q.pane.renderOrder = 2; q.m.add(q.pane); } if (q.pane) q.pane.visible = !l; }
  cockpit(ride, fp, dt); const v = ride && ride.loan ? ride : null; if (v) Object.assign(LOANL, { x: v.x, z: v.z, a: v.a });
}
