# Traffic and bus: visible, keeping the limits, never touching each other or parked cars, no jams
import json

pg = page(480, 300)
pg.click("#go")
r = json.loads(pg.evaluate("""(()=>{P.x=60;P.z=-330;const Z={},lim=(n)=>{const x=n.x,z=n.z;if(n.way===main){const i=n.i;return i<SI[0]?80:i<SI[1]?30:i<SI[2]?50:60}return 80};const at=(x,z)=>main.reduce((b,p,i)=>{const d=Math.hypot(p[0]-x,p[1]-z);return d<b[0]?[d,i]:b},[1e9,0])[1];window.SI=[at(-386,13),at(-6,-204),at(-7,-610)];for(let t=0;t<30*1500;t++){if(t%9000===0)tod=.4;step(1/30);if(t<300)continue;for(const n of NPC){if(n.idle)continue;const k=(n.way===main?'dorf ':'B8 ')+lim(n)+(n.bus?' bus':''),q=Z[k]||(Z[k]=[0,0,0,0]),v=n.v*3.6;q[0]=Math.max(q[0],v);q[1]+=v;q[2]++;if(v>lim(n)+1)q[3]++}}for(const k in Z){const q=Z[k];Z[k]=[+q[0].toFixed(1),+(q[1]/q[2]).toFixed(1),q[3]]}return JSON.stringify([Z,BUS.lead])})()"""))
for zone, (top, mean, over) in r[0].items():
    limit = int("".join(c for c in zone.split()[1] if c.isdigit()))
    check(f"speed {zone}", top <= limit + 2, f"top {top}, mean {mean} km/h")
check("bus was on the road", any("bus" in k for k in r[0]))
strip, gap, where, near, still = json.loads(pg.evaluate("""(()=>{P.x=60;P.z=-330;let m=99,at=null,near=0;const still=NPC.map(()=>0),mx=NPC.map(()=>0);for(let t=0;t<30*1500;t++){if(t%9000===0){BUS.idle||0;tod=.4+t*1e-6}step(1/30);const L=NPC.filter(q=>q.way===main&&!q.idle&&q.v!==undefined&&t>900);for(let i=0;i<L.length;i++){for(let j=i+1;j<L.length;j++){const a=L[i],b=L[j],dx=b.x-a.x,dz=b.z-a.z,s=Math.sin(a.a),c=Math.cos(a.a),u=Math.abs(dx*s+dz*c),v=Math.abs(dx*c-dz*s),lim=a.bus||b.bus?7:4;if(u<lim&&Math.min(a.i,b.i)>8&&Math.max(a.i,b.i)<main.length-9){if(v<m){m=v;at=[a.x|0,a.z|0,a.d,b.d,!!(a.bus||b.bus)]}if(v<(a.bus||b.bus?2.25:1.95))near++}}}NPC.forEach((n,i)=>{if(!n.idle&&n.v<.3){still[i]++;mx[i]=Math.max(mx[i],still[i])}else still[i]=0})}return JSON.stringify([STRIP,+m.toFixed(2),at,near,mx.map(q=>Math.round(q/30))])})()"""))
check("oncoming vehicles keep apart", near == 0, f"closest {gap} m")
check("no jams", max(still) < 60, f"longest stop {max(still)} s")
n, hit, side, opp, _ = pg.evaluate("""(()=>{let hit=0,n=0,m=9,opp=9,W=[];P.x=60;P.z=-330;const cars=world.lane;for(let t=0;t<14000;t++){step(1/30);if(t%2500===0)W.push(NPC.map(q=>[q.x|0,q.z|0,+q.v.toFixed(1)]).slice(0,3));const L=NPC.filter(q=>q.way===main&&stripAt(q.x,q.z));for(const q of L){n++;for(const c of cars){const u=q.x-c[0],v=q.z-c[1];if(Math.abs(u*Math.sin(c[2])+v*Math.cos(c[2]))<4){const s=Math.abs(u*Math.cos(c[2])-v*Math.sin(c[2]));m=Math.min(m,s);if(s<1.9)hit++}}for(const o of L)if(o!==q&&Math.abs(o.z-q.z)<4)opp=Math.min(opp,Math.abs(o.x-q.x))}}return [n,hit,+m.toFixed(2),+opp.toFixed(2),JSON.stringify(W)]})()""")
check("clear of parked cars", hit == 0, f"{side} m")
check("every vehicle has a valid height", pg.evaluate("NPC.every(n => n.idle || !n.g.visible || Number.isFinite(n.g.position.y))"))
check("some vehicle is drawn", pg.evaluate("NPC.some(n => n.g.visible)"))
r = pg.evaluate("""(()=>{cur=null;ride=null;playing=false;live=false;tod0=0;tod=378/1440;t0=Date.parse('2026-12-22T00:00:00Z');BUS.idle=1;step(1/30);const first=!BUS.idle;BUS.idle=1;t0+=864e5;step(1/30);return [first,!BUS.idle,BUS.to]})()""")
check("bus runs again on the next day", all(r[:2]), r)
