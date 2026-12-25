// Arable fields through the year: colour, rows and tram lines in the ground material, plants around the camera, round bales.
// Outlines come from the land use of the cadastre (fields.json, tools/pipeline/fields.py). Which crop stands where and all dates are invented.
'use strict';
const FIELDS = D0.fields || [];
// Day of the year as month * 100 + day: today, or a typical day when another season is chosen in the menu
const FDAY = SEA === SEA_AUTO ? (d => (d.getMonth() + 1) * 100 + d.getDate())(new Date()) : [115, 501, 715, 1020][SEA];
// Crops: w wheat, b barley, r rapeseed, h oats. Each line holds until its day: plants (0 none, 1 blades, 2 ears, 3 rapeseed), height, colour, share of the ground they cover, bales
const PLOW = [0, 0, '#5c4830', .5], SOWN = [0, 0, '#786346', .3], CROPS = {
  w: [[301, 1, .09, '#738030', .5], [415, 1, .2, '#6e7f2b', .8], [515, 1, .42, '#687c27', .96], [615, 2, .85, '#7f8c3b', 1], [705, 2, .92, '#a5a04c', 1], [801, 2, .9, '#d8ab4c', 1], [905, 1, .14, '#d9bd7c', .74, 1], [1001, ...PLOW], [1101, ...SOWN], [1232, 1, .06, '#808f3e', .34]],
  b: [[301, 1, .11, '#738230', .6], [415, 1, .26, '#71852c', .88], [515, 1, .5, '#788930', .97], [601, 2, .82, '#93a548', 1], [620, 2, .86, '#bdb067', 1], [705, 2, .84, '#dcc27a', 1], [815, 1, .13, '#dcc384', .72, 1], [925, ...PLOW], [1101, 1, .08, '#849440', .45], [1232, 1, .1, '#778635', .55]],
  r: [[401, 1, .16, '#656f38', .78], [416, 3, .5, '#768531', .95], [522, 3, 1.15, '#e6cb16', 1], [628, 3, 1.2, '#8d9343', 1], [722, 3, 1.1, '#a98c58', 1], [825, 1, .2, '#b8a076', .5], [925, ...SOWN], [1101, 1, .12, '#707d3d', .6], [1232, 1, .16, '#677239', .74]],
  h: [[405, ...PLOW], [505, 1, .08, '#899740', .4], [601, 1, .36, '#7c8d36', .95], [708, 2, .85, '#9ba84d', 1], [810, 2, .88, '#e0c886', 1], [1106, 1, .13, '#d6bc80', .7, 1], [1232, ...PLOW]] };
