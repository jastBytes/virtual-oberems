# The strips north (z -1424 to -848), south (z 688 to 1072) and limes (z 1072 to 1648) of the first map -> data.json, pictures n0-n3.jpg / s0-s3.jpg / l0-l3.jpg and map.jpg. What is there stays as it is.
# Start in tools/pipeline/work, north first: `strip.py north land` once (it stops if the strip is already there), then stream.py and trees.py -848,
# then `strip.py north paint` (can be repeated), fields.py -848, trails.py -848, far.py. The same with `south` and 688, then `limes` and 1072.
# Needs vt/ (basemap.de, zoom 15) and north/, south/, limes/ (orthophoto) from download.sh.
import glob,json,math,sys,collections,numpy as np,cv2,mapbox_vector_tile as mvt
from pyproj import Transformer as T
from shapely.geometry import shape,box,LineString,Point
from shapely.ops import unary_union,linemerge,transform,split
from survey import at,DGM,DOM
E0,N0=457547.5,5565148.87; X0,X1=-1584,1488; SIDE,JOB=sys.argv[1:3]; S=SIDE!='north'; Z0,Z1={'north':(-1424,-848),'south':(688,1072),'limes':(1072,1648)}[SIDE]; OLD=Z0 if S else Z1; inner=lambda z:OLD-z if S else z-OLD; GAME='../../../game/'; R=20037508.342789244; tr=T.from_crs(3857,25832,always_xy=True)
D=json.load(open(GAME+'data.json')); W=box(X0,Z0,X1,Z1); hyp=math.dist
def forks(L): # carriageways that part at an island leave the common road along its line, not with a wedge
    for r in L:
        for e in (0,-1):
            P=r['p'] if e else r['p'][::-1]; p,q=P[-1],P[-2]; u=((p[0]-q[0])/hyp(p,q),(p[1]-q[1])/hyp(p,q)); at_=[o['p'][:2] if o['p'][0]==p else o['p'][:-3:-1] for o in L if o is not r and r['k']=='l'==o['k'] and p in(o['p'][0],o['p'][-1])]
            if len(at_)!=2: continue
            d=[((b[0]-a[0])/hyp(a,b),(b[1]-a[1])/hyp(a,b)) for a,b in at_]; g=[u[0]*x+u[1]*y for x,y in d]; k=max((0,1),key=lambda i:g[i]) # d[k]: the common road
            if g[k]>.8 and g[1-k]<0 and d[0][0]*d[1][0]+d[0][1]*d[1][1]<-.98 and .5<abs(math.degrees(math.acos(min(1,g[k]))))*.1: P.insert(-1,[round(p[0]-d[k][0]*8,1),round(p[1]-d[k][1]*8,1)]); r['p']=P if e else P[::-1]
def game(x,y,z=None): e,n=tr.transform(x,y); return np.asarray(e)-E0,N0-np.asarray(n)
F=collections.defaultdict(list)
for f in glob.glob('vt/*.pbf'):
    tx,ty=map(int,f[3:-4].split('_')); s=2*R/2**15; ox=-R+tx*s; oy=R-(ty+1)*s; core=box(0,0,4096,4096)
    for l,v in mvt.decode(open(f,'rb').read()).items():
        for a in v['features']:
            g=shape(a['geometry']); g=g if g.is_valid else g.buffer(0); edge=not core.buffer(-1).contains(g); g=g.intersection(core)
            if g.is_empty: continue
            g=transform(game,transform(lambda x,y,z=None:(ox+np.asarray(x)/4096*s,oy+np.asarray(y)/4096*s),g))
            if g.intersects(W): F[l].append((g,a['properties'],edge))
