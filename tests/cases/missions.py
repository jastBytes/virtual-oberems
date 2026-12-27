# An autopilot plays all nine missions
import json

pg = page(480, 300)
pg.evaluate("realEnv = () => {}")  # hours pass here: do not draw new reflections for every height of the sun
pg.click("#go")
pg.evaluate("sim(.5)")
r = json.loads(pg.evaluate("""(()=>{const out={},ALL=0;
const steer=(v,t)=>{let d=(Math.atan2(t.x-v.x,t.z-v.z)-v.a)%6.2832;if(d>Math.PI)d-=6.2832;if(d<-Math.PI)d+=6.2832;return d};
// all targets reachable?
out.drops=drop.map(p=>[roadAt(p.x,p.z).d.toFixed(1),roadAt(p.x,p.z).r.n]);
// race autopilot follows the roads via dense graph
const nodes=[],id=new Map();let CAR=1;const bld=()=>{nodes.length=0;ROADS.forEach(r=>{if(CAR&&r.k==='p')return;let pr=-1;resample(r.p,6).forEach(p=>{const k=nodes.push({x:p[0],z:p[1],e:[]})-1;if(pr>=0){nodes[pr].e.push(k);nodes[k].e.push(pr)}pr=k})});
nodes.forEach((a,i)=>nodes.forEach((b,j)=>{if(j>i&&Math.hypot(a.x-b.x,a.z-b.z)<9&&!a.e.includes(j)){a.e.push(j);b.e.push(i)}}))};bld();
const nr=p=>nodes.reduce((m,n,i)=>Math.hypot(n.x-p.x,n.z-p.z)<Math.hypot(nodes[m].x-p.x,nodes[m].z-p.z)?i:m,0);
const path=(a,b)=>{const D=nodes.map(()=>1e9),pv=[],s=nr(a),t=nr(b),Q=new Set([s]);D[s]=0;while(Q.size){let u=null;for(const q of Q)if(u===null||D[q]<D[u])u=q;Q.delete(u);if(u===t)break;nodes[u].e.forEach(w=>{const d=D[u]+Math.hypot(nodes[u].x-nodes[w].x,nodes[u].z-nodes[w].z);if(d<D[w]){D[w]=d;pv[w]=u;Q.add(w)}})}const o=[];for(let u=t;u!==undefined;u=pv[u])o.unshift(nodes[u]);o.push(b);return o};
// make room for oncoming traffic: on the centre line the bus stops for the car and both wait for ever
const room=(v,L,k)=>{const a=L[k],b=L[k+1];if(!b||!NPC.some(n=>!n.idle&&Math.hypot(n.x-v.x,n.z-v.z)<35&&Math.cos(n.a-v.a)<-.5))return a;const l=Math.hypot(b.x-a.x,b.z-a.z)||1;return{x:a.x-(b.z-a.z)/l*1.8,z:a.z+(b.x-a.x)/l*1.8}};
const drv=(m,vm)=>{go(m);const v=VEH[m.id==='pak'?1:0];ride=v;P.g.visible=false;begin(m);v.fr=0;v.px=v.pz=1e9;let n=-1,pa=[],k=0,t=0;while(cur&&t<620){if(ci!==n){n=ci;pa=path(v,m.pts[ci]);k=0}while(k<pa.length-1&&Math.hypot(pa[k].x-v.x,pa[k].z-v.z)<8)k++;const d=steer(v,room(v,pa,k)),last=Math.hypot(m.pts[ci].x-v.x,m.pts[ci].z-v.z);const w=m.slow&&last<16?(last<7?0:4):Math.abs(d)>.5?5:vm;jx=clamp(-d*2.5,-1,1);jy=v.v<w-.5?1:v.v>w+1?-1:0;if(Math.abs(v.v)<.8&&w>1)v.stk=(v.stk||0)+1;else v.stk=0;if(!(++v.fr%90)){if(w>1&&!(v.rev>0)&&Math.hypot(v.x-v.px,v.z-v.pz)<1.5)v.stk=46;v.px=v.x;v.pz=v.z}if(v.stk>45){v.rev=50;v.stk=0;v.jam=(v.jam||0)+1}if(v.rev>0){v.rev--;jy=-1;jx=-jx}step(1/30);t+=1/30;}jx=jy=0;const r=['jams '+(v.jam||0),document.getElementById('msg').textContent,ci<m.pts.length&&[m.pts[ci].x|0,m.pts[ci].z|0],S.m[m.id]?'ok':'FAIL ci'+n+' at '+[v.x|0,v.z|0],t|0,S.best[m.id]];ride=null;cur=null;return r};
out.pak=drv(MIS[0],11);out.run=drv(MIS[1],15);
// fire alarm: the cars of the missions before go home first, a bus that waits behind one blocks the street. Then walk into the hall, drive to the house, get out, hold the water on the fire
const alarm=(h,vm)=>{const m=MIS[6];delete S.m.feu;VEH.forEach(resetV);ride=null;P.g.visible=true;go(m);sim(.2);begin(m);FIRE.stop();FIRE.begin(h);showGoal();sim(2.5);const gate=FIRE.open;[P.x,P.z]=FIRE.at(7.6,2.5);sim(.1);const offer=near&&near.t;act();const v=LF10,ho=FIRE.house,pa=[...[4,8,13].map(q=>{const[x,z]=FIRE.at(5,q);return{x,z}}),...path({x:FIRE.at(5,19)[0],z:FIRE.at(5,19)[1]},{x:ho.dx,z:ho.dz})];let k=0,t=0,st=0,bk=0;while(cur&&t<300){while(k<pa.length-1&&Math.hypot(pa[k].x-v.x,pa[k].z-v.z)<(k<3?3:7))k++;const d=steer(v,room(v,pa,k)),last=Math.hypot(ho.dx-v.x,ho.dz-v.z);if(last<18&&Math.abs(v.v)<.5)break;const w=last<17?0:Math.abs(d)>.5?4:k<4?4:vm;jx=clamp(-d*2.5,-1,1);jy=v.v<w-1?1:v.v>w+1?-1:0;if(last<17)jy=v.v>.6?-1:0;st=Math.abs(v.v)<.3&&last>18?st+1:0;if(st>60)bk=40;if(bk>0){bk--;jy=-1;jx=-jx}step(1/30);t+=1/30}
jx=jy=0;const drove=t|0;sim(1);act();sim(.2);const hose=FIRE.hose;let w=0;const cx=ho.dx-ho.x,cz=ho.dz-ho.z,L=Math.hypot(cx,cz);while(cur&&w<90){const s=FIRE.spots.find(s=>s.hp>0),far=Math.hypot(P.x-ho.dx,P.z-ho.dz);if(far>4){yaw=Math.atan2(ho.dx-P.x,ho.dz-P.z);jy=1;key.Space=0}else{jy=0;key.Space=1;yaw=Math.atan2(s.x-P.x,s.z-P.z)}dragT=1;step(1/30);w+=1/30}key.Space=0;jy=0;const o=[ho.n,gate,offer,drove,hose,S.m.feu===1,w|0,Math.hypot(v.x-ho.dx,v.z-ho.dz)|0];if(cur)finish(false);return o};
{const H=FIRE.homes,pick=ALL?Object.values(H.reduce((o,h)=>(o[h.n]=o[h.n]||h,o),{})):[H.find(h=>h.n==='Am Emsbach'),H.find(h=>h.n==='Erlenblick')];out.feu=pick.map(h=>alarm(h,11));}
;CAR=0;bld();
go(MIS[3]);begin(MIS[3]);{let n=-1,pa,k,t=0;key.ShiftLeft=1;while(cur&&t<900){if(ci!==n){n=ci;pa=path(P,MIS[3].pts[ci]);k=0}while(k<pa.length-1&&Math.hypot(pa[k].x-P.x,pa[k].z-P.z)<3)k++;yaw=Math.atan2(pa[k].x-P.x,pa[k].z-P.z);jy=1;dragT=1;step(1/30);t+=1/30}key.ShiftLeft=0;jy=0;out.hik=[S.m.hik,t|0,n]}
return JSON.stringify(out)})()"""))
check("parcels can be delivered from the road", all(abs(float(d)) < 2 for d, _ in r["drops"]))
check("Pakettour", r["pak"][3] == "ok", r["pak"][1])
check("Rund um Oberems", r["run"][3] == "ok", r["run"][1])
for q in r["feu"]:
    check("Feueralarm, " + q[0], q[1] == 1 and "Einsteigen" in q[2] and q[4] and q[5], q[1:])