const FSTATE = Object.fromEntries(Object.entries(CROPS).map(([c, L]) => { const [, kind, h, hex, cover, bales] = L.find(q => FDAY < q[0]), stub = +(kind === 1 && parseInt(hex.slice(1, 3), 16) > 170), sp = kind === 3 || c === 'r' ? .44 : kind ? .3 : .62; return [c, { c, kind, h, cover, bales, stub, sp, col: LC(hex).multiplyScalar(.72), soil: LC(kind ? '#6b563a' : hex).multiplyScalar(.72) }]; }));
// Map of the fields: r = number of the field, g = distance to its edge (-4 to 12 m, inside is positive), FT m per pixel
const FN = 1024, FT = 1.6, FID = new Uint8Array(FN * FN), FDI = new Float32Array(FN * FN).fill(-4);
{ const D = new Float32Array(FN * FN).fill(12), IN = new Uint8Array(FN * FN);
  FIELDS.forEach((f, k) => { let z0 = 1e9, z1 = -1e9; f.p[0].forEach(p => { z0 = Math.min(z0, p[1]); z1 = Math.max(z1, p[1]); }); const E = f.E = []; f.p.forEach(r => r.forEach((p, i) => E.push([p, r[(i + 1) % r.length]])));
    for (let j = Math.max(0, Math.floor((z0 - BZ0) / FT)); j < Math.min(FN, (z1 - BZ0) / FT); j++) { const z = BZ0 + (j + .5) * FT, X = []; for (const [a, b] of E) if ((a[1] > z) !== (b[1] > z)) X.push(a[0] + (z - a[1]) / (b[1] - a[1]) * (b[0] - a[0])); X.sort((a, b) => a - b); for (let q = 0; q + 1 < X.length; q += 2) for (let i = Math.max(0, Math.ceil((X[q] - BX0) / FT - .5)); i < Math.min(FN, (X[q + 1] - BX0) / FT - .5); i++) IN[j * FN + i] = k + 1; } });
  FIELDS.forEach((f, k) => { for (const [a, b] of f.E) { const i = (v, o, m) => clamp(Math.floor((v - o + m) / FT), 0, FN - 1); for (let v = i(Math.min(a[1], b[1]), BZ0, -12), v1 = i(Math.max(a[1], b[1]), BZ0, 12); v <= v1; v++) for (let u = i(Math.min(a[0], b[0]), BX0, -12), u1 = i(Math.max(a[0], b[0]), BX0, 12); u <= u1; u++) { const q = v * FN + u; if (IN[q] && IN[q] !== k + 1) continue; const d = segDist(BX0 + (u + .5) * FT, BZ0 + (v + .5) * FT, a, b); if (d < D[q]) { D[q] = d; if (d < 4) FID[q] = k + 1; } } } delete f.E; });
  for (let q = 0; q < FN * FN; q++) { if (IN[q]) FID[q] = IN[q]; FDI[q] = IN[q] ? D[q] : Math.max(-4, -D[q]); }
  // stamps stay easy to find
  for (const s of STAMPS) for (let v = -5; v <= 5; v++) for (let u = -5; u <= 5; u++) { const i = Math.floor((s.x - BX0) / FT) + u, j = Math.floor((s.z - BZ0) / FT) + v; if (i >= 0 && j >= 0 && i < FN && j < FN) FDI[j * FN + i] = Math.min(FDI[j * FN + i], Math.max(-4, Math.hypot(u, v) * FT - 5)); } } // below -4 the bytes of the map would wrap round
