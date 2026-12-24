# Moves road axes into the middle of the cadastral road parcels (ALKIS), allowing for one-sided pavements (OSM). Source axes: game_v17/data.json
import shapely,json,math,pickle,numpy as np
from shapely.geometry import LineString,Point
from shapely.prepared import prep
U=shapely.from_wkb(open('stages/roadarea.wkb','rb').read()); D=json.load(open('../../../game/data.json')); O=json.load(open('stages/before_roads.json')); S=O['osm']['s']; PW=1.45
def walks(x,z,tx,tz):
    b,bd=None,7
    for s in S:
        l=math.hypot(s[7]-s[5],s[8]-s[6]) or 1; dx,dz=(s[7]-s[5])/l,(s[8]-s[6])/l
        if abs(dx*tx+dz*tz)<.75: continue
        d=LineString([(s[5],s[6]),(s[7],s[8])]).distance(Point(x,z))
        if d<bd: bd,b=d,(s,dx*tx+dz*tz>0)
    if not b: return 0,0
    L,R=bool(b[0][0]),bool(b[0][1]); return (L,R) if b[1] else (R,L)
def dens(P,h=5):
    o=[]
    for a,b in zip(P,P[1:]):
        n=max(1,round(math.dist(a,b)/h)); o+=[(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n)]
    return o+[tuple(P[-1])]
G=[]
for r in O['r']:
    P=dens(r['p']) if r['k'] in 'ls' else None
    if not P: G.append(None); continue
    n=len(P); off=np.full(n,np.nan); wd=[]; nn=[]
    for i,(x,z) in enumerate(P):
        a,b=P[max(0,i-1)],P[min(n-1,i+1)]; l=math.dist(a,b) or 1; tx,tz=(b[0]-a[0])/l,(b[1]-a[1])/l; nx,nz=-tz,tx; nn.append((nx,nz)) # normal points to the right of travel (z south)
        c=U.intersection(LineString([(x-nx*11,z-nz*11),(x+nx*11,z+nz*11)])); g=[q for q in getattr(c,'geoms',[c]) if q.length>2.4]
        if not g: continue
        q=min(g,key=lambda q:q.distance(Point(x,z))); s=[(p[0]-x)*nx+(p[1]-z)*nz for p in q.coords]; lo,hi=min(s),max(s)
        if hi-lo>13.5 or q.distance(Point(x,z))>3: continue
        L,R=walks(x,z,tx,tz); off[i]=np.clip((lo+PW*L+hi-PW*R)/2,-4,4); wd.append(hi-lo-PW*(L+R))
    ok=~np.isnan(off)
    if ok.sum()>=2:
        med=np.array([np.median(off[max(0,i-3):i+4][ok[max(0,i-3):i+4]]) if ok[max(0,i-3):i+4].any() else np.nan for i in range(n)]); k=~np.isnan(med); off=np.interp(np.arange(n),np.where(k)[0],med[k]); pad=np.pad(off,4,'edge'); w=np.exp(-np.arange(-4,5)**2/6.); off=np.convolve(pad,w/w.sum(),'valid')
    else: off=np.zeros(n)
    G.append(dict(P=P,line=LineString(P) if n>1 else None,d=np.array(nn)*off[:,None],w=np.median(wd) if len(wd)>3 else None,pr=(r['k']=='l',len(P))))
def disp(g,q): i=min(range(len(g['P'])),key=lambda i:math.dist(g['P'][i],q)); return g['d'][i]
node={}
for g in G:
    if not g: continue
    for q in (g['P'][0],g['P'][-1]):
        c=[h for h in G if h and h['line'].distance(Point(q))<1.2]; node[q]=disp(max(c,key=lambda h:h['pr']),q)
new=[]; mx=[]
for r,g in zip(O['r'],G):
    r=dict(r)
    if g:
        P=np.array(g['P']); d=g['d'].copy(); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))])
        for e,q in ((s,g['P'][0]),(s[-1]-s,g['P'][-1])): t=np.clip(1-e/min(12,max(1,s[-1])),0,1)[:,None]; t=t*t*(3-2*t); d=d*(1-t)+node[q]*t
        mx.append((round(float(np.linalg.norm(d,axis=1).max()),1),r['n'])); r['p']=[[round(float(a),1) for a in p] for p in LineString(P+d).simplify(.15).coords]
        if g['w'] and abs(P[0][0])<700 and P[0][1]>-720: r['w']=round(float(np.clip(min(r['w'],g['w']-.1),3,6.6)),1)
    new.append(r)
def mv(p):
    c=[h for h in G if h and h['pr'][0]]; h=min(c,key=lambda h:h['line'].distance(Point(p))); 
    if h['line'].distance(Point(p))>6: return p
    v=disp(h,p); return [round(p[0]+float(v[0]),1),round(p[1]+float(v[1]),1)]
D['r']=new; D['main']=[mv(p) for a in [dens(O['main'],15)] for p in a]; D['main']+=[q for q in [r for r in new if r['n']=='Seelenberger Straße' and r['p'][0]==[-93.2,-847.1]][0]['p'][::-1] if q[1]<-634] # traffic goes on to the map edge
json.dump(D,open('../../../game/data.json','w'),separators=(',',':'),ensure_ascii=False)
print(sorted(mx,reverse=True)[:12]); print([(r['n'],a['w'],r['w']) for r,a in zip(new,O['r']) if r['w']!=a['w']])
# generic houses outside the village: push them off the road
from shapely.geometry import Polygon
from shapely.strtree import STRtree
RL=[(LineString(r['p']),r['w']/2+.6) for r in D['r'] if r['k']!='p' and len(r['p'])>1]; RT=STRtree([a for a,_ in RL]); D['b']=O['b']; bad=0; real=[(b[0],b[1]) for b in D['B'] if isinstance(b[0],float)]
def box(b): x,z,w,d,r=b[:5]; c,s=math.cos(r),math.sin(r); return Polygon([(x+u*w/2*c+v*d/2*s,z-u*w/2*s+v*d/2*c) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))])
nb=[]
for b in D['b']:
    b=list(b); m=0
    for _ in range(12 if not(-700<b[0]<700 and -760<b[1]<700) else 0):
        B=box(b); h=[(RL[i][1]-RL[i][0].distance(B),i) for i in RT.query(B.buffer(5))]; h=[q for q in h if q[0]>.05]
        if not h: break
        e,i=max(h); q=RL[i][0].interpolate(RL[i][0].project(Point(b[0],b[1]))); l=math.hypot(b[0]-q.x,b[1]-q.y) or 1; st=max(.4,min(1,e)); b[0]=round(b[0]+(b[0]-q.x)/l*st,1); b[1]=round(b[1]+(b[1]-q.y)/l*st,1); m+=st
    if m: bad+=1; print('moved',b[:4],round(m,1),'STILL' if h else '')
    nb.append(b)
D['b']=nb; json.dump(D,open('../../../game/data.json','w'),separators=(',',':'),ensure_ascii=False); print(bad)
