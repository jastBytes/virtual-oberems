# Nothing may stand on the roads. Known narrow spots, where the road is drawn narrower, reach in by up to 1.6 m
pg = page(480, 300)
found, colliders = pg.evaluate("""(()=>{const C=new Map(),V=new THREE.Vector3(),A=new THREE.Vector3(),B=new THREE.Vector3(),D=new THREE.Vector3(),skip=new Set([...VEH,...NPC,...FOLK,...SHEEP,P].map(o=>o.g));
const add=(x,y,z,n)=>{const q=roadAt(x,z,r=>r.k!=='p');if(q.d>-.3)return;const h=y-surf(x,z);if(h<.3||h>3)return;const k=Math.round(x/5)+','+Math.round(z/5);const c=C.get(k)||C.set(k,{x:0,z:0,n:0,d:0,s:q.r.n,m:{}}).get(k);c.x+=x;c.z+=z;c.n++;c.d=Math.min(c.d,q.d);c.m[n]=(c.m[n]||0)+1};
scene.updateMatrixWorld(true);scene.traverse(o=>{if(!o.isMesh||o.isInstancedMesh||o===sky)return;for(let p=o;p;p=p.parent)if(skip.has(p))return;const g=o.geometry,a=g.attributes.position;if(!a||o.renderOrder>0)return;const key=o.material.customProgramCacheKey?o.material.customProgramCacheKey().slice(0,9):o.material.type;if(/ground|road|Basic/.test(key))return;const ix=g.index,n=ix?ix.count:a.count;for(let i=0;i<n;i+=3){const G=k=>ix?ix.getX(i+k):i+k;A.fromBufferAttribute(a,G(0)).applyMatrix4(o.matrixWorld);if(!inVill(A.x,A.z)&&roadAt(A.x,A.z).d>12)continue;B.fromBufferAttribute(a,G(1)).applyMatrix4(o.matrixWorld);D.fromBufferAttribute(a,G(2)).applyMatrix4(o.matrixWorld);const L=Math.max(A.distanceTo(B),B.distanceTo(D),A.distanceTo(D)),m=Math.min(14,Math.ceil(L/.7));for(let u=0;u<=m;u++)for(let v=0;v<=m-u;v++){const s=u/m,t=v/m;add(A.x+(B.x-A.x)*s+(D.x-A.x)*t,A.y+(B.y-A.y)*s+(D.y-A.y)*t,A.z+(B.z-A.z)*s+(D.z-A.z)*t,key)}}});
const col=new Map();for(const r of ROADS){if(r.k==='p')continue;const p=resample(r.p,1);for(let i=1;i<p.length-1;i++){const dx=p[i+1][0]-p[i-1][0],dz=p[i+1][1]-p[i-1][1],l=Math.hypot(dx,dz)||1;for(const o of [-.38,-.2,0,.2,.38]){const x=p[i][0]-dz/l*o*r.w,z=p[i][1]+dx/l*o*r.w;if(collide({x,z},.05,1)){const k=Math.round(x/6)+','+Math.round(z/6);col.set(k,[Math.round(x),Math.round(z),o,r.n])}}}}
return [[...C.values()].map(c=>[Math.round(c.x/c.n),Math.round(c.z/c.n),c.n,+c.d.toFixed(1),c.s,JSON.stringify(c.m)]).sort((a,b)=>a[3]-b[3]),[...col.values()]]})()""")
bad = [f for f in found if f[3] < -1.6 and "onBeforeC" not in f[5] and "rpaint" not in f[5] and "rcar" not in f[5]]  # mission beams and parked cars belong there
check("no building part on a road", not bad, bad[:5])
print("       narrow spots:", [f[:5] for f in found if -1.6 <= f[3] < -.8 and "onBeforeC" not in f[5] and "rpaint" not in f[5] and "rcar" not in f[5]])

