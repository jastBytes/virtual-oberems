// Cars, people, sheep, fox, squirrel and the glider. Cars, people and animals (also those of birds.js) come from files made by tools/models/, loaded in index.html (REALM)
'use strict';
const RM = (() => {
  const open = b => { const n = new DataView(b).getUint32(0, true); return { h: JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), get: (T, [at, len]) => new T(b, 4 + n + at, len) }; };
  const tex = im => { const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = LOWEND ? 2 : 8; t.needsUpdate = true; return t; };
  // whole numbers in the file -> plain floats
  const geo = (F, m) => { const g = new THREE.BufferGeometry(), f = (T, r, s, k, d) => { const a = F.get(T, r), o = new Float32Array(m.n * k); for (let i = 0; i < m.n; i++) for (let j = 0; j < k; j++) o[i * k + j] = a[i * d + j] * s; return new THREE.BufferAttribute(o, k); }; g.setIndex(new THREE.BufferAttribute(F.get(Uint16Array, m.i), 1)); g.setAttribute('position', f(Int16Array, m.pos, m.q || 1e-4, 3, 3)); g.setAttribute('normal', f(Int8Array, m.nrm, 1 / 127, 3, 4)); g.setAttribute('uv', f(Uint16Array, m.uv, 1 / 65535, 2, 2)); return g; };
  return { C: open(REALM.cars), P: open(REALM.people), A: open(REALM.animals), carT: tex(REALM.carT), busT: tex(REALM.busT), manT: REALM.manT.map(tex), geo };
})();

// ---- cars: hatch | estate | hybrid | van | bus (own picture). Alpha of the picture: 1 = paint in the vertex colour, .5 = glass, 0 = anything else
const RCAR = {}, CARM = {}, carMat = (k = 'carT') => CARM[k] = CARM[k] || shiny(patch(new THREE.MeshPhysicalMaterial({ map: RM[k], vertexColors: true, roughness: .4, metalness: .1, clearcoat: .9, clearcoatRoughness: .06 }), 'rcar', {
  fc: 'vec4 ct=texture2D(map,vMapUv);float pm=smoothstep(.72,.95,ct.a),gl=1.-smoothstep(.12,.24,abs(ct.a-.5));diffuseColor=vec4(ct.rgb*mix(vec3(1.),vColor.rgb*(.55+.45*vColor.rgb),pm),1.);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8,.85,.93),uSnow*.55*pm*smoothstep(.75,.97,normalize(vWn).y));',
  fr: 'roughnessFactor=mix(mix(.62,.4,pm),.06,gl);', fl: 'material.clearcoat*=max(pm,gl*.6);float dl=mix(.3,1.,max(pm,gl));material.specularColor*=dl;material.specularColorBlended*=dl;material.specularF90*=dl;',
  // paint and glass mirror the surroundings: the cube picture near the player, elsewhere (and on weak devices) sky and dark ground. The pictures are finished ones, cM turns them back into light
  fh: 'uniform samplerCube uCa,uCb;uniform float uCw;uniform vec4 uCx;vec3 cM(vec3 c){c=pow(clamp(c,0.,.98),vec3(2.2));return c/(1.12-c);}',
  fo: 'float mi=max(pm,gl)*(1.-uSnow*.5*pm);if(mi>.02){vec3 V=normalize(vWp-uCam),N=normalize(vWn);if(dot(V,N)>0.)N=-N;vec3 r=reflect(V,N),e=mix(vec3(.05,.05,.045),skyR(r),smoothstep(-.06,.05,r.y))*max(uDay,.02);float k=uCx.w*smoothstep(70.,30.,distance(vWp,uCx.xyz));if(k>0.)e=mix(e,cM(mix(textureLod(uCa,r,0.).rgb,textureLod(uCb,r,0.).rgb,uCw)),k);float F=(mix(.055,.1,gl)+.9*pow(1.-max(dot(-V,N),0.),4.5))*mi;gl_FragColor.rgb=mix(gl_FragColor.rgb,e,min(F,1.));if(uLg.w>0.)gl_FragColor.rgb+=lampS(vWp,r)*(.12+F)*mi;}' }));