check("Gipfelwanderung", r["hik"][0], f"{r['hik'][1]} s")
r = json.loads(pg.evaluate("""(()=>{const m=MIS[2];cur=null;go(m);ride=GL;P.g.visible=false;begin(m);let t=0,log=[],n=0,mn=999;const v=GL;while(cur&&t<300){if(ci!==n){log.push([n,t|0,v.y-H(v.x,v.z)|0]);n=ci}const p=m.pts[ci];let d=(Math.atan2(p.x-v.x,p.z-v.z)-v.a)%6.2832;if(d>Math.PI)d-=6.2832;if(d<-Math.PI)d+=6.2832;if(!v.air||v.w)jy=1,jx=0;else{jx=clamp(-d*1.6,-1,1);const dh=p.y-v.y,D=Math.hypot(p.x-v.x,p.z-v.z);jy=v.v<17?.4:clamp(-dh/D*2.5+(v.v<21?.1:-.05),-1,1);}step(1/30);t+=1/30}jx=jy=0;return JSON.stringify([S.m.fly,t|0,n,log,v.y-H(v.x,v.z)|0,$('msg').textContent,m.pts.map(p=>p.y|0)])})()"""))
check("Segelflug", r[0], r[5])
r = pg.evaluate("""(()=>{const m=MIS[4];cur=null;if(GL.air)GL.air=0;resetV(GL);go(m);begin(m);let t=0;key.ShiftLeft=1;while(cur&&t<200){const s=SHEEP.filter(s=>!s.in).sort((a,b)=>Math.hypot(b.x-PEN[0],b.z-PEN[1])-Math.hypot(a.x-PEN[0],a.z-PEN[1]))[0];if(!s){step(1/30);continue}const a=Math.atan2(s.x-PEN[0],s.z-PEN[1]);const tx=s.x+Math.sin(a)*5,tz=s.z+Math.cos(a)*5;let q=Math.atan2(tx-P.x,tz-P.z);const ds=Math.hypot(P.x-s.x,P.z-s.z);yaw=q;dragT=1;jy=Math.hypot(tx-P.x,tz-P.z)>1?1:.0;step(1/30);t+=1/30}jy=0;key.ShiftLeft=0;return [S.m.shp,t|0,SHEEP.filter(s=>s.in).length]})()""")
check("Schafe hüten", r[0], f"{r[1]} s")
# Round flight, at different times of day and in rain: neither may matter. Then a pilot who only turns gently
FLY = """([time, wet, bank]) => { const m = MIS[5], v = GL; delete S.m.rfl; cur = null; tod = time; rain = !!wet; go(m); ride = v; P.g.visible = false; begin(m); let t = 0, n = -1, log = [], low = 999;
  const steer = p => { let d = (Math.atan2(p.x - v.x, p.z - v.z) - v.a) % 6.2832; if (d > Math.PI) d -= 6.2832; if (d < -Math.PI) d += 6.2832; return clamp(-d * 1.6, -bank, bank); };
  while (cur && t < 700) { const p = m.pts[ci]; if (ci !== n) { n = ci; log.push([n, t | 0, v.y | 0]); } const D = Math.hypot(p.x - v.x, p.z - v.z); if (ci) low = Math.min(low, p.land ? 999 : v.y - H(v.x, v.z)); jx = 0;
    if (!v.air || v.w) jy = 1; else if (p.up) { jy = v.v < 17 ? .2 : v.v > 20 ? -.12 : 0; const t0 = TH.reduce((a, b) => Math.hypot(b[0] - v.x, b[1] - v.z) < Math.hypot(a[0] - v.x, a[1] - v.z) ? b : a), q = Math.hypot(t0[0] - v.x, t0[1] - v.z); jx = q < 60 ? bank : steer({ x: t0[0], z: t0[1] }); }
    else { if (p.land) { const u = [-Math.sin(v.ha), -Math.cos(v.ha)], [X, Z] = RUNWAY[1], k = Math.max(0, (v.x - X) * u[0] + (v.z - Z) * u[1]) + 120; jx = steer({ x: X + u[0] * k, z: Z + u[1] * k }); } else jx = steer(p); const dh = p.y + (p.land ? 1 : 0) - v.y; jy = v.v < 17 ? .4 : clamp(-dh / Math.max(D, 60) * 2.5 + (v.v < 21 ? .1 : -.05), -1, p.land && v.y - H(v.x, v.z) < 12 ? .15 : 1); }
    step(1 / 30); t += 1 / 30; } jx = jy = 0; rain = false; if (cur) finish(false); return [S.m.rfl, t | 0, log, low | 0, m.time, $('msg').textContent]; }"""
