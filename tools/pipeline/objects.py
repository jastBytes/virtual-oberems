# Hedges, shrubs, sheds and retaining walls measured in the 1 m survey (surface minus ground) and the 20 cm orthophoto (colour and infrared, HVBG, Zero 2.0)
# Reads game/data.json and replaces only fv, S, hg, Y, W, gone, the heights of the simple houses in b and the marks in bx of houses that are gone. Can be repeated, the result stays the same.
import json,math,os,sys,urllib.request,numpy as np,cv2
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from survey import at,DGM,DOM,HERE,E0,N0
P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../game/data.json'); D=json.load(open(P)); hyp=math.hypot
# sheds, garages, carports and annexes that are missing in the surveyed houses, each one checked by eye in the photo: x,z (rounded), o = light, see-through roof on posts
SEEN='''
-457,-97o -423,-115 -423,-72 -400,-137o -394,-167 -358,-170o -358,-118 -357,-97 -354,-286 -353,-79 -351,-223 -343,-206o -343,-199o -328,-180 -327,-224 -325,-219 -312,-118 -300,-97 -299,-107 -294,-135 -290,46 -289,-117 -284,-120
-279,24 -263,41 -250,-35 -226,19 -216,-49 -215,-78 -214,-16 -199,-37o -196,43 -195,-13o -184,-24o -182,15 -180,-56 -179,-135 -164,-51 -159,-74 -158,-92 -150,-60 -145,-79 -134,-119 -130,-80 -129,-728 -115,62 -105,9o -96,-242 -90,59
-78,-35 -73,-61 -69,-12 -61,-61 -47,-14 -38,-301 -36,-435 -34,-252 -31,-85 -29,25 -25,-166o -24,-393 -24,-95 -24,193 -22,-212 -15,21 -13,-396 -9,-447 -7,-27 -4,-393o -1,216 1,-130o 8,-323o 9,132o 14,-144 17,-345o 18,-610o 18,13
20,-490 29,59o 31,-111 32,-490o 32,-190o 36,-225 41,-636o 43,-443o 51,14 52,-400 52,-273 57,-108o 57,85 61,-197 64,-288 64,88 68,-267 70,148 79,-468 83,-78 84,140 91,-7 92,-418 94,-105 103,-467 117,-206o 120,-99 120,-94 129,-470
136,-99 139,-19 147,311 159,-418 160,1 161,102 163,-435 165,-21 168,-470 168,-4 170,-23 170,127o 190,-339 192,218 193,179 195,-128 198,401 212,420o 216,211o 216,437 220,136 225,-348 242,444 242,481 253,508 255,58o 272,284o 286,87
290,-104 290,103 299,130o 309,223 320,253o 324,175 328,272 339,56 347,219 370,143 376,269 382,143 386,84o 387,281o 404,425 408,181 414,317o 417,600 468,422 486,354 521,348 527,347
'''.split()
WALLS='''
-128,76 -275,12 -116,33 -121,33 -328,-16 -322,-159 152,-118 243,-32 194,-6 198,3 202,10 209,30 222,43 249,45 269,46 278,46 296,41 80,-269 36,-35 30,-242 24,-242 -2,-128 178,-404 177,-338 153,-37 168,-328 1,221 -2,157 -19,161 314,142 397,158 56,195
'''.split()                                    # steps in the ground where the photo shows a wall or the edge of one, middle of each
GONE=[60,369,523,700,785,799]                # surveyed houses that neither the photo nor the surface model shows any more
BARE=[12,13,50,51,893]                        # simple houses of the map where the photo shows trees or bare ground
EE,NN=456900,5564400; X0,Z0=EE-E0,N0-(NN+1750); R=4; W,H=1400*R,1750*R     # raster of the village, 25 cm
def tile(e,n):
    p=f'{HERE}/dop20_{e}_{n}.tif'
    if not os.path.exists(p):
        u=f'https://inspire-hessen.de/raster/dop20/ows?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID=he_dop20&SUBSET=E({e},{e+350})&SUBSET=N({n},{n+350})&FORMAT=image/tiff'
        d=urllib.request.urlopen(u,timeout=300).read(); open(p,'wb').write(d)
    return cv2.imread(p,cv2.IMREAD_UNCHANGED)                                   # blue, green, red, infrared