geo=lambda g:[q for q in getattr(g,'geoms',[g]) if not q.is_empty]
def un(l,f): return unary_union([g for g,p,e in F[l] if f(p)]).buffer(.2).buffer(-.2).intersection(W)
wood=un('Vegetationsflaeche',lambda p:'holz' in p['klasse'] or p['klasse'] in('Wald','Gehölz')); con=un('Vegetationsflaeche',lambda p:p['klasse']=='Nadelholz')
air=un('Verkehrsflaeche',lambda p:p['klasse']=='Segelfluggelände'); sied=un('Siedlungsflaeche',lambda p:p['klasse']!='Friedhof'); dop=np.hstack([cv2.imread(f'{SIDE}/{i}.jpg') for i in range(4)]); assert dop.shape==((Z1-Z0)*2,6144,3)
lut=[np.clip((np.arange(256)/255)**g*k*255,0,255).astype(np.uint8) for g,k in ((1.02,.97),(.97,1.0),(.93,1.03))]; col=cv2.merge([cv2.LUT(c,l) for c,l in zip(cv2.split(dop),lut)]) # as in build.py
def mask(g,k=2):
    M=np.zeros(((Z1-Z0)*k,(X1-X0)*k),np.uint8)
    for q in geo(g):
        if q.geom_type=='Polygon':
            cv2.fillPoly(M,[np.array([((x-X0)*k,(z-Z0)*k) for x,z in q.exterior.coords]).astype(np.int32)],255)
            for h in q.interiors: cv2.fillPoly(M,[np.array([((x-X0)*k,(z-Z0)*k) for x,z in h.coords]).astype(np.int32)],0)
    return M
def rings(g): # the game knows no holes: areas with a clearing are cut in two there
    o=[]
    for q in geo(g):
        if q.geom_type!='Polygon' or q.area<200: continue
        h=[i for i in q.interiors if LineString(i).envelope.area>400]
        if h: c=h[0].centroid; o+=rings(unary_union(geo(q.intersection(box(X0,Z0,c.x,Z1)))))+rings(unary_union(geo(q.intersection(box(c.x,Z0,X1,Z1))))) ; continue
        o.append([[round(a),round(b)] for a,b in q.simplify(1.5).exterior.coords])
    return o

