# Streets as measured in the orthophoto (0.2 m), from stages/streets.json -> game/data.json: centre lines and widths `r`, traffic line `main`, pavements `wk`, widened mouths and turning places `jn`, the edge of the asphalt in the village with the pavements along it `kb`, road markings `mk`, arrows `ar`, lamps `lp`; one letter for each new road in `trk` of osm.json.
# Edges, kerbs, lines and shadows of lamps were read by eye in the photo, straightened along each street, and checked by drawing them over it (about 0.4 m). Dashes below trees are filled in evenly, edges in deep shade are guesses.
# Start in tools/pipeline/work, after roads.py, routes.py and stream.py (then stream.py once more). Starts from the roads in `stages/before_streets.json`, so it can be repeated.
import json,gzip,math,numpy as np,shapely
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import unary_union
G='../../../game/'; D=json.load(open(G+'data.json')); O=json.load(open(G+'osm.json')); M=json.load(open('../stages/streets.json'))
Z=json.load(gzip.open('../stages/before_streets.json.gz')); D.update(r=Z['r'],main=Z['main'],bund=Z['bund']); R=D['r']; trk=list(Z['trk']); src=list(range(len(R))); rnd=lambda p:[round(float(v),1) for v in p]
for q in M['roads']:
    r=R[q['i']]; assert r['n']==q['n']
    if q['p']: r['p']=q['p']
    if q['w']: r['w']=q['w']
for q in M['ends']: R[q['i']]['p'][-1 if q['end']=='end' else 0]=q['at']
axis={i:LineString(r['p']) for i,r in enumerate(R)}
for i in sorted({q['i'] for q in M['split']}):
    r=R[i]; L=axis[i]; cut=sorted(((L.project(Point(q['at'])),q) for q in M['split'] if q['i']==i),key=lambda a:a[0]); P=[(L.project(Point(p)),p) for p in r['p']]; s=[0]+[c for c,_ in cut]+[L.length]; w=[cut[0][1]['w1']]+[q['w2'] for _,q in cut]; new=[]
    for a,b,v in zip(s,s[1:],w): new.append(dict(r,w=v,p=[r['p'][0] if a==0 else rnd(L.interpolate(a).coords[0])]+[p for t,p in P if a+.5<t<b-.5]+[r['p'][-1] if b==L.length else rnd(L.interpolate(b).coords[0])]))
    R[i]=new[0]; R+=new[1:]; trk+=[trk[i]]*(len(new)-1); src+=[i]*(len(new)-1)
# paved lanes that were missing or drawn as tracks
for q in M['ways']:
    for i in q['instead'][1:]: R[i]['p']=q['p'][-2:]; R[i]['w'],trk[i]=q['w'],'a' # one line replaces both pieces
    for i in q['instead'][:1]:
        o=R[i]['p']; L=LineString(o); N=q['p'] if L.project(Point(q['p'][0]))<L.project(Point(q['p'][-1])) else q['p'][::-1]; f=[(L.project(Point(p)),p) for p in o]; u,v=(L.project(Point(p)) for p in(N[0],N[-1])); rest=[] if len(q['instead'])>1 else [[p for t,p in f if t<u-3]+[N[0]],[N[-1]]+[p for t,p in f if t>v+3]]
        for c in rest: # what the photo did not show stays as it was
            if len(c)>1: R.append(dict(R[i],p=c)); trk.append(trk[i]); src.append(-1)
        R[i]['p'],R[i]['w'],trk[i]=N,q['w'],'a'
    if not q['instead']: R.append({'n':q['n'],'k':'p','w':q['w'],'p':q['p']}); trk.append('a'); src.append(-1)