// The blurred sky light no longer counts for the clear coat, the sharp mirror replaces it
function shiny(m) { const old = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { old(s, r); s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\nclearcoatRadiance*=0.;'); }; return m; }
const realKind = col => ['hatch', 'estate', 'hybrid'][parseInt(col.slice(1), 16) % 3];
function realParts(kind, col) { const m = RM.C.h.cars[kind], key = kind + col; if (!RCAR[key]) { const c = LC(col), G = k => { const b = RCAR[kind + k] = RCAR[kind + k] || RM.geo(RM.C, m[k]), g = b.clone(), n = b.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) a.set([c.r, c.g, c.b], i * 3); g.setAttribute('color', new THREE.BufferAttribute(a, 3)); return g; }; RCAR[key] = { body: G('body'), wheel: G('wheel'), m }; } return RCAR[key]; }
function realCar(kind, col) {
  const { body, wheel, m } = realParts(kind, col), g = new THREE.Group(), add = q => { const o = new THREE.Mesh(q, carMat(kind === 'bus' ? 'busT' : 'carT')); o.castShadow = true; g.add(o); return o; }; add(body); g.W = []; g.lamp = m.len / 2;
  for (const [x, y, z] of m.w) { const w = new THREE.Group(), o = add(wheel); if (x < 0) o.rotation.y = Math.PI; w.add(o); w.position.set(x, y, z); w.rotation.order = 'YXZ'; g.add(w); g.W.push(w); } return g;
}
// Line bus with everything bus.js moves: lamps, lit windows and destination displays
function realBus() {
  const g = realCar('bus', '#ffffff'), L = 4.7, lamps = new THREE.Group(), lg = new THREE.CircleGeometry(.075, 16); g.lamp = new THREE.MeshBasicMaterial({ color: 0xffffff }); for (const x of [-.92, -.71, .71, .92]) { const o = new THREE.Mesh(lg, g.lamp); o.position.set(x, .625, L + .012); lamps.add(o); } g.add(lamps); g.lamps = lamps;
  // passenger room at night: ceiling lights, poles and seat backs; invented and empty
  const c = document.createElement('canvas'); c.width = 256; c.height = 192; const q = c.getContext('2d'), gr = q.createLinearGradient(0, 0, 0, 192); gr.addColorStop(0, '#fff3d2'); gr.addColorStop(.14, '#d9bf8d'); gr.addColorStop(.7, '#a58a60'); gr.addColorStop(1, '#5a4a36'); q.fillStyle = gr; q.fillRect(0, 0, 256, 192); q.fillStyle = '#fffbe9'; q.fillRect(0, 10, 256, 7); q.fillStyle = '#20414a'; for (const x of [18, 100, 182]) { q.beginPath(); q.roundRect(x, 108, 50, 100, 12); q.fill(); } q.fillStyle = '#e2aa3c'; q.fillRect(84, 14, 5, 178); q.fillRect(0, 34, 256, 4); q.fillStyle = 'rgba(20,18,14,.85)'; q.fillRect(0, 60, 256, 3);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; g.win = new THREE.MeshBasicMaterial({ map: t }); g.wins = new THREE.Group(); const P = RM.C.h.cars.bus.panes;
  for (const [k, S] of [[1, P.left], [-1, P.right]]) for (const [a, b] of S) { const p = new THREE.PlaneGeometry(b - a - .06, 1.1), u = p.attributes.uv; for (let i = 0; i < 4; i++) u.setX(i, u.getX(i) * (b - a) / 1.45); const o = new THREE.Mesh(p, g.win); o.position.set(k * 1.222, 1.86, (a + b) / 2); o.rotation.order = 'YXZ'; o.rotation.set(-.033, k * Math.PI / 2, 0); g.wins.add(o); }
  g.add(g.wins); g.at = [[0, 2.54, L - .106, -.09, 0], [-1.217, 2.33, 2.525, -.033, -Math.PI / 2, .74]]; return g;
}
// car and wheels in one geometry (parked cars)
function realStatic(kind, col) {
  const g = realCar(kind, col), A = { position: [], normal: [], uv: [], color: [] }, I = [], v = new THREE.Vector3(); g.updateMatrixWorld(true); let n = 0;
  g.traverse(o => { if (!o.isMesh) return; const G = o.geometry.attributes, c = G.position.count; for (let i = 0; i < c; i++) { A.position.push(...v.fromBufferAttribute(G.position, i).applyMatrix4(o.matrixWorld)); A.normal.push(...v.fromBufferAttribute(G.normal, i).transformDirection(o.matrixWorld)); A.uv.push(G.uv.getX(i), G.uv.getY(i)); A.color.push(G.color.getX(i), G.color.getY(i), G.color.getZ(i)); } for (const i of o.geometry.index.array) I.push(i + n); n += c; });
  const q = new THREE.BufferGeometry(); for (const k in A) q.setAttribute(k, new THREE.BufferAttribute(new Float32Array(A[k]), k === 'uv' ? 2 : 3)); q.setIndex(I); return q;
}

// Our own tractor: bonnet, glass cab, tyres with lugs. Plain vertex colours in the PAINT material
const RTYRE = {};
function realTractor(col) {
  const g = new THREE.Group(), S = new Soft(), G = new Geo(), blk = '#17191b', dark = '#25282b', glass = '#0b0f12', rim = '#c9c6b4';
  S.hull([[.12, 1.27, .3, .37], [.2, 1.27, .33, .4], [1.2, 1.24, .31, .38], [1.72, 1.19, .28, .35], [1.86, 1.15, .22, .3], [1.92, 1.1, .14, .24]], 6, col, 28);
  S.hull([[-1.45, .84, .14, .3], [-1.4, .84, .22, .34], [.2, .84, .2, .3], [1.55, .82, .16, .2], [1.62, .82, .1, .16]], 5, dark); G.box(0, .5, 1.25, 1.2, .14, .16, dark); G.box(0, .68, -.9, 1.3, .24, .24, dark); // engine and axles
  G.box(0, .92, 1.88, .44, .3, .06, blk); for (let i = 0; i < 4; i++) G.box(0, .97 + i * .07, 1.915, .4, .015, .01, '#4a4e52'); G.box(0, .62, 1.78, .5, .28, .3, dark); for (const k of [-1, 1]) { G.box(k * .385, 1.12, .95, .012, .26, .8, blk); for (let i = 0; i < 6; i++) G.box(k * .392, 1.14, .6 + i * .13, .01, .22, .03, '#3c4043'); G.box(k * .19, 1.27, 1.885, .13, .08, .05, '#eef1f2'); }
  // cab: glass inside a slim frame, doors reach down to the step
  S.hull([[-1.42, 1.76, .5, .56], [-1.38, 1.76, .54, .6], [.06, 1.74, .56, .6], [.1, 1.74, .52, .56]], 12, glass, 28); for (const k of [-1, 1]) { for (const z of [-1.42, -.62, .1]) G.box(k * .6, 1.16, z, .06, 1.16, .06, blk); G.box(k * .6, 1.14, -.66, .05, .06, 1.5, blk); G.box(k * .6, .52, -.02, .34, .05, .34, blk); G.box(k * .6, .74, -.02, .3, .04, .3, blk); G.box(k * .5, .8, -.05, .3, .38, .4, dark); G.box(k * .82, 1.72, .2, .16, .28, .05, blk); G.box(k * .7, 1.96, .16, .24, .03, .03, blk); }
  S.hull([[-1.56, 2.37, .05, .6], [-1.5, 2.38, .1, .68], [.18, 2.38, .1, .68], [.27, 2.36, .05, .6]], 7, col, 28); for (const k of [-1, 1]) { G.box(k * .5, 2.3, .26, .16, .08, .05, '#eef1f2'); G.box(k * .95, 1.55, -1.52, .16, .09, .04, '#a3160f'); }
  S.tube(.46, 1.3, 2.35, .62, .045, .04, '#33373a', 10); G.box(0, 1.1, -1.5, .5, .1, .05, '#e9e9e4');
  // mudguards
  for (const k of [-1, 1]) for (let i = 0; i < 12; i++) { const P = (t, x) => { const a = .25 + t / 12 * 2.3; return [k * x, .8 + Math.sin(a) * .9, -.9 + Math.cos(a) * .9]; }; G.quad(P(i, .62), P(i, 1.12), P(i + 1, 1.12), P(i + 1, .62), col); const q = [P(i, .62), P(i + 1, .62)]; G.quad(q[0], q[1], [k * .62, .85, -.9], [k * .62, .85, -.9], dark); }
  const tyre = (r, w) => { const T = new Geo(), n = 40, P = (i, x, q) => { const a = i / n * 6.28319; return [x, Math.sin(a) * q, Math.cos(a) * q]; }, pr = [[-.5, .62], [-.52, .72], [-.5, .88], [-.4, .95], [.4, .95], [.5, .88], [.52, .72], [.5, .62]]; for (let i = 0; i < n; i++) { for (let j = 0; j < 7; j++) T.quad(P(i, pr[j][0] * w, pr[j][1] * r), P(i, pr[j + 1][0] * w, pr[j + 1][1] * r), P(i + 1, pr[j + 1][0] * w, pr[j + 1][1] * r), P(i + 1, pr[j][0] * w, pr[j][1] * r), '#1b1c1d'); for (const s of [-1, 1]) for (const [x0, r0, x1, r1, c] of [[.5, .62, .42, .6, rim], [.42, .6, .2, .5, rim], [.2, .5, .16, .2, rim], [.16, .2, .3, .17, rim], [.3, .17, .3, .001, dark]]) T.quad(P(i, s * x0 * w, r0 * r), P(i + 1, s * x0 * w, r0 * r), P(i + 1, s * x1 * w, r1 * r), P(i, s * x1 * w, r1 * r), c); }
    for (let i = 0; i < 20; i++) for (const s of [-1, 1]) { const a = i * 2 + (s > 0 ? 1 : 0), L = [P(a, s * .5 * w, r * .93), P(a + .55, s * .5 * w, r * .93), P(a + 1.5, s * .02 * w, r), P(a + .95, s * .02 * w, r)], U = L.map((p, q) => { const f = (q < 2 ? .985 : 1) * r / Math.hypot(p[1], p[2]); return [p[0], p[1] * f, p[2] * f]; }), B = L.map(p => [p[0], p[1] * .92, p[2] * .92]); T.quad(...U, '#232425'); for (let q = 0; q < 4; q++) T.quad(B[q], B[(q + 1) % 4], U[(q + 1) % 4], U[q], '#151617'); } return T.make(); };
  g.W = []; for (const [k, z] of [[1, 1.25], [-1, 1.25], [1, -.9], [-1, -.9]]) { const r = z < 0 ? .8 : .52, w = new THREE.Mesh(RTYRE[r] = RTYRE[r] || tyre(r, z < 0 ? .46 : .32), RTYRE.m = RTYRE.m || LMat({ vertexColors: true, side: THREE.DoubleSide, roughness: .7 })); w.castShadow = true; w.rotation.order = 'YXZ'; w.position.set(k * (z < 0 ? .87 : .72), r, z); g.add(w); g.W.push(w); }
  S.add(G); const m = new THREE.Mesh(S.make(), PAINT); m.castShadow = true; g.add(m); return g;
}

// ---- people: one skeleton for all, each with own proportions; the movements belong to men and women
const randomPerson = () => Math.floor(Math.random() * RM.P.h.who.length);
function realPerson(n) {
  const F = RM.P, h = F.h, w = h.who[n % h.who.length], g = new THREE.Group(), geo = RM.geo(F, w), B = h.bones.map((k, i) => { const b = new THREE.Bone(), r = w.rest[i]; b.name = k; b.position.set(r[0], r[1], r[2]); b.quaternion.set(r[3], r[4], r[5], r[6]); return b; });
  geo.setAttribute('skinIndex', new THREE.BufferAttribute(F.get(Uint8Array, w.si), 4)); geo.setAttribute('skinWeight', new THREE.BufferAttribute(F.get(Uint8Array, w.sw), 4, true));
  const mt = LMat({ map: RM.manT[n % h.who.length], alphaTest: .45, side: THREE.DoubleSide, roughness: .82 }), m = new THREE.SkinnedMesh(geo, mt); B.forEach((b, i) => (h.parent[i] < 0 ? m : B[h.parent[i]]).add(b)); m.updateMatrixWorld(true); m.bind(new THREE.Skeleton(B)); m.castShadow = true; m.frustumCulled = false; g.add(m);
  const mx = new THREE.AnimationMixer(m), A = {}, S = {}, nb = B.length, y0 = F.get(Float32Array, h.clips[w.sex + 'Idle'].p)[1];
  const clip = (name, only) => { const c = h.clips[w.sex + name], t = only === undefined ? F.get(Float32Array, c.t) : [0, 1], Q = F.get(Int16Array, c.q), P = F.get(Float32Array, c.p), at = i => only === undefined ? i : only, N = t.length, T = [];
    B.forEach((b, j) => { const v = new Float32Array(N * 4); for (let i = 0; i < N; i++) for (let k = 0; k < 4; k++) v[i * 4 + k] = Q[(at(i) * nb + j) * 4 + k] / 32767; T.push(new THREE.QuaternionKeyframeTrack(b.name + '.quaternion', t, v)); });
    const p = new Float32Array(N * 3); for (let i = 0; i < N; i++) p.set([P[at(i) * 3], P[at(i) * 3 + 1] - y0 + w.rest[0][1], P[at(i) * 3 + 2]], i * 3); T.push(new THREE.VectorKeyframeTrack(B[0].name + '.position', t, p)); return new THREE.AnimationClip(name, -1, T); };
  for (const [k, c] of [['Idle', clip('Idle')], ['Walk', clip('Walk')], ['Run', clip('Run')], ['Jump', clip('Run', 3)]]) { A[k] = mx.clipAction(c); A[k].play(); S[k] = k === 'Idle' ? 1 : 0; A[k].setEffectiveWeight(S[k]); }
  const vw = h.clips[w.sex + 'Walk'].v, vr = h.clips[w.sex + 'Run'].v; mx.setTime(Math.random() * 9);
  g.walk = (v, dt, air) => { const to = air ? 'Jump' : v > 2.6 ? 'Run' : v > .25 ? 'Walk' : 'Idle', k = 1 - Math.exp(-dt * 9); for (const q in S) { S[q] += ((q === to ? 1 : 0) - S[q]) * k; if (S[q] < .002) S[q] = 0; A[q].setEffectiveWeight(S[q]); } A.Walk.setEffectiveTimeScale(clamp(v / vw, .6, 1.8)); A.Run.setEffectiveTimeScale(clamp(v / vr, .8, 2)); mx.update(dt); };
  return g;
}

// ---- sheep and glider: made here, without files ------------------------------------
// Smooth table: rows [x, a, b, ...] -> f(x) = [a, b, ...] without overshooting
const curve = T => x => { x = clamp(x, T[0][0], T[T.length - 1][0]); let i = 0; while (i < T.length - 2 && x > T[i + 1][0]) i++; const A = T[i], B = T[i + 1], h = B[0] - A[0], t = (x - A[0]) / h, sl = (j, k) => j < 0 || j > T.length - 2 ? null : (T[j + 1][k] - T[j][k]) / (T[j + 1][0] - T[j][0]), tn = (p, q) => p === null ? q : q === null ? p : p * q <= 0 ? 0 : 2 * p * q / (p + q); return A.slice(1).map((a, n) => { const k = n + 1, m = sl(i, k), d0 = tn(sl(i - 1, k), m), d1 = tn(m, sl(i + 1, k)), b = B[k]; return a * (1 + 2 * t) * (1 - t) ** 2 + b * t * t * (3 - 2 * t) + h * (d0 * t * (1 - t) ** 2 - d1 * t * t * (1 - t)); }); };
class Skin {
  constructor() { Object.assign(this, { p: [], n: [], u: [], c: [], b: [], w: [], o: [], ix: [] }); }
  // Patch of nu x nv cells; f(i / nu, j / nv) = { p, u: place in the picture, c: colour, b: [bone, bone, share of the second], l: length of the wool, n: its own normal }. It looks away from its middle, inv = towards it. sharp = no common normal along the seam
  grid(nu, nv, f, { inv = false, sharp = false, shells = 0 } = {}) {
    const V = [], I = [], M = [0, 0, 0]; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const q = f(i / nu, j / nv); V.push(q); q.p.forEach((v, k) => { M[k] += v; }); } M.forEach((v, k) => { M[k] = v / V.length; });
    const N = V.map(() => [0, 0, 0]), w = nu + 1, F = []; let out = 0; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * w + i; F.push([a, a + 1, a + w + 1], [a, a + w + 1, a + w]); }
    for (const t of F) { const [A, B, C] = t.map(i => V[i].p), e = B.map((v, k) => v - A[k]), g = C.map((v, k) => v - A[k]), n = [e[1] * g[2] - e[2] * g[1], e[2] * g[0] - e[0] * g[2], e[0] * g[1] - e[1] * g[0]]; if (Math.hypot(...n) < 1e-10) continue; I.push(t); out += n.reduce((s, v, k) => s + v * (A[k] - M[k]), 0); for (const i of t) n.forEach((v, k) => { N[i][k] += v; }); }
    const s = out < 0 !== inv ? -1 : 1; if (!sharp) { const K = new Map(), key = q => q.p.map(v => Math.round(v * 1e4)).join(); V.forEach((q, i) => { const k = key(q), a = K.get(k); if (a) a.forEach((v, t) => { a[t] = v + N[i][t]; }); else K.set(k, [...N[i]]); }); V.forEach((q, i) => { N[i] = K.get(key(q)); }); } V.forEach((q, i) => { if (q.n) N[i] = q.n.map(v => v * s); });
    for (let k = 0; k <= shells; k++) { const at = this.p.length / 3; V.forEach((q, i) => { const L = Math.hypot(...N[i]) || 1, n = N[i].map(v => v * s / L), h = shells ? k / shells : -1, d = shells ? h * q.l : 0; this.p.push(...q.p.map((v, t) => v + n[t] * d)); this.n.push(...n); this.u.push(...(q.u || [0, 0])); this.c.push(q.c.r, q.c.g, q.c.b); this.o.push(...q.p, h); const [a = 0, b = 0, m = 0] = q.b || []; this.b.push(a, b, 0, 0); this.w.push(1 - m, m, 0, 0); }); for (const [a, b, c] of I) this.ix.push(at + a, at + (s > 0 ? b : c), at + (s > 0 ? c : b)); }
    return this;
  }
  ball(x, y, z, r, c, b, k = [1, 1, 1]) { return this.grid(8, 6, (u, v) => ({ p: [x + Math.sin(v * Math.PI) * Math.sin(u * 6.28319) * r * k[0], y + Math.cos(v * Math.PI) * r * k[1], z + Math.sin(v * Math.PI) * Math.cos(u * 6.28319) * r * k[2]], c, b })); }
  make(skin) { const g = new THREE.BufferGeometry(), A = (k, a, n) => g.setAttribute(k, new THREE.Float32BufferAttribute(a, n)); A('position', this.p, 3); A('normal', this.n, 3); A('color', this.c, 3); if (skin) { A('wo', this.o, 4); g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(this.b, 4)); A('skinWeight', this.w, 4); } else A('uv', this.u, 2); g.setIndex(this.ix); return g; }
}