# Pavements stop at side streets and run through where one piece of a street follows the other
bad = pg.evaluate("""(() => { const o = []; for (const r of ROADS) { if (r.k === 'p') continue; const p = resample(r.p, .5); for (let i = 1; i < p.length - 1; i++) { const dx = p[i + 1][0] - p[i - 1][0], dz = p[i + 1][1] - p[i - 1][1], l = Math.hypot(dx, dz) || 1; for (let u = .8 - r.w / 2; u <= r.w / 2 - .8; u += .4) { const x = p[i][0] - dz / l * u, z = p[i][1] + dx / l * u; if (PV.has(pvk(x, z))) o.push([r.n, Math.round(x), Math.round(z)]); } } } return o; })()""")
check("no pavement on a road", not bad, [len(bad), bad[:5]])
check("pavement has no gap where a street goes on", pg.evaluate("[[-2, -357], [6, -357], [138.6, -387.5]].every(p => PV.has(pvk(...p)))"))

check("pavements meet at a corner", pg.evaluate("[[-2.8, 2], [147.5, -393.2]].every(p => onPave(...p, .5))"))
check("no fence across the cobbled square and yard", pg.evaluate("[24, 27, 30, 33, 36].every(z => [-46, -45, -44, -43].every(x => !collide({ x, z }, .2)))"))
near = pg.evaluate("VEH.map(v => [v.n, Math.hypot(v.x - START[0], v.z - START[1])]).sort((a, b) => a[1] - b[1])[0]")
check("nobody starts inside a parked vehicle", near[1] > 6 and pg.evaluate("!collide({ x: START[0], z: START[1] }, .5)"), near)
# Where a street goes on in its next piece, both have the same edges, even if their widths differ. A side street or a widened mouth at the joint is left out
jump = pg.evaluate("""(() => { const tip = (p, e) => { const a = p[e ? p.length - 1 : 0], b = p[e ? p.length - 2 : 1], L = Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; return [a[0], a[1], (a[0] - b[0]) / L, (a[1] - b[1]) / L]; }, o = [], E = [];
  ROADS.forEach(r => r.k !== 'p' && [0, 1].forEach(e => E.push([r, ...tip(r.p, e)]))); const half = (x, z, nx, nz) => { let d = .8; while (d < 6 && roadY(x + nx * d, z + nz * d, -1e9) > -1e8) d += .02; return d; };
  E.forEach((a, i) => E.slice(i + 1).forEach(b => { if (a[0] === b[0] || Math.hypot(a[1] - b[1], a[2] - b[2]) > .5 || a[3] * b[3] + a[4] * b[4] > -.9) return; for (const s of [-1, 1]) { if ([a, b].some(q => mouthAt(q[1] - q[3] * .3 - q[4] * (q[0].w / 2 + .4) * (q === a ? s : -s), q[2] - q[4] * .3 + q[3] * (q[0].w / 2 + .4) * (q === a ? s : -s)) < 1.5)) continue; const h = [half(a[1] - a[3] * .3, a[2] - a[4] * .3, -a[4] * s, a[3] * s), half(b[1] - b[3] * .3, b[2] - b[4] * .3, b[4] * s, -b[3] * s)]; if (Math.max(...h) < 5) o.push([+Math.abs(h[0] - h[1]).toFixed(2), a[0].n, Math.round(a[1]), Math.round(a[2])]); } })); return o.sort((a, b) => b[0] - a[0]); })()""")
check("no jump in the edge where a street goes on", len(jump) > 30 and jump[0][0] < .3, [len(jump), jump[:3]])

