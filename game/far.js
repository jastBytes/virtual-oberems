// The land beyond the map edge: coarse hills up to 9.6 km away with forest, the Feldberg and the buildings on its summit. Nobody can go there.
// Data: far.bin and far.webp from tools/pipeline/far.py. Without them the world ends at the map edge as before.
'use strict';
const LAND_D = 9600, LAND_S = 1200, LAND_BAND = LOWEND ? 132 : 264, // width of the land; stretch of the colour picture (FAR_S in far.py); strip with single trees
  LAND_G = [[32, 161, 161, -2608, -2448, .25], [96, 97, 97, -4656, -4496, .5], [256, 89, 89, -11312, -11152, 1]]; // cell, columns, rows, x, z, unit of the heights: printed by far.py
const landEdge = (x, z) => Math.hypot(Math.max(BX0 - x, 0, x - BX1), Math.max(BZ0 - z, 0, z - BZ1)); // distance to the map
const LAND = (() => {
  const buf = window.OBEREMS.far; if (!buf) return null; const V = new DataView(buf); let o = 0;
  const G = LAND_G.map(([s, w, h, x, z, u]) => { const y = new Float32Array(w * h), t = new Uint8Array(buf, o + 2 + w * h, w * h); let r = V.getInt16(o, true); for (let j = 0; j < h; j++) { let a = r += V.getInt8(o + 2 + j * w); for (let i = 0; i < w; i++) { if (i) a += V.getInt8(o + 2 + j * w + i); y[j * w + i] = a * u; } } o += 2 + w * h * 2; return { s, w, h, x, z, y, t }; });
  const at = (g, x, z, f) => { const u = clamp((x - g.x) / g.s, 0, g.w - 1.001), v = clamp((z - g.z) / g.s, 0, g.h - 1.001), i = u | 0, j = v | 0, p = u - i, q = v - j, k = j * g.w + i; return (f(k) * (1 - p) + f(k + 1) * p) * (1 - q) + (f(k + g.w) * (1 - p) + f(k + g.w + 1) * p) * q; };
  // the finest grid that reaches this far, blended into the next one over its last cells
  const mix = (x, z, f) => { let r = null; for (let n = G.length - 1; n >= 0; n--) { const g = G[n], k = Math.min(x - g.x, g.x + (g.w - 1) * g.s - x, z - g.z, g.z + (g.h - 1) * g.s - z) / g.s / 4; if (k > 0 || !r) { const v = f(g, x, z); r = r === null ? v : r + (v - r) * Math.min(k, 1); } } return r; };
  const raw = (x, z) => mix(x, z, (g, x, z) => at(g, x, z, k => g.y[k]));
  const w = BX1 - BX0, h = BZ1 - BZ0, nt = Math.ceil(((w + 528) * (h + 528) - w * h) / 144 / 4); // bytes of the strip of trees, see far.py: 264 m around the map, four cells of 12 m in a byte
  const trees = new Uint8Array(buf, o, nt), lines = []; for (o += nt; o < buf.byteLength;) { const w = V.getUint8(o) / 10, n = V.getUint8(o + 1), p = []; for (let i = 0; i < n; i++) p.push([V.getInt16(o + 2 + i * 4, true) / 2, V.getInt16(o + 4 + i * 4, true) / 2]); o += 2 + n * 4; lines.push({ w, p }); }
  return { trees, lines, raw, wood: (x, z) => mix(x, z, (g, x, z) => at(g, x, z, k => g.t[k] >> 4)) / 15, firs: (x, z) => mix(x, z, (g, x, z) => at(g, x, z, k => g.t[k] & 15)) / 15 };
})();
// Height of the ground, inside the map H(). At the edge both are the same, the difference between the two sources fades out behind it
function landH(x, z) { const d = landEdge(x, z); if (!LAND || !d) return H(x, z); const r = LAND.raw(x, z); return d > 240 ? r : r + (H(x, z) - LAND.raw(clamp(x, BX0, BX1), clamp(z, BZ0, BZ1))) * (1 - sstep(0, 240, d)); }
// Top of the forest as the mesh shows it: rises behind the strip of single trees
const landTop = (x, z) => LAND ? LAND.wood(x, z) * 20 * sstep(LAND_BAND * .4, LAND_BAND, landEdge(x, z)) : 0;
// Single trees next to the map, for makeForest: [x, z, size, turn, y, conifer, width]. Heights are random like those measured along the inside of the edge
function landTrees() {
  const L = []; if (!LAND) return L; let sd = 41, k = 0; const rn = () => (sd = sd * 16807 % 2147483647) / 2147483647, B = 264, C = 12;
  for (let z = BZ0 - B + C / 2; z < BZ1 + B; z += C) for (let x = BX0 - B + C / 2; x < BX1 + B; x += C) { if (x > BX0 && x < BX1 && z > BZ0 && z < BZ1) continue; const t = LAND.trees[k >> 2] >> (k++ & 3) * 2 & 3; if (!t) continue; const X = x + rn() * 9 - 4.5, Z = z + rn() * 9 - 4.5, s = (12 + rn() * 17) / (t > 1 ? 8.9 : 7.65), a = rn() * 6.3, d = landEdge(X, Z); if (d > 1 && d < LAND_BAND) L.push([X, Z, s, a, landH(X, Z) - .3, t - 1, s * .8]); }
  return L;
}
function makeLand(scene) {
  if (!LAND) return null;
  // rings around the map, each with its own number of corners. The innermost has the corners of the terrain inside, so there is no gap
  const pos = [], nor = [], uv = [], wood = [], ix = [], q = LOWEND ? 2.1 : 1, CX = (BX0 + BX1) / 2, CZ = (BZ0 + BZ1) / 2, HX = (BX1 - BX0) / 2, HZ = (BZ1 - BZ0) / 2, top = LAND_S * Math.log(1 + LAND_D / LAND_S), sq = (v, h) => { const a = Math.abs(v); return Math.sign(v) * (a < h ? a : h + LAND_S * Math.log(1 + (a - h) / LAND_S)) / (h + top) / 2 + .5; };
  const ring = (d, s, exact) => [[-1, -1, 1, -1], [1, -1, 1, 1], [1, 1, -1, 1], [-1, 1, -1, -1]].map(([a, b, c, e]) => { const L = a === c ? 2 * (HZ + d) : 2 * (HX + d), n = exact ? L / CELL : Math.ceil(L / s), S = []; for (let i = 0; i <= n; i++) { const t = i / n, x = CX + lerp(a, c, t) * (HX + d), z = CZ + lerp(b, e, t) * (HZ + d); if (exact && i & 1) { const u = Math.floor((x - BX0 - .1) / 192), v = Math.floor((z - BZ0 - .1) / 192); const I = Math.min(Math.round((x - BX0) / CELL), NX - 1) & ~1, J = Math.min(Math.round((z - BZ0) / CELL), NZ - 1) & ~1; if (!FINE.has(Math.max(v, 0) * 16 + Math.max(u, 0)) && !FC[J * NX + I] && !FC[J * NX + I + 1] && !FC[J * NX + NX + I] && !FC[J * NX + NX + I + 1]) continue; } // a corner every 4 m where the ground inside is that fine
    const g = Math.max(6, s / 2), y = landH(x, z), nx = landH(x - g, z) - landH(x + g, z), nz = landH(x, z - g) - landH(x, z + g), l = Math.hypot(nx, 2 * g, nz), f = landTop(x, z); S.push([t, pos.length / 3]); pos.push(x, y + f, z); nor.push(nx / l, 2 * g / l, nz / l); uv.push(sq(x - CX, HX), 1 - sq(z - CZ, HZ)); wood.push(f / 20, LAND.firs(x, z)); } return S; });
  let A = ring(0, 8, 1); for (let d = 10 * q; ;) { const last = d >= LAND_D, s = 15 + d * .042, B = ring(Math.min(d, LAND_D), s * q); for (let k = 0; k < 4; k++) { const a = A[k], b = B[k]; let i = 0, j = 0; while (i < a.length - 1 || j < b.length - 1) { if (j === b.length - 1 || i < a.length - 1 && a[i + 1][0] <= b[j + 1][0]) { ix.push(a[i][1], a[i + 1][1], b[j][1]); i++; } else { ix.push(a[i][1], b[j + 1][1], b[j][1]); j++; } } } if (last) break; A = B; d += s * q; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setAttribute('aF', new THREE.Float32BufferAttribute(wood, 2)); g.setIndex(ix);
  const map = new THREE.TextureLoader().load('far.webp'); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = LOWEND ? 2 : 8;
  // the ground like inside the map; forest further away is drawn as a relief of crowns, lit from the side of the sun
  const leaf = ['vec3(.082,.066,.05)', 'vec3(.085,.115,.03)', 'vec3(.05,.08,.022)', 'vec3(.17,.088,.02)'][SEA];
  // the aerial photo shows ripe or bare fields. In the other seasons this open land takes the mean colour of the fields inside the map, more or less of it from place to place
  const crop = (() => { let n = 0; const c = [0, 0, 0]; if (SEA !== 2) for (let x = BX0 + 24; x < BX0 + 700; x += 24) for (let z = BZ0 + 24; z < BZ1; z += 24) { const q = fieldRGB(x, z); if (q) { n++; q.forEach((v, i) => c[i] += v); } } return n ? 'vec3(' + new THREE.Color().setRGB(c[0] / n / 255, c[1] / n / 255, c[2] / n / 255, THREE.SRGBColorSpace).toArray().map(v => v.toFixed(3)) + ')' : ''; })();
  const m = patch(LMat({ map }), 'land', { vh: 'attribute vec2 aF;varying vec2 vF;', vb: 'vF=aF;', fh: 'varying vec2 vF;' + (LOWEND ? '' : 'uniform sampler2D uV;uniform float uVon;'), wet: 'pv*(1.-vF.x)', fn: NRM('(1.-vF.x)'), fr: 'roughnessFactor=mix(clamp(tn.z+.05,.6,1.),1.,vF.x);',
    fc: GROUND_R + (crop && `{vec3 q=diffuseColor.rgb;float l=dot(q,vec3(.3,.6,.1));diffuseColor.rgb=mix(q,${crop}*(.6+.25*l/.3),smoothstep(-.03,.06,q.r-q.g)*(1.-uSnow)*(.55+.4*smoothstep(.35,.65,ns(vWp.xz*.006))));}`) + 'diffuseColor.rgb*=1.-.22*uWet*(1.-pv);{vec2 k=vWp.xz*.115;float a=ns(k)*.7+ns(k*2.3+5.)*.3,b=ns(k+uAs.xz*.55)*.7+ns(k*2.3+5.+uAs.xz*.55)*.3,e=ns(vWp.xz*.011),fi=smoothstep(.35,.65,vF.y+(ns(vWp.xz*.031+9.)-.5)*.9);vec3 c=mix(' + leaf + '*(.7+.6*ns(k*.7+3.)),vec3(.024,.043,.021),fi)*clamp(1.+(a-b)*2.6+(a-.5)*.9,.25,2.)*(.75+.5*e);c=mix(c,vec3(.8,.86,.94),uSnow*(.4+.4*a));diffuseColor.rgb=mix(diffuseColor.rgb,c,smoothstep(.15,.6,vF.x));}' });
  const M = new THREE.Mesh(g, m); M.renderOrder = 3; M.receiveShadow = true; M.frustumCulled = false; scene.add(M);

  // streets and tracks run on for a few hundred metres, a little above the ground and pulled towards the eye in the depth buffer, because the ground triangles are coarser
  const W = new Geo(), TR = new Geo(); for (const { w, p } of LAND.lines) { const Q = resample(p, LOWEND ? 16 : 8), up = w > 3.3 ? .22 : .08, side = (i, k) => { const a = Q[Math.max(0, i - 1)], b = Q[Math.min(Q.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, x = Q[i][0] - (b[1] - a[1]) / l * w / 2 * k, z = Q[i][1] + (b[0] - a[0]) / l * w / 2 * k; return [x, landH(x, z) + up + landEdge(x, z) * .0015, z]; }; for (let i = 1; i < Q.length; i++) (w > 3.3 ? W : TR).quad(side(i - 1, -1), side(i - 1, 1), side(i, 1), side(i, -1), w > 5 ? '#5b5d62' : w > 3.3 ? '#696a6e' : '#93835c'); }
  const dirt = patch(VC(), 'dirt', { fc: 'diffuseColor.rgb*=.75+.5*ns(vWp.xz*.8);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.78,.83,.9),uSnow*.75);' }); for (const [g, m] of [[W, MATS.road()], [TR, dirt]]) { m.polygonOffset = true; m.polygonOffsetFactor = -6; m.polygonOffsetUnits = -40; const M = new THREE.Mesh(g.make(), m); M.receiveShadow = true; M.renderOrder = 1; scene.add(M); }

  // --- summit of the Großer Feldberg. Places: OpenStreetMap. Heights: radio tower 69.13 m (concrete 21.2, steel 17.65, wood 30.28), tubular mast of the Hessischer Rundfunk 116.17 m, lookout tower 40 m.
  // Colours, the heights of the houses, the thickness of the masts and all details are invented
  const G = new Geo(), put = (x, z, r = 0) => { G.t(x, landH(x, z) - 1, z, r); }, oct = (y, h, r, c) => G.cone(0, y, 0, r, h, 8, c, r), roof = '#6d6a66';
  put(3748, 566, .1); oct(0, 22.2, 7.6, '#b9b6ae'); oct(22.2, 17.65, 11.6, '#8f9290'); oct(39.85, 30.28, 7.6, '#a7a49b'); G.cone(0, 70.1, 0, 7.6, 1.4, 8, roof, 5);
  put(3801, 578.2, .44); G.box(0, 0, 0, 10, 36, 10.4, '#8d8478'); G.box(0, 36, 0, 11, 5, 11.4, '#a39a8c'); G.cone(0, 41, 0, .8, 14, 6, '#c9cbc8', .5);
  put(3866.9, 528.5); G.cone(0, 0, 0, 1.1, 88, 8, '#c4c6c4', 1.1); G.cone(0, 88, 0, 1.6, 29.17, 8, '#dcdcd8', 1.4);
  for (const [x, z, w, d, h, r] of [[3749.5, 627.5, 30, 22, 10, .47], [3816, 569, 27, 10, 10, .45], [3817, 592, 20, 18, 7, .45], [3750, 652, 30, 5, 4, .47], [3745, 536, 34, 12, 8, .1], [3717, 526, 10, 18, 6, -.4], [3660, 665, 13, 10, 7, -.5], [2961, 1705, 7, 10, 9, 0], [3049, 1674, 12, 12, 8, 0], [3126, 1639, 14, 10, 8, .5]]) { put(x, z, r); G.box(0, 0, 0, w, h + 1, d, '#c2bbad'); G.box(0, h + 1, 0, w + .6, .8, d + .6, roof); }
  const T = new THREE.Mesh(G.make(), VC()); T.renderOrder = 3; scene.add(T);
  // red lights at night on the two highest masts: masts of more than 100 m carry such lights in Germany, number and height here are invented
  const lp = [[3866.9, 528.5, 117], [3866.9, 528.5, 60], [3748, 566, 72]].flatMap(([x, z, h]) => [x, landH(x, z) + h, z]), lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(lp, 3));
  const L = new THREE.Points(lg, new THREE.PointsMaterial({ map: glowTex(), color: 0xff2a1a, size: LOWEND ? 7 : 9, sizeAttenuation: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); L.renderOrder = 10; L.onBeforeRender = () => { L.material.opacity = sstep(.25, .7, NIGHT_) * (snow ? 0 : 1 - .8 * GU.uRain.value); }; scene.add(L);
  return { mesh: M, summit: T, lights: L };
}