// Sheep like the Rhoen breed of Hesse: black head without wool, white legs. The fleece is a stack of shells with holes, one draw call and one skeleton for everything
let SHEEPG = null;
const SHB = [[0, 0, 0], [0, .6, .3], [0, .289, .306], [.11, .5, .27], [-.11, .5, .27], [.12, .52, -.36], [-.12, .52, -.36], [0, -.24, -.005], [0, -.24, -.005], [0, -.2, -.085], [0, -.2, -.085]], SHP = [-1, 0, 1, 0, 0, 0, 0, 3, 4, 5, 6];
function sheepGeo() {
  const S = new Skin(), sh = LOWEND ? 5 : 9, q = LOWEND ? .7 : 1, n = v => Math.round(v * q), wool = LC('#cdc5b2'), dirt = LC('#8f7f64'), black = LC('#0f0f10'), grey = LC('#232224'), white = LC('#b5ad9d'), pink = LC('#7a5d52'), mix = (a, b, t) => a.clone().lerp(b, clamp(t, 0, 1)), at = i => { const o = [0, 0, 0]; for (; i > 0; i = SHP[i]) SHB[i].forEach((v, k) => { o[k] += v; }); return o; };
  const wob = (x, y, z) => .5 * Math.sin(x * 23 + y * 9) * Math.sin(y * 21 - z * 8) + .5 * Math.sin(z * 19 + x * 11) * Math.sin(y * 17 + z * 5 + 2);
  const ring = (a, w, h) => [Math.sin(a) * w, Math.cos(a) * h], B = curve([[-.62, .6, .012, .012], [-.6, .605, .1, .09], [-.54, .6, .175, .155], [-.42, .59, .222, .2], [-.2, .575, .232, .222], [.05, .57, .232, .23], [.25, .58, .23, .212], [.38, .6, .205, .175], [.46, .62, .14, .12], [.49, .62, .012, .012]]);
  S.grid(n(30), n(26), (u, v) => { const z = -.065 - Math.cos(v * Math.PI) * .555, [y, h, w] = B(z), [x, t] = ring(u * 6.28319, w, h), k = 1 + .055 * wob(x, t, z); return { p: [x * k, y + t * k, z], c: mix(wool, dirt, -.3 - t * 3.2 + (z < -.5 ? .35 : 0)), b: [0], l: .038 }; }, { shells: sh });
  // neck: from the chest up to the head, bends between body and head
  const [, ny, nz] = at(1), [, hy, hz] = at(2), dy = hy - ny, dz = hz - nz, L = Math.hypot(dy, dz), NK = curve([[-.35, .17, .15], [0, .165, .145], [.35, .13, .112], [.7, .098, .084], [.95, .08, .07], [1.02, .05, .045]]);
  S.grid(n(22), n(14), (u, v) => { const t = lerp(-.35, 1.02, v), [h, w] = NK(t), [x, d] = ring(u * 6.28319, w, h), k = 1 + .05 * wob(x, d, t); return { p: [x * k, ny + dy * t + d * k * dz / L, nz + dz * t - d * k * dy / L], c: mix(wool, dirt, -.2 - d * 2 - t * .3), b: t < .35 ? [0, 1, clamp((t + .3) / .65, 0, 1)] : [1, 2, clamp((t - .75) / .5, 0, .5)], l: .036 * (1 - .75 * Math.max(0, t) ** 2) }; }, { shells: sh });
  // tail
  S.grid(n(10), n(8), (u, v) => { const [x, d] = ring(u * 6.28319, .036 * Math.sin(.35 + v * 2.6), .034 * Math.sin(.35 + v * 2.6)); return { p: [x, .72 - v * .3, -.6 - Math.sin(v * 2.4) * .035 + d], c: mix(wool, dirt, v * .8), b: [0], l: .024 }; }, { shells: sh });
  // head: its axis runs from the poll to the muzzle, forward and down
  const ca = Math.cos(.62), sa = Math.sin(.62), HD = curve([[-.07, 0, .01, .01], [-.055, 0, .045, .04], [0, .004, .074, .062], [.06, .002, .076, .062], [.12, -.006, .064, .049], [.18, -.012, .05, .038], [.225, -.014, .043, .035], [.25, -.016, .034, .03], [.262, -.018, .008, .008]]), HP = (x, d, t) => [x, hy + d * ca - t * sa, hz + t * ca + d * sa];
  S.grid(n(22), n(24), (u, v) => { const t = lerp(-.07, .262, .5 - Math.cos(v * Math.PI) / 2), [o, h, w] = HD(t), a = u * 6.28319, [x, d] = ring(a, w, h), m = t > .2 && d < -.012 && d > -.02 ? .4 : 1; return { p: HP(x * (d < 0 ? .9 : 1), o + d, t), c: mix(black, grey, (t - .14) * 5).multiplyScalar(m), b: [2] }; });
  for (const k of [-1, 1]) {
    S.ball(...HP(k * .052, .026, .07), .0165, LC('#080706'), [2]).ball(...HP(k * .056, .03, .072), .0125, LC('#6a4c1e'), [2]).ball(...HP(k * .0635, .031, .074), .0062, LC('#000000'), [2], [.6, .7, 1.5]).ball(...HP(k * .017, .008, .252), .0085, LC('#050404'), [2], [1, .7, .8]);
    // ear: a leaf, hollow in front
    for (const inv of [false, true]) S.grid(6, 8, (u, v) => { const s = (u - .5) * 2, w = .034 * Math.sin(Math.PI * (.12 + v * .88)) ** .7, e = v * .125; return { p: HP(k * (.05 + e), .042 - e * .3 + s * w * .8, -.005 - e * .22 - (1 - s * s) * .014 * (1 - v)), c: inv ? mix(black, pink, .45 * (1 - s * s)) : black, b: [2] }; }, { inv });
    // legs: short hair, a real knee and hock, split hooves
    for (const hind of [0, 1]) {
      const i = 3 + hind * 2 + (k > 0 ? 0 : 1), [x, y, z] = at(i), [, ky, kz] = at(i + 4), foot = kz + (hind ? .045 : .012);
      const J = hind ? [[y + .1, z + .02, .085, .05], [y, z + .015, .082, .05], [y - .1, z - .025, .055, .036], [ky + .03, kz - .005, .032, .024], [ky, kz - .004, .03, .0235], [ky - .05, kz + .006, .0215, .0185], [.14, foot - .012, .0185, .0165], [.085, foot - .004, .0235, .021], [.055, foot + .008, .02, .019], [.04, foot + .014, .023, .023]] : [[y + .08, z, .07, .044], [y, z, .06, .04], [y - .12, z - .004, .038, .029], [ky + .03, kz, .029, .0245], [ky, kz + .002, .0295, .026], [ky - .04, kz, .021, .019], [.14, foot - .01, .018, .0165], [.085, foot - .006, .0235, .021], [.055, foot + .008, .02, .019], [.04, foot + .014, .023, .023]];
      const T = curve(J.map(r => [-r[0], ...r.slice(1)])); S.grid(n(12), n(22), (u, v) => { const yy = lerp(J[0][0], .04, v), [zz, rz, rx] = T(-yy), a = u * 6.28319; return { p: [x + Math.sin(a) * rx, yy, zz + Math.cos(a) * rz], c: mix(white, dirt, (.16 - yy) * 5), b: [i, i + 4, clamp((ky + .035 - yy) / .07, 0, 1)] }; });
      for (const s of [-1, 1]) S.grid(8, 3, (u, v) => { const a = u * 6.28319, r = [.8, 1, 1.08, 0][Math.round(v * 3)]; return { p: [x + s * .0125 + Math.sin(a) * .0125 * r, [.045, .03, .002, .002][Math.round(v * 3)], foot + .018 + Math.cos(a) * .029 * r + (v > .5 ? .006 : 0)], c: LC('#2a231d'), b: [i + 4] }; });
    }
  }
  return S.make(true);
}
const WOOLF = 'varying vec4 vO;float h3(vec3 p){p=fract(p*.3183099+.1)*17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}';
function realSheep(i) {
  SHEEPG = SHEEPG || { g: sheepGeo(), m: patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .9 }), 'sheep', { sp: .5, vh: 'attribute vec4 wo;varying vec4 vO;', vb: 'vO=wo;', fh: WOOLF,
    fc: 'if(vO.w>-.5){vec3 q=vO.xyz;q+=.014*(vec3(n3(q*34.),n3(q*34.+7.),n3(q*34.+13.))-.5);float lk=n3(q*64.)*.72+n3(q*25.)*.28,fi=n3(q*170.),nr=1.-smoothstep(5.,16.,length(vWp-uCam));float d=lk*.62+mix(.5,fi,nr)*.38;if(vO.w>.01&&d<vO.w*.46+.14)discard;diffuseColor.rgb*=mix(.5,1.06,smoothstep(0.,.85,vO.w))*(.72+.5*lk)*(.88+.24*n3(q*7.));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8,.85,.93),uSnow*.5*smoothstep(.6,.95,normalize(vWn).y));}' }) };
  const g = new THREE.Group(), B = SHB.map((p, k) => { const b = new THREE.Bone(); b.position.set(...p); return b; }), m = new THREE.SkinnedMesh(SHEEPG.g, SHEEPG.m); B.forEach((b, k) => (k ? B[SHP[k]] : m).add(b)); m.updateMatrixWorld(true); m.bind(new THREE.Skeleton(B)); m.castShadow = true; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, .55, .1), 1.2); m.boundingBox = new THREE.Box3(new THREE.Vector3(-.4, 0, -.75), new THREE.Vector3(.4, 1.2, 1.05)); m.scale.setScalar(.94 + i * 5 % 6 * .025); g.add(m);
  let ph = i * 1.7, t = i * 7.3, eat = i % 3 ? 1 : 0, run = 0;
  // v = speed in m/s. The feet move as fast as the ground; standing sheep graze and look up now and then
  g.walk = (v, dt) => { t += dt; const A = v < .03 ? 0 : .14 + Math.min(v, 4) * .1; if (A) ph += v * dt / (A * .5); run = lerp(run, v > 1.8 ? 1 : 0, 1 - Math.exp(-dt * 5)); eat = lerp(eat, v < .9 && Math.sin(t * .21 + i * 2.1) > -.55 ? 1 : 0, 1 - Math.exp(-dt * 2.2));
    const amp = Math.min(1, v * 4) * A; for (let k = 0; k < 4; k++) { const hind = k > 1, q = ph + lerp([1.57, 4.71, 0, 3.14][k], [0, 3.14, 3.14, 0][k], run), s = Math.sin(q), lift = Math.max(0, Math.cos(q)); B[3 + k].rotation.x = -s * amp - (hind ? -.25 : .2) * lift * amp * 2; B[7 + k].rotation.x = (hind ? 1 : 1.5) * lift * amp * 1.6; }
    B[0].position.y = Math.abs(Math.sin(ph)) * amp * .07; B[0].rotation.x = Math.sin(ph * 2) * amp * .05; B[1].rotation.x = eat * (1.72 + .05 * Math.sin(t * 1.3)) + run * .25 + Math.sin(ph * 2) * amp * .12; B[1].rotation.y = eat * .22 * Math.sin(t * .37 + i) + (1 - eat) * (1 - run) * .5 * Math.sin(t * .5 + i * 2); B[2].rotation.x = -eat * (.82 + .06 * Math.sin(t * 9)) - run * .2; };
  g.walk(0, .01); return g;
}

