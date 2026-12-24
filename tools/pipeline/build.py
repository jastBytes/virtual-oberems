# Convert open geodata (DOP, basemap.de vector tiles, terrarium DEM) into game data.
import glob,json,math,collections,numpy as np,cv2,mapbox_vector_tile as mvt
from pyproj import Transformer as T
from shapely.geometry import shape,box,Polygon,LineString,Point,MultiPolygon
from shapely.ops import unary_union,linemerge,transform,split
from shapely import affinity
E0,N0=457547.5,5565148.87; X0,X1,Z0,Z1=-1584,1488,-848,688
R=20037508.342789244; tr=T.from_crs(3857,25832,always_xy=True)
def game(x,y,z=None): e,n=tr.transform(x,y); return np.asarray(e)-E0,N0-np.asarray(n)
W=box(X0,Z0,X1,Z1)
F=collections.defaultdict(list)
for f in glob.glob('vt/*.pbf'):
    tx,ty=map(int,f[3:-4].split('_')); s=2*R/2**15; ox=-R+tx*s; oy=R-(ty+1)*s; core=box(0,0,4096,4096)
    for l,v in mvt.decode(open(f,'rb').read()).items():
        for a in v['features']:
            g=shape(a['geometry'])
            if not g.is_valid: g=g.buffer(0)
            edge=not core.buffer(-1).contains(g); g=g.intersection(core)
            if g.is_empty: continue
            g=transform(lambda x,y,z=None:(ox+np.asarray(x)/4096*s,oy+np.asarray(y)/4096*s),g); g=transform(game,g)
            if g.intersects(W): F[l].append((g,a['properties'],edge))
# orthophoto mosaic, 0.5 m per pixel, slightly warmed up
dop=np.vstack([np.hstack([cv2.imread(f'dop/{i}_{j}.jpg') for i in range(4)]) for j in (0,1)])
lut=[np.clip((np.arange(256)/255)**g*k*255,0,255).astype(np.uint8) for g,k in ((1.02,.97),(.97,1.0),(.93,1.03))]
col=cv2.merge([cv2.LUT(c,l) for c,l in zip(cv2.split(dop),lut)])
hsv=cv2.cvtColor(col,cv2.COLOR_BGR2HSV); hsv[:,:,1]=cv2.LUT(hsv[:,:,1],np.clip(np.arange(256)*1.15,0,255).astype(np.uint8)); col=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
for i in range(4):
    for j in range(2): cv2.imwrite(f'../../../game/g{i}{j}.jpg',col[j*1536:j*1536+1536,i*1536:i*1536+1536],[1,84])
cv2.imwrite('../../../game/map.jpg',cv2.resize(col,(2048,1024),interpolation=cv2.INTER_AREA),[1,84])
# ground outside the photo rows (height is exactly 1536 m)
px=lambda x,z:(int((x-X0)*2),int((z-Z0)*2))
# heights
def tilepx(x,z):
    lo,la=T.from_crs(25832,4326,always_xy=True).transform(E0+x,N0-z); r=np.radians(la); k=2**14*256
    return (lo+180)/360*k,(1-np.arcsinh(np.tan(r))/math.pi)/2*k
fs=[tuple(map(int,f[4:-4].split('_'))) for f in glob.glob('dem/*.png')]; ax=min(a for a,_ in fs); ay=min(b for _,b in fs)
D=np.zeros((512,768),np.float32)
for a,b in fs:
    t=cv2.imread(f'dem/{a}_{b}.png').astype(np.float32); D[(b-ay)*256:(b-ay)*256+256,(a-ax)*256:(a-ax)*256+256]=t[:,:,2]*256+t[:,:,1]+t[:,:,0]/256-32768
