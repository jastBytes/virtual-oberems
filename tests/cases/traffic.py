# Traffic and bus: visible, keeping the limits, never touching each other or parked cars, no jams
import json

pg = page(480, 300)
pg.evaluate("realEnv = () => {}")  # hours pass here: do not draw new reflections for every height of the sun
pg.click("#go")
r = json.loads(pg.evaluate("""(()=>{P.x=60;P.z=-330;const Z={},lim=(n)=>{const x=n.x,z=n.z;if(n.way===main){const i=n.i;return i<SI[0]?80:i<SI[1]?30:i<SI[2]?50:60}return 80};const at=(x,z)=>main.reduce((b,p,i)=>{const d=Math.hypot(p[0]-x,p[1]-z);return d<b[0]?[d,i]:b},[1e9,0])[1];window.SI=[at(-386,13),at(-6,-204),at(-7,-610)];for(let t=0;t<30*1500;t++){if(t%9000===0)tod=.4;step(1/30);if(t<300)continue;for(const n of NPC){if(n.idle)continue;const k=(n.way===main?'dorf ':'B8 ')+lim(n)+(n.bus?' bus':''),q=Z[k]||(Z[k]=[0,0,0,0]),v=n.v*3.6;q[0]=Math.max(q[0],v);q[1]+=v;q[2]++;if(v>lim(n)+1)q[3]++}}for(const k in Z){const q=Z[k];Z[k]=[+q[0].toFixed(1),+(q[1]/q[2]).toFixed(1),q[3]]}return JSON.stringify([Z,BUS.lead])})()"""))
for zone, (top, mean, over) in r[0].items():
    limit = int("".join(c for c in zone.split()[1] if c.isdigit()))
    check(f"speed {zone}", top <= limit + 2, f"top {top}, mean {mean} km/h")
check("bus was on the road", any("bus" in k for k in r[0]))
strip, gap, where, near, still = json.loads(pg.evaluate("""(()=>{P.x=60;P.z=-330;let m=99,at=null,near=0;const still=NPC.map(()=>0),mx=NPC.map(()=>0);for(let t=0;t<30*1500;t++){if(t%9000===0){BUS.idle||0;tod=.4+t*1e-6}step(1/30);const L=NPC.filter(q=>q.way===main&&!q.idle&&q.v!==undefined&&t>900);for(let i=0;i<L.length;i++){for(let j=i+1;j<L.length;j++){const a=L[i],b=L[j],dx=b.x-a.x,dz=b.z-a.z,s=Math.sin(a.a),c=Math.cos(a.a),u=Math.abs(dx*s+dz*c),v=Math.abs(dx*c-dz*s),lim=a.bus||b.bus?7:4;if(u<lim&&Math.min(a.i,b.i)>8&&Math.max(a.i,b.i)<main.length-9){if(v<m){m=v;at=[a.x|0,a.z|0,a.d,b.d,!!(a.bus||b.bus)]}if(v<(a.bus||b.bus?2.25:1.95))near++}}}NPC.forEach((n,i)=>{if(!n.idle&&n.v<.3){still[i]++;mx[i]=Math.max(mx[i],still[i])}else still[i]=0})}return JSON.stringify([STRIP,+m.toFixed(2),at,near,mx.map(q=>Math.round(q/30))])})()"""))
check("oncoming vehicles keep apart", near == 0, f"closest {gap} m {where}")
check("no jams", max(still) < 60, f"longest stop {max(still)} s")
n, hit, side, opp, _ = pg.evaluate("""(()=>{let hit=0,n=0,m=9,opp=9,W=[];P.x=60;P.z=-330;const cars=world.lane;for(let t=0;t<14000;t++){step(1/30);if(t%2500===0)W.push(NPC.map(q=>[q.x|0,q.z|0,+q.v.toFixed(1)]).slice(0,3));const L=NPC.filter(q=>q.way===main&&stripAt(q.x,q.z));for(const q of L){n++;for(const c of cars){const u=q.x-c[0],v=q.z-c[1];if(Math.abs(u*Math.sin(c[2])+v*Math.cos(c[2]))<4){const s=Math.abs(u*Math.cos(c[2])-v*Math.sin(c[2]));m=Math.min(m,s);if(s<1.9)hit++}}for(const o of L)if(o!==q&&Math.abs(o.z-q.z)<4)opp=Math.min(opp,Math.abs(o.x-q.x))}}return [n,hit,+m.toFixed(2),+opp.toFixed(2),JSON.stringify(W)]})()""")
check("clear of parked cars", hit == 0, f"{side} m")
check("every vehicle has a valid height", pg.evaluate("NPC.every(n => n.idle || !n.g.visible || Number.isFinite(n.g.position.y))"))
check("some vehicle is drawn", pg.evaluate("NPC.some(n => n.g.visible)"))

# Buses drive the trips of the timetable: through the village in both directions, or with a turn at the north end; the sign at the stop names the next ones
trip = """(k, way) => { for (const b of BUSES) b.idle = 1; BUSES[1].clock = () => {}; live = false; const q = BUST[k].find(q => q[4] === way), i = [], S = BUS.stops.map(() => 0); playing = false; const T0 = tod; tod = q[0] / 1440; GONE.length = 0; BUS.clock(q[0], k, false); if (BUS.trip !== q) return 'not started'; const a = [BUS.x, BUS.i]; let dirs = new Set(), waits = 0, w = 0; for (let t = 0; t < 30 * 1100 && !BUS.idle; t++) { step(1 / 30); tod = q[0] / 1440; dirs.add(BUS.d); if (BUS.wait > 0 && !w) waits++; w = BUS.wait > 0; } tod = T0; playing = true; return [BUS.idle, [...dirs].join(), waits, Math.round(BUS.i / main.length * 10)]; }"""
for k, way, want in ((0, 1, "1"), (0, -1, "-1"), (0, 2, "1,-1")):
    r = pg.evaluate(f"({trip})({k}, {way})"); check(f"bus trip, way {way}", isinstance(r, list) and r[0] == 1 and r[1] == want and r[2] == (6 if way == 2 else 3) and r[3] == (10 if way == 1 else 0), r)
# The last bus of a Saturday comes at 01:03 on Sunday, in the timetable at minute 1503. In other nights there is none
night = pg.evaluate("""[17, 18].map(d => { for (const b of BUSES) { b.idle = 1; b.trip = null; } GONE.length = 0; live = false; tod = tod0 = 63 / 1440; t0 = Date.UTC(2027, 0, d, 0, 3); step(1 / 30); return BUS.trip && BUS.trip[0]; })""")
check("bus after midnight belongs to the day before", night == [1503, None], night)
check("timetable at the stop", pg.evaluate("/^Ab Am Pol: 07:00 Linie 60 nach Königstein|^Ab Am Pol: 07:01 Linie 60/.test(busInfo(Date.UTC(2027, 0, 19, 6), 420))"), pg.evaluate("busInfo(Date.UTC(2027, 0, 19, 6), 420)"))
check("timetable after the last bus", pg.evaluate("busInfo(Date.UTC(2027, 0, 19, 22), 1439)").startswith("Ab Am Pol: heute kein Bus mehr"))
