# The land around the map: heights (Terrain Tiles), colours (orthophotos of the HVBG) and forest (basemap.de) -> game/far.bin and game/far.webp.
# Start in tools/pipeline/work (after setup.sh). Downloads into far/, a second run only fetches what is missing.
#
# far.bin: 3 height grids (GRIDS: cell size, columns, rows, origin, unit in m), each row as int8 steps from the left neighbour, the first column from the row above
# (the very first value is an int16 in front), then for each grid one byte per node: forest share 0..15 and share of conifers in it 0..15,
# then 2 bits per 12 m cell of the strip around the map: 0 no tree, 1 broadleaf, 2 conifer (four cells in a byte),
# then streets and tracks up to the end of the file.
# far.webp: colours; both axes are stretched near the map and squeezed far away, see warp() and FAR_S in game/far.js.
import os,sys,json,math,time,urllib.request,numpy as np,cv2,mapbox_vector_tile as mvt
from concurrent.futures import ThreadPoolExecutor
from pyproj import Transformer as T
E0,N0=457547.5,5565148.87; X0,X1,Z0,Z1=-1584,1488,-848,688; D=9600; GAME='../../../game/'
CX,CZ,HX,HZ=(X0+X1)/2,(Z0+Z1)/2,(X1-X0)/2,(Z1-Z0)/2
GRIDS=[(32,1024,.25),(96,3072,.5),(256,D,1)] # cell, how far beyond the map edge, unit of the heights
BAND,TREE=264,12                             # strip with single trees
os.makedirs('far',exist_ok=True)
def get(name,url):
    p='far/'+name
    for k in range(9):
        if os.path.exists(p): return p
        try:
            d=urllib.request.urlopen(url,timeout=60).read()
            if name.endswith('.jpg') and d[-2:]!=b'\xff\xd9': raise OSError('cut off')
            open(p,'wb').write(d)
        except Exception as e: print(name,e,file=sys.stderr); time.sleep(1+k)
    sys.exit('no '+url)
t4=T.from_crs(25832,4326,always_xy=True); t3=T.from_crs(3857,25832,always_xy=True)
def merc(x,z,zoom): # game metres -> pixels of the web mercator tiles
    lo,la=t4.transform(E0+x,N0-z); n=2**zoom*256; r=np.radians(la); return (np.asarray(lo)+180)/360*n,(1-np.arcsinh(np.tan(r))/math.pi)/2*n
