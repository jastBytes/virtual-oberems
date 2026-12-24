# Garden vegetation and pools from the 20 cm orthophotos (RGB + infrared): crowns, shrubs, hedges on parcel lines, pools -> data.json
import json,math,collections,numpy as np,cv2,os,sys
P='../../../game/data.json'; D=json.load(open(P)); i0,i1,j0,j1=3,6,0,4; X0,Z0=-1584+i0*320,-848+j0*320; W,H=(i1-i0+1)*1600,(j1-j0+1)*1600
def mos(d): return np.vstack([np.hstack([cv2.imread(f'{d}/{i}_{j}.jpg') if os.path.exists(f'{d}/{i}_{j}.jpg') else np.zeros((1600,1600,3),np.uint8) for i in range(i0,i1+1)]) for j in range(j0,j1+1)])
rgb,cir=mos('d20'),mos('c20'); have=rgb.any(2)
nir=cv2.GaussianBlur(cir[:,:,2],(0,0),1).astype(np.int16); red=cv2.GaussianBlur(cir[:,:,1],(0,0),1).astype(np.int16)
ndvi=(nir-red)/np.maximum(nir+red,1).astype(np.float32)
px=lambda x,z:(int(round((x-X0)*5)),int(round((z-Z0)*5)))
bld=np.zeros((H,W),np.uint8)
for b in D['B']:
    for p in b[6]:
        for F in p[2]: cv2.fillPoly(bld,[np.array([px(b[0]+F[k]/100,b[2]+F[k+2]/100) for k in range(0,len(F),3)])],255)
def polym(L):
    m=np.zeros((H,W),np.uint8)
    for q in L: cv2.fillPoly(m,[np.array([px(*c) for c in q])],255)
    return m
