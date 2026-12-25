# An autopilot plays all five missions
import json

pg = page(480, 300)
pg.evaluate("realEnv = () => {}")  # hours pass here: do not draw new reflections for every height of the sun
pg.click("#go")
pg.evaluate("sim(.5)")
r = json.loads(pg.evaluate("""(()=>{const out={};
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
;CAR=0;bld();
go(MIS[3]);begin(MIS[3]);{let n=-1,pa,k,t=0;key.ShiftLeft=1;while(cur&&t<900){if(ci!==n){n=ci;pa=path(P,MIS[3].pts[ci]);k=0}while(k<pa.length-1&&Math.hypot(pa[k].x-P.x,pa[k].z-P.z)<3)k++;yaw=Math.atan2(pa[k].x-P.x,pa[k].z-P.z);jy=1;dragT=1;step(1/30);t+=1/30}key.ShiftLeft=0;jy=0;out.hik=[S.m.hik,t|0,n]}
return JSON.stringify(out)})()"""))
check("parcels can be delivered from the road", all(abs(float(d)) < 2 for d, _ in r["drops"]))
check("Pakettour", r["pak"][3] == "ok", r["pak"][1])
check("Rund um Oberems", r["run"][3] == "ok", r["run"][1])
check("Gipfelwanderung", r["hik"][0], f"{r['hik'][1]} s")
r = json.loads(pg.evaluate("""(()=>{const m=MIS[2];cur=null;go(m);ride=GL;P.g.visible=false;begin(m);let t=0,log=[],n=0,mn=999;const v=GL;while(cur&&t<300){if(ci!==n){log.push([n,t|0,v.y-H(v.x,v.z)|0]);n=ci}const p=m.pts[ci];let d=(Math.atan2(p.x-v.x,p.z-v.z)-v.a)%6.2832;if(d>Math.PI)d-=6.2832;if(d<-Math.PI)d+=6.2832;if(!v.air||v.w)jy=1,jx=0;else{jx=clamp(-d*1.6,-1,1);const dh=p.y-v.y,D=Math.hypot(p.x-v.x,p.z-v.z);jy=v.v<17?.4:clamp(-dh/D*2.5+(v.v<21?.1:-.05),-1,1);}step(1/30);t+=1/30}jx=jy=0;return JSON.stringify([S.m.fly,t|0,n,log,v.y-H(v.x,v.z)|0,$('msg').textContent,m.pts.map(p=>p.y|0)])})()"""))
check("Segelflug", r[0], r[5])
r = pg.evaluate("""(()=>{const m=MIS[4];cur=null;if(GL.air)GL.air=0;resetV(GL);go(m);begin(m);let t=0;key.ShiftLeft=1;while(cur&&t<200){const s=SHEEP.filter(s=>!s.in).sort((a,b)=>Math.hypot(b.x-PEN[0],b.z-PEN[1])-Math.hypot(a.x-PEN[0],a.z-PEN[1]))[0];if(!s){step(1/30);continue}const a=Math.atan2(s.x-PEN[0],s.z-PEN[1]);const tx=s.x+Math.sin(a)*5,tz=s.z+Math.cos(a)*5;let q=Math.atan2(tx-P.x,tz-P.z);const ds=Math.hypot(P.x-s.x,P.z-s.z);yaw=q;dragT=1;jy=Math.hypot(tx-P.x,tz-P.z)>1?1:.0;step(1/30);t+=1/30}jy=0;key.ShiftLeft=0;return [S.m.shp,t|0,SHEEP.filter(s=>s.in).length]})()""")
check("Schafe hüten", r[0], f"{r[1]} s")