# the traffic follows the new lines
def follow(line,kind):
    ax=[LineString(r['p']) for r in R if r['k'] in kind]; m=LineString(line); out=[]
    for t in np.arange(0,m.length,4):
        p=m.interpolate(t); a=min(ax,key=lambda a:a.distance(p)); q=a.interpolate(a.project(p)); q=p if a.distance(p)>6 else q
        if not out or math.dist(out[-1],(q.x,q.y))>2: out.append((q.x,q.y))
    return [rnd(p) for p in LineString(out+[tuple(line[-1])]).simplify(.08).coords]
D['main'],D['bund']=follow(D['main'],'l'),follow(D['bund'],'b')
next(r for r in R if r['n']=='Brunnenplatz')['p'][:2]=[[-56,2.4],[-56.2,7.5],[-52.5,16.5]] # leaves the main road west of the old lime tree and goes around it
# pavements: pieces along the axis with width and kind (0 none, 1 asphalt, 2 paving) on the left and right. Where the photo cannot tell, those of OpenStreetMap with 1.3 m
S=O['s']; rib=unary_union([LineString(r['p']).buffer(r['w']/2,cap_style='flat') for r in R if r['k']!='p']); wk=[]; side_of=[]
def osm(x,z,tx,tz):
    b,bd=None,7
    for s in S:
        l=math.hypot(s[7]-s[5],s[8]-s[6]) or 1; c=((s[7]-s[5])*tx+(s[8]-s[6])*tz)/l
        if abs(c)<.75: continue
        d=LineString([(s[5],s[6]),(s[7],s[8])]).distance(Point(x,z))
        if d<bd: bd,b=d,(s,c>0)
    return (0,0) if not b else (b[0][0],b[0][1]) if b[1] else (b[0][1],b[0][0])
span={}
for i,side,a,b,w,t in M['walks']: L=axis[i]; u,v=sorted((L.project(Point(a)),L.project(Point(b)))); span.setdefault((i,side),[]).append((u,v,w,t))
for i,r in enumerate(R):
    if r['k'] not in 'ls': continue
    L=LineString(r['p']); A=axis[src[i]]; n=max(1,round(L.length/3)); run=None
    if not any(abs(x)<700 and -900<z<700 for x,z in r['p']): continue
    for k in range(n):
        a,b=(L.interpolate(L.length*t/n) for t in(k,k+1)); m=L.interpolate(L.length*(k+.5)/n); l=a.distance(b) or 1; f=A.project(m); o=osm(m.x,m.y,(b.x-a.x)/l,(b.y-a.y)/l); v=[]
        for side in(0,1):
            h=[q for q in span.get((src[i],side),[]) if q[0]<=f<=q[1]]; v+=[h[0][2],h[0][3] if h[0][2] else 0] if h else [1.3 if o[side] else 0,o[side]]
        if run and run[:4]==v and k%4: run[6:]=rnd((b.x,b.y))
        else: run=v+rnd((a.x,a.y))+rnd((b.x,b.y)); wk.append(run); side_of.append(r['w']/2)
D['wk']=[w for w in wk]
# The edge of all asphalt as one line: ribbons and measured areas together, corners rounded, never across a house
house=unary_union([shapely.make_valid(Polygon([(b[0]+F[t]/100,b[2]+F[t+2]/100) for t in range(0,len(F),3)])) for k,b in enumerate(D['B']) if k not in D['gone'] for p in b[6] for F in p[2]]).buffer(.2)
lots=unary_union([Polygon(p) for p in json.load(open('../stages/yards.json'))['lots']]).buffer(.3); lanes=unary_union([LineString(r['p']).buffer(r['w']/2+.2) for r in R if r['k']=='p']); water=unary_union([LineString([p[:2] for p in w]) for w in D['w']]); vill=unary_union([Polygon(p).buffer(0) for p in D['sied']])
fl=unary_union([Polygon(q['p']).buffer(0) for q in M['flares']]); allr=unary_union([rib,fl]); blur=lambda v,s:sum(np.roll(v,k,0)*math.exp(-k*k/2/s/s) for k in range(-12,13))/sum(math.exp(-k*k/2/s/s) for k in range(-12,13))
def dots(c): # a point every half metre on a ring
    c=np.array(c); l=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; n=max(8,round(l[-1]/.5)); s=np.arange(n)*l[-1]/n; return np.stack([np.interp(s,l,c[:,k]) for k in(0,1)],1)