if JOB=='land':
    RO=(OLD+1424)//8+1 if S else 193; assert len(D['h'])==RO*385,'the strip is already there'
    # --- heights: 8 m nodes, softened like those outside the village (lod2.py). The row at the old edge keeps its heights, the small difference fades out over 40 m
    old=np.array(D['h']).reshape(RO,385); old[:,0]=np.cumsum(old[:,0]); old=np.cumsum(old,axis=1); gx,gz=np.meshgrid(np.arange(X0,X1+1,8.),np.arange(Z0,Z1+1,8.))
    H=np.round(at(cv2.GaussianBlur(DGM,(0,0),3.2),gx,gz)*100); e=(-1,0) if S else (0,-1); d=old[e[0]]-H[e[1]]; print('step at the old edge, cm: median %.0f, most %.0f'%(np.median(abs(d)),abs(d).max())); H+=d*np.clip(1+inner(gz)/40,0,1); H=np.round(H).astype(int); H=np.vstack([old,H[1:]] if S else [H[:-1],old])
    h=H.copy(); h[:,1:]=np.diff(H,axis=1); h[1:,0]=np.diff(H[:,0]); D['h']=h.flatten().tolist()
    for t,V in zip(*D['hf']): # fine tiles at the old edge now have a coarse neighbour: their rim lies on its triangles
        if S and t>>4==(OLD+1424)//192-1: V[-24:]=[0]*24
        if not S and t<16: V[:24]=[0]*24
    if not S: D['hf'][0]=[t+48 for t in D['hf'][0]]
    # --- streets and tracks. Those that end at the old edge are carried on, new ones are added
    K={'Bundesstraße':('b',8),'Landesstraße, Staatsstraße':('l',6.6),'Kreisstraße':('l',6),'Gemeindestraße':('s',4.8),'Nicht öffentliche Straße':('s',3.4),'Sonstige öffentliche Straße':('s',4),'Hauptwirtschaftsweg':('p',3.2),'Wirtschaftsweg':('p',2.6)}
    G=collections.defaultdict(list); new=[]
    for g,p,e in F['Verkehrslinie']: k,w=K.get(p['klasse'],('p',1.8)); G[((p.get('name') or (p.get('nummer') or 'Landstraße')) if k!='p' else 'Waldweg',k,w)]+=geo(g)
    for (n,k,w),L in G.items():
        m=linemerge(L) if len(L)>1 else L[0]
        for q in geo(m):
            for r in geo(q.intersection(box(X0+1,Z0-1 if S else Z0+1,X1-1,Z1-1 if S else Z1+1))):
                if r.geom_type=='LineString' and r.length>6 and min(inner(z) for _,z in r.coords)<-1: new.append({'n':n,'k':k,'w':w,'p':[[round(a,1),round(b,1)] for a,b in r.simplify(.35).coords]})
    ends=[(r,e) for r in D['r'] for e in(0,-1) if inner(r['p'][e][1])<8]; used=set(); joined=0; loose=[]
    for q in new:
        for e in(0,-1): # each end near the old edge looks for the piece of road that stopped there
            c=q['p'][e]
            if inner(c[1])<-4: continue
            o=min(((hyp(c,r['p'][f]),i) for i,(r,f) in enumerate(ends) if i not in used and r['k']==q['k'] and (abs(r['w']-q['w'])<.3 or r['n']==q['n']!='Waldweg')),default=(99,0))
            if o[0]>9: loose.append((q['n'],q['w'],c,round(o[0],1))); continue
            r,f=ends[o[1]]; used.add(o[1]); joined+=1; P=q['p'] if e==0 else q['p'][::-1]; t=r['p'][f]
            while len(P)>2 and inner(P[0][1])>-12: P=P[1:]
            P=[t]+P if inner(P[0][1])<-1 else [t]+P[1:]; q['p']=P if e==0 else P[::-1]; q['k'],q['w'],q['n']=r['k'],r['w'],r['n']
    forks(new)
    print('roads',len(new),'joined',joined,'without partner',loose,'old ends left',[ends[i][0]['p'][ends[i][1]] for i in range(len(ends)) if i not in used]); D['r']+=new
    # --- the way of the traffic follows the roads to the new edge: L 3023 (in the north with a hairpin, back through the old map and north again), B 8
    for key,kind in(('main','l'),('bund','b')):
      P=D[key]; turn=S and P[0][1]>P[-1][1]; P=P[::-1] if turn else P; n=len(P); l0=LineString(P).length; L=[r['p'] for r in D['r'] if r['k']==kind]; seen=[]
      while True:
          q=min(((hyp(P[-1],p[f]),i,f) for i,p in enumerate(L) for f in(0,-1) if i not in seen and min(LineString(P).distance(LineString(p).interpolate(.5,normalized=True)),99)>4),default=(9,))
          if q[0]>(4 if S else 1.5): break
          seen.append(q[1]); s=L[q[1]]; P=P+(s[1:] if q[2]==0 else s[::-1][1:])
      print(key,n,'->',len(P),P[-1],round(l0),round(LineString(P).length)); D[key]=P[::-1] if turn else P
    # --- simple houses: outline from basemap.de as rectangles, ridge from the surface model, colour of the roof from the photo
    def rect(g):
        q=list(g.minimum_rotated_rectangle.exterior.coords)[:4]; a,b,c=map(np.array,q[:3]); w,d=np.linalg.norm(b-a),np.linalg.norm(c-b); v=(b-a) if w>=d else (c-b); m=(a+c)/2; return m[0],m[1],max(w,d),min(w,d),math.atan2(-v[1],v[0])
    fill=lambda g:g.area/max(.1,g.minimum_rotated_rectangle.area)
    def parts(g,n=4):
        if n==0 or fill(g)>.86 or g.area<45: return [g]
        c=list(g.simplify(.4).exterior.coords)[:-1]; best=None
        for i in range(len(c)):
            for o in (c[i-1],c[(i+1)%len(c)]):
                p=np.array(c[i]); d=p-np.array(o); l=np.linalg.norm(d)
                if l<1: continue
                s=[q for q in geo(split(g,LineString([p-d/l*.01,p+d/l*60]))) if q.geom_type=='Polygon']
                if len(s)<2 or min(q.area for q in s)<9: continue
                k=sum(q.minimum_rotated_rectangle.area for q in s)
                if best is None or k<best[0]: best=(k,s)
        return [g] if best is None or best[0]>g.minimum_rotated_rectangle.area*.97 else [r for q in best[1] for r in parts(q,n-1)]
    B=collections.defaultdict(list); n0=len(D['b']); have=[Point(b[:2]).buffer(max(b[2:4])*.4) for b in D['b'] if inner(b[1])<40]
    for g,p,e in F['Gebaeudeflaeche']:
        if p.get('lage')!='Unter der Erdoberfläche': B[p['klasse']].append(g)
    for k,L in B.items():
        for g in geo(unary_union([q.buffer(.15) for q in L]).buffer(-.15)):
            if g.area<8 or not box(X0+12,Z0-6 if S else Z0+12,X1-12,Z1-12 if S else Z1+6).contains(g) or any(h.intersects(g) for h in have): continue
            for q in parts(g):
                x,z,w,d,r=rect(q); i=q.buffer(-min(1,d*.2)); i=i if i.geom_type=='Polygon' and not i.is_empty else q; m=mask(i)[int((z-Z0)*2)-80:,:][:160]>0 if z-Z0>40 else mask(i)[:160]>0
                y=slice(max(0,int((z-Z0)*2)-80) if z-Z0>40 else 0,None); c=np.median(col[y][:160][m],axis=0) if m.any() else (70,70,80); a,b=np.meshgrid(np.arange(-w/2+.5,w/2,.7),np.arange(-d/2+.5,d/2,.7)); co,si=math.cos(r),math.sin(r); hg=np.percentile(at(DOM,x+a*co+b*si,z-a*si+b*co)-at(DGM,x+a*co+b*si,z-a*si+b*co),92)
                if d<1.8 or hg<1.8: continue
                D['b'].append([round(x,1),round(z,1),round(w,1),round(d,1),round(r,3),round(min(float(hg),14),1),'#%02x%02x%02x'%tuple(int(v) for v in c[::-1]),{'Wohngebäude':0,'Gebäude zum Parken':2,'Kirche':3,'Kapelle':3}.get(k,1)])
    print('houses',len(D['b'])-n0); D['wood']+=rings(wood); D['sied']+=rings(sied); D['air']+=rings(air); print('rings',len(rings(wood)),len(rings(sied)),len(rings(air)),'share of forest',round(wood.area/W.area,2))
    if not S: D['rocks'].append([-568,-952,170]) # Hohenstein, climbing rock (OpenStreetMap)
    json.dump(D,open(GAME+'data.json','w'),separators=(',',':'),ensure_ascii=False)