# Things measured in the surface model: off the roads, solid, and surveyed houses that no longer stand leave nothing behind
bad = pg.evaluate("""D0.Y.filter(([x, z, w, d, r]) => [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, 0]].some(([a, b]) => roadAt(x + a * w / 2 * Math.cos(r) + b * d / 2 * Math.sin(r), z - a * w / 2 * Math.sin(r) + b * d / 2 * Math.cos(r), q => q.k !== 'p' && q !== JN).d < 0))""") # some garages stand right at the asphalt or on a paved yard, as in the photo
check("sheds and carports keep off the roads", not bad, bad[:5])
check("sheds are solid, hedges have a sound height", pg.evaluate("D0.Y.length > 100 && D0.Y.every(y => y[8] || collide({ x: y[0], z: y[1] }, .1)) && D0.hg.length > 300 && D0.hg.every(h => h[4] >= .7 && h[4] <= 4.2)"))
age = pg.evaluate("[D0.age, D0.B.length, Object.keys(D0.A).map(Number).filter(k => D0.age[k] === '-' && !D0.gone.includes(k)), Object.keys(MONUMENTS).filter(k => D0.age[k] !== 'a')]")
check("every house with an address has a building period, listed houses the oldest", len(age[0]) == age[1] and set(age[0]) <= set("abcdef-") and not age[2] and not age[3], age[1:])
check("nothing is left of houses that are gone", pg.evaluate("D0.gone.every(k => REAL_SKIP.has(k) && !collide({ x: D0.B[k][0], z: D0.B[k][2] }, .1))"))
inside = pg.evaluate("[...VEH.filter(v => v.x !== undefined), ...NPC, P].filter(o => D0.Y.some(([x, z, w, d, r, , , , open]) => { const X = o.x - x, Z = o.z - z, c = Math.cos(r), s = Math.sin(r); return !open && Math.abs(X * c - Z * s) < w / 2 && Math.abs(X * s + Z * c) < d / 2; })).map(o => [o.x, o.z])")
check("nobody stands in a shed", not inside, inside)

# Fields: open land only, nothing grows or lies on roads, in the airfield, the substation or the sheep's meadow; bales can be hit
HOOK = """(() => { let m; scene.traverse(o => { if (o.isMesh && o.material.customProgramCacheKey && o.material.customProgramCacheKey() === 'ground') m = o.material; }); const s = { uniforms: {}, ...THREE.ShaderLib.standard }; s.uniforms = {}; m.onBeforeCompile(s); return s.fragmentShader.includes('texelFetch(uFp') && s.uniforms.uFi === GU.uFi; })()"""
pg = page(400, 300, season=3)
check("fields are in the ground shader", pg.evaluate(HOOK))
bad = pg.evaluate("""(() => { const o = []; for (const r of ROADS) for (const [x, z] of resample(r.p, 4)) if (fieldAt(x, z)) o.push([r.n, x, z]); return o; })()""")
check("no field on a road", not bad, bad[:5])
check("fields stay out of special places", pg.evaluate("""FIELDS.length > 30 && [RUNWAY[0], RUNWAY[1], [-385, -474], [-560, -100], [-600, -90], PEN, ...STAMPS.map(s => [s.x, s.z]), ...SHEEP.map(s => [s.x, s.z])].every(p => !fieldAt(...p))"""))
check("bales lie in fields and are solid", pg.evaluate("BALES.length > 50 && BALES.every(([x, z]) => fieldAt(x, z) && roadAt(x, z).d > 5 && collide({ x: x + .3, z }, .3))"), pg.evaluate("BALES.length"))
check("colour of a field can be asked for", pg.evaluate("fieldRGB(...BALES[0]).every(v => v > 0 && v < 256) && fieldRGB(...START) === null"))

# Smooth ride: how far the road surface leaves a straight line over 10 m (root mean square, m). Before the roads were graded: 0.13 on the B8
pg = page(300, 200)
rough = pg.evaluate("""(() => { const by = {}; for (const r of ROADS) { if (r.k === 'p') continue; const y = resample(r.p, 1).map(p => surf(p[0], p[1])), o = by[r.k] = by[r.k] || [0, 0, 0]; for (let i = 5; i < y.length - 5; i++) { const c = Math.abs(y[i - 5] - 2 * y[i] + y[i + 5]); o[0] += c * c; o[1]++; o[2] = Math.max(o[2], c); } }
  for (const k in by) by[k] = [Math.sqrt(by[k][0] / by[k][1]), by[k][2]]; return by; })()""")
check("roads are smooth", rough["b"][0] < .01 and rough["l"][0] < .025 and rough["s"][0] < .035, rough)
# The survey itself has sharp breaks (0.4 to 0.8 m where steep streets meet flat ones), the drawn roads stay below that
check("no kinks where roads meet", rough["b"][1] < .05 and rough["l"][1] < .15 and rough["s"][1] < .3, rough)