ring=lambda c:blur(dots(c),3.4) # evened out over about 3 m
def smooth(g): return unary_union([Polygon(ring(p.exterior.coords),[ring(h.coords) for h in p.interiors if Polygon(h).area>4]).buffer(0) for p in getattr(g,'geoms',[g]) if p.length>12])
face=allr.buffer(2.5).buffer(-2.5).intersection(allr.buffer(1.2)).union(allr); face=smooth(face.difference(house)).buffer(1.5).buffer(-1.5).difference(house)
D['jn']=[]
g=face.difference(rib).buffer(-.12).buffer(.3,join_style='mitre').intersection(face).difference(rib.buffer(-.3))
for g in getattr(g,'geoms',[g]):
    if g.area<.6: continue
    g=shapely.set_precision(g.simplify(.05),.01); D['jn'].append([[round(v,2) for p in list(t.exterior.coords)[:3] for v in p] for q in getattr(g,'geoms',[g]) for t in shapely.constrained_delaunay_triangles(q).geoms if t.area>.004])
# `kb`: pieces of that edge, asphalt on the left: kind (0 a pale strip, 1 asphalt, 2 paving), then x, z and width of the pavement. Along a mouth the pavements of the two streets grow together; one that has none on the other side runs round the corner and ends there
E=[]; EW=[]
for w,h in zip(wk,side_of):
    l=math.hypot(w[6]-w[4],w[7]-w[5]) or 1; tx,tz=(w[6]-w[4])/l,(w[7]-w[5])/l
    for s,o in((0,-1),(1,1)): E.append(LineString([(w[4]-tz*h*o,w[5]+tx*h*o),(w[6]-tz*h*o,w[7]+tx*h*o)])); EW.append((w[s*2],w[s*2+1],tx,tz))
tree=shapely.STRtree(E); shapely.prepare([face,house,vill,lots,lanes]); D['kb']=[]; flat=fl.buffer(.1); shapely.prepare(flat)
def runs(v): # equal neighbours on a ring: [start, length, value]
    n=len(v); o=next((i for i in range(n) if v[i]!=v[i-1]),0); r=[]
    for i in range(o,o+n):
        if r and r[-1][2]==v[i%n]: r[-1][1]+=1
        else: r.append([i,1,v[i%n]])
    return r
def thin(P,e=.03): # Douglas and Peucker, the width counts like a third direction
    if len(P)<3: return P
    a,b=P[0],P[-1]; d=b-a; t=np.clip((P-a)@d/max(d@d,1e-9),0,1); q=np.linalg.norm(P-a-t[:,None]*d,axis=1); k=int(q.argmax()); return np.array([a,b]) if q[k]<e else np.vstack([thin(P[:k+1],e)[:-1],thin(P[k:],e)])