if JOB=='paint': # the ground picture, 1 m per pixel, with the recipe of paint.py
    sz=(3072,Z1-Z0); f=cv2.medianBlur(cv2.pyrMeanShiftFiltering(cv2.resize(dop,sz,interpolation=cv2.INTER_AREA),7,16,maxLevel=1),5); lum=f.astype(np.float32).mean(2); G_,R_=f[:,:,1].astype(np.float32),f[:,:,2].astype(np.float32); rng=np.random.default_rng(4 if S else 3)
    def noise(s,o=4):
        a=np.zeros(sz[::-1],np.float32); k=1
        for i in range(o): a+=cv2.resize(rng.random((max(2,int(sz[1]/s*2**i)),max(2,int(sz[0]/s*2**i)))).astype(np.float32),sz,interpolation=cv2.INTER_CUBIC)*k; k*=.55
        return (a-a.min())/(a.max()-a.min())*2-1
    n1,n2,n3=noise(90),noise(22),noise(7,3); C=lambda h:np.array([int(h[i:i+2],16) for i in(5,3,1)],np.float32); flat=lambda h:np.broadcast_to(C(h),(sz[1],sz[0],3)); half=lambda m:cv2.resize(m,sz,interpolation=cv2.INTER_AREA)
    def mix(a,b,t): t=np.clip(t,0,1)[...,None]; return a*(1-t)+b*t
    def lines(L,w,b):
        m=np.zeros(sz[::-1],np.uint8)
        for p,q in L: cv2.polylines(m,[np.array([[int((x-X0)*8),int((z-Z0)*8)] for x,z in p])],False,255,max(1,int(round(q+w))),cv2.LINE_AA,3)
        return cv2.GaussianBlur(m,(0,0),b).astype(np.float32)/255
    grass=mix(mix(flat('#7f9f42'),C('#a3b155'),n1*.5+.3),C('#64883b'),n2*.5+.1); hs=cv2.cvtColor(f,cv2.COLOR_BGR2HSV).astype(np.float32); hs[:,:,1]=np.clip(hs[:,:,1]*1.55+22,0,175); hs[:,:,2]=np.clip(hs[:,:,2]*1.12+8,0,235); hh=hs[:,:,0]; hs[:,:,0]=np.where((hh<21)|(hh>150),21+((hh%180)%21)*.14,hh)
    out=cv2.cvtColor(hs.astype(np.uint8),cv2.COLOR_HSV2BGR).astype(np.float32); out=mix(out,grass,np.clip((G_-R_*.93)/14,0,1)*.85)
    fl=mix(mix(flat('#4f6a2c'),C('#6b6a35'),n2*.6+.25),C('#3b5526'),n1*.6+.3); fl=mix(fl,mix(grass,flat('#b5a35c'),n2*.5+.45),cv2.GaussianBlur(np.clip((lum-92)/22,0,1),(0,0),3)); out=mix(out,fl,cv2.GaussianBlur((half(mask(wood))>127).astype(np.float32),(0,0),2.5))
    near=[r for r in D['r'] if min(inner(p[1]) for p in r['p'])<20]; tr_=[(r['p'],r['w']) for r in near if r['k']=='p']; out=mix(out,C('#5b7d33'),lines([([q[:2] for q in w],3) for w in D['w']],5,1.6)*.8); out=mix(out,C('#b89f6e'),lines(tr_,.6,.7)*(.9+.1*n3)); out=mix(out,grass*.95,lines([(p,.5) for p,w in tr_ if w>2],0,.5)*.75); out=mix(out,C('#a89c88'),lines([(r['p'],r['w']) for r in near if r['k']!='p'],1.6,.8)*.7)
    bm=np.zeros(sz[::-1],np.uint8); tm=np.zeros(sz[::-1],np.float32)
    for b in D['b']:
        if inner(b[1])<0: c,s=math.cos(b[4]),math.sin(b[4]); cv2.fillPoly(bm,[np.array([(b[0]+u*b[2]/2*c+v*b[3]/2*s-X0,b[1]-u*b[2]/2*s+v*b[3]/2*c-Z0) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]).astype(np.int32)],1)
    for t in D['t']:
        if inner(t[1])<0: cv2.circle(tm,(int(t[0]-X0),int(t[1]-Z0)),max(2,int(t[3]*.24)),1,-1)
    out*=(1-.5*np.clip(cv2.GaussianBlur(bm.astype(np.float32),(0,0),2.6)*1.5,0,1))[...,None]; out*=(1-.27*cv2.GaussianBlur(tm,(0,0),2))[...,None]; out*=(1+.05*n3+.05*n1)[...,None]
    o=np.hstack([cv2.imread(f'{GAME}'+(f's{i}' if SIDE=='limes' else f'p{i}{int(S)}')+'.jpg') for i in range(4)]).astype(np.float32); y=np.arange(sz[1]); a,b,y=(o[-12:],out[:12],y+.5) if S else (o[:12],out[-12:],sz[1]-.5-y) # rows at both sides of the old edge, distance to it
    dif=cv2.blur(a,(15,1)).mean(0)-cv2.blur(b.astype(np.float32),(15,1)).mean(0); out+=dif[None]*(np.clip(1-y/45,0,1)**1.5)[:,None,None] # same colour at the old edge
    out=np.clip(out,0,255).astype(np.uint8)
    for i in range(4): cv2.imwrite(f'{GAME}{SIDE[0]}{i}.jpg',out[:,i*768:i*768+768],[1,90])
    m=cv2.imread(GAME+'map.jpg'); q=cv2.resize(out,(2048,sz[1]*2//3),interpolation=cv2.INTER_AREA); cv2.imwrite(GAME+'map.jpg',np.vstack([m[:(OLD+1424)*2//3],q] if S else [q,m[384 if len(m)>1024 else 0:]]),[1,86])
