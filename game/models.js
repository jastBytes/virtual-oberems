// Realistic look only: cars and people that fit the scanned materials. Files made by tools/models/, loaded in index.html (REALM); without them the KayKit models stay.
'use strict';
const RM = REAL && window.REALM ? (() => {
  const open = b => { const n = new DataView(b).getUint32(0, true); return { h: JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), get: (T, [at, len]) => new T(b, 4 + n + at, len) }; };
  const tex = im => { const t = new THREE.Texture(im); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = LOWEND ? 2 : 8; t.needsUpdate = true; return t; };
  // whole numbers in the file -> plain floats
  const geo = (F, m) => { const g = new THREE.BufferGeometry(), f = (T, r, s, k, d) => { const a = F.get(T, r), o = new Float32Array(m.n * k); for (let i = 0; i < m.n; i++) for (let j = 0; j < k; j++) o[i * k + j] = a[i * d + j] * s; return new THREE.BufferAttribute(o, k); }; g.setIndex(new THREE.BufferAttribute(F.get(Uint16Array, m.i), 1)); g.setAttribute('position', f(Int16Array, m.pos, m.q || 1e-4, 3, 3)); g.setAttribute('normal', f(Int8Array, m.nrm, 1 / 127, 3, 4)); g.setAttribute('uv', f(Uint16Array, m.uv, 1 / 65535, 2, 2)); return g; };
  return { C: open(REALM.cars), P: open(REALM.people), carT: tex(REALM.carT), busT: tex(REALM.busT), manT: REALM.manT.map(tex), geo };
})() : null;

// ---- cars: hatch | estate | hybrid | van | bus (own picture). Alpha of the picture: 1 = paint in the vertex colour, .5 = glass, 0 = anything else
const RCAR = {}, CARM = {}, carMat = (k = 'carT') => CARM[k] = CARM[k] || patch(new THREE.MeshPhysicalMaterial({ map: RM[k], vertexColors: true, roughness: .4, metalness: .1, clearcoat: .9, clearcoatRoughness: .06 }), 'rcar', {
  fc: 'vec4 ct=texture2D(map,vMapUv);float pm=smoothstep(.72,.95,ct.a),gl=1.-smoothstep(.12,.24,abs(ct.a-.5));diffuseColor=vec4(ct.rgb*mix(vec3(1.),vColor.rgb,pm),1.);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8,.85,.93),uSnow*.55*pm*smoothstep(.75,.97,normalize(vWn).y));',
  fr: 'roughnessFactor=mix(mix(.62,.4,pm),.06,gl);', fl: 'material.clearcoat*=max(pm,gl*.6);float dl=mix(.3,1.,max(pm,gl));material.specularColor*=dl;material.specularColorBlended*=dl;material.specularF90*=dl;' });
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

// ---- people: number 0 is the player. One skeleton for all, each with own proportions; the movements belong to men and women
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