# Streams: the water falls downstream in a bed below the banks, in the open only beside houses and streets, and the ground one stands on is the drawn one
r = pg.evaluate("""(() => { const o = { up: [], dry: [], bank: [], road: [], house: [], n: 0 }, walls = []; D0.B.forEach(b => b[6].forEach(p => p[1].forEach(q => walls.push([b[0] + q[0] / 100, b[2] + q[1] / 100, b[0] + q[2] / 100, b[2] + q[3] / 100]))));
  for (const L of D0.w) for (let i = 1; i < L.length; i++) { const a = L[i - 1], b = L[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; if (b[2] > a[2]) o.up.push(b);
    for (const t of [.2, .7]) { const x = lerp(a[0], b[0], t), z = lerp(a[1], b[1], t), y = lerp(a[2], b[2], t), w = lerp(a[3], b[3], t); if (x < BX0 + 8 || z < BZ0 + 8 || z > BZ1 - 8) continue; o.n++; const at = d => H(x - (b[1] - a[1]) / l * d, z + (b[0] - a[0]) / l * d);
      if (i > 1 && i < L.length - 1 && surf(x, z) > y - .05) o.dry.push([x, z, surf(x, z) - y]); for (const s of [-1, 1]) if (i > 1 && i < L.length - 1 && !D0.w.some(q => q !== L && q.some(p => Math.hypot(p[0] - x, p[1] - z) < 4)) && at(s * (w + .5)) < y - .06) o.bank.push([x, z, at(s * (w + .5)) - y]);
      if (roadAt(x, z, q => q.k !== 'p').d < w) o.road.push([x, z]); if (walls.some(q => segDist(x, z, [q[0], q[1]], [q[2], q[3]]) < Math.min(w, .6))) o.house.push([x, z]); } }
  return o; })()""")
check("water falls downstream", r["n"] > 1500 and not r["up"], [r["n"], r["up"][:3]])
check("water covers its bed and stays inside the banks", not r["dry"] and not r["bank"], [len(r["dry"]), len(r["bank"]), r["dry"][:3], r["bank"][:3]])
r2 = pg.evaluate("""(() => { let n = 0, k = 0; D0.w.forEach(L => L.forEach((p, i) => { if (!i || i > L.length - 2 || landEdge(p[0], p[1]) > 0) return; const a = L[i - 1], b = L[i + 1], m = Math.hypot(b[0] - a[0], b[1] - a[1]); for (const o of [-.9, -.7, -.4, 0, .4, .7, .9]) { n++; if (H(p[0] - (b[1] - a[1]) / m * o * p[3], p[1] + (b[0] - a[0]) / m * o * p[3]) > p[2]) k++; } })); return [n, k]; })()""")
check("no ground sticks out of the water at the shore", r2[0] > 10000 and r2[1] < r2[0] * .01, r2)
check("no stream over streets or through houses", not r["road"] and not r["house"], [r["road"][:3], r["house"][:3]])
r = pg.evaluate("""(() => { let n = 0, tri = 0, worst = [0]; const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), area = [0]; scene.traverse(o => { if (!o.isMesh || !o.material.customProgramCacheKey || o.material.customProgramCacheKey() !== 'ground') return; const p = o.geometry.attributes.position, q = o.geometry.index; if (Math.abs(p.getX(0) - BX0) % CELL || p.getX(0) < BX0 || p.getZ(0) < BZ0) return;
  for (let i = 0; i < q.count; i += 3) { A.fromBufferAttribute(p, q.getX(i)); B.fromBufferAttribute(p, q.getX(i + 1)); C.fromBufferAttribute(p, q.getX(i + 2)); tri++; area[0] += ((B.z - A.z) * (C.x - A.x) - (B.x - A.x) * (C.z - A.z)) / 2; for (const [u, v] of [[.34, .33], [.1, .8], [.05, .05]]) { const x = A.x + (B.x - A.x) * u + (C.x - A.x) * v, y = A.y + (B.y - A.y) * u + (C.y - A.y) * v, z = A.z + (B.z - A.z) * u + (C.z - A.z) * v, d = Math.abs(H(x, z) - y); n++; if (d > worst[0]) worst = [d, x, z]; } } });
  return { n, tri, worst, area: area[0] / (BX1 - BX0) / (BZ1 - BZ0), fine: FC.reduce((a, c) => a + (c > 0), 0) }; })()""")
