# Packs CC0 materials (Poly Haven, ambientCG) into strips for texture arrays, builds leaf atlas, leaf carpet and cloud map.
import cv2,numpy as np,json,urllib.request,math
from PIL import Image
R='raw/'; G='../../game/'; N=1024; rng=np.random.default_rng(4)
def rd(f,s=None,fl=1): a=cv2.imread(R+f,fl); return a if s is None else cv2.resize(a,(s,s),interpolation=cv2.INTER_AREA)
def leaves(k):
    c=rd(f'{k}_1K-JPG_Color.jpg'); a=rd(f'{k}_1K-JPG_Opacity.jpg',fl=0); n,l,st,_=cv2.connectedComponentsWithStats((a>127).astype(np.uint8)); L=[]
    for i in range(1,n):
        x,y,w,h,A=st[i]
        if A<4000: continue
        m=((l[y:y+h,x:x+w]==i)*a[y:y+h,x:x+w]).astype(np.uint8); L.append(np.dstack([c[y:y+h,x:x+w],m]))
    return L
def put(C,L,x,y,ang,size,gain,wrap=False,H=None,z=0):
    # leaf with its stalk at (x,y), pointing towards ang
    h,w=L.shape[:2]; s=size/max(h,w); co,si=math.cos(ang),math.sin(ang); ang2=ang+math.pi/2; c,s_=math.cos(ang2)*s,math.sin(ang2)*s; M=np.array([[c,-s_,0],[s_,c,0]],np.float32); b=M[:,:2]@np.array([w/2,h]); M[:,2]=(x-b[0],y-b[1])
    pad=int(size*1.3)+4; x0,y0=int(x)-pad,int(y)-pad; M[:,2]-=(x0,y0); q=cv2.warpAffine(L,M,(2*pad,2*pad),flags=cv2.INTER_AREA if s<.5 else cv2.INTER_LINEAR); al=q[:,:,3:].astype(np.float32)/255; S=C.shape[0]
    yi=np.arange(y0,y0+2*pad); xi=np.arange(x0,x0+2*pad)
    if wrap: yi%=S; xi%=S; ix=np.ix_(yi,xi)
    else:
        ky=(yi>=0)&(yi<S); kx=(xi>=0)&(xi<S); q=q[ky][:,kx]; al=al[ky][:,kx]; ix=np.ix_(yi[ky],xi[kx])
    d=C[ix]; d[:,:,:3]=d[:,:,:3]*(1-al)+q[:,:,:3]*gain*al; d[:,:,3:]=np.maximum(d[:,:,3:],al*255); C[ix]=d
    if H is not None: h_=H[ix]; H[ix]=h_*(1-al[:,:,0])+(z+np.linspace(0,.06,al.shape[1])[None,:])*al[:,:,0]
def tone(L,h=0,s=1.,v=1.):
    o=[]
    for a in L: q=cv2.cvtColor(a[:,:,:3],cv2.COLOR_BGR2HSV).astype(np.float32); q[:,:,0]=np.clip(q[:,:,0]+h,0,179); q[:,:,1]=np.clip(q[:,:,1]*s,0,255); q[:,:,2]=np.clip(q[:,:,2]*v,0,255); o.append(np.dstack([cv2.cvtColor(q.astype(np.uint8),cv2.COLOR_HSV2BGR),a[:,:,3]]))
    return o