// ---- fox and squirrel: vertex colours and thin shells of fur (fourth value of the colour = its length in 0.2 mm). k = metres per unit of the file
const FURM = () => FURM.m = FURM.m || patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .85 }), 'fur', { sp: .5, vh: 'attribute vec4 wo;varying vec4 vO;', vb: 'vO=wo;', fh: WOOLF,
  fc: 'float nr=1.-smoothstep(4.,14.,length(vWp-uCam)),ha=n3(vO.xyz*vec3(700.,700.,260.)),lk=n3(vO.xyz*vec3(130.,130.,46.));if(vO.w>.01&&ha*.6+lk*.4<vO.w*.62+.12)discard;diffuseColor.rgb*=mix(1.,mix(.66,1.08,vO.w<-.5?.8:vO.w)*(.82+.36*mix(.5,ha,nr)),vO.w<-1.5?0.:1.)*(.88+.24*lk);' });
function furGeo(m, k, tail) {
  const N = LITE ? 0 : LOWEND ? 4 : 8, n = m.n, g = new THREE.BufferGeometry(), P = RM.A.get(Int16Array, m.pos), Q = RM.A.get(Int8Array, m.nrm), C = RM.A.get(Uint8Array, m.col), I = RM.A.get(Uint16Array, m.i), p = [], q = [], c = [], o = [], ix = [], j = [], w = [], L = new THREE.Color();
  for (let s = 0; s <= N; s++) { for (let i = 0; i < n; i++) { const f = C[i * 4 + 3] * 2e-4 / k * s / (N || 1), v = [0, 1, 2].map(t => P[i * 3 + t] * m.q), u = [0, 1, 2].map(t => Q[i * 4 + t] / 127); p.push(v[0] + u[0] * f, v[1] + u[1] * f - f * .25, v[2] + u[2] * f - (tail ? 0 : f * .6)); q.push(...u); L.setRGB(C[i * 4] / 255, C[i * 4 + 1] / 255, C[i * 4 + 2] / 255, THREE.SRGBColorSpace); c.push(L.r, L.g, L.b); o.push(...v.map(e => e * k), C[i * 4 + 3] ? N ? s / N : -1 : -2); }
    for (let i = 0; i < I.length; i += 3) if (!s || C[I[i] * 4 + 3]) ix.push(I[i] + s * n, I[i + 1] + s * n, I[i + 2] + s * n); if (m.joint) { j.push(...RM.A.get(Uint8Array, m.joint)); w.push(...RM.A.get(Uint8Array, m.weight)); } }
  for (const [name, a, z] of [['position', p, 3], ['normal', q, 3], ['color', c, 3], ['wo', o, 4]]) g.setAttribute(name, new THREE.Float32BufferAttribute(a, z)); if (m.joint) { g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(j, 4)); g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(w.map(v => v / 255), 4)); } g.setIndex(ix); return g;
}
// b = body with the tail t; it sits
let SQG; function realSquirrel() {
  SQG = SQG || [furGeo(RM.A.h.squirrel, 1), furGeo(RM.A.h.brush, 1, 1)]; const g = new THREE.Group(), b = new THREE.Group(), [m, t] = SQG.map(q => { const o = new THREE.Mesh(q, FURM()); o.castShadow = o.receiveShadow = true; b.add(o); return o; }); t.position.set(.004, .02, -.022); g.add(b); return { g, b, t };
}
// walk(speed, seconds) moves the legs: standing and looking around, walking, running
function realFox() {
  const K = .0072, h = RM.A.h.fox, R = h.bones, g = new THREE.Group(), m = new THREE.SkinnedMesh(furGeo(h, K), FURM()), B = R.parent.map((p, i) => { const b = new THREE.Bone(); b.position.set(...R.at[i]); return b; }); R.parent.forEach((p, i) => (p < 0 ? m : B[p]).add(B[i]));
  const clip = q => ({ ...q, r: RM.A.get(Int16Array, q.rot) }), C = [R.clips.Survey, R.clips.Walk, R.clips.Run].map(clip), W = [1, 0, 0], ph = [0, 0, 0], a = new THREE.Quaternion(), e = new THREE.Quaternion(), hip = C[0].move[0];
  const at = (c, f, i, o) => { const k = f * c.n, x = Math.floor(k) % c.n, y = (x + 1) % c.n, s = i * 4; e.fromArray(c.r, (y * B.length) * 4 + s).normalize(); return o.fromArray(c.r, (x * B.length) * 4 + s).normalize().slerp(e, k % 1); }, away = (c, f, o) => { const k = f * c.n, x = Math.floor(k) % c.n, y = (x + 1) % c.n; return o.map((v, i) => lerp(c.at[x * 3 + i], c.at[y * 3 + i], k % 1)); };
  m.bind(new THREE.Skeleton(B, R.ibm.map(q => new THREE.Matrix4().fromArray(q))), new THREE.Matrix4()); m.scale.setScalar(K); m.castShadow = m.receiveShadow = true; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 40, -10), 110); m.boundingBox = new THREE.Box3(new THREE.Vector3(-25, -5, -100), new THREE.Vector3(25, 90, 80)); g.add(m);
  const walk = (v, dt) => { const run = clamp((v - 2.2) / 2, 0, 1), go = clamp(v / .5, 0, 1); ph[0] = (ph[0] + dt / C[0].dur * .6) % 1; ph[1] = (ph[1] + v * dt / .47) % 1; ph[2] = (ph[2] + v * dt / 2.3) % 1; W[1] = lerp(W[1], go, 1 - Math.exp(-dt * 9)); W[2] = lerp(W[2], run, 1 - Math.exp(-dt * 6));
    for (let i = 0; i < B.length; i++) { const q = B[i].quaternion; at(C[0], ph[0], i, q); if (W[1] > .01) q.slerp(at(C[1], ph[1], i, a), W[1]); if (W[2] > .01) q.slerp(at(C[2], ph[2], i, a), W[2]); }
    const o = [0, 0, 0], [s, w, r] = C.map((c, i) => away(c, ph[i], o)); B[hip].position.set(...s.map((x, i) => lerp(lerp(x, w[i], W[1]), r[i], W[2]))); }; walk(0, 0); return { g, walk };
}