runs = [pg.evaluate(FLY, a) for a in ([.55, 0, 1], [.05, 0, 1], [.8, 1, 1], [.55, 0, .6])]
for name, q in zip(("day", "night", "evening rain", "gentle pilot"), runs):
    check("Rundflug, " + name, q[0] and q[1] < q[4] * .75, f"{q[1]} of {q[4]} s, {q[5]}, steps {q[2]}, lowest {q[3]} m")
check("time of day and rain do not change the flight", runs[0][1:4] == runs[1][1:4] == runs[2][1:4])
offer = """(done, i) => { S.m = done; cur = null; resetV(GL); if (i) go(MIS[i]); else want = null; ride = GL; step(1 / 30); const t = near && near.m && near.m.id; ride = null; return t; }"""
check("glider offers both flights", [pg.evaluate(f"({offer})({a})") for a in ("{}, 0", "{fly: 1}, 0", "{fly: 1, rfl: 1}, 5", "{}, 5", "{rfl: 1}, 2")] == ["fly", "rfl", "rfl", "rfl", "fly"])
check("landing beside the runway fails", pg.evaluate("""(() => { const m = MIS[5]; S.m = {}; go(m); ride = GL; begin(m); ci = m.pts.length - 1; Object.assign(GL, { x: -480, z: -430, air: 1, w: 0, v: 18, p: -.2 }); GL.y = H(GL.x, GL.z) + 1; sim(4); return !cur && !S.m.rfl && $('msg').textContent; })()""") == "Das war neben dem Flugplatz.")
# After a crash the glider must get up again, also from a wood or between houses: forward brings it back to the start, forward again starts it
back = pg.evaluate("""[[560, -200], [-60, 20], [-385, -474], [936, -678]].map(([x, z]) => { cur = null; go(MIS[2]); ride = GL; Object.assign(GL, { x, z, a: 1, air: 1, w: 0, v: 30, p: -.9, b: .8 }); GL.y = H(x, z) + 3; sim(6); const down = !GL.air, hint = $('msg').textContent.includes('zurück zum Start'); jy = 1; step(1 / 30); const home = Math.hypot(GL.x - GL.hx, GL.z - GL.hz) < 1; sim(8); jy = 0; const up = GL.air && GL.y > H(GL.x, GL.z) + 30; ride = null; resetV(GL); return [down, hint, home, up]; })""")
check("glider starts again after a crash", all(all(q) for q in back), back)
check("glider starts on the rise and looks to the village", pg.evaluate("H(GL.hx, GL.hz) > 398 && inAir(GL.hx, GL.hz) && Math.cos(GL.ha - Math.atan2(START[0] - GL.hx, START[1] - GL.hz)) > .95"))
check("travelling to a mission: the sign does not cover the view", pg.evaluate("""MIS.map(m => { go(m); sim(.6); const k = MARKS.find(k => Math.hypot(k.x - m.at[0], k.z - m.at[1]) < 1); return camP.distanceTo(k.sign.position) > 4 && k.sign.scale.x < 2; })"""  ) == [True] * 9)
# The marked trail along the rocks, walked on its own line
r = pg.evaluate("""(() => { const m = MIS[7], r = ROUTES.find(r => r.s === 'kite').p[0]; cur = null; ride = null; P.g.visible = true; delete S.m.zbs; go(m); begin(m); const L = resample(r.filter(q => q[0] < 1466), 2.5); let k = 0, t = 0; key.ShiftLeft = 1; while (cur && t < 700) { while (k < L.length - 1 && Math.hypot(L[k][0] - P.x, L[k][1] - P.z) < 2) k++; yaw = Math.atan2(L[k][0] - P.x, L[k][1] - P.z); jy = 1; dragT = 1; step(1 / 30); t += 1 / 30; } key.ShiftLeft = 0; jy = 0; return [!!S.m.zbs, t | 0, m.time, ci, k, L.length, P.x | 0, P.z | 0]; })()""")
check("Zacken-Beilstein-Steig", r[0], r)
# Watch at the Limes: along the trail to the tower and through the wood to the second building. The Roman buildings stand there only during the mission
r = pg.evaluate("""(() => { const m = MIS[8], r = ROUTES.find(r => r.s === 'tower').p.find(q => q.length > 9).filter(q => q[0] < 1190), [T, B] = m.pts.slice(-2); cur = null; ride = null; P.g.visible = true; delete S.m.lim; const seen = () => [LIMES.on === true && LIMES.g.parent === scene, LIMES.fires.map(f => f.visible).join()].join('/'); go(m); begin(m); const o = [seen()], L = [...resample(r, 2.5).filter(q => q[0] > m.at[0] + 6), [T.x, T.z], [B.x, B.z]]; let k = 0, t = 0; key.ShiftLeft = 1;
  while (cur && t < m.time + 5) { while (k < L.length - 1 && Math.hypot(L[k][0] - P.x, L[k][1] - P.z) < 2) k++; yaw = Math.atan2(L[k][0] - P.x, L[k][1] - P.z); jy = 1; dragT = 1; step(1 / 30); t += 1 / 30; if (ci === m.pts.length - 1 && o.length < 2) o.push(seen()); } key.ShiftLeft = 0; jy = 0; o.push(seen()); const logs = LIMES.logs; LIMES.show(false); o.push([LIMES.on, LIMES.g.parent === null].join('/')); return [!!S.m.lim, t | 0, m.time, ci, k, L.length, P.x | 0, P.z | 0, logs, o]; })()""")