beech=tone(leaves('LeafSet001'),2,1.15,.92); hazel=tone(leaves('LeafSet024'),1,1.0,.66); maple=tone(leaves('LeafSet010'),4,.9,.62)
def cluster(L,n,size):
    S=512; C=np.zeros((S,S,4),np.float32); tw=[]
    for k in range(17):
        a=-math.pi/2+rng.uniform(-1.45,1.45); y=S*.98-rng.uniform(.0,.55)*S*.6; x=S/2+rng.uniform(-14,14); ln=rng.uniform(.3,.52)*S; tw.append((x,y,a,ln))
    for x,y,a,ln in tw: cv2.line(C,(int(x),int(y)),(int(x+math.cos(a)*ln*.92),int(y+math.sin(a)*ln*.92)),(38,52,66,255),2,cv2.LINE_AA)
    cv2.line(C,(S//2,S),(S//2+6,int(S*.35)),(36,48,62,255),4,cv2.LINE_AA)
    for i in range(n):
        x,y,a,ln=tw[rng.integers(len(tw))]; t=rng.uniform(.18,1); g=.5+.55*i/n*rng.uniform(.85,1.15); s=size*rng.uniform(.75,1.2); px,py=x+math.cos(a)*ln*t,y+math.sin(a)*ln*t; b=a+rng.choice([-1,1])*rng.uniform(.3,1.1); ex,ey=px+math.cos(b)*s,py+math.sin(b)*s
        if not(8<ex<S-8 and 8<ey<S-8): continue
        put(C,L[rng.integers(len(L))],px,py,b,s,g)
    return C
def frond():
    S=512; C=np.zeros((S,S,4),np.float32); t=rd('m_fir_sapling_medium_twigs_diff_1k.jpg'); g=t.max(2); m=((g>26)*255).astype(np.uint8); m=cv2.GaussianBlur(m,(3,3),0); T=[]
    for x,y,w,h in ((620,370,270,410),(640,5,310,300),(330,420,320,350)) if False else ((300*1024//300*0+310,400,340,400),(660,50,320,330),(640,440,370,430),(190,40,260,290)):
        q=t[y:y+h,x:x+w]; a=m[y:y+h,x:x+w]; ys,xs=np.where(a>120)
        if len(xs)<2000: continue
        q=np.dstack([q,a])[ys.min():ys.max()+1,xs.min():xs.max()+1]; T.append(q)
    T=tone(T,3,1.15,1.75); print('fir twigs',[a.shape for a in T])
    cv2.line(C,(0,S//2),(int(S*.93),S//2),(40,58,78,255),7,cv2.LINE_AA)
    for i in range(78):
        t_=rng.uniform(.03,.97); x=t_*S*.9; sd=rng.choice([-1,1]); a=sd*rng.uniform(.55,1.05); s=S*(.42*(1-t_)+.16)*rng.uniform(.75,1.1); put(C,T[rng.integers(len(T))],x,S/2+sd*2,a,s,.55+.5*i/78)
    put(C,T[0],S*.8,S/2,0,S*.2,1.05); return C
def dilate(C):
    c=C[:,:,:3].copy(); a=C[:,:,3].copy(); w=(a>60).astype(np.float32); acc=c*w[...,None]; ww=w.copy()
    for s in (2,4,8,16,40):
        b=cv2.GaussianBlur(acc,(0,0),s); q=cv2.GaussianBlur(ww,(0,0),s); f=(w<.5)&(q>1e-3)&(ww<.5); acc[f]=(b/np.maximum(q,1e-3)[...,None])[f]; ww[f]=1
    o=np.where((ww>.5)[...,None],acc,np.array((40,60,50))); return np.dstack([np.clip(o,0,255),a]).astype(np.uint8)
A=np.zeros((1024,1024,4),np.uint8); A[:512,:512]=dilate(cluster(beech+hazel[:3],820,34)); A[:512,512:]=dilate(cluster(maple+hazel[3:],560,43)); A[512:,:512]=dilate(frond()); b=rd('bark_brown_02_d.jpg',512); A[512:,512:]=np.dstack([b,np.full((512,512),255,np.uint8)])
Image.fromarray(cv2.cvtColor(A,cv2.COLOR_BGRA2RGBA)).save(G+'leaf.webp',quality=86,alpha_quality=80,method=5)
# leaf carpet (tileable) for hedges and shrubs
C=np.zeros((N,N,4),np.float32); C[:,:]=(14,26,18,255); H=np.zeros((N,N),np.float32); L=beech+tone(hazel,0,1,.9)
for i in range(2600): z=i/2600; put(C,L[rng.integers(len(L))],rng.uniform(0,N),rng.uniform(0,N),rng.uniform(0,6.28),rng.uniform(46,78),.32+.78*z,True,H,z)
hb=cv2.GaussianBlur(np.tile(H,(3,3)),(0,0),1.5)[N:2*N,N:2*N]; gx=cv2.Sobel(np.tile(hb,(2,2)),cv2.CV_32F,1,0)[:N,:N]; gy=cv2.Sobel(np.tile(hb,(2,2)),cv2.CV_32F,0,1)[:N,:N]; nn=np.dstack([-gx*1.4,gy*1.4,np.ones_like(gx)]); nn/=np.linalg.norm(nn,axis=2,keepdims=True); carpet=(C[:,:,:3].clip(0,255).astype(np.uint8),((nn*.5+.5)*255).astype(np.uint8))
LAY=[('plastered_wall',0),('brown_planks_03',0),('roof_slates_03',0),('concrete_wall_008',0),('brick_wall_10',0),('clay_roof_tiles_03',0),('roof_tiles_14',0),('asphalt_04',0),('Grass001',1),('concrete_pavers_02',0),('forest_leaves_02',0),('withered_grass',0),('rock_face_03',0),('carpet',2)]
D,NN,info=[],[],[]
for k,t in LAY:
    if t==2: d,n=carpet; r=np.full((N,N),190,np.uint8); dim=1.5
    elif t==1: d=rd(f'{k}_1K-JPG_Color.jpg',N); n=rd(f'{k}_1K-JPG_NormalGL.jpg',N)[:,:,::-1]; r=np.full((N,N),225,np.uint8); dim=2.2
    else:
        d=rd(f'{k}_d.jpg',N); n=rd(f'{k}_n.jpg',N)[:,:,::-1]; r=rd(f'{k}_r.jpg',N,0); i=json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/info/'+k,headers={'User-Agent':'oberems-game'}))); dim=i.get('dimensions',[2000])[0]/1000
    lin=((d[:,:,::-1]/255.)**2.2).reshape(-1,3).mean(0); D.append(d); q=cv2.resize(n,(512,512),interpolation=cv2.INTER_AREA).copy(); q[:,:,2]=cv2.resize(r,(512,512),interpolation=cv2.INTER_AREA); NN.append(q); info.append([k,round(dim,2),[round(float(v),4) for v in lin]]); print(info[-1])
Image.fromarray(np.vstack(D)[:,:,::-1]).save(G+'mat_d.webp',quality=80,method=5); Image.fromarray(np.vstack(NN)).save(G+'mat_n.webp',quality=86,method=5)
for f,q in (('mat_d',80),('mat_n',86)): Image.open(G+f+'.webp').reduce(2).save(G+f+'_s.webp',quality=q,method=5) # half size for phones and economy mode; 2 x 2 pixels each, so the layers do not mix
json.dump(info,open('layers.json','w'))
# cloud map from the sky photo: r = cloud cover, g = brightness; the sun disc is taken out
S=cv2.imread(R+'sky.hdr',-1).astype(np.float32); S=S[:S.shape[0]//2]; lum=S.mean(2); y,x=np.unravel_index(cv2.GaussianBlur(lum,(0,0),4).argmax(),lum.shape); print('sun at',x,y,S.shape)
sat=(S[:,:,0]-S[:,:,2])/np.maximum(S[:,:,0],1e-4); base=np.percentile(sat,80,axis=1,keepdims=True); base=cv2.GaussianBlur(base,(1,0+31),0) if False else base; cov=np.clip((base*.93-sat)/np.maximum(base*.75,.05),0,1); yy,xx=np.mgrid[:S.shape[0],:S.shape[1]]; dx=np.minimum(abs(xx-x),S.shape[1]-abs(xx-x))*np.cos((1-yy/S.shape[0])*math.pi/2*.9); r=np.hypot(dx,yy-y); cov*=np.clip((r-60)/110,0,1); br=np.clip((lum/np.percentile(lum,90))**.5,0,1.25)/1.25
Image.fromarray((np.dstack([cov,br,cov*0])*255).astype(np.uint8)).save(G+'sky.webp',quality=88,method=5)
v=np.vstack([cv2.resize(cv2.cvtColor((A[:,:,:3]*(A[:,:,3:]/255.)+np.array((200,170,150))*(1-A[:,:,3:]/255.)).astype(np.uint8),cv2.COLOR_BGR2RGB)[:,:,::-1],(900,900)),np.hstack([cv2.resize(carpet[0],(450,450)),cv2.resize((np.dstack([br,br,cov])*255).astype(np.uint8),(450,450))])]); cv2.imwrite('preview/z.png',v)