photo=np.vstack([np.hstack([tile(e,n) for e in range(EE,EE+1400,350)]) for n in range(NN+1400,NN-1,-350)]); assert photo.shape==(8750,7000,4)
img=cv2.resize(photo,(W,H),interpolation=cv2.INTER_AREA); nir,red=img[:,:,3].astype(np.float32),img[:,:,2].astype(np.float32); ndvi=(nir-red)/np.maximum(nir+red,1)   # roofs .28, lawn .5
X,Z=np.meshgrid(X0+(np.arange(W)+.5)/R,Z0+(np.arange(H)+.5)/R); hag=(at(DOM,X,Z)-at(DGM,X,Z)).astype(np.float32); hag[Z<-834]=0; del X,Z,nir,red
get=lambda A,x,z: A[np.clip(((np.asarray(z)-Z0)*R).astype(int),0,H-1),np.clip(((np.asarray(x)-X0)*R).astype(int),0,W-1)]
def fill(L):
    k=np.zeros((H,W),np.uint8)
    for p in L:
        for g in getattr(p,'geoms',[p]):
            if not g.is_empty: cv2.fillPoly(k,[np.array([[(a-X0)*R,(b-Z0)*R] for a,b in g.exterior.coords]).round().astype(np.int32)],1)
    return k
def rect(x,z,w,d,r): c,s=math.cos(r),math.sin(r); return Polygon([(x+u*w/2*c+v*d/2*s,z-u*w/2*s+v*d/2*c) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))])
FP=[unary_union([Polygon([(b[0]+F[k]/100,b[2]+F[k+2]/100) for k in range(0,len(F),3)]).buffer(0) for p in b[6] for F in p[2]]) for b in D['B']]
HAND=[104,153,223,224,225,156,361,362,113,190,334,247]                        # PLACE_SKIP in places.js
D['bx']+=[-i-1 for i in BARE if -i-1 not in D['bx']]; bx={i if i>=0 else -i-1 for i in D['bx']}; near=[p for i,p in enumerate(FP) if i not in GONE]+[rect(*b[:5]) for i,b in enumerate(D['b']) if i not in bx or i in HAND]
roads=unary_union([LineString(r['p']).buffer(r['w']/2) for r in D['r'] if r['k']!='p']); village=unary_union([Polygon(p).buffer(10) for p in D['sied']]); settled=unary_union([Polygon(p).buffer(0) for p in D['sied']]); wood=unary_union([Polygon(p).buffer(0) for p in D['wood']])
house=fill([p.buffer(.8) for p in near]); tight=fill([p.buffer(.3) for p in near]); E=lambda d:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(d,d))

# ---- sheds: Y = [x, z, width, depth, turn, height of the eaves, of the ridge, roof colour, open]
def fit(K,r):   # rectangle that covers as much of the shape and as little else as possible
    I=cv2.integral(K.astype(np.float32)); ys,xs=np.where(K>0); P=np.c_[xs,ys]+.5; best=None; Q=np.c_[np.meshgrid(np.arange(K.shape[1]),np.arange(K.shape[0]))[0].ravel(),np.meshgrid(np.arange(K.shape[1]),np.arange(K.shape[0]))[1].ravel()]+.5; val=np.where(K.ravel()>0,1.,-1.)
    for da in np.radians(np.arange(-12,13,3)) if r is not None else np.radians(np.arange(0,90,5)):
        a=(r or 0)+da; c,s=math.cos(a),math.sin(a); U=np.c_[Q[:,0]*c-Q[:,1]*s,Q[:,0]*s+Q[:,1]*c]; O=U.min(0).astype(int)-1; n=U.max(0).astype(int)-O+3; G=np.zeros((n[1],n[0])); np.add.at(G,((U[:,1]-O[1]).astype(int),(U[:,0]-O[0]).astype(int)),val)
        C=G.cumsum(0).cumsum(1); C=np.pad(C,((1,0),(1,0))); u=np.c_[P[:,0]*c-P[:,1]*s,P[:,0]*s+P[:,1]*c]-O; B=[int(np.percentile(u[:,0],2)),int(np.percentile(u[:,1],2)),int(np.percentile(u[:,0],98))+1,int(np.percentile(u[:,1],98))+1]; f=lambda B:C[B[3],B[2]]-C[B[1],B[2]]-C[B[3],B[0]]+C[B[1],B[0]]; v=f(B); go=True
        while go:
            go=False
            for k in range(4):
                for t in(-1,1,-2,2,-4,4):
                    N=list(B); N[k]+=t
                    if 0<=N[0]<N[2]<=n[0] and 0<=N[1]<N[3]<=n[1] and f(N)>v: B,v,go=N,f(N),True
        if best is None or v>best[0]: q=np.array([(B[0]+B[2])/2,(B[1]+B[3])/2])+O; best=(v,q[0]*c+q[1]*s,-q[0]*s+q[1]*c,B[2]-B[0],B[3]-B[1],a)
    return best[1:]
