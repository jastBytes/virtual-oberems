# The houses around the map: outlines from basemap.de (CC BY 4.0) -> end of game/far.bin. Run it after every run of far.py, which writes the file without them.
# Start in tools/pipeline/work (after setup.sh). Downloads into far/, a second run only fetches what is missing and replaces the houses.
#
# A byte 0 (no line is that narrow) ends the streets and tracks, then 8 bytes per house: x, z as int16 in quarter metres, width and depth as uint8 in half metres
# (the ridge runs along the width), turn as uint8 in 1/256 of half a circle, height of the ridge in metres + 64 * kind (0 dwelling, 1 business, 2 public, 3 church).
# Outlines that are not rectangles are cut into up to three. The source has only one height for each kind, everything else about the houses is invented in far.js.
import os,sys,json,math,time,struct,urllib.request,numpy as np,mapbox_vector_tile as mvt
from pyproj import Transformer as T
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely import affinity
E0,N0=457547.5,5565148.87; X0,X1,Z0,Z1=-1584,1488,-1424,1648; GAME=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../game/')
REACH,MIN=1500,24 # how far beyond the map edge, smallest outline in m²: garages and sheds cannot be told from there
R=20037508.342789244; Zm=14; s=2*R/2**Zm; t3=T.from_crs(3857,25832,always_xy=True); t4=T.from_crs(25832,3857,always_xy=True)
os.makedirs('far',exist_ok=True)
def tile(a,b):
    p=f'far/v14_{a}_{b}.pbf'
    for k in range(6):
        if os.path.exists(p): return mvt.decode(open(p,'rb').read())
        try: d=urllib.request.urlopen(f'https://sgx.geodatenzentrum.de/gdz_basemapde_vektor/tiles/v2/bm_web_de_3857/{Zm}/{a}/{b}.pbf',timeout=60).read(); open(p,'wb').write(d)
        except Exception as e: print(p,e,file=sys.stderr); time.sleep(1+k)
    sys.exit('no '+p)
beyond=lambda x,z:math.hypot(max(X0-x,0,x-X1),max(Z0-z,0,z-Z1))
cx,cy=t4.transform([E0+X0-REACH,E0+X1+REACH]*2,[N0-Z0+REACH]*2+[N0-Z1-REACH]*2); K={}
for a in range(int((min(cx)+R)//s),int((max(cx)+R)//s)+1):
    for b in range(int((R-max(cy))//s),int((R-min(cy))//s)+1):
        lay=tile(a,b).get('Gebaeudeflaeche',{'features':[]}); ext=lay.get('extent',4096); core=box(0,0,ext,ext)
        for f in lay['features']:
            k=f['properties'].get('klasse',''); h=f['properties'].get('hoehe')
            if not h or 'garage' in k: continue
            g=f['geometry']
            for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
                q=Polygon(poly[0]).buffer(0).intersection(core)
                for p in getattr(q,'geoms',[q]):
                    if p.geom_type!='Polygon' or p.is_empty: continue
                    r=np.array(p.exterior.coords); e,n=t3.transform(-R+a*s+r[:,0]/ext*s,R-(b+1)*s+r[:,1]/ext*s); K.setdefault((3 if k=='Kirche' else 2 if 'öffentliche' in k else 0 if 'Wohn' in k else 1,int(h)),[]).append(Polygon(np.stack([e-E0,N0-n],1)).buffer(.15,join_style=2)) # parts cut by the edge of a tile grow together
# what stands inside the map already, also where it reaches over the edge
D=json.load(open(GAME+'data.json')); own=[affinity.translate(affinity.rotate(box(-b[2]/2,-b[3]/2,b[2]/2,b[3]/2),-b[4],use_radians=True),b[0],b[1]) for b in D['b']]
for b in D['B']: p=np.array([[b[0]+u/100,b[2]+v/100] for o in b[6] for q in o[1] for u,v in ((q[0],q[2]),(q[1],q[3]))]); own.append(Polygon(p).convex_hull if len(p)>2 else Point(p[0]))
own=[o.buffer(1) for o in own if beyond(*o.centroid.coords[0])>0 or not box(X0+60,Z0+60,X1-60,Z1-60).contains(o)]; tree=STRtree(own)
def parts(p,n=3): # rectangles that cover the outline: cut where the least empty space remains
    m=p.minimum_rotated_rectangle; c=np.array(m.exterior.coords)[:4]; e=c[1]-c[0]; w=math.atan2(e[1],e[0]); q=affinity.rotate(p,-w,origin=(0,0),use_radians=True)
    def cut(q,n):
        a,b,c,d=q.bounds; best=(c-a)*(d-b)
        if n<2 or q.area/best>.8: return [(a,b,c,d)]
        o=None
        for ax in (0,1):
            for t in np.arange(.15,.86,.05):
                L=(box(a,b,a+(c-a)*t,d),box(a+(c-a)*t,b,c,d)) if ax==0 else (box(a,b,c,b+(d-b)*t),box(a,b+(d-b)*t,c,d)); S=[q.intersection(l) for l in L]
                if any(v.is_empty for v in S): continue
                f=sum((v.bounds[2]-v.bounds[0])*(v.bounds[3]-v.bounds[1]) for v in S)
                if f<best*.9: best=f; o=S
        return [r for v in sorted(o,key=lambda v:v.area) for r in cut(v,n-1 if v is max(o,key=lambda v:v.area) else 1)] if o else [(a,b,c,d)]
    for a,b,c,d in cut(q,n):
        x,z=(a+c)/2,(b+d)/2; X,Z=x*math.cos(w)-z*math.sin(w),x*math.sin(w)+z*math.cos(w); W,Dp,r=c-a,d-b,-w # the turn of the game goes the other way round
        if W<Dp: W,Dp,r=Dp,W,r+math.pi/2
        yield X,Z,W,Dp,r
out=b''; n=0; far=[0]*4
for (k,h),L in K.items():
    U=unary_union(L)
    for p in getattr(U,'geoms',[U]):
        p=Polygon(p.exterior).buffer(-.15,join_style=2)
        if p.is_empty or p.geom_type!='Polygon' or p.area<MIN: continue
        x,z=p.centroid.coords[0]; d=beyond(x,z)
        if not 0<d<REACH or any(own[i].intersects(p) for i in tree.query(p)): continue
        for X,Z,W,Dp,r in parts(p):
            if W*Dp<MIN*.6 or Dp<2.5: continue
            if beyond(X,Z)<=0: continue
            out+=struct.pack('<hhBBBB',round(X*4),round(Z*4),min(255,round(W*2)),min(255,round(Dp*2)),round(r/math.pi*256)%256,min(h,63)+64*k); n+=1; far[min(3,int(d//400))]+=1
buf=open(GAME+'far.bin','rb').read(); g=[(161,161),(97,97),(89,89)] # LAND_G in far.js
o=sum(2+2*w*h for w,h in g); o+=math.ceil(((X1-X0+528)*(Z1-Z0+528)-(X1-X0)*(Z1-Z0))/144/4); lines=0
while o<len(buf) and buf[o]: o+=2+buf[o+1]*4; lines+=1
open(GAME+'far.bin','wb').write(buf[:o]+b'\0'+out); print('lines',lines,'houses',n,'by distance, 400 m each',far,'bytes',len(out),'file',o+1+len(out))