for g in getattr(face,'geoms',[face]):
    g=shapely.geometry.polygon.orient(g,1)
    for c in [g.exterior,*g.interiors]:
        if c.length<12 or not vill.intersects(c): continue
        P=dots(c.coords); n=len(P); T=np.roll(P,-2,0)-np.roll(P,2,0); T/=np.maximum(np.linalg.norm(T,axis=1),1e-6)[:,None]; N=np.stack([T[:,1],-T[:,0]],1); pts=shapely.points(P); val=[]; w=np.zeros(n); kind=[0]*n
        in_vill,in_flat,near=shapely.contains(vill,pts),shapely.contains(flat,pts),[[] for _ in pts]
        for k,i in tree.query(pts,'dwithin',.6).T: near[k].append(i)
        for p,t,o,L in zip(pts,T,in_flat,near):
            q=[(E[i].distance(p),i) for i in L if abs(EW[i][2]*t[0]+EW[i][3]*t[1])>.85]; q=min(q) if q else (9,0); val.append(EW[q[1]][:2] if q[0]<.6 and not o else None)
        state=['x' if v is None else 'w' if v[0] and v[1] else '0' for v in val]
        for k,v in enumerate(val):
            if v and v[0] and v[1]: w[k],kind[k]=v
        def fill(a,m):
            i,j=(a-1)%n,(a+m)%n; u,v=(w[i],kind[i]),(w[j],kind[j]); u,v=u if u[1] else v,v if v[1] else u
            for k in range(m): f=(k+1)/(m+1); q=(a+k)%n; w[q]=u[0]+(v[0]-u[0])*f; kind[q]=u[1] if f<.5 else v[1]
        for a,m,s in runs(state):
            if s=='x' and m<n: b=[kind[(a-1)%n]>0,kind[(a+m)%n]>0]; fill(a,m) if all(b) or any(b) and m<=32 else None
        for a,m,s in runs([k>0 for k in kind]):
            if not s and m<=12 and m<n: fill(a,m)
        cap=shapely.distance(water,pts)-1.15 # room up to houses, water and other asphalt
        for d in np.arange(2.6,.25,-.1): Q=shapely.points(P+N*d); cap=np.where(shapely.contains(house,Q),np.minimum(cap,d-.2),np.where(shapely.contains(face,Q),np.minimum(cap,d-.55),cap))
        cap=np.min([np.roll(cap,k) for k in range(-3,4)],0); w=np.minimum(w,cap); w[w<.5]=0; kind=[k if v else 0 for k,v in zip(kind,w)]
        for a,m,s in runs([k>0 for k in kind]):
            if s and m<8 and m<n:
                for k in range(a,a+m): kind[k%n]=0
        for a,m,s in runs([k>0 for k in kind]): # the width changes gently, up to the ends of the pavement
            if s: q=[k%n for k in range(a,a+m)]; v=np.pad(w[q],12,mode='edge'); w[q]=blur(v,3)[12:-12]
        inside=in_vill&~((shapely.contains(lots,pts)|shapely.contains(lanes,pts))&np.array([v is None for v in val]))
        for a,m,s in runs([k if i else -1 for k,i in zip(kind,inside)]):
            if s<0 or m<3: continue
            q=[k%n for k in range(a,a+m+(1 if inside[(a+m)%n] or m==n else 0))]; W=w[q]*(s>0)
            if s and len(q)>m: W[-1]=w[q[-1]] or W[-2]
            D['kb'].append([s]+[round(float(v),2) for p in thin(np.column_stack([P[q],W])) for v in p])
D['mk']=[m for m in M['marks']]+[[.2]+[v for p in q+q[:1] for v in p] for q in M['islands'] if Polygon(q).area<45]; D['ar']=M['symbols']; D['lp']=M['lamps']
# signs the photo or the rules of the road ask for, beside those of OpenStreetMap: y give way, s stop, p priority road, v speed limit, o place name, z zone 30. Which post they hang on is a guess
mv={(a,b):[c,d] for a,b,c,d in M['moved']}; O['signs']=[[k,*mv.get((x,z),[x,z]),*q] for k,x,z,*q in O['signs'] if [k,x,z,*q] not in M['signs']]+M['signs']
O['trk']=''.join(trk); assert len(trk)==len(R)
json.dump(D,open(G+'data.json','w'),separators=(',',':'),ensure_ascii=False); json.dump(O,open(G+'osm.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(R),'roads,',len(wk),'pieces of pavement,',len(D['jn']),'mouths with',sum(map(len,D['jn'])),'triangles,',len(D['kb']),'pieces of edge with',sum(len(k)//3 for k in D['kb']),'points,',len(D['mk']),'marks')
