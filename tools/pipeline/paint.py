# Hand-painted looking ground map (1 m per pixel) derived from the aerial photo and vector data.
src=open('../build.py').read().split("rocks=[[")[0].replace("cv2.imwrite(","(lambda *a:0)(")
exec(src)
S=0.5; sz=(3072,1536)
R=lambda m,i=cv2.INTER_AREA: cv2.resize(m,sz,interpolation=i)
ph=R(dop); ms=cv2.pyrMeanShiftFiltering(ph,7,16,maxLevel=1); ms=cv2.medianBlur(ms,5)
f=ms.astype(np.float32); B_,G_,R_=f[:,:,0],f[:,:,1],f[:,:,2]; lum_=f.mean(2)
wood_=R(Mw)>127; bld=R(bm)>100; sm=R(mask(sied))>127; airm=R(Ma)>127
rng=np.random.default_rng(3)
def noise(s,o=4):
    a=np.zeros((1536,3072),np.float32); k=1
    for i in range(o):
        h=cv2.resize(rng.random((max(2,int(1536/s*2**i)),max(2,int(3072/s*2**i)))).astype(np.float32),sz,interpolation=cv2.INTER_CUBIC); a+=h*k; k*=.55
    return (a-a.min())/(a.max()-a.min())*2-1
n1,n2,n3=noise(90),noise(22),noise(7,3)
col3=lambda h:np.array([int(h[5:7],16),int(h[3:5],16),int(h[1:3],16)],np.float32)
def mix(a,b,t): t=np.clip(t,0,1)[...,None]; return a*(1-t)+b*t
lushA,lushB,lushC=map(col3,('#7f9f42','#a3b155','#64883b'))
grass=mix(mix(np.broadcast_to(lushA,(1536,3072,3)),lushB,n1*.5+.3),lushC,n2*.5+.1)
# open country: keep each parcel's own tone, cleaned up and enriched
hs=cv2.cvtColor(ms,cv2.COLOR_BGR2HSV).astype(np.float32); hs[:,:,1]=np.clip(hs[:,:,1]*1.55+22,0,175); hs[:,:,2]=np.clip(hs[:,:,2]*1.12+8,0,235)
hh=hs[:,:,0]; hs[:,:,0]=np.where((hh<21)|(hh>150),21+((hh%180)%21)*.14,hh); field=cv2.cvtColor(hs.astype(np.uint8),cv2.COLOR_HSV2BGR).astype(np.float32)
greenish=np.clip((G_-R_*.93)/14,0,1); field=mix(field,grass,greenish*.85); field=mix(field,grass,airm*.55)
# village: decide between lawn and paving by chroma, not brightness (shadows are ignored)
r=cv2.GaussianBlur((G_*2-R_-B_)/(lum_+18),(0,0),1.6); lawn=np.clip((r-.035)/.05,0,1); lawn=np.maximum(lawn,np.clip((66-lum_)/12,0,1))
# infrared: real vegetation index where 20 cm images exist (columns 3-6 of the 320 m tiles)
nd=np.load('preview/ndvi.npy').astype(np.float32); ok2=(nd!=0).astype(np.float32); vx,vz=-1584+960,-848; nh,nw=nd.shape; ns_=cv2.resize(nd,(nw//5,nh//5),interpolation=cv2.INTER_AREA); os_=cv2.resize(ok2,(nw//5,nh//5),interpolation=cv2.INTER_AREA); h_=min(1536,ns_.shape[0]); sl=(slice(0,h_),slice(960,960+ns_.shape[1]))
lawn[sl]=np.where(os_[:h_]>.9,np.clip((ns_[:h_]-.09)/.05,0,1),lawn[sl])
lw=cv2.GaussianBlur((lawn>.5).astype(np.float32),(0,0),2.2); lw=np.clip((lw-.42)/.16,0,1)
pave=mix(np.broadcast_to(col3('#b9ad9b'),(1536,3072,3)),col3('#a2988a'),n2*.5+.5)
vill=mix(pave,grass,lw)
out=np.where(sm[...,None],vill,field)
# forest floor, with sunny clearings where the photo is bright
fl=mix(mix(np.broadcast_to(col3('#4f6a2c'),(1536,3072,3)),col3('#6b6a35'),n2*.6+.25),col3('#3b5526'),n1*.6+.3)
clear=cv2.GaussianBlur(np.clip((lum_-92)/22,0,1),(0,0),3); fl=mix(fl,mix(grass,np.broadcast_to(col3('#b5a35c'),(1536,3072,3)),n2*.5+.45),clear)
wm=cv2.GaussianBlur(wood_.astype(np.float32),(0,0),2.5); out=mix(out,fl,wm)
# streams and tracks
def lines(L,w,b): 
    m=np.zeros((1536,3072),np.uint8)
    for p,q in L: cv2.polylines(m,[np.array([[int((x-X0)*8),int((z-Z0)*8)] for x,z in p])],False,255,max(1,int(round(q+w))),cv2.LINE_AA,3)
    return cv2.GaussianBlur(m,(0,0),b).astype(np.float32)/255
out=mix(out,col3('#5b7d33'),lines([(w,3) for w in water],5,1.6)*.8)
tr_=[(q['p'],q['w']) for q in roads if q['k']=='p']; out=mix(out,col3('#b89f6e'),lines(tr_,.6,.7)*(.9+.1*n3)); out=mix(out,grass*.95,lines([(p,.5) for p,w in tr_ if w>2],0,.5)*.75)
import pickle; street,way,par=pickle.load(open('parcels.pkl','rb'))
def pm(g):
    M=np.zeros((1536*2,3072*2),np.uint8)
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.geom_type!='Polygon': continue
        cv2.fillPoly(M,[np.array([[int((x-X0)*2),int((z-Z0)*2)] for x,z in q.exterior.coords])],255)
        for h in q.interiors: cv2.fillPoly(M,[np.array([[int((x-X0)*2),int((z-Z0)*2)] for x,z in h.coords])],0)
    return cv2.GaussianBlur(cv2.resize(M,sz,interpolation=cv2.INTER_AREA).astype(np.float32)/255,(0,0),.6)
inner=cv2.GaussianBlur(sm.astype(np.float32),(0,0),6); sp=pm(street)
st=[(q['p'],q['w']) for q in roads if q['k']!='p']; out=mix(out,col3('#a89c88'),lines(st,1.6,.8)*.7)
out=mix(out,mix(np.broadcast_to(col3('#b5aa99'),(1536,3072,3)),col3('#a99e8e'),n2*.5+.5),sp*np.clip(inner*1.6-.3,0,1))
# baked ambient occlusion: around buildings and under trees
ao=cv2.GaussianBlur(bld.astype(np.float32),(0,0),2.6); out*=(1-.5*np.clip(ao*1.5,0,1))[...,None]
tm=np.zeros((1536,3072),np.float32)
trees=__import__('json').load(open('../../../game/data.json'))['t']
for x,z,t,h in trees: cv2.circle(tm,(int(x-X0),int(z-Z0)),max(2,int(h*.24)),1,-1)
out*=(1-.27*cv2.GaussianBlur(tm,(0,0),2))[...,None]
out*=(1+.05*n3+.05*n1)[...,None]; out=np.clip(out,0,255).astype(np.uint8)
import os
# ---- detail map of the village for desktop: 0.4 m per pixel, x -448..384, z -704..688
def detail():
    import os
    dw,dh=2080,3480; gx,gz=np.meshgrid((np.arange(dw)+.5)*.4-448,(np.arange(dh)+.5)*.4-704); gx=gx.astype(np.float32); gz=gz.astype(np.float32)
    up=lambda a:cv2.remap(a,gx-X0-.5,gz-Z0-.5,cv2.INTER_CUBIC); base=up(out).astype(np.float32); gr=up(grass.astype(np.float32)); 
    rows=[np.hstack([cv2.imread(f'd20/{i}_{j}.jpg') if os.path.exists(f'd20/{i}_{j}.jpg') else np.zeros((1600,1600,3),np.uint8) for i in range(3,7)]) for j in range(5)]; M=np.vstack(rows)
    mx,mz=(gx-vx)*5-.5,(gz-vz)*5-.5; ph_=cv2.remap(cv2.GaussianBlur(M,(0,0),.8),mx,mz,cv2.INTER_LINEAR); n_=cv2.remap(cv2.GaussianBlur(nd,(0,0),1),mx,mz,cv2.INTER_LINEAR); okm=cv2.remap(ok2,mx,mz,cv2.INTER_NEAREST); ph_=cv2.bilateralFilter(ph_,7,28,5).astype(np.float32)
    l_=ph_.mean(2); sh=np.clip((92-l_)/40,0,1); lift=ph_*(1+.75*sh)[...,None]; ref=np.array((150,152,156),np.float32); g_=np.clip((lift-ref)*1.15+ref+np.array((-22,-6,10),np.float32)+6,60,236)
    pv_=mix(g_,up((mix(np.broadcast_to(col3('#b5aa99'),(1536,3072,3)),col3('#a2988a'),n2*.5+.5)).astype(np.float32)),.42)
    dry=np.clip((.24-n_)/.12,0,1); lwn=mix(gr*(.9+.2*np.clip((l_-70)/90,0,1))[...,None],np.broadcast_to(col3('#b3a662'),gr.shape),dry*.5); v_=cv2.GaussianBlur(np.clip((n_-.1)/.035,0,1),(0,0),.7)
    d=mix(pv_,lwn,v_); tr=cv2.imread('preview/tree.png',0); t_=cv2.remap(cv2.GaussianBlur(tr,(0,0),4),mx,mz,cv2.INTER_LINEAR).astype(np.float32)/255; d=mix(d,gr*np.array((.62,.72,.7),np.float32),t_*.7)
    w_=cv2.GaussianBlur((up(sm.astype(np.float32))>.5).astype(np.float32)*okm,(0,0),5); a_=up(np.clip(ao*1.5,0,1).astype(np.float32)); sp_=np.clip(up((sp*np.clip(inner*1.6-.3,0,1)).astype(np.float32)),0,1); d*=(1-.42*a_)[...,None]; r_=mix(d,base,np.maximum(1-w_,sp_*.8)); return np.clip(r_*(1+.04*up(n3))[...,None],0,255).astype(np.uint8)
DT=detail(); cv2.imwrite('../../../game/v.jpg',DT,[1,80]); cv2.imwrite('preview/z.png',np.hstack([cv2.resize(DT[1600:2000,700:1200],None,fx=2,fy=2),cv2.resize(out[688:848,968:1168],(1000,800))]))
for i in range(4):
    for j in range(2): cv2.imwrite(f'../../../game/p{i}{j}.jpg',out[j*768:j*768+768,i*768:i*768+768],[1,90])
cv2.imwrite('../../../game/map.jpg',cv2.resize(out,(2048,1024),interpolation=cv2.INTER_AREA),[1,86])
cv2.imwrite('full.png',cv2.resize(out,(1536,768),interpolation=cv2.INTER_AREA)); cv2.imwrite('crop.png',cv2.resize(out[720:1060,1300:1810],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC))
