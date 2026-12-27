# Streets as measured in the orthophoto (0.2 m), from stages/streets.json -> game/data.json: centre lines and widths `r`, traffic line `main`, pavements `wk`, widened mouths and turning places `jn`, road markings `mk`, arrows `ar`, lamps `lp`; one letter for each new road in `trk` of osm.json.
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
# pavements: pieces along the axis with width and kind (0 none, 1 asphalt, 2 paving) on the left and right. Where the photo cannot tell, those of OpenStreetMap with 1.3 m
S=O['s']; rib=unary_union([LineString(r['p']).buffer(r['w']/2,cap_style='flat') for r in R if r['k']!='p']); wk=[]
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
        else: run=v+rnd((a.x,a.y))+rnd((b.x,b.y)); wk.append(run)
D['wk']=[w for w in wk]
# mouths: close the gaps between the measured areas and the ribbons, keep off the houses
house=unary_union([shapely.make_valid(Polygon([(b[0]+F[t]/100,b[2]+F[t+2]/100) for t in range(0,len(F),3)])) for k,b in enumerate(D['B']) if k not in D['gone'] for p in b[6] for F in p[2]]).buffer(.2)
lots=unary_union([Polygon(p) for p in json.load(open('../stages/yards.json'))['lots']]).buffer(.3); lanes=unary_union([LineString(r['p']).buffer(r['w']/2+.2) for r in R if r['k']=='p']); fl=unary_union([Polygon(q['p']).buffer(0) for q in M['flares']]); near=fl.buffer(4); allr=unary_union([rib,fl]); area=allr.buffer(.9,join_style='mitre').buffer(-.9,join_style='mitre').union(allr).intersection(near).difference(house).difference(rib).buffer(-.2).buffer(.32,join_style='mitre').intersection(allr.buffer(.95)).difference(house).difference(rib.buffer(-.6)); water=unary_union([LineString([p[:2] for p in w]) for w in D['w']])
def width(x,z):
    b,bd=(0,0),2.2
    for w in wk:
        l=math.hypot(w[6]-w[4],w[7]-w[5]) or 1; tx,tz=(w[6]-w[4])/l,(w[7]-w[5])/l; t=(x-w[4])*tx+(z-w[5])*tz
        if not -1.5<t<l+1.5: continue
        o=(z-w[5])*tx-(x-w[4])*tz; s=1 if o>0 else 0; r=min((r for r in R if r['k'] in 'ls'),key=lambda r:LineString(r['p']).distance(Point(w[4],w[5]))); d=abs(abs(o)-r['w']/2)
        if d<bd and w[s*2]: bd,b=d,(w[s*2],w[s*2+1])
    return b
D['jn']=[]; n=0
for g in getattr(area,'geoms',[area]):
    if g.area<.6: continue
    g=shapely.set_precision(g.simplify(.08),.01); g=shapely.geometry.polygon.orient(max(getattr(g,'geoms',[g]),key=lambda q:q.area),1); T=[[round(v,2) for p in list(t.exterior.coords)[:3] for v in p] for t in shapely.constrained_delaunay_triangles(g).geoms if t.area>.004]; E=[]
    out=g.exterior.difference(rib.buffer(.12)).difference(lanes).difference(lots); out=shapely.ops.linemerge(out) if out.geom_type=='MultiLineString' else out
    keep=[] # an edge that has asphalt again just outside is no kerb
    for e in getattr(out,'geoms',[out]):
        if e.is_empty: continue
        c=list(e.segmentize(.5).coords); c=c if (g.exterior.project(Point(c[1]))-g.exterior.project(Point(c[0])))%g.exterior.length<g.exterior.length/2 else c[::-1]
        for (x,z),(u,v) in zip(c,c[1:]):
            l=math.hypot(u-x,v-z) or 1
            if not rib.contains(Point((x+u)/2+(v-z)/l*.9,(z+v)/2-(u-x)/l*.9)): keep.append(((x,z),(u,v)))
    out=shapely.ops.linemerge(keep).simplify(.02) if keep else LineString()
    for e in getattr(out,'geoms',[out]):
        if e.is_empty or e.length<.8: continue
        c=list(e.coords)
        for _ in(0,1): # the blunt end of an area is no kerb
            while len(c)>2 and math.dist(c[0],c[1])<1.2 and (c[1][0]-c[0][0])*(c[2][0]-c[1][0])+(c[1][1]-c[0][1])*(c[2][1]-c[1][1])<.77*math.dist(c[0],c[1])*math.dist(c[1],c[2]): c=c[1:]
            c=c[::-1]
        e=LineString(c); a,b=width(*c[0]),width(*c[-1]); w=a if a[0] and (b[0]==0 or a[0]<=b[0]) else b
        if e.length>16 and not(a[0] and b[0]): w=(0,0)
        if w[0]:
            f=e.parallel_offset(w[0],'right') if e.length>1 else e; room=min(min(house.distance(Point(p))+.05,water.distance(Point(p))-1) for p in c); w=(round(min(w[0],room),2),w[1]) if room>.5 else (0,0)
        E.append([w[0],w[1]]+[round(v,2) for p in c for v in p]); n+=1
    D['jn'].append([T,E])
D['mk']=[m for m in M['marks']]+[[.2]+[v for p in q+q[:1] for v in p] for q in M['islands'] if Polygon(q).area<45]; D['ar']=M['symbols']; D['lp']=M['lamps']
# signs the photo or the rules of the road ask for, beside those of OpenStreetMap: y give way, s stop, p priority road, v speed limit, o place name, z zone 30. Which post they hang on is a guess
mv={(a,b):[c,d] for a,b,c,d in M['moved']}; O['signs']=[[k,*mv.get((x,z),[x,z]),*q] for k,x,z,*q in O['signs'] if [k,x,z,*q] not in M['signs']]+M['signs']
O['trk']=''.join(trk); assert len(trk)==len(R)
json.dump(D,open(G+'data.json','w'),separators=(',',':'),ensure_ascii=False); json.dump(O,open(G+'osm.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(R),'roads,',len(wk),'pieces of pavement,',len(D['jn']),'mouths with',n,'edges,',sum(len(t) for t,_ in D['jn']),'triangles,',len(D['mk']),'marks')