check("the ground underfoot is the drawn ground", r["worst"][0] < .002 and abs(r["area"] - 1) < 1e-4 and r["fine"] > 4000, r)
# the hand-built house has walls down to .7 m below its zero, its yard was levelled: there the ground only has to stay above the foot of the walls
off = pg.evaluate("(() => { const o = [], R = NX + 1; D0.B.forEach((b, bi) => b[6].forEach(p => p[1].forEach(q => { for (const t of [0, .25, .5, .75, 1]) { const x = b[0] + lerp(q[0], q[2], t) / 100, z = b[2] + lerp(q[1], q[3], t) / 100, u = (x - BX0) / CELL, v = (z - BZ0) / CELL, i = u | 0, j = v | 0, f = u - i, g = v - j, k = j * R + i, c = f + g < 1 ? HG[k] + f * (HG[k + 1] - HG[k]) + g * (HG[k + R] - HG[k]) : HG[k + R + 1] + (1 - f) * (HG[k + R] - HG[k + R + 1]) + (1 - g) * (HG[k + 1] - HG[k + R + 1]), w = brook(x, z); if ((bi === HOME.b ? H(x, z) < HOME.y - .6 : Math.abs(H(x, z) - c) > .1) && !(w && w.d < 2.5)) o.push([x, z, H(x, z) - c]); } }))); return o; })()")
check("finer ground leaves the houses where they are", not off, off[:4])
# On foot and by car through the bed, at places along all streams and in both directions
r = pg.evaluate("""(() => { $('go').click(); sim(.2); const bad = [], S = []; D0.w.forEach(L => { for (let i = 6; i < L.length - 6; i += 24) if (Math.abs(L[i][0]) < 1500 && Math.abs(L[i][1]) < 640) S.push([L[i], L[i + 1]]); }); let n = 0;
  for (const [a, b] of S) for (const s of [0, Math.PI]) { const h = Math.atan2(b[0] - a[0], b[1] - a[1]) + Math.PI / 2 + s, far = d => [a[0] + Math.sin(h) * d, a[1] + Math.cos(h) * d], [x, z] = far(-4); if ([-4, -2, 0, 2, 4].some(d => collide({ x: far(d)[0], z: far(d)[1] }, .5))) continue; n++; ride = null; P.x = x; P.z = z; P.y = surf(x, z); yaw = h; key.KeyW = 1; dragT = 9; sim(2.2); key.KeyW = 0; if ((P.x - x) * Math.sin(h) + (P.z - z) * Math.cos(h) < 8 || Math.abs(P.y - surf(P.x, P.z)) > .5) bad.push(['foot', ...a]); }
  const v = VEH.find(v => v.t !== 'glider'); let m = 0; for (const [a, b] of S) { if (m > 24) break; const h = Math.atan2(b[0] - a[0], b[1] - a[1]); let free = 1; for (let d = -9; d <= 9; d += 1.5) if (collide({ x: a[0] + Math.cos(h) * d, z: a[1] - Math.sin(h) * d }, 1.2)) free = 0; if (!free) continue; m++; v.x = a[0]; v.z = a[1]; v.a = h + 1.57; v.v = 0; ride = v; key.KeyW = 1; sim(4); key.KeyW = 0; if (Math.hypot(v.x - a[0], v.z - a[1]) < 6 || !isFinite(v.y)) bad.push(['car', ...a]); } ride = null; return { n, m, bad }; })()""")
