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

# Things measured in the surface model: off the roads, solid, and surveyed houses that no longer stand leave nothing behind
bad = pg.evaluate("""D0.Y.filter(([x, z, w, d, r]) => [[-1, -1], [1, -1], [1, 1], [-1, 1], [0, 0]].some(([a, b]) => roadAt(x + a * w / 2 * Math.cos(r) + b * d / 2 * Math.sin(r), z - a * w / 2 * Math.sin(r) + b * d / 2 * Math.cos(r), q => q.k !== 'p').d < .3))""")
check("sheds and carports keep off the roads", not bad, bad[:5])
check("sheds are solid, hedges have a sound height", pg.evaluate("D0.Y.length > 100 && D0.Y.every(y => y[8] || collide({ x: y[0], z: y[1] }, .1)) && D0.hg.length > 300 && D0.hg.every(h => h[4] >= .7 && h[4] <= 4.2)"))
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

# WebGL refuses to draw without a word when a material misses a picture. Best quality on desktop and phone, and the economy mode
for name, how in (("desktop", {}), ("phone", {"phone": True}), ("economy mode", {"lite": True})):
    pg = page(240, 160, season=2, full=True, **how)
    check("everything is drawn, " + name, pg.evaluate("(() => { const g = R.getContext(); LITE || quality(2); while (g.getError()); sim(.2); paint(); return g.getError(); })()") == 0)
# Trees from the survey: thousands of them, free of roads and fields, as high as measured
trees = pg.evaluate("""(() => { const T = world.TL, h = T.map(q => q[2] * (q[5] ? 8.9 : 7.65) - .3).sort((a, b) => a - b), bad = T.filter(q => roadAt(q[0], q[1]).d < .3 || fieldAt(q[0], q[1]) || inAir(q[0], q[1]) || !q.slice(0, 7).every(Number.isFinite));
  const top = D0.t.filter(t => Math.hypot(t[0] + 95.5, t[1] + 55.5) < 3)[0]; return { n: T.length, mid: h[h.length >> 1], max: h[h.length - 1], bad: bad.slice(0, 5), nbad: bad.length, top }; })()""")
check("trees off roads, fields and airfield", trees["nbad"] == 0, trees)
check("trees as high as measured", 12000 < trees["n"] < 15000 and 17 < trees["mid"] < 25 and trees["max"] <= 41 and trees["top"][3] > 15, trees)