// Single-seat glider, 15 m, not after a certain type. The mark OE on the fin is invented
function realGlider() {
  const g = new THREE.Group(), S = new Skin(), K = new Skin(), GS = new Skin(), W = LC('#ffffff'), blk = LC('#17181a'), grey = LC('#55585b'), TAU = 6.28319;
  // picture, four rows: wing from above, wing from below, fuselage, fin on both sides and tailplane
  const c = document.createElement('canvas'), w = c.width = LOWEND ? 1024 : 2048, h = c.height = w / 2, q = c.getContext('2d'), r4 = h / 4, line = (x0, y0, x1, y1, col = '#8d9092', t = w / 1024) => { q.strokeStyle = col; q.lineWidth = t; q.beginPath(); q.moveTo(x0 * w, y0 * r4); q.lineTo(x1 * w, y1 * r4); q.stroke(); }, red = '#c3301f';
  q.fillStyle = '#e6e6e2'; q.fillRect(0, 0, w, h); q.fillStyle = red; q.fillRect(.83 * w, 0, .07 * w, 2 * r4); q.fillRect(.965 * w, 0, .035 * w, 2 * r4);
  for (const y of [0, 1]) { line(.05, y + .8, .56, y + .8); line(.56, y + .8, .56, y + 1); line(.565, y + .78, .9, y + .78); line(.9, y + .78, .9, y + 1); line(.565, y + .78, .565, y + 1); line(.05, y + .8, .05, y + 1); } line(.3, .42, .47, .42, '#6f7274', w / 340); line(.3, .47, .47, .47, '#a9acad');
  line(.2, 2.52, .74, 2.56, red, w / 170); line(.2, 2.6, .7, 2.62, '#2a2c2f', w / 700); for (const x of [.545, .5]) line(x, 2.9, x, 3, '#77797b'); line(.5, 2.9, .6, 2.9, '#77797b');
  for (const k of [0, 1]) { const x = k * .25, fx = t => x + (k ? 1 - t : t) * .25; line(fx(.64), 3, fx(.64), 4); q.fillStyle = red; q.fillRect(x * w, 3 * r4, .25 * w, .16 * r4); q.fillStyle = '#1d1f22'; q.font = `700 ${.4 * r4}px "Baloo 2",sans-serif`; q.textAlign = 'center'; q.textBaseline = 'middle'; q.save(); q.translate(fx(.4) * w, 3.5 * r4); q.scale(1.25, 1); q.fillText('OE', 0, 0); q.restore(); } line(.5, 3.7, 1, 3.7);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.flipY = false; map.anisotropy = LOWEND ? 2 : 8;
  // fuselage: [z, top, bottom, half width]. The canopy is cut out along a line of the same grid
  const F = curve([[-4.62, .705, .675, .004], [-4.56, .75, .62, .03], [-4.2, .77, .565, .062], [-3, .755, .5, .08], [-1.7, .765, .4, .105], [-.9, .82, .27, .155], [-.2, .92, .14, .235], [.4, 1.01, .08, .29], [1, 1.085, .06, .305], [1.6, 1.07, .07, .3], [2.2, .93, .12, .275], [2.7, .75, .2, .215], [2.9, .665, .262, .165], [3.02, .6, .325, .112], [3.1, .54, .385, .063], [3.14, .491, .431, .025], [3.15, .464, .458, .003]]), Z0 = .72, Z1 = 2.82, cut = z => z <= Z0 || z >= Z1 ? 0 : 1.32 * Math.sin(Math.PI * ((z - Z0) / (Z1 - Z0)) ** 1.12) ** .55;
  const P = (z, a, k = 1) => { const [t, b, x] = F(z), e = v => Math.sign(v) * Math.abs(v) ** .92; return [e(Math.sin(a)) * x * k, (t + b) / 2 + e(Math.cos(a)) * (t - b) / 2 * k, z]; }, PN = (z, a) => { const e = .004, d = (p, q) => p.map((v, k) => v - q[k]), A = d(P(z, a + e), P(z, a - e)), B = d(P(Math.min(z + e, 3.15), a), P(z - e, a)); return [A[1] * B[2] - A[2] * B[1], A[2] * B[0] - A[0] * B[2], A[0] * B[1] - A[1] * B[0]].map(v => -v); }, zs = []; for (let i = 0; i <= 26; i++) zs.push(lerp(-4.62, Z0, i / 26)); for (let i = 1; i <= 30; i++) zs.push(lerp(Z0, Z1, .5 - Math.cos(i / 30 * Math.PI) / 2)); for (let i = 1; i <= 10; i++) zs.push(lerp(Z1, 3.15, Math.sin(i / 10 * Math.PI / 2))); const nz = zs.length - 1;
  S.grid(36, nz, (u, v) => { const z = zs[Math.round(v * nz)], o = cut(z), a = o + (TAU - 2 * o) * u; return { p: P(z, a), n: PN(z, a), u: [(z + 4.62) / 7.8, .505 + .24 * (1 - Math.abs(1 - a / Math.PI))], c: W }; });
  const zc = v => lerp(Z0, Z1, .5 - Math.cos(v * Math.PI) / 2); GS.grid(20, 30, (u, v) => { const z = zc(v), o = cut(z); return { p: P(z, (u * 2 - 1) * o, .998), c: W }; });
  K.grid(28, 30, (u, v) => { const z = zc(v), o = cut(z); return { p: P(z, o + (TAU - 2 * o) * u, .955), c: grey }; }, { inv: true }); for (const s of [-1, 1]) K.grid(1, 30, (u, v) => { const z = zc(v), o = cut(z); return { p: P(z, s * (o + (u ? .04 : -.07)), 1.004), c: LC('#3a3d40') }; });
  for (const [z, inv] of [[Z0 + .1, false], [Z1 - .1, true]]) for (const back of [false, true]) K.grid(24, 1, (u, v) => { const p = P(z + (back ? .004 : 0), u * TAU, .95 * v + .001); return { p, c: blk }; }, { inv: back !== inv });
  // cockpit: seat, instruments, stick
  const box = (x, y, z, a, b, d, col, rx = 0) => { const B = new THREE.BoxGeometry(a, b, d); B.rotateX(rx); B.translate(x, y, z); const at = K.p.length / 3, e = B.attributes; K.p.push(...e.position.array); K.n.push(...e.normal.array); for (let i = 0; i < e.position.count; i++) { K.u.push(0, 0); K.c.push(col.r, col.g, col.b); } for (const i of B.index.array) K.ix.push(at + i); };
  box(0, .3, 1.5, .42, .05, .62, LC('#2f3a46')); box(0, .52, 1.08, .42, .05, .62, LC('#2f3a46'), 1.05); box(0, .84, 1.02, .2, .15, .06, blk, -.4); box(0, .55, 2.2, .34, .26, .1, blk, -.25); box(0, .7, 2.24, .38, .03, .2, blk); box(0, .46, 1.83, .025, .3, .025, blk); for (const [x, y] of [[-.1, .6], [0, .6], [.1, .6], [-.05, .5], [.05, .5]]) box(x, y, 2.143 - (.6 - y) * .1, .075, .075, .004, LC('#c9ccc8'), -.25);
  // wing sections: t = depth from the leading edge. Upper side first, then the lower one
  const foil = (s, th, cam) => { const t = s * s, y = 5 * th * (.2969 * Math.abs(s) - .126 * t - .3516 * t * t + .2843 * t ** 3 - .1036 * t ** 4); return [t, (s < 0 ? y : -y) + cam * 4 * t * (1 - t)]; };
  // [length along the wing, x, height, leading edge, chord, thickness, x and y of the direction across]
  const wing = curve([[0, 0, .8, .72, 1.02, .15, 0, 1], [.35, .35, .815, .72, .96, .15, 0, 1], [4.4, 4.4, .99, .68, .76, .145, 0, 1], [6.4, 6.4, 1.1, .58, .52, .135, 0, 1], [7.15, 7.15, 1.15, .47, .36, .125, -.05, 1], [7.35, 7.34, 1.19, .4, .29, .12, -.5, .87], [7.45, 7.41, 1.27, .34, .25, .11, -.95, .3], [7.75, 7.46, 1.56, .16, .14, .1, -1, .1], [7.76, 7.46, 1.57, .15, .13, .004, -1, .1]]), ls = [0, .35, 1.2, 2.4, 3.6, 4.8, 5.8, 6.5, 7, 7.15, 7.25, 7.35, 7.4, 7.45, 7.6, 7.75, 7.76];
  for (const k of [-1, 1]) S.grid(28, ls.length - 1, (u, v) => { const l = ls[Math.round(v * (ls.length - 1))], [x, y, z, ch, th, nx, ny] = wing(l), s = u * 2 - 1, [t, d] = foil(s, th, .025); return { p: [k * (x + nx * d * ch), y + ny * d * ch, z - t * ch], u: [l / 7.76, (s < 0 ? 0 : .25) + .004 + t * .242], c: W }; }, { sharp: true });
  S.grid(24, 6, (u, v) => { const y = [.62, .8, 1.1, 1.4, 1.7, 1.83, 1.84][Math.round(v * 6)], f = (y - .62) / 1.2, ch = lerp(.98, .64, f), z = lerp(-3.62, -4.03, f), s = u * 2 - 1, [t, d] = foil(s, y > 1.835 ? .004 : .11, 0); return { p: [-d * ch, y, z - t * ch], u: [s < 0 ? .25 + (1 - t) * .25 : t * .25, .752 + (1 - clamp(f, 0, 1)) * .245], c: W }; }, { sharp: true });
  S.grid(20, 12, (u, v) => { const x = [-1.3, -1.29, -1.2, -.9, -.6, -.3, 0, .3, .6, .9, 1.2, 1.29, 1.3][Math.round(v * 12)], a = Math.abs(x) / 1.3, ch = lerp(.52, .33, a * a), s = u * 2 - 1, [t, d] = foil(s, a > .995 ? .004 : .11, 0); return { p: [x, 1.85 + d * ch, -4.04 - a * a * .08 - t * ch], u: [.5 + (x + 1.3) / 5.2, .752 + t * .245], c: W }; }, { sharp: true });
  K.grid(6, 1, (u, v) => ({ p: [Math.sin(u * TAU) * .006, 1.5 + Math.cos(u * TAU) * .006, -3.85 + v * .42], c: W }));
  const paint = patch(new THREE.MeshPhysicalMaterial({ map, vertexColors: true, roughness: .35, clearcoat: .7, clearcoatRoughness: .08 }), 'glider', { fl: 'float dl=.6;material.specularColor*=dl;material.specularColorBlended*=dl;' }), add = (s, m) => { const o = new THREE.Mesh(s.make(), m); g.add(o); return o; }; add(S, paint).castShadow = true; add(K, LMat({ vertexColors: true, roughness: .6, side: THREE.DoubleSide }));
  const glass = add(GS, new THREE.MeshPhysicalMaterial({ color: 0x101a20, transparent: true, opacity: .42, roughness: .04, clearcoat: 1, clearcoatRoughness: .03, depthWrite: false })); glass.material.onBeforeCompile = s => air(s); glass.renderOrder = 2;
  // main wheel (drawn in during flight) and tail wheel
  const T = new Skin(), tyre = (y, z, r, b) => { const R0 = curve([[0, .001, .5], [.3, .5, .5], [.42, .62, .8], [.5, .85, 1], [.62, 1, .7], [.75, 1, -.7], [1, .001, -.9]]); T.grid(24, 14, (u, v) => { const [k, x] = R0(v); return { p: [x * b, y + Math.cos(u * TAU) * r * k, z + Math.sin(u * TAU) * r * k], c: k < .55 ? LC('#a9adb0') : blk }; }); }; tyre(.03, .3, .18, .06); g.gear = add(T, LMat({ vertexColors: true, roughness: .8 })); g.gear.castShadow = true; const T2 = new Skin(); T2.ball(0, .555, -4.18, .07, blk, [0], [.3, 1, 1]); add(T2, g.gear.material);
  // the player in the seat, legs forward, only to be seen while flying
  { const p = realPerson(PLAYER), b = p.children[0].skeleton.bones, X = new THREE.Vector3(1, 0, 0), v = new THREE.Vector3(), Q = new THREE.Quaternion(), T = new THREE.Quaternion(), k = .93;
    for (const s of ['L', 'R']) for (const [n, r] of [['Thigh', -1.3], ['Calf', .3], ['UpperArm', -.3], ['Forearm', -.6]]) { const o = b.find(q => q.name === `Bip01_${s}_${n}`); p.updateMatrixWorld(true); o.parent.getWorldQuaternion(Q); T.setFromAxisAngle(X, r); o.quaternion.premultiply(Q.clone().invert().multiply(T).multiply(Q)); }
    p.updateMatrixWorld(true); b[0].getWorldPosition(v); p.scale.setScalar(k); p.rotation.x = -.45; v.multiplyScalar(k).applyEuler(p.rotation); p.position.set(-v.x, .28 - v.y, 1.47 - v.z); p.visible = false; g.pilot = p; g.add(p); }
  g.W = []; g.sit = true; return g;
}