check("nobody gets stuck in the stream", r["n"] > 40 and r["m"] > 10 and not r["bad"], [r["n"], r["m"], r["bad"][:6]])
bad = pg.evaluate("STAMPS.filter(s => onPave(s.x, s.z) || roadAt(s.x, s.z).d < .6 || roadAt(s.x, s.z, q => q.k !== 'p').d < .8 || [.8, 1.4, 2].some(d => collide({ x: s.x + Math.sin(s.a) * d, z: s.z + Math.cos(s.a) * d }, .3))).map(s => s.n)")
check("stamp boxes stand beside the way, free in front", not bad, bad)
check("no vehicle and no stamp stands in the water", pg.evaluate("(() => { VEH.forEach(resetV); return [...VEH, ...STAMPS].every(o => !(b => b && b.d < b.w + .3)(brook(o.x, o.z))); })()"), pg.evaluate("STAMPS.filter(s => /Emsbach/.test(s.n)).map(s => [s.x, s.z, H(s.x, s.z)])"))

# WebGL refuses to draw without a word when a material misses a picture. Best quality on desktop and phone, and the economy mode
for name, how in (("desktop", {}), ("phone", {"phone": True}), ("economy mode", {"lite": True})):
    pg = page(240, 160, season=2, full=True, **how)
    check("everything is drawn, " + name, pg.evaluate("(() => { const g = R.getContext(); LITE || quality(2); while (g.getError()); sim(.2); paint(); return g.getError(); })()") == 0)
# Trees from the survey: thousands of them, free of roads and fields, as high as measured
rock = pg.evaluate("""(() => { const o = {}; for (const [n, x, z] of [['gz', 1330, 817], ['kz', 1152, 751], ['be', 1190, 400]]) { let s = 0, lo = 1e9, hi = -1e9; for (let u = -30; u <= 30; u++) for (let v = -30; v <= 30; v++) { const c = cliff(x + u, z + v), y = H(x + u, z + v); s = Math.max(s, c); if (c > 1) { lo = Math.min(lo, y); hi = Math.max(hi, y); } } o[n] = [+s.toFixed(1), Math.round(hi - lo)]; }
  return { o, views: VIEWS.filter(v => v.rock).every(v => cliff(v.x, v.z) < 1.2), trees: world.TL.filter(t => cliff(t[0], t[1]) > 1.6).length }; })()""")
check("measured cliffs stand there, with room to look from", all(v[0] > 1.8 and v[1] >= 10 for v in rock["o"].values()) and rock["views"] and not rock["trees"], rock)
# Hiking routes, field names, surface of the tracks
r = pg.evaluate("""(() => ({ n: ROUTES.length, km: ROUTES.reduce((s, r) => s + r.len, 0) / 1000, off: ROUTES.flatMap(r => r.p.flatMap(p => resample(p, 10))).filter(q => roadAt(q[0], q[1]).d > 3).length, all: ROUTES.flatMap(r => r.p.flatMap(p => resample(p, 10))).length, marks: ROUTES.marks, posts: ROUTES.posts, pins: ROUTES.every(r => r.pin.every(Number.isFinite)), trk: OSM.trk.length === ROADS.length, names: [[-1482, -287], [1240, -1310], [1318, 834], [-563, -948], [0, 0]].map(q => landName(...q)) }))()""")
check("hiking routes follow the tracks and carry marks", r["n"] == 16 and 26 < r["km"] < 31 and r["off"] < r["all"] * .03 and r["marks"] > 180 and r["posts"] < r["marks"] / 2 and r["pins"] and r["trk"], r)
check("field names", r["names"][:4] == ["Galgenstatt", "Pfaffenwald", "Großer Zacken", "Hohenstein"], r["names"])
trees = pg.evaluate("""(() => { const T = world.TL, h = T.map(q => q[2] * (q[5] ? 8.9 : 7.65) - .3).sort((a, b) => a - b), bad = T.filter(q => roadAt(q[0], q[1]).d < .3 || fieldAt(q[0], q[1]) || inAir(q[0], q[1]) || !q.slice(0, 7).every(Number.isFinite));
  const top = D0.t.filter(t => Math.hypot(t[0] + 95.5, t[1] + 55.5) < 3)[0]; return { n: T.length, mid: h[h.length >> 1], max: h[h.length - 1], bad: bad.slice(0, 5), nbad: bad.length, top }; })()""")