k=cv2.morphologyEx(((hag>1.7)&(hag<7)&(ndvi<.42)&(house==0)).astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); n,lab,st,_=cv2.connectedComponentsWithStats(k); mid=[]
for i in range(1,n):
    if st[i][4]<80: continue
    s=(slice(st[i][1],st[i][1]+st[i][3]),slice(st[i][0],st[i][0]+st[i][2])); q=max(cv2.findContours((lab[s]==i).astype(np.uint8),0,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); (a,b),_,_=cv2.minAreaRect(q); mid.append((X0+(a+st[i][0])/R,Z0+(b+st[i][1])/R,i))
Y=[]; lost=[]
for t in SEEN:
    x,z=map(float,t.rstrip('o').split(',')); m=min(mid,key=lambda q:hyp(q[0]-x,q[1]-z))
    if hyp(m[0]-x,m[1]-z)>1.5: lost.append(t); continue
    i=m[2]; a,b=st[i][0]-8,st[i][1]-8; s=(slice(b,b+st[i][3]+16),slice(a,a+st[i][2]+16)); core=(lab[s]==i).astype(np.uint8); h=float(np.median(hag[s][core>0]))
    K=((hag[s]>max(1.2,.6*h))&(hag[s]<h+1.3)&(ndvi[s]<.45)&(tight[s]==0)&(cv2.dilate(core,np.ones((7,7),np.uint8))>0)).astype(np.uint8); n_,l2=cv2.connectedComponents(K); K=(l2==np.bincount(l2[(core>0)&(K>0)]).argmax()).astype(np.uint8)
    nb=min(near,key=lambda p:p.distance(Point(x,z))); r0=None
    if nb.distance(Point(m[0],m[1]))<6: c=np.array(nb.minimum_rotated_rectangle.exterior.coords); r0=math.atan2(-(c[1]-c[0])[1],(c[1]-c[0])[0])%(math.pi/2)   # annexes follow the house
    cx,cz,w,d,r=fit(K,r0); w,d=w/R,d/R; cx,cz=X0+(a+cx)/R,Z0+(b+cz)/R
    if d>w: w,d,r=d,w,r+math.pi/2                                                                                    # w = long side
    u=np.linspace(-.5,.5,25); U,V=np.meshgrid(u,u); xs,zs=cx+U*w*math.cos(r)+V*d*math.sin(r),cz-U*w*math.sin(r)+V*d*math.cos(r); T=get(hag,xs,zs); inn=(abs(U)<.36)&(abs(V)<.36); h=float(np.median(T[inn])); top=lambda A:float(np.median(T[inn&(abs(A)<.1)])-np.median(T[(abs(U)<.36)&(abs(V)<.36)&(abs(A)>.27)])); rise=max(top(U),top(V)); op=t[-1]=='o'
    if top(U)>top(V) and rise>.3: w,d,r=d,w,r+math.pi/2                                                              # ridge along w
    c=np.median(img[:,:,:3][((zs[inn]-Z0)*R).astype(int),((xs[inn]-X0)*R).astype(int)],axis=0); e,g=(h,h) if rise<=.3 or op or w*d<14 else (h-rise*1.1,h+rise*.75); p=rect(cx,cz,w,d,r)
    if roads.distance(p)<.4: lost.append(t); continue
    Y.append([round(cx,1),round(cz,1),round(w,1),round(d,1),round(r%(2*math.pi),2),round(e,1),round(g,1),'#%02x%02x%02x'%tuple(int(v) for v in c[::-1]),int(op)]); near.append(p)
print('sheds',len(Y),'open',sum(y[8] for y in Y),'gabled',sum(y[6]>y[5] for y in Y),'left out',lost)
house=fill([p.buffer(.8) for p in near])

# ---- simple houses without a surveyed model: height of the ridge
hs=[]
for i,b in enumerate(D['b']):
    if i in bx or i in HAND or b[7]==3: continue
    p=rect(b[0],b[1],max(1,b[2]-1.2),max(1,b[3]-1.2),b[4]); a,c,e,f=p.bounds; g=[(x,z) for x in np.arange(a,e+.1,.5) for z in np.arange(c,f+.1,.5) if p.contains(Point(x,z))] or [(b[0],b[1])]; g=np.array(g); v=at(DOM,g[:,0],g[:,1])-at(DGM,g[:,0],g[:,1]); h=float(np.percentile(v,92)); hs.append(h)
    b[5]=round(min(max(h,2.4),14.),1)
print('simple houses measured',len(hs),'height pct 5 50 95',np.percentile(hs,[5,50,95]).round(1))

# ---- hedges on parcel lines, every 2 m: green, .7 to 3.4 m high, and not the edge of a tree
OFF=np.arange(-14,15)*.25; fv=[]; HG=[]; pieces=[]; was=sum(c!='0' for s in D['fv'] for c in s)
def run(p,q,h): HG.append([round(float(v),1) for v in(*p,*q)]+[round(h,1)])
for f in D['f']:
    x0,z0,x1,z1=f[:4]; L=hyp(x1-x0,z1-z0); n=max(1,int(math.ceil(L/2))); ux,uz=(x1-x0)/max(L,.01),(z1-z0)/max(L,.01); hh=[]; raw=[]; oo=[]
    for k in range(n):
        t=(k+np.linspace(.1,.9,8))/n; px,pz=(x0+(x1-x0)*t)[:,None]-uz*OFF,(z0+(z1-z0)*t)[:,None]+ux*OFF; A=np.percentile(get(hag,px,pz),35,axis=0); G=np.median(get(ndvi,px,pz),axis=0); j=10+int(np.argmax(A[10:19]-.25*abs(OFF[10:19]))); h=float(A[j]); raw.append(h); oo.append(OFF[j])
        sd=(A[j-9:j-3].min(),A[j+4:j+10].min()); hh.append(h if .7<=h<=3.4 and G[j-1:j+2].mean()>.45 and max(sd)<1.1*h and min(sd)<.7*h and get(house,px,pz)[:,j].mean()<.5 else 0)
    for i in range(1,n-1):
        if not hh[i] and hh[i-1] and hh[i+1] and .5<raw[i]<3.8: hh[i]=min(hh[i-1],hh[i+1])
    pieces.append((hh,oo))
# a hedge is at least 6 m long, also across the ends of parcel lines
on=np.zeros((H,W),np.uint8); cv_=lambda g:tuple(int(v) for v in((g[0]-X0)*R,(g[1]-Z0)*R)); mid=lambda f,t:(f[0]+(f[2]-f[0])*t,f[1]+(f[3]-f[1])*t)
for f,(hh,_) in zip(D['f'],pieces):
    for i,h in enumerate(hh):
        if h: cv2.line(on,cv_(mid(f,i/len(hh))),cv_(mid(f,(i+1)/len(hh))),1,1)
n,lab,st,_=cv2.connectedComponentsWithStats(cv2.dilate(on,np.ones((3,3),np.uint8)))
for f,(hh,oo) in zip(D['f'],pieces):
    x0,z0,x1,z1=f[:4]; L=hyp(x1-x0,z1-z0); n=len(hh); ux,uz=(x1-x0)/max(L,.01),(z1-z0)/max(L,.01)
    for i in range(n):
        if hh[i]: c=mid(f,(i+.5)/n); a,b=cv_(c); q=st[lab[b,a]]; hh[i]=hh[i] if hyp(q[2],q[3])>=6*R and settled.contains(Point(c)) else 0
    fv.append(''.join('1' if h else '0' for h in hh)); i=0
    while i<n:                                                # runs of similar height, moved from the parcel line to where the hedge really is
        if not hh[i]: i+=1; continue
        j=i+1
        while j<n and hh[j] and abs(hh[j]-np.mean(hh[i:j]))<.9: j+=1
        o=np.polyfit(range(i,j),oo[i:j],1) if j-i>3 else (0,np.median(oo[i:j])); o=[float(np.clip(o[0]*v+o[1],-1,1)) for v in(i-.5 if j-i>3 else i,j-.5 if j-i>3 else i)]; q=lambda t,o:(x0+(x1-x0)*t-uz*o,z0+(z1-z0)*t+ux*o); run(q(i/n,o[0]),q(j/n,o[1]),float(np.median(hh[i:j]))); i=j
a=len(HG); print('hedge pieces of 2 m',was,'->',sum(s.count('1') for s in fv),'runs',a)
# hedges elsewhere: narrow, straight and green
on[:]=0
for q in HG: cv2.line(on,cv_(q[:2]),cv_(q[2:4]),1,10)
k=((hag>.75)&(hag<4.2)&(ndvi>.45)&(house==0)).astype(np.uint8)&(1-cv2.dilate(cv2.morphologyEx((hag>.75).astype(np.uint8),cv2.MORPH_OPEN,E(14)),E(3)))&(1-on); n,lab,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(k,cv2.MORPH_OPEN,E(3)))
for i in range(1,n):
    if st[i][4]<80: continue
    s=(slice(st[i][1],st[i][1]+st[i][3]),slice(st[i][0],st[i][0]+st[i][2])); K=(lab[s]==i).astype(np.uint8); (cx,cy),(a_,b_),an=cv2.minAreaRect(max(cv2.findContours(K,0,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea)); L,B=max(a_,b_)/R,min(a_,b_)/R; an=math.radians(an+90*(b_>a_)); u=np.array([math.cos(an),math.sin(an)])*(L/2-.2); c=np.array([X0+(cx+st[i][0]+.5)/R,Z0+(cy+st[i][1]+.5)/R])
    if L<6 or B>2.9 or L<3.2*B or st[i][4]/R/R<.55*L*B or roads.distance(LineString([c-u,c+u]))<.3 or not village.contains(Point(c)) or wood.contains(Point(c)) or hyp(c[0]-273.5,c[1]-496)<3: continue                              # the last one is a covered boat
    run(c-u,c+u,float(np.percentile(hag[s][K>0],65)))
print('hedges off the lines',len(HG)-a,'length',round(sum(math.dist(q[:2],q[2:4]) for q in HG)),'m, height pct 5 50 95',np.percentile([q[4] for q in HG],[5,50,95]))

# ---- retaining walls: the ground jumps by .9 m or more within 1 m along a parcel line, level on both sides
WL=[]; OF=np.arange(-20,21)*.25
for f in D['f']:
    x0,z0,x1,z1=f[:4]; L=hyp(x1-x0,z1-z0)
    if L<5: continue
    n=round(L); ux,uz=(x1-x0)/L,(z1-z0)/L; t=(np.arange(n)+.5)/n; G=at(DGM,(x0+(x1-x0)*t)[:,None]-uz*OF,(z0+(z1-z0)*t)[:,None]+ux*OF); d=G[:,8:]-G[:,:-8]; ce=OF[4:-4]; j=np.argmax(np.abs(np.where(abs(ce)<=1.25,d,0)),axis=1); I=np.arange(n); s=d[I,j]; one=np.abs(G[:,4:]-G[:,:-4]); one=one[I[:,None],np.clip(j[:,None]+np.arange(5),0,36)].max(1)
    lo,hi=abs(G[I,np.maximum(0,j-6)]-G[I,j]),abs(G[I,np.minimum(40,j+8)]-G[I,np.minimum(40,j+14)]); ok=(abs(s)>.75)&(one>.58*abs(s))&(lo<.4*abs(s))&(hi<.4*abs(s)); i=0
    while i<n:
        if not ok[i]: i+=1; continue
        k=i
        while k<n and s[k]*s[i]>0 and (ok[k] or k+1<n and ok[k+1]): k+=1
        if k-i>=5 and np.median(abs(s[i:k]))>.9 and np.median(one[i:k]/abs(s[i:k]))>.63:
            o=float(np.median(ce[j[i:k]])); q=lambda t:(x0+(x1-x0)*t-uz*o,z0+(z1-z0)*t+ux*o); v=float(np.median(s[i:k])); a,b=q(i/n),q(k/n)
            if v<0: a,b=b,a                                   # the high side lies to the right of a -> b, seen from above
            l=LineString([a,b])
            if village.contains(Point(a)) and roads.distance(l)>.3 and not any(l.buffer(.5).intersection(LineString([w[:2],w[2:4]])).length>1 for w in WL): WL.append([round(c,1) for c in(*a,*b,abs(v))])
        i=k
seen=[tuple(map(float,t.split(','))) for t in WALLS]; k=len(WL); WL=[w for w in WL if any(hyp((w[0]+w[2])/2-x,(w[1]+w[3])/2-z)<1 for x,z in seen)]; print('steps',k,'walls',len(WL),'of',len(seen),'length',round(sum(math.dist(q[:2],q[2:4]) for q in WL)))
for q in HG:                                                  # a hedge above a wall stands behind it, on the high side
    for w in WL:
        L=math.dist(w[:2],w[2:4]); nx,nz=-(w[3]-w[1])/L,(w[2]-w[0])/L; c=((q[0]+q[2])/2-w[0],(q[1]+q[3])/2-w[1]); o,t=c[0]*nx+c[1]*nz,(c[0]*(w[2]-w[0])+c[1]*(w[3]-w[1]))/L
        if -.8<o<.7 and 0<t<L: q[:4]=[round(v+(.7-o)*n,1) for v,n in zip(q[:4],(nx,nz,nx,nz))]

# ---- shrubs: drop those where nothing stands, add clear ones that are missing
hed=[LineString([q[:2],q[2:4]]) for q in HG]; HT=STRtree(hed); trees=np.array([t[:2] for t in D['t']]); was=len(D['S'])
def free(x,z,r): p=Point(x,z); return not get(house,x,z) and not any(hed[i].distance(p)<.8 for i in HT.query(p.buffer(1))) and roads.distance(p)>r*.7
top=cv2.dilate(hag,E(5)); S=[q for q in D['S'] if get(top,q[0],q[1])>.5 and free(*q)]; low=len(S)
g=cv2.GaussianBlur(hag,(0,0),1.5); ys,xs=np.where((g>=cv2.dilate(g,E(9))-1e-4)&(hag>.9)&(hag<2.6)&(ndvi>.5)&(house==0)); P_=np.array([q[:2] for q in S])
for i in np.argsort(-g[ys,xs]):
    x,z=round(X0+(xs[i]+.5)/R,1),round(Z0+(ys[i]+.5)/R,1); r=round(float(np.clip(hag[ys[i],xs[i]]*.58,.55,1.45)),2)
    if get(top,x,z)<=.5 or not settled.contains(Point(x,z)) or wood.contains(Point(x,z)) or not free(x,z,r) or np.hypot(*(P_-(x,z)).T).min()<1.6 or np.hypot(*(trees-(x,z)).T).min()<1.8: continue
    S.append([round(x,1),round(z,1),r]); P_=np.vstack([P_,[x,z]])
print('shrubs',was,'dropped',was-low,'added',len(S)-low)

# ---- write
D['b']=[[float(v) if isinstance(v,np.floating) else v for v in b] for b in D['b']]; plain=lambda L:[[v if isinstance(v,(str,int)) else float(v) for v in q] for q in L]
for i,b in enumerate(D['b']):                                 # the old outline of a house that is gone is no obstacle either
    if i in D['bx'] and any(FP[k].intersection(rect(*b[:5])).area>.5*b[2]*b[3] for k in GONE): D['bx'][D['bx'].index(i)]=-i-1; print('outline',i,'gone')
D.update(fv=fv,S=plain(S),hg=plain(HG),Y=plain(Y),W=plain(WL),gone=GONE)
json.dump(D,open(P,'w'),separators=(',',':'),ensure_ascii=False)