def span(zoom,m=300):
    x=np.array([X0-D-m,X1+D+m]*2); z=np.array([Z0-D-m]*2+[Z1+D+m]*2); u,v=merc(x,z,zoom); return int(u.min()//256),int(v.min()//256),int(u.max()//256),int(v.max()//256)
# --- heights
a0,b0,a1,b1=span(13); L=[(a,b) for a in range(a0,a1+1) for b in range(b0,b1+1)]
P=list(ThreadPoolExecutor(4).map(lambda q:get(f'dem_{q[0]}_{q[1]}.png',f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/13/{q[0]}/{q[1]}.png'),L))
DEM=np.zeros(((b1-b0+1)*256,(a1-a0+1)*256),np.float32)
for (a,b),p in zip(L,P): t=cv2.imread(p).astype(np.float32); DEM[(b-b0)*256:(b-b0+1)*256,(a-a0)*256:(a-a0+1)*256]=t[:,:,2]*256+t[:,:,1]+t[:,:,0]/256-32768
def remap(M,u,v): return cv2.remap(M,u.astype(np.float32),v.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def heights(x,z,cell):
    M=cv2.GaussianBlur(DEM,(0,0),max(1,cell/12.2*.35)); u,v=merc(x,z,13); return remap(M,u-a0*256-.5,v-b0*256-.5)
# --- forest from the vector tiles, painted at 8 m
W=8; nw,nh=int((2*HX+2*D)/W),int((2*HZ+2*D)/W); F=np.zeros((nh,nw),np.uint8); C=np.zeros((nh,nw),np.uint8); R=20037508.342789244; kinds={}
c0,d0,c1,d1=span(12); L=[(a,b) for a in range(c0,c1+1) for b in range(d0,d1+1)]
P=list(ThreadPoolExecutor(3).map(lambda q:get(f'vt_{q[0]}_{q[1]}.pbf',f'https://sgx.geodatenzentrum.de/gdz_basemapde_vektor/tiles/v2/bm_web_de_3857/12/{q[0]}/{q[1]}.pbf'),L))
for (a,b),p in zip(L,P):
    s=2*R/2**12; lay=mvt.decode(open(p,'rb').read()).get('Vegetationsflaeche',{'features':[]}); ext=lay.get('extent',4096)
    for f in lay['features']:
        k=f['properties'].get('klasse',''); kinds[k]=kinds.get(k,0)+1
        if not ('holz' in k or k in('Wald','Gehölz')): continue
        g=f['geometry']
        for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates'] if g['type']=='MultiPolygon' else []):
            q=[]
            for r in poly: r=np.array(r,float); e,n=t3.transform(-R+a*s+r[:,0]/ext*s,R-(b+1)*s+r[:,1]/ext*s); q.append(np.int32(np.stack([(e-E0-X0+D)/W,(N0-n-Z0+D)/W],1).round()))
            cv2.fillPoly(F,q,255); cv2.fillPoly(C,q,230 if k=='Nadelholz' else 40 if k=='Laubholz' else 128)
print('vegetation',kinds,'forest share',round(float((F>0).mean()),2))
# --- orthophoto at 8 m: small pictures, the server cuts large ones off
S=512; B='https://www.gds-srv.hessen.de/cgi-bin/lika-services/ogc-free-images.ows?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&STYLES=&SRS=EPSG:25832&FORMAT=image/jpeg&LAYERS=he_dop_rgb'
L=[(i,j) for j in range(-(-nh//S)) for i in range(-(-nw//S))]
def dop(q): x,n=E0+X0-D+q[0]*S*W,N0-(Z0-D)-q[1]*S*W; return get(f'dop_{q[0]}_{q[1]}.jpg',f'{B}&WIDTH={S}&HEIGHT={S}&BBOX={x},{n-S*W},{x+S*W},{n}')
P=list(ThreadPoolExecutor(3).map(dop,L)); A=np.zeros((-(-nh//S)*S,-(-nw//S)*S,3),np.uint8)
for (i,j),p in zip(L,P): A[j*S:j*S+S,i*S:i*S+S]=cv2.imread(p)
A=A[:nh,:nw].astype(np.float32); cv2.imwrite('far/dop8.jpg',A); cv2.imwrite('far/wood.png',F)
np.savez_compressed('far/raw.npz',A=A.astype(np.uint8),F=F,C=C)
# --- main roads close to the map: they run on in the picture, no trees on them
road=[]
for (a,b),p in zip([(a,b) for a in range(c0,c1+1) for b in range(d0,d1+1)],[f'far/vt_{a}_{b}.pbf' for a in range(c0,c1+1) for b in range(d0,d1+1)]):
    s=2*R/2**12; lay=mvt.decode(open(p,'rb').read()).get('Verkehrslinie',{'features':[]}); ext=lay.get('extent',4096)
    for f in lay['features']:
        k=f['properties'].get('klasse',''); g=f['geometry']
        if not k.startswith(('Bundesstr','Landesstr','Kreisstr','Bundesautobahn')): continue
        for r in ([g['coordinates']] if g['type']=='LineString' else g['coordinates']): r=np.array(r,float); e,n=t3.transform(-R+a*s+r[:,0]/ext*s,R-(b+1)*s+r[:,1]/ext*s); road.append(np.stack([e-E0,N0-n],1))
RM=np.zeros((nh,nw),np.uint8)
for r in road: cv2.polylines(RM,[np.int32(((r-[X0-D,Z0-D])/W-.5)*16)],False,255,1,cv2.LINE_AA,4)
RT=np.zeros((nh,nw),np.uint8)
for r in road: cv2.polylines(RT,[np.int32(((r-[X0-D,Z0-D])/W-.5)*16)],False,255,3,cv2.LINE_8,4)
# --- colours like those of the painted ground inside the map
IN=np.vstack([np.hstack([cv2.imread(f'{GAME}p{i}{j}.jpg') for i in range(4)]) for j in (0,1)]); IN=cv2.resize(IN,(int(2*HX/W),int(2*HZ/W)),interpolation=cv2.INTER_AREA).astype(np.float32); ih,iw=IN.shape[:2]; o=int(D/W); jj,ii=np.meshgrid(np.arange(nh),np.arange(nw),indexing='ij'); inn=(slice(int((nh-ih)/2),int((nh-ih)/2)+ih),slice(int((nw-iw)/2),int((nw-iw)/2)+iw))
G=cv2.medianBlur(A.astype(np.uint8),3).astype(np.float32); lum=G.mean(2); clear=np.clip((cv2.GaussianBlur(lum,(0,0),1.5)-92)/22,0,1); wood=cv2.GaussianBlur(F,(0,0),.7).astype(np.float32)/255
def fit(m): # colour here = matrix * colour of the photo; the variance that the fit loses is given back
    q=np.c_[G[inn][m],np.ones(m.sum())]; k=np.linalg.lstsq(q,IN[m],rcond=None)[0]; e=q@k; g=np.minimum(IN[m].std(0)/(e.std(0)+1e-3),1.5); c=e.mean(0); return lambda X:((np.c_[X.reshape(-1,3),np.ones(X.size//3)]@k-c)*g+c).reshape(X.shape)
w=wood[inn]; fo,fw=fit(w<.05),fit(w>.95); out=np.clip(fo(G)*(1-wood)[...,None]+fw(G)*wood[...,None],20,235)
out=out*(1-RM[...,None]/255.)+np.array([100,96,92.])*(RM[...,None]/255.)
# at the seam: exactly the colour inside, the difference fades out over 160 m
ci,cj=np.clip(ii,inn[1].start,inn[1].stop-1),np.clip(jj,inn[0].start,inn[0].stop-1); d=np.hypot(ii-ci,jj-cj)*W; T_=out.copy(); T_[inn]=IN; dif=(cv2.blur(IN,(3,3))-cv2.blur(out[inn].astype(np.float32),(3,3)))[cj-inn[0].start,ci-inn[1].start]; T_=np.where((d>0)[...,None],out+dif*np.clip(1-d/160,0,1)[...,None]**2,T_)
# both axes: true to scale inside, then squeezed with the logarithm of the distance (the same in far.js)
FAR_S=1200; TW,TH=1536,1248; k=FAR_S*math.log(1+D/FAR_S)
def back(q,h): a=np.abs(q); return np.sign(q)*np.where(a<h,a,h+FAR_S*(np.exp((a-h)/FAR_S)-1))
qx=back(((np.arange(TW)+.5)/TW*2-1)*(HX+k),HX); qz=back(((np.arange(TH)+.5)/TH*2-1)*(HZ+k),HZ); gx,gz=np.meshgrid(qx,qz); gx+=CX; gz+=CZ
T2=cv2.GaussianBlur(T_.astype(np.float32),(0,0),2.2); u,v=(gx-X0+D)/W-.5,(gz-Z0+D)/W-.5; far=np.clip((np.hypot(np.maximum(np.abs(gx-CX)-HX,0),np.maximum(np.abs(gz-CZ)-HZ,0))-600)/1800,0,1)[...,None]
OUT=remap(T_.astype(np.float32),u,v)*(1-far)+remap(T2,u,v)*far
# --- the same once more at 4 m for the first kilometre: sharper fields and forest edges, streets and tracks as lines
W2,D2=4,1024; mw,mh=(X1-X0+2*D2)//W2,(Z1-Z0+2*D2)//W2; F2=np.zeros((mh,mw),np.uint8); lines=[]; ROAD={'Bundesstraße':8,'Landesstraße, Staatsstraße':6.5,'Kreisstraße':6,'Gemeindestraße':4.8,'Sonstige öffentliche Straße':4,'Nicht öffentliche Straße':3.4,'Hauptwirtschaftsweg':3.2,'Wirtschaftsweg':2.6}
u,v=merc(np.array([X0-D2,X1+D2]*2),np.array([Z0-D2]*2+[Z1+D2]*2),14); L=[(a,b) for a in range(int(u.min()//256),int(u.max()//256)+1) for b in range(int(v.min()//256),int(v.max()//256)+1)]
P=list(ThreadPoolExecutor(3).map(lambda q:get(f'v14_{q[0]}_{q[1]}.pbf',f'https://sgx.geodatenzentrum.de/gdz_basemapde_vektor/tiles/v2/bm_web_de_3857/14/{q[0]}/{q[1]}.pbf'),L))
from shapely.geometry import LineString,box
for (a,b),p in zip(L,P):
    s=2*R/2**14; T4=mvt.decode(open(p,'rb').read())
    def pts(r,ext): r=np.array(r,float); e,n=t3.transform(-R+a*s+r[:,0]/ext*s,R-(b+1)*s+r[:,1]/ext*s); return np.stack([e-E0,N0-n],1)
    lay=T4.get('Vegetationsflaeche',{'features':[]})
    for f in lay['features']:
        k=f['properties'].get('klasse',''); g=f['geometry']
        if 'holz' in k or k in('Wald','Gehölz'):
            for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates'] if g['type']=='MultiPolygon' else []): cv2.fillPoly(F2,[np.int32(((pts(r,lay.get('extent',4096))-[X0-D2,Z0-D2])/W2).round()) for r in poly],255)
    lay=T4.get('Verkehrslinie',{'features':[]}); core=box(0,0,lay.get('extent',4096),lay.get('extent',4096))
    for f in lay['features']:
        w=ROAD.get(f['properties'].get('klasse','')); g=f['geometry']
        if not w or f['properties'].get('bauwerk') in('Tunnel',): continue
        reach=900 if w>5 else 420; zone=box(X0-reach,Z0-reach,X1+reach,Z1+reach).difference(box(X0,Z0,X1,Z1))
        for r in ([g['coordinates']] if g['type']=='LineString' else g['coordinates']):
            q=LineString(r).intersection(core)
            for h in getattr(q,'geoms',[q]):
                if h.geom_type!='LineString': continue
                h=LineString(pts(h.coords,lay.get('extent',4096))).intersection(zone)
                for m in getattr(h,'geoms',[h]):
                    if m.geom_type=='LineString' and m.length>12: lines.append((w,np.array(m.simplify(.7 if w>5 else 1.5).coords)))
S2=[(i,j) for j in range(-(-mh//S)) for i in range(-(-mw//S))]
def dop4(q): x,n=E0+X0-D2+q[0]*S*W2,N0-(Z0-D2)-q[1]*S*W2; return get(f'dop4_{q[0]}_{q[1]}.jpg',f'{B}&WIDTH={S}&HEIGHT={S}&BBOX={x},{n-S*W2},{x+S*W2},{n}')
A2=np.zeros((-(-mh//S)*S,-(-mw//S)*S,3),np.uint8)
for (i,j),p in zip(S2,ThreadPoolExecutor(2).map(dop4,S2)): A2[j*S:j*S+S,i*S:i*S+S]=cv2.imread(p)
G2=cv2.medianBlur(cv2.pyrMeanShiftFiltering(A2[:mh,:mw],4,14,maxLevel=1),3).astype(np.float32); w2=cv2.GaussianBlur(F2,(0,0),.7).astype(np.float32)/255; o2=np.clip(fo(G2)*(1-w2)[...,None]+fw(G2)*w2[...,None],20,235)
I2=np.vstack([np.hstack([cv2.imread(f'{GAME}p{i}{j}.jpg') for i in range(4)]) for j in (0,1)]); q=D2//W2; I2=cv2.resize(I2,((X1-X0)//W2,(Z1-Z0)//W2),interpolation=cv2.INTER_AREA).astype(np.float32); jj,ii=np.meshgrid(np.arange(mh),np.arange(mw),indexing='ij'); ci,cj=np.clip(ii,q,mw-q-1),np.clip(jj,q,mh-q-1); d=np.hypot(ii-ci,jj-cj)*W2
dif=(cv2.blur(I2,(3,3))-cv2.blur(o2[q:-q,q:-q].astype(np.float32),(3,3)))[cj-q,ci-q]; o2+=dif*np.clip(1-d/60,0,1)[...,None]**2; o2[q:-q,q:-q]=I2
o2=(o2+.7*(o2-cv2.GaussianBlur(o2,(0,0),1.6))).astype(np.float32); u,v=(gx-X0+D2)/W2-.5,(gz-Z0+D2)/W2-.5; dd=np.hypot(np.maximum(np.abs(gx-CX)-HX,0),np.maximum(np.abs(gz-CZ)-HZ,0)); t=np.clip((950-dd)/300,0,1)[...,None]
OUT=remap(o2,u,v)*t+OUT*(1-t); mid=np.clip((np.minimum(HX-np.abs(gx-CX),HZ-np.abs(gz-CZ))-30)/60,0,1)[...,None]; OUT=OUT*(1-mid)+cv2.GaussianBlur(OUT.astype(np.float32),(0,0),25)*mid # inside the map nobody sees it
cv2.imwrite('far/far.png',np.clip(OUT,0,255).astype(np.uint8)); cv2.imwrite(GAME+'far.webp',np.clip(OUT,0,255).astype(np.uint8),[cv2.IMWRITE_WEBP_QUALITY,int(os.environ.get('Q',38))])
# --- height grids with forest
trees=np.clip(wood*(1-clear),0,1)*(RT==0); buf=b''; meta=[]
for cell,ext,un in GRIDS:
    x=np.arange(X0-math.ceil(ext/cell)*cell,X1+ext+cell-1,cell); z=np.arange(Z0-math.ceil(ext/cell)*cell,Z1+ext+cell-1,cell); X,Z=np.meshgrid(x,z); h=np.round(heights(X,Z,cell)/un).astype(int)
    r=np.diff(h,axis=1,prepend=0); r[:,0]=np.diff(h[:,0],prepend=h[0,0]); assert np.abs(r).max()<128,np.abs(r).max()
    b=max(1,cell//W)|1; u,v=(X-X0+D)/W-.5,(Z-Z0+D)/W-.5; f=remap(cv2.blur(trees.astype(np.float32),(b,b)),u,v); c=remap(cv2.blur((trees*C/255).astype(np.float32),(b,b)),u,v)/np.maximum(f,.01)
    buf+=np.int16(h[0,0]).tobytes()+r.astype(np.int8).tobytes()+(np.round(np.clip(f,0,1)*15).astype(np.uint8)*16+np.round(np.clip(c,0,1)*15).astype(np.uint8)).tobytes(); meta.append([cell,len(x),len(z),int(x[0]),int(z[0]),un])
# --- streets and tracks next to the map: for each line width in dm, number of points, points as int16 in half metres
rb=b''.join(bytes([round(w*10),len(p)])+np.round(p*2).astype('<i2').tobytes() for w,p in ((w,p[i:i+200]) for w,p in lines for i in range(0,len(p)-1,199)))
# --- single trees: 2 bits for each 12 m cell of the strip
rg=np.random.default_rng(5); x=np.arange(X0-BAND+TREE/2,X1+BAND,TREE); z=np.arange(Z0-BAND+TREE/2,Z1+BAND,TREE); X,Z=np.meshgrid(x,z); u,v=(X-X0+D)/W-.5,(Z-Z0+D)/W-.5; t=remap(trees.astype(np.float32),u,v)>.5; c=remap(C.astype(np.float32)/255,u,v)
for w,p in lines:
    for a_,b_ in zip(p[:-1],p[1:]): e=b_-a_; h=np.clip(((X-a_[0])*e[0]+(Z-a_[1])*e[1])/max(e@e,1e-6),0,1); t&=np.hypot(X-a_[0]-e[0]*h,Z-a_[1]-e[1]*h)>w/2+5.5 # keep clear of them
K=np.where(t,np.where(rg.random(t.shape)<c*.9+.05,2,1),0)[(X<X0)|(X>X1)|(Z<Z0)|(Z>Z1)].astype(np.uint8); K=np.r_[K,np.zeros(-len(K)%4,np.uint8)].reshape(-1,4); buf+=(K*[1,4,16,64]).sum(1).astype(np.uint8).tobytes()
open(GAME+'far.bin','wb').write(buf+rb); print('lines',len(lines),'bytes',len(rb)); print('GRIDS for far.js',json.dumps(meta),'trees',int((K>0).sum()),'bytes',len(buf),os.path.getsize(GAME+'far.webp'))