wood=polym(D['wood'])
veg=((ndvi>.24)&(red<118)&(nir>70)&have).astype(np.uint8)*255; print('ndvi veg share',(veg>0).mean())
# crowns are darker and rougher than lawns
lum=cv2.cvtColor(rgb,cv2.COLOR_BGR2GRAY); g=cv2.GaussianBlur(lum,(0,0),1.2).astype(np.float32); mu=cv2.blur(g,(9,9)); sd=np.sqrt(np.maximum(cv2.blur(g*g,(9,9))-mu*mu,0))
tree=((veg>0)&((red<96)|((red<112)&(sd>4.5)))).astype(np.uint8)*255
tree[bld>0]=0; tree=cv2.morphologyEx(tree,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))); tree=cv2.morphologyEx(tree,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))); tree[bld>0]=0
np.save('preview/ndvi.npy',ndvi.astype(np.float16)); cv2.imwrite('preview/tree.png',tree)
dt=cv2.GaussianBlur(cv2.distanceTransform((tree>0).astype(np.uint8),cv2.DIST_L2,5),(0,0),2)/5; free=(cv2.dilate(wood,np.ones((9,9),np.uint8))==0)
mx=cv2.dilate(dt,np.ones((7,7),np.uint8)); ys,xs=np.where((dt>=mx-1e-6)&(dt>.42)&free); o=np.argsort(-dt[ys,xs]); acc=[]; G=collections.defaultdict(list)
for k in o:
    x,y=xs[k]/5+X0,ys[k]/5+Z0; r=min(float(dt[ys[k],xs[k]])*1.12+.15,6.2); c=(int(x//8),int(z//8)) if False else (int(x//8),int(y//8))
    if any(math.hypot(x-a,y-b)<max(q,r)*.62+min(q,r)*.55 for u in(-1,0,1) for v in(-1,0,1) for a,b,q in G[(c[0]+u,c[1]+v)]): continue
    G[c].append((x,y,r)); acc.append((x,y,r))
HAND=[(-116.2,-27,6.5),(-101.6,-29,5.5),(-87.3,-14.5,5.5),(-88,-21,3),(-108,-36,2.5),(-103.6,-38.8,2.2),(-95.5,-55.5,5),(-94,-63,5),(-130.5,-36.5,3),(-126.5,-31.5,3),(-48.4,7.2,8),(-105.3,-16.3,7),(-95.2,-16.6,2.5),(-112.3,-16,2.5)]
acc=[a for a in acc if not any(math.hypot(a[0]-h[0],a[1]-h[1])<h[2] for h in HAND)]
# hedges: share of dense green in a 1.2 m strip along each parcel line, every 2 m
from math import hypot
fv=[]; hl=np.zeros((H,W),np.uint8); st=collections.Counter()
for f in D['f']:
    x0,z0,x1,z1=f[:4]; L=hypot(x1-x0,z1-z0); n=max(1,int(math.ceil(L/2))); s=''
    for k in range(n):
        t0,t1=k/n,(k+1)/n; best=0; nx,nz=-(z1-z0)/max(L,.01),(x1-x0)/max(L,.01)
        ok=False
        for off in(-.7,-.35,0,.35,.7):
            v=[]
            for t in np.linspace(t0,t1,5):
                a,b=px(x0+(x1-x0)*t+nx*off,z0+(z1-z0)*t+nz*off)
                if 0<=a<W and 0<=b<H and have[b,a]: ok=True; v.append(tree[b,a]>0)
            if v: best=max(best,sum(v)/len(v))
        s+='?' if not ok else '1' if best>=.6 else '0'; st[s[-1]]+=1
        if s[-1]=='1': cv2.line(hl,px(x0+(x1-x0)*t0,z0+(z1-z0)*t0),px(x0+(x1-x0)*t1,z0+(z1-z0)*t1),255,9)
    fv.append(s)
T,S=[],[]
for x,y,r in acc:
    a,b=px(x,y)
    m=max(2,int(r*3)); q0=(slice(max(0,b-m),b+m),slice(max(0,a-m),a+m))
    if float(np.percentile(nir[q0],60))<104: continue # building shadow
    if r<2.1 and hl[max(0,b-4):b+5,max(0,a-4):a+5].any(): continue # part of a hedge
    if r>=1.45:
        m=max(1,int(r*3)); q=(slice(max(0,b-m),b+m),slice(max(0,a-m),a+m)); n_=float(np.median(nir[q])); f=int(r<4.2 and n_<124); T.append([round(x,1),round(y,1),f,round(min(19,r*(4.3 if f else 3.2)),1)])
    elif hl[b,a]==0 and r>.5: S.append([round(x,1),round(y,1),round(r,2)])
print('trees',len(T),'conifers',sum(t[2] for t in T),'shrubs',len(S),'hedge',st)
# pools
b_,g_,r_=[rgb[:,:,k].astype(np.int16) for k in range(3)]; w=((b_-r_>30)&(g_-r_>14)&(b_>115)&(ndvi<.05)&(bld==0)).astype(np.uint8)*255; w=cv2.morphologyEx(w,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); w=cv2.morphologyEx(w,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); C,_=cv2.findContours(w,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); pools=[]; crops=[]
for c in C:
    A=cv2.contourArea(c)/25
    if not 4<A<70: continue
    (cx,cy),(a,b),an=cv2.minAreaRect(c); a/=5;b/=5
    if min(a,b)<1.6 or max(a,b)>3.5*min(a,b) or A<.62*a*b: continue
    rnd=int(max(a,b)<1.2*min(a,b) and A<.86*a*b); pools.append([round(cx/5+X0,1),round(cy/5+Z0,1),round(a,1),round(b,1),round(-math.radians(an),2),rnd]); u,v=int(cx),int(cy); q=rgb[max(0,v-30):v+30,max(0,u-30):u+30]; q=cv2.resize(q,(150,150)); cv2.putText(q,str(len(pools)-1)+(' o' if rnd else ''),(3,18),0,.6,(0,255,255),2); crops.append(q)
print('pools',len(pools))
while len(crops)%8: crops.append(np.zeros((150,150,3),np.uint8))
if crops: cv2.imwrite('preview/pools.png',np.vstack([np.hstack(crops[k:k+8]) for k in range(0,len(crops),8)]))
pools=[pools[k] for k in (0,1,2,6)] # confirmed by eye
def cov(x,z): a,b=px(x,z); return 0<=a<W and 0<=b<H and have[b,a]
def inw(x,z): a,b=px(x,z); return wood[b,a]>0
old=json.load(open('stages/base.json'))['t']; D['t']=[t for t in old if not cov(t[0],t[1]) or inw(t[0],t[1])]+T; D['S']=S; D['fv']=fv; D['P']=pools; print('trees total',len(old),'->',len(D['t'])); json.dump(D,open(P,'w'),separators=(',',':'))
def show(x,z,w=110):
    a,b=px(x-w/2,z-w/2); q=rgb[b:b+w*5,a:a+w*5].copy(); q=cv2.resize(q,(1000,1000)); k=1000/w
    for t in T: cv2.circle(q,(int((t[0]-x+w/2)*k),int((t[1]-z+w/2)*k)),int(t[3]/(4.3 if t[2] else 3.2)*k),(255,160,0) if t[2] else (0,255,255),2)
    for t in S: cv2.circle(q,(int((t[0]-x+w/2)*k),int((t[1]-z+w/2)*k)),int(t[2]*k),(255,0,255),1)
    for f,s in zip(D['f'],fv):
        n=len(s)
        for i,c in enumerate(s): p=[(int((f[0]+(f[2]-f[0])*t-x+w/2)*k),int((f[1]+(f[3]-f[1])*t-z+w/2)*k)) for t in(i/n,(i+1)/n)]; cv2.line(q,p[0],p[1],(0,255,0) if c=='1' else (0,0,255),2)
    return q
cv2.imwrite('preview/z.png',np.hstack([show(80,-150),show(-110,20)]))