check("trees off roads, fields and airfield", trees["nbad"] == 0, trees)
limes = pg.evaluate("""(() => { const up = (x, z, r) => H(x, z) - Math.min(...[0, 1, 2, 3, 4, 5, 6, 7].map(i => H(x + Math.sin(i * .785) * r, z + Math.cos(i * .785) * r))); return { wall: [[217, 1632], [235, 1628]].map(([x, z]) => +Math.min(H(x, z) - H(x - 1.2, z - 5), H(x, z) - H(x + 1.2, z + 5)).toFixed(2)), mounds: [LIMES.T, LIMES.P].map(p => +up(...p, 7).toFixed(1)), trees: world.TL.filter(t => Math.hypot(t[0] - LIMES.T[0], t[1] - LIMES.T[1]) < 11).length }; })()""")
check("Limes: wall and mounds stand in the ground, free of trees", min(limes["wall"]) > .2 and min(limes["mounds"]) > 1 and not limes["trees"], limes)
check("trees as high as measured", 28000 < trees["n"] < 34000 and 17 < trees["mid"] < 25 and trees["max"] <= 41 and trees["top"][3] > 15, trees)

# The streets beyond the edge (far.bin) stay outside the map. Read from the wrong place they once ran through the middle of the village
L = pg.evaluate("(() => { const p = LAND.lines.flatMap(l => l.p); return { n: LAND.lines.length, inside: p.filter(q => landEdge(...q) === 0 && q[0] > BX0 + 1 && q[0] < BX1 - 1 && q[1] > BZ0 + 1 && q[1] < BZ1 - 1).length, wide: LAND.lines.filter(l => l.w < 2.5 || l.w > 8).length }; })()")
check("streets of the land around stay outside", L["n"] > 200 and L["inside"] == 0 and L["wide"] == 0, L)
wide = pg.evaluate("world.TL.filter(t => t[5] && t[6] > t[2] * .56 && roadAt(t[0], t[1]).d < t[6] * 2).length")
check("firs beside a road are slim, their branches do not block it", wide == 0, wide)
# Signs of the bus stops: beside the road and near the recorded place, also at the mouth of a side street, three for each direction
stops = pg.evaluate("(() => { const o = []; scene.traverse(g => g.name === 'stop' && o.push([roadAt(g.position.x, g.position.z).d, Math.min(...OSM.stops.map(s => Math.hypot(s[0] - g.position.x, s[1] - g.position.z))), g.way])); return o; })()")
check("bus stops stand beside the road", len(stops) == 6 and all(d > .8 and off < 6 for d, off, _ in stops) and sum(w for *_, w in stops) == 0, stops)
# Traffic signs: every record has its faces (place names and zones on both sides), none hangs over the road, and each face shows a picture up to its middle
signs = pg.evaluate("""(() => { const o = []; scene.traverse(m => { if (m.name !== 'sign') return; const g = m.geometry, P = g.attributes.position, I = g.index, c = Math.cos(m.rotation.y), s = Math.sin(m.rotation.y); let w = 0, area = 0; g.computeBoundingBox(); const b = g.boundingBox; for (let i = 0; i < I.count; i += 3) { const [p, q, r] = [0, 1, 2].map(k => I.getX(i + k)); area += ((P.getX(q) - P.getX(p)) * (P.getY(r) - P.getY(p)) - (P.getX(r) - P.getX(p)) * (P.getY(q) - P.getY(p))) / 2; }
  o.push([Math.min(...[b.min.x, b.max.x].map(u => roadAt(m.position.x + c * u, m.position.z - s * u).d)), area / ((b.max.x - b.min.x) * (b.max.y - b.min.y))]); }); return [o, OSM.signs.reduce((n, q) => n + ('oz'.includes(q[0]) ? 2 : 1), 0)]; })()""")
check("traffic signs have all their faces, whole and clear of the road", len(signs[0]) == signs[1] and all(d > .1 and .48 < a < 1.01 for d, a in signs[0]), [len(signs[0]), signs[1], sorted(signs[0])[:4]])