// Metres to the edge of the field, positive inside
const fieldEdge = (x, z) => { const u = (x - BX0) / FT - .5, v = (z - BZ0) / FT - .5, i = clamp(Math.floor(u), 0, FN - 2), j = clamp(Math.floor(v), 0, FN - 2), f = clamp(u - i, 0, 1), g = clamp(v - j, 0, 1), q = j * FN + i; return u > FN ? -4 : (FDI[q] * (1 - f) + FDI[q + 1] * f) * (1 - g) + (FDI[q + FN] * (1 - f) + FDI[q + FN + 1] * f) * g; };
// Field at a place, or null
const fieldAt = (x, z) => { const u = Math.floor((x - BX0) / FT), v = Math.floor((z - BZ0) / FT), k = u >= 0 && v >= 0 && u < FN && v < FN ? FID[v * FN + u] : 0; return k && fieldEdge(x, z) > 0 ? FIELDS[k - 1] : null; };
const cropHeight = (x, z) => { const f = fieldAt(x, z); return f ? FSTATE[f.c].h : 0; };
// Mean colour of the field as it is drawn from far away, in the same form as PHOTO.at (sRGB, 0 to 255), or null. For everything that has to match the ground
const fieldRGB = (x, z) => { const f = fieldAt(x, z); if (!f) return null; const s = FSTATE[f.c], c = s.soil.clone().lerp(s.col, s.kind ? s.cover : 1).convertLinearToSRGB(); return [c.r * 255, c.g * 255, c.b * 255]; };
{ const D = new Uint8Array(FN * FN * 2); for (let q = 0; q < FN * FN; q++) { D[q * 2] = FID[q]; D[q * 2 + 1] = Math.round((FDI[q] + 4) / 16 * 255); }
  const t = new THREE.DataTexture(D, FN, FN, THREE.RGFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
  // for each field: colour of the plants and share of the ground, colour of the soil and kind, direction of the rows and their distance, height, tone
  const n = 64, P = new Float32Array(n * 3 * 4); FIELDS.forEach((f, i) => { const s = FSTATE[f.c], k = i + 1; P.set([s.col.r, s.col.g, s.col.b, s.kind ? s.cover : .5], k * 4); P.set([s.soil.r, s.soil.g, s.soil.b, s.kind ? s.stub ? 2 : s.kind === 3 ? 3 : 1 : 0], (n + k) * 4); P.set([f.a, s.sp, s.h, .92 + (i * 37 % 17) / 100], (2 * n + k) * 4); });
  const p = new THREE.DataTexture(P, n, 3, THREE.RGBAFormat, THREE.FloatType); p.needsUpdate = true; Object.assign(GU, { uFi: { value: t }, uFp: { value: p }, uFn: { value: 0 } }); }
const CROP_R = LOWEND ? 14 : 31, TRAM = 18; // radius of the plants; the sprayer drives every 18 m
// The code of the fields goes in front of the snow of the ground material (GROUND_R in gfx.js)
const FIELD_FH = 'uniform highp sampler2D uFi,uFp;uniform float uFn;';
const fieldGround = s => { const o = s.replace('diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8,.86,.95)', `
{vec2 fq=(p-vec2(${BX0}.,${BZ0}.))/${(FN * FT).toFixed(1)};vec4 fn=texture2D(uN,p*.31),fo=texture2D(uN,p*.043);float fl=dot(mtl(p,11),vec3(.33)),fe=max(length(dFdx(p)),length(dFdy(p))),fd=texture2D(uFi,fq).g*16.-4.;
if(fq.x>0.&&fq.y>0.&&fq.x<1.&&fq.y<1.&&fd>-.6){int fi=int(texelFetch(uFi,ivec2(fq*${FN}.),0).r*255.+.5);vec4 fa=texelFetch(uFp,ivec2(fi,0),0),fb=texelFetch(uFp,ivec2(fi,1),0),fc=texelFetch(uFp,ivec2(fi,2),0);
float u=p.x*cos(fc.x)-p.y*sin(fc.x),wo=(fo.r-.5)*.5,ro=.5+.5*cos((u+wo*.12)*6.28319/fc.y),rv=1.-smoothstep(.22,.6,fe/fc.y);float nn=fn.a*.6+fn.r*.5-.55,cv=fa.a,pm=mix(cv,smoothstep(.75-cv,1.25-cv,ro+nn*.7),rv);vec3 so=fb.rgb*(.82+.5*nn+.3*(fo.g-.5));vec3 fcol;
if(fb.a<.5)fcol=so*mix(1.,.62+.62*ro,rv*fa.a*1.6)*(1.+.12*sin(u*2.0944)*(1.-smoothstep(.8,2.,fe)));
else{vec3 pl=fa.rgb*mix(1.,fl,.55)*(.9+.4*(fo.r-.5));if(abs(fb.a-2.)<.5)pl*=1.+.07*sign(sin(u*.5236))*(1.-smoothstep(3.,8.,fe));fcol=mix(so,pl,pm);
float tw=fd<9.?abs(fd-9.):abs(mod(u,${TRAM}.)-9.),tr=clamp((.2+fe*.5-abs(tw-.9))/max(fe,.07),0.,1.)*min(1.,.4/max(fe,.4));if(abs(fb.a-2.)>.5)fcol=mix(fcol,so*.9,tr*.75*smoothstep(.05,.2,fc.z));
float nr2=uFn*(1.-smoothstep(${(CROP_R * .45).toFixed(1)},${(CROP_R * .92).toFixed(1)},dd));if(fb.a>2.5)fcol=mix(fcol,so*vec3(.75,.95,.6),nr2*.85);fcol*=1.-.5*nr2*smoothstep(.2,.8,fc.z);}
float fm=smoothstep(-.55,.6,fd+(fn.r-.5)*.5+(fo.r-.5)*1.3);diffuseColor.rgb=mix(diffuseColor.rgb,fcol*fc.w*(.94+.24*(mc-.5)),fm);pv*=1.-fm;tn=mix(tn,vec3(.5,.5,.8),fm*.55);}}
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8,.86,.95)`); if (o === s) console.error('fieldGround: the snow line of the ground shader has changed, the fields are missing'); return o; };

// ---- plants around the camera: tufts that stand in the rows, kept in cells like the grass (makeGrass in gfx.js) ----
// Rapeseed is drawn: left half = plants from the side, right half = the tops from above. In bloom with flowers, later with thin pods
function rapeTex() {
  const n = 256, c = document.createElement('canvas'); c.width = 4 * n; c.height = 2 * n; const g = c.getContext('2d', { willReadFrequently: true }), bloom = FDAY < 522, ripe = FDAY > 627, T = LC(FSTATE.r.col.clone().multiplyScalar(1 / .72).getHex()); let sd = 77; const rn = (a, b) => a + (sd = sd * 16807 % 2147483647) / 2147483647 * (b - a);
  const css = (h, k) => { const q = LC(h).multiplyScalar(k); return '#' + q.getHexString(); }, stem = ripe ? '#8f7d4c' : '#7d9446', top = '#' + T.getHexString(); g.lineCap = 'round'; g.scale(2, 2);
  const line = (a, b, d, e, w, h) => { g.strokeStyle = h; g.lineWidth = w; g.beginPath(); g.moveTo(a, b); g.lineTo(d, e); g.stroke(); };
  const flower = (x, y) => { const r = rn(2, 3.1), a = rn(0, 1.5); g.fillStyle = css(top, rn(.55, 1.3)); for (let i = 0; i < 4; i++) { g.beginPath(); g.arc(x + Math.cos(a + i * 1.57) * r * .75, y + Math.sin(a + i * 1.57) * r * .6, r * .72, 0, 7); g.fill(); } g.fillStyle = css('#a8901c', 1); g.fillRect(x - .5, y - .5, 1, 1); };
  const pod = (x, y, s, up) => { const l = rn(12, 24); line(x, y, x + s * l * .75, y - l * up, rn(1.1, 1.7), css(top, rn(.45, 1.25))); };
  g.save(); g.beginPath(); g.rect(2, 0, n - 4, n); g.clip();
  for (let i = 0; i < 5; i++) { const x = 34 + i * 47 + rn(-8, 8), h = rn(196, 238), lean = rn(-10, 10), at = t => [x + lean * t, n - h * t]; for (let k = 0; k < 4; k++) { const [a, b] = at(rn(.12, .6)), s = rn(0, 1) < .5 ? -1 : 1, l = rn(18, 34) * (ripe ? .5 : 1); g.fillStyle = css(ripe ? '#8a7443' : '#66803c', rn(.6, 1.1)); g.beginPath(); g.moveTo(a, b); g.quadraticCurveTo(a + s * l * .5, b - 16, a + s * l, b + 4); g.quadraticCurveTo(a + s * l * .5, b + 8, a, b); g.fill(); }
    line(x, n, ...at(1), 3.2, css(stem, .8)); for (const [t, s, l] of [[1, 0, 0], [.6, -1, rn(16, 26)], [.68, 1, rn(16, 26)]]) { const [a, b] = at(t), X = a + s * l, Y = b - Math.abs(s) * rn(26, 42), L = s ? 34 : 50; if (s) line(a, b, X, Y, 2.2, css(stem, 1)); if (bloom) { for (let k = 0; k < (s ? 19 : 28); k++) { const v = rn(0, 1); flower(X + rn(-1, 1) * 13 * (1 - v * .55), Math.max(6, Y - 4 + (v < .5 ? 1 : -.2) * rn(0, L * .5))); } } else { line(X, Y + L * .5, X, Y - 4, 2, css(stem, 1)); for (let k = 0; k < (s ? 15 : 24); k++) pod(X, Y + L * .7 - k * (s ? 2.2 : 2.6), k % 2 ? 1 : -1, rn(.4, 1.3)); } } }
  g.restore(); g.save(); g.beginPath(); g.rect(n + 2, 0, n - 4, n); g.clip();
  for (let i = 0; i < 12; i++) { const a = i * 2.4, r = Math.sqrt(i / 12) * 96, x = n * 1.5 + Math.cos(a) * r, y = n / 2 + Math.sin(a) * r; for (let k = 0; k < 17; k++) { const e = k * 2.4, q = rn(2, 17); if (bloom) flower(x + Math.cos(e) * q, y + Math.sin(e) * q); else { const l = rn(11, 22); line(x, y, x + Math.cos(e) * l, y + Math.sin(e) * l, 1.5, css(top, rn(.45, 1.25))); } } }
  g.restore(); const I = g.getImageData(0, 0, 4 * n, 2 * n), D = I.data, F = new THREE.Color(top), S = new THREE.Color(stem), u8 = v => Math.round(Math.pow(v, 1 / 2.2) * 255);
  for (let y = 0, i = 0; y < 2 * n; y++) for (let x = 0; x < 4 * n; x++, i += 4) if (D[i + 3] < 40) { const q = x > 2 * n || y < n ? F : S; D[i] = u8(q.r); D[i + 1] = u8(q.g); D[i + 2] = u8(q.b); D[i + 3] = 0; } // clear pixels carry the colour too, else the edges get dark
  const t = new THREE.DataTexture(new Uint8Array(D.buffer), 4 * n, 2 * n, THREE.RGBAFormat); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t;
}
function rapeGeo() {
  const v = [], c = [], n = [], uv = [], quad = (P, U, K) => { for (const i of [0, 1, 2, 0, 2, 3]) { v.push(...P[i]); uv.push(...U[i]); c.push(K[i], K[i], K[i]); n.push(0, 1, 0); } }; let a = .3;
  for (let i = 0; i < 3; i++, a += 1.05) { const x = Math.cos(a) * .3, z = Math.sin(a) * .3, o = (i - 1) * .09, l = i * .33 % 1; quad([[-x - z * o, 0, -z + x * o], [x - z * o, 0, z + x * o], [x - z * o, 1.04, z + x * o], [-x - z * o, 1.04, -z + x * o]], [[.005, .99], [.495, .99], [.495, .01], [.005, .01]].map(p => i & 1 ? [.5 - p[0], p[1]] : p), [.4, .4, 1.1, 1.1]); }
  for (const [x, z, y, t] of [[-.1, .06, .84, .12], [.12, -.08, .93, -.1]]) quad([[x - .24, y - t, z - .24], [x + .24, y + t, z - .24], [x + .24, y + t * .6, z + .24], [x - .24, y - t * .6, z + .24]], [[.505, .01], [.995, .01], [.995, .99], [.505, .99]], [1.1, 1.1, 1.1, 1.1]);
  const o = new THREE.BufferGeometry(); for (const [k, A, s] of [['position', v, 3], ['color', c, 3], ['normal', n, 3], ['uv', uv, 2]]) o.setAttribute(k, new THREE.Float32BufferAttribute(A, s)); return o;
}
function cropGeo(kind) {
  if (kind === 3) return rapeGeo();
  const v = [], c = [], n = []; let sd = 9; const rn = () => (sd = sd * 16807 % 2147483647) / 2147483647, q = (a, k) => { v.push(...a); n.push(0, 1, 0); Array.isArray(k) ? c.push(...k) : c.push(k, k, k); }, tri = (a, b, d, k, l) => { q(a, k); q(b, k); q(d, l); };
  const G = [.8, .8, .8], dark = G.map(a => a * .45);
  for (let i = 0; i < (kind === 1 ? 7 : LOWEND ? 6 : 8); i++) { const a = rn() * 6.3, x = (rn() - .5) * .42, z = (rn() - .5) * (kind === 1 ? .12 : .2), lx = (rn() - .5) * .2, lz = (rn() - .5) * .2, h = .78 + rn() * .3, cx = Math.cos(a), cz = Math.sin(a), S = (y, w, s) => [x + lx * y * y + cx * w * s, y * h, z + lz * y * y + cz * w * s];
    if (kind === 1) { tri(S(0, .012, -1), S(0, .012, 1), S(1, 0, 0), .7, 1.15); continue; }
    tri(S(0, .009, -1), S(0, .009, 1), S(.9, 0, 0), dark, G);
    if (kind === 2) { const w = .009 + rn() * .005, d = rn() * .06; tri(S(.84 - d, w, -1), S(.84 - d, w, 1), S(1.04 - d, .002, 0), 1.15, 1.35); tri(S(.84 - d, w, 1), S(.84 - d, w, -1), S(.78 - d, 0, 0), 1.05, .8); if (i % 4 === 1) tri(S(0, .06, -1), S(0, .06, 1), S(.82, .02, 1), .32, .75); } }
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); o.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); o.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); return o;
}
function makeCrops(scene) {
  const R = CROP_R, S = 2 * R, N = LOWEND ? 2200 : 28000, K = LOWEND ? 3 : 8, kinds = [1, 2, 3].filter(k => FIELDS.some(f => FSTATE[f.c].kind === k)); if (!kinds.length) return () => {};
  const mat = (o, key) => patch(VC({  roughness: .8 , ...o }), key, { vb: `vec3 ip=instanceMatrix[3].xyz;float dc=distance(ip.xz,uCam.xz);transformed*=1.-smoothstep(${(R * .6).toFixed(1)},${(R * .98).toFixed(1)},dc);transformed.xz+=vec2(sin(uTime*1.6+ip.x*.35+ip.z*.2),cos(uTime*1.3+ip.z*.4))*position.y*position.y*.07;`, fn: 'normal=normalize(mat3(viewMatrix)*vec3(0.,1.,0.));' }), m = kinds.map(k => k === 3 ? mat({ map: rapeTex(), alphaTest: .35 }, 'cropR') : mat({}, 'crop')), white = new THREE.Color().setScalar(.72);
  const geo = kinds.map(k => cropGeo(k)), D = new THREE.Object3D(), col = new THREE.Color(); let sd = 21, ox = 1e9, oz = 0; const rn = () => (sd = sd * 16807 % 2147483647) / 2147483647, wrap = (b, x) => x - R + (((b - x + R) % S) + S) % S;
  const cells = Array.from({ length: K * K }, (_, i) => ({ B: [], a: Math.floor(i / K) * S / K, b: i % K * S / K })); for (let i = 0; i < N; i++) { const x = rn() * S, z = rn() * S; cells[Math.floor(x / S * K) * K + Math.floor(z / S * K)].B.push(x, z); }
  for (const c of cells) { const n = c.n = c.B.length / 2; c.L = new Float32Array(n * 2).fill(1e9); c.k = new Uint8Array(n); c.M = new Float32Array(n * 16); c.C = new Float32Array(n * 3); c.I = kinds.map((k, i) => { const I = new THREE.InstancedMesh(geo[i], m[i], n); I.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3); I.boundingSphere = new THREE.Sphere(); I.count = 0; I.visible = false; I.receiveShadow = true; scene.add(I); return I; }); }
  const fill = c => { for (let j = 0; j < kinds.length; j++) { const I = c.I[j], A = I.instanceMatrix.array, F = I.instanceColor.array; let n = 0, y0 = 1e9, y1 = -1e9, X = 0, Z = 0; for (let i = 0; i < c.n; i++) if (c.k[i] === kinds[j]) { for (let q = 0; q < 16; q++) A[n * 16 + q] = c.M[i * 16 + q]; for (let q = 0; q < 3; q++) F[n * 3 + q] = c.C[i * 3 + q]; X = c.M[i * 16 + 12]; Z = c.M[i * 16 + 14]; y0 = Math.min(y0, c.M[i * 16 + 13]); y1 = Math.max(y1, c.M[i * 16 + 13]); n++; }
    I.count = n; I.visible = n > 0; if (!n) continue; I.boundingSphere.center.set(X, (y0 + y1) / 2, Z); I.boundingSphere.radius = (c.one ? S / K * 1.42 : S * 1.42) + (y1 - y0) / 2 + 2; I.instanceMatrix.needsUpdate = I.instanceColor.needsUpdate = true; } };
  // on = draw them; walker and vehicles press them down
  return (x, z, on, walker, veh) => { GU.uFn.value = on ? 1 : 0; if (!on) { if (ox < 1e8) { ox = 1e9; for (const c of cells) for (const I of c.I) I.visible = false; } return; }
    const far = Math.hypot(x - ox, z - oz) > 10; ox = x; oz = z; let left = far ? N : LOWEND ? 300 : 2600;
    for (const c of cells) { const w = S / K, k = [x, z].map((p, i) => [Math.ceil((p - R - (i ? c.b : c.a)) / S), Math.ceil((p - R - (i ? c.b : c.a) - w) / S)]), one = k[0][0] === k[0][1] && k[1][0] === k[1][1]; if (one && c.done && c.kx === k[0][0] && c.kz === k[1][0]) { if (far) for (const I of c.I) I.visible = I.count > 0; continue; } if (left <= 0) continue;
      let dirty = far ? 1 : 0, more = 0; for (let i = 0; i < c.n; i++) { const X = wrap(c.B[i * 2], x), Z = wrap(c.B[i * 2 + 1], z); if (Math.abs(X - c.L[i * 2]) < .01 && Math.abs(Z - c.L[i * 2 + 1]) < .01) continue; if (left <= 0) { more = 1; break; } left--; c.L[i * 2] = X; c.L[i * 2 + 1] = Z; dirty = 1; c.k[i] = 0;
        const f = fieldAt(X, Z); if (!f) continue; const s = FSTATE[f.c]; if (!s.kind) continue; const co = Math.cos(f.a), si = Math.sin(f.a), u = X * co - Z * si, r = Math.round(u / s.sp) * s.sp, px = X + (r - u) * co, pz = Z - (r - u) * si, e = fieldEdge(px, pz), t = e < 9 ? Math.abs(e - 9) : Math.abs(((r % TRAM) + TRAM) % TRAM - 9), h = (c.B[i * 2] * 7.3) % 1;
        if (e < .35 || s.h > .2 && Math.abs(t - .9) < .3 || roadAt(px, pz).d < .8 || collide({ x: px, z: pz }, .25)) continue; c.k[i] = s.kind; D.position.set(px, H(px, pz) - .03, pz); D.rotation.y = s.kind === 3 ? h * 6.28 : f.a + (h > .5 ? 3.1416 : 0) + (h - .5) * .5; const g = s.kind === 1 ? .9 : 1.05; D.scale.set(g, s.h * (.82 + h * .3), g); D.updateMatrix(); D.matrix.toArray(c.M, i * 16); col.copy(s.kind === 3 ? white : s.col).multiplyScalar((.86 + ((h * 13) % 1) * .3) * (s.kind === 1 ? 1 : 1.08)).toArray(c.C, i * 3); }
      c.one = one; c.done = one && !more; c.kx = k[0][0]; c.kz = k[1][0]; if (dirty) fill(c); }
    // what somebody walks or drives over lies flat until the place is planted again
    for (let j = -1; j < veh.length; j++) { const w = j < 0 ? walker : veh[j], wx = w.x, wz = w.z; if (j < 0 && !w.g.visible || w.air || Math.abs(wx - x) > R || Math.abs(wz - z) > R || !fieldAt(wx, wz)) continue; const si = Math.sin(w.a), co = Math.cos(w.a), hw = j < 0 ? .3 : w.t === 'glider' ? .6 : 1.1, hl = j < 0 ? .3 : 2.4, r = hw + hl; for (const c of cells) { const X = wrap(c.a + S / K / 2, wx), Z = wrap(c.b + S / K / 2, wz); if (c.one && (Math.abs(X - wx) > S / K / 2 + r + .3 || Math.abs(Z - wz) > S / K / 2 + r + .3)) continue; let hit = 0; for (let i = 0; i < c.n; i++) if (c.k[i] > 0 && c.M[i * 16 + 5] > .1) { const dx = c.M[i * 16 + 12] - wx, dz = c.M[i * 16 + 14] - wz; if (Math.abs(dx * co - dz * si) < hw && Math.abs(dx * si + dz * co) < hl) { c.M[i * 16 + 5] = .07; hit = 1; } } if (hit) fill(c); } } };
}
// ---- round bales on the stubble ----
function makeBales(scene) {
  const G = new THREE.CylinderGeometry(.66, .66, 1.22, LOWEND ? 9 : 16); G.rotateZ(Math.PI / 2); G.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(G.attributes.position.count * 3).fill(1), 3));
  const m = patch(VC({ side: THREE.FrontSide }), 'bale', { vh: 'varying vec3 vBl;', vb: 'vBl=position;', fh: 'varying vec3 vBl;', fc: `float r=length(vBl.yz),a=atan(vBl.z,vBl.y);bool cap=abs(vBl.x)>.6;vec2 q=cap?vBl.yz:vec2(vBl.x,a*.66);float n=ns(cap?q*24.:vec2(q.x*40.,q.y*7.)),l=cap?.5+.5*sin(r*62.-a):n;diffuseColor.rgb=mix(vec3(.3,.2,.08),vec3(.62,.46,.2),.35+.4*n+.25*l)*mix(vec3(.75),mtl(cap?q:q.yx,11),.4);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.8,.86,.95),uSnow*smoothstep(.2,.7,normalize(vWn).y));` });
  const D = new THREE.Object3D(), out = [];
  FIELDS.forEach((f, k) => { const s = FSTATE[f.c]; if (!s.bales) return; let sd = 101 + k * 977; const rn = () => (sd = sd * 16807 % 2147483647) / 2147483647, si = Math.sin(f.a), co = Math.cos(f.a), X = f.p[0].map(p => p[0]), Z = f.p[0].map(p => p[1]), cx = (Math.min(...X) + Math.max(...X)) / 2, cz = (Math.min(...Z) + Math.max(...Z)) / 2, L = [];
    for (let i = 0; i < 9; i++) rn(); for (let u = -400; u <= 400; u += 24) for (let v = -400 + rn() * 20; v < 400; v += 24 + rn() * 16) { const x = cx + co * (u + rn() * 3) + si * v, z = cz - si * u + co * v; if (fieldAt(x, z) === f && fieldEdge(x, z) > 7 && roadAt(x, z).d > 6 && !collide({ x, z }, 2)) L.push([x, z, f.a + (rn() - .5) * .7]); }
    if (!L.length) return; const I = new THREE.InstancedMesh(G, m, L.length); L.forEach(([x, z, a], i) => { D.position.set(x, H(x, z) + .6, z); D.rotation.set(0, a, 0); D.updateMatrix(); I.setMatrixAt(i, D.matrix); addCol({ x, z, r: .72, low: 1 }); out.push([x, z]); }); I.computeBoundingSphere(); I.castShadow = I.receiveShadow = true; scene.add(I); });
  return out;
}