D=cv2.GaussianBlur(D,(0,0),1.3)
gx,gz=np.meshgrid(np.arange(X0,X1+1,8.),np.arange(Z0,Z1+1,8.)); u,v=tilepx(gx,gz)
H=cv2.remap(D,(u-ax*256-.5).astype(np.float32),(v-ay*256-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
print('height',H.min(),H.max(),'village',H[106,198])
# buildings -> rectangles
def rect(g):
    q=list(g.minimum_rotated_rectangle.exterior.coords)[:4]; a,b,c=map(np.array,q[:3]); w,d=np.linalg.norm(b-a),np.linalg.norm(c-b); v=(b-a) if w>=d else (c-b)
    if w<d: w,d=d,w
    m=(a+c)/2; return m[0],m[1],w,d,math.atan2(-v[1],v[0])
fill=lambda g:g.area/max(.1,g.minimum_rotated_rectangle.area)
def parts(g,n=4):
    if n==0 or fill(g)>.86 or g.area<45: return [g]
    c=list(g.simplify(.4).exterior.coords)[:-1]; best=None
    for i in range(len(c)):
        for o in (c[i-1],c[(i+1)%len(c)]):
            p=np.array(c[i]);d=p-np.array(o);L=np.linalg.norm(d)
            if L<1: continue
            try: s=[q for q in split(g,LineString([p-d/L*.01,p+d/L*60])).geoms if q.geom_type=='Polygon']
            except Exception: continue
            if len(s)<2 or min(q.area for q in s)<9: continue
            k=sum(q.minimum_rotated_rectangle.area for q in s)
            if best is None or k<best[0]: best=(k,s)
    if best is None or best[0]>g.minimum_rotated_rectangle.area*.97: return [g]
    return [r for q in best[1] for r in parts(q,n-1)]
B=[x for x in F['Gebaeudeflaeche'] if x[1].get('lage')!='Unter der Erdoberfläche']
polys=[]; cut=collections.defaultdict(list)
for g,p,e in B:
    if e: cut[(p['klasse'],p.get('hoehe'),p.get('name'))].append(g)
    else: polys.append((g,p))
for k,gs in cut.items():
    m=unary_union([g.buffer(.15) for g in gs]).buffer(-.15)
    polys+=[(g,{'klasse':k[0],'hoehe':k[1],'name':k[2]}) for g in (m.geoms if hasattr(m,'geoms') else [m])]
out=[]; names=[]; T_={'Wohngebäude':0,'Gebäude zum Parken':2,'Kirche':3,'Kapelle':3}
bm=np.zeros(dop.shape[:2],np.uint8); foot=[]
for g,p in polys:
    if g.geom_type!='Polygon': g=max(g.geoms,key=lambda q:q.area)
    if g.area<8 or not W.buffer(-12).contains(g): continue
    foot.append(g); cv2.fillPoly(bm,[np.array([px(*c) for c in g.exterior.coords])],255)
    if p.get('name'): names.append((p['name'],round(g.centroid.x),round(g.centroid.y),p['klasse'],p.get('hoehe')))
    t=T_.get(p['klasse'],1); h=float(p.get('hoehe') or 6)
    for q in parts(g):
        x,z,w,d,r=rect(q)
        if d<1.8: continue
        i=q.buffer(-min(1,d*.2)); i=i if i.geom_type=='Polygon' and not i.is_empty else q
        m=np.zeros((160,160),np.uint8); X,Y=px(x,z); X-=80;Y-=80
        cv2.fillPoly(m,[np.array([(a-X,b-Y) for a,b in (px(*c) for c in i.exterior.coords)])],255)
        sub=col[max(0,Y):Y+160,max(0,X):X+160]; m=m[max(0,-Y):,max(0,-X):][:sub.shape[0],:sub.shape[1]]; px_=sub[m>0]
        c=np.median(px_,axis=0) if len(px_) else (70,70,80)
        out.append([round(x,1),round(z,1),round(w,1),round(d,1),round(r,3),h,'#%02x%02x%02x'%tuple(int(v) for v in c[::-1]),t])
print('buildings',len(foot),'parts',len(out)); print(names)
# roads
K={'Bundesstraße':('b',8),'Landesstraße, Staatsstraße':('l',6.5),'Kreisstraße':('l',6),'Gemeindestraße':('s',4.8),'Nicht öffentliche Straße':('s',3.4),'Sonstige öffentliche Straße':('s',4),'Hauptwirtschaftsweg':('p',3.2),'Wirtschaftsweg':('p',2.6)}
G=collections.defaultdict(list)
for g,p,e in F['Verkehrslinie']:
    k,w=K.get(p['klasse'],('p',1.8)); G[(p.get('name') or ({'b':'Bundesstraße 8','l':p.get('nummer') or 'Landstraße','s':'Zufahrt','p':'Feldweg'}[k] if k!='p' else 'Waldweg'),k,w)].append(g)
roads=[]
for (n,k,w),gs in G.items():
    L=[q for g in gs for q in (g.geoms if hasattr(g,'geoms') else [g])]; m=linemerge(L) if len(L)>1 else L[0]
    for q in (m.geoms if hasattr(m,'geoms') else [m]):
        q=q.intersection(W.buffer(-1))
        for r in (q.geoms if hasattr(q,'geoms') else [q]):
            if r.geom_type=='LineString' and r.length>6: roads.append({'n':n,'k':k,'w':w,'p':[[round(a,1),round(b,1)] for a,b in r.simplify(.35).coords]})
print('roads',len(roads),sum(len(r['p']) for r in roads),sorted({r['n'] for r in roads}))
def through(num):
    L=[q for g,p,e in F['Verkehrslinie'] if p.get('nummer')==num for q in (g.geoms if hasattr(g,'geoms') else [g])]
    m=linemerge(L); ms=[r for q in (m.geoms if hasattr(m,'geoms') else [m]) for z in [q.intersection(W.buffer(-3))] for r in (z.geoms if hasattr(z,'geoms') else [z]) if r.geom_type=='LineString' and r.length>1]
    ms.sort(key=lambda q:-q.length); c=list(ms.pop(0).coords)
    while True:
        best=None
        for i,q in enumerate(ms):
            k=list(q.coords)
            for rev in(0,1):
                k2=k[::-1] if rev else k
                for end in(0,1):
                    d=math.dist(c[-1],k2[0]) if end else math.dist(c[0],k2[-1])
                    if d<4 and (best is None or q.length>best[0]): best=(q.length,i,k2,end)
        if not best: break
        ms.pop(best[1]); c=c+best[2][1:] if best[3] else best[2][:-1]+c
    q=LineString(c); print(num,round(q.length),c[0],c[-1]); return [[round(a,1),round(b,1)] for a,b in q.simplify(.3).coords]
main=through('L3023'); bund=through('8')
water=[]
m=linemerge([q for g,p,e in F['Gewaesserlinie'] if not p.get('bauwerk') and p.get('ebene',0)>=0 for q in (g.geoms if hasattr(g,'geoms') else [g])])
for q in m.geoms if hasattr(m,'geoms') else [m]:
    if q.length>15: water.append([[round(a,1),round(b,1)] for a,b in q.simplify(.4).coords])
# vegetation
def un(l,f): return unary_union([g for g,p,e in F[l] if f(p)]).intersection(W)
wood=un('Vegetationsflaeche',lambda p:'holz' in p['klasse'] or p['klasse']=='Wald' or p['klasse']=='Gehölz'); con=un('Vegetationsflaeche',lambda p:p['klasse']=='Nadelholz')
air=un('Verkehrsflaeche',lambda p:p['klasse']=='Segelfluggelände'); sied=un('Siedlungsflaeche',lambda p:True)
def rings(g): return [[[round(a),round(b)] for a,b in q.simplify(1.5).exterior.coords] for q in (g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>200]
def mask(g):
    M=np.zeros(dop.shape[:2],np.uint8)
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type=='Polygon':
            cv2.fillPoly(M,[np.array([px(*c) for c in q.exterior.coords])],255)
            for h in q.interiors: cv2.fillPoly(M,[np.array([px(*c) for c in h.coords])],0)
    return M
Mw,Mc,Ma=mask(wood),mask(con),mask(air)
f=dop.astype(np.float32); lum=cv2.GaussianBlur(f.mean(2),(0,0),5); green=cv2.GaussianBlur(f[:,:,1]-f[:,:,2],(0,0),5)
rm=np.zeros(dop.shape[:2],np.uint8)
for r in roads: cv2.polylines(rm,[np.array([px(*c) for c in r['p']])],False,255,int(r['w']*2+5))
bad=cv2.dilate(bm,np.ones((9,9),np.uint8))|rm
rg=np.random.default_rng(5); trees=[]
print('lum in wood pct',np.percentile(lum[Mw>0][::50],[5,25,50,75,95]),'green',np.percentile(green[Mw>0][::50],[5,25,50,75,95]))
canopy=(green>7)&(lum<92)
s=12.2
for z in np.arange(Z0+4,Z1-4,s):
    for x in np.arange(X0+4,X1-4,s):
        a,b=x+rg.uniform(-5,5),z+rg.uniform(-5,5); X,Y=px(a,b)
        if 0<=X<6144 and 0<=Y<3072 and Mw[Y,X] and not bad[Y,X] and canopy[Y,X]: trees.append([round(a,1),round(b,1),int(Mc[Y,X]>0 or rg.random()<.22),int(rg.uniform(13,21))])
nf=len(trees)
# single trees: dark green blobs outside of forest
q=np.where((Mw==0)&(bad==0)&(Ma==0)&canopy,95-lum,0).astype(np.float32); q=cv2.GaussianBlur(q,(0,0),3); mx=cv2.dilate(q,np.ones((13,13),np.uint8))
ys,xs=np.where((q==mx)&(q>7))
for X,Y in zip(xs,ys):
    if 6<X<6138 and 6<Y<3066: trees.append([round(X/2+X0,1),round(Y/2+Z0,1),int(rg.random()<.15),int(np.clip(5+q[Y,X]*.25,6,12))])
print('trees',nf,len(trees)-nf)
rocks=[[round(g.centroid.x),round(g.centroid.y),round(g.area)] for l in('Reliefflaeche','Relieflinie','Reliefpunkt') for g,p,e in F[l] if 'Felsen' in p['klasse']]
pts=[(p['klasse'],p.get('name'),round(g.x),round(g.y)) for l in('Bauwerkspunkt','Historischer_Punkt','Reliefpunkt') for g,p,e in F[l] if g.geom_type=='Point' and W.contains(g)]
print('rocks',[(r,round(float(H[int((r[1]-Z0)/8),int((r[0]-X0)/8)]))) for r in rocks],'huhn',H[int((-605-Z0)/8),int((1166-X0)/8)],[o for o in out if o[7]==3]);print(pts); print('spiel',[(round(g.centroid.x),round(g.centroid.y),p['klasse']) for g,p,e in F['Siedlungsflaeche'] if p['klasse'] in('Freizeitanlage','Grünanlage','Umspannstation','Friedhof','Sportanlage')])
print('air',air.bounds,air.area)
json.dump({'h':[int(round(v*100)) for v in H.flatten()],'b':out,'r':roads,'main':main,'bund':bund,'w':water,'t':trees,'wood':rings(wood),'rocks':rocks,'air':rings(air),'sied':rings(sied)},open('../../../game/data.json','w'),separators=(',',':'))