check("Wache am Limes", r[0] and r[1] < r[2] * .85, r)
check("Roman buildings only during the mission, fires one after the other", r[8] > 1500 and r[9] == ["true/false,false", "true/true,false", "true/true,true", "false/true"], r[8:])
# Fire station: the gate is solid while shut, opens for a visitor, and the engine leaves nobody inside. Blue light and siren go through three steps
check("gate shuts and opens", pg.evaluate("""(() => { if (cur) finish(false); ride = null; resetV(LF10); const p = (u, v) => { [P.x, P.z] = FIRE.at(u, v); sim(3); }; p(60, 60); const shut = FIRE.open === 0 && collide({ x: FIRE.at(5, 5.5)[0], z: FIRE.at(5, 5.5)[1] }, .3); p(5, 9); const [x, z] = FIRE.at(5, 5.5), free = FIRE.open === 1 && !collide({ x, z }, .3); return shut && free; })()"""))
# Turnout gear: on from the alarm to its end, for the sex of the player, casts its shadow like the own clothes, and the own clothes are back afterwards
suit = pg.evaluate("""async () => { if (cur) finish(false); FIRE.stop(); ride = null; playing = true; const own = RM.manT[PLAYER], w = RM.P.h.who, mesh = () => P.g.children[0], lay = mesh().layers.mask, at = m => w[RM.manT.indexOf(m.material.map)]; sim(.1); const o = [mesh().material.map === own]; go(MIS[6]); sim(.1); begin(MIS[6]); for (let i = 0; i < 200 && mesh().material.map === own; i++) { await new Promise(q => setTimeout(q, 50)); sim(.1); }
  o.push(at(mesh()).suit === 1 && at(mesh()).sex === w[PLAYER].sex, P.g.visible && P.g.parent === scene && mesh().layers.mask === lay, Math.hypot(P.g.position.x - P.x, P.g.position.z - P.z) < .1); finish(false); sim(.1); o.push(mesh().material.map === own && P.g.visible && P.g.parent === scene); resetV(LF10); return o; }""")
check("turnout gear during the fire alarm only", all(suit), suit)
check("blue light and siren", pg.evaluate("(() => { ride = LF10; const o = []; for (let i = 0; i < 3; i++) { horn(); o.push(FIRE.siren); } ride = null; return o.join(); })()") == "1,2,0")
check("houses that burn are in the village, on a street", pg.evaluate("FIRE.homes.length > 150 && FIRE.homes.every(h => inVill(h.x, h.z) && h.n)"))

# A sign without its light ground is a plain disc: a symbol that forgets beginPath() fills all of it
plain = pg.evaluate("""Object.keys(ICON).filter(k => { const D = signTex(k, '#ffd23f').image.getContext('2d').getImageData(0, 0, 256, 256).data; let n = 0; for (let i = 0; i < D.length; i += 4) if (D[i] > 250 && D[i + 1] > 240 && D[i + 2] > 220) n++; return n < 12000 || n > 27000; })""")
check("every mission sign shows its symbol on a light ground", not plain and pg.evaluate("MIS.every(m => ICON[m.id] || m.id === 'rfl')"), plain)
# The guide: a way on the roads to every house that can burn, a word before each turn, a new way after leaving the old one, and nothing left when the mission ends
r = pg.evaluate("""(() => { const tick = () => { hudT = 0; hud(1); }, bad = [], len = (L, k) => { let s = 0; for (let i = 1; i <= k; i++) s += Math.hypot(L[i][0] - L[i - 1][0], L[i][1] - L[i - 1][1]); return s; }; cur = null; ride = null; VEH.forEach(resetV); go(MIS[6]); begin(MIS[6]); ride = LF10; P.g.visible = false;
  for (const h of FIRE.homes) { FIRE.stop(); FIRE.begin(h); tick(); const L = NAV.way, d = Math.hypot(h.dx - LF10.x, h.dz - LF10.z); if (d > 25 && (!L || L.slice(0, -1).some(p => roadAt(p[0], p[1]).d > 5) || len(L, L.length - 1) > 5 * d + 300)) bad.push(h.n); }
  const h = FIRE.homes.find(h => h.n === 'Zur Herrnwiese'); FIRE.stop(); FIRE.begin(h); tick(); const L = NAV.way, words = []; for (let k = 0; k < L.length - 8; k++) { LF10.x = L[k][0]; LF10.z = L[k][1]; LF10.a = Math.atan2(L[k + 1][0] - L[k][0], L[k + 1][1] - L[k][1]); tick(); const t = $('gN').textContent; if (/^Jetzt/.test(t) && !words.includes(t)) words.push(t); }
  const kept = NAV.way === L; LF10.x = L[10][0] + 60; LF10.z = L[10][1] + 60; for (let i = 0; i < 20; i++) tick(); const again = NAV.way !== L && !!NAV.way; finish(false); tick(); ride = null; resetV(LF10); return { bad, words, kept, again, gone: !NAV.way && !NAV.mesh.visible }; })()""")
check("guide leads to every burning house", not r["bad"], r["bad"])
check("guide names the turns", r["words"] == ["Jetzt links · Hauptstraße", "Jetzt rechts · Eckgasse", "Jetzt rechts · Röderter Weg", "Jetzt rechts · Zur Herrnwiese"], r["words"])
check("guide keeps its way, finds a new one, and goes", r["kept"] and r["again"] and r["gone"], r)
