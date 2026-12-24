# LoD2 buildings + DGM1 terrain (HVBG) -> data.json: h (row deltas), hf (fine tiles), B (real buildings), bx (replaced rectangles)
import glob,json,math,re,collections,pickle,os,sys,numpy as np,cv2
from lxml import etree
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
E0,N0=457547.5,5565148.87; X0,X1,Z0,Z1=-1584,1488,-848,688; RT=''
os.environ['OPENCV_LOG_LEVEL']='OFF'
SRC='stages/base.json'; D=json.load(open(SRC))
# ---- terrain
MX,MN=455000,5564000; M=np.full((3000,5000),np.nan,np.float32) # row 0 = north 5567000
for f in glob.glob(RT+'dgm1/*.tif'):
    e,n=map(int,re.search(r'32_(\d+)_(\d+)_1',f).groups()); e=e*1000-MX; r=5566-n; M[r*1000:r*1000+1000,e:e+1000]=cv2.imread(f,-1)
old=np.array(D['h'],np.float32).reshape(193,385)/100
def sample(A,x,z): # pixel centres at .5
    return cv2.remap(A,(E0+x-MX-.5).astype(np.float32),(5567000-(N0-z)-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
ok=~np.isnan(M); W=ok.astype(np.float32); A=np.where(ok,M,0); blur=lambda s:cv2.GaussianBlur(A,(0,0),s)/np.maximum(cv2.GaussianBlur(W,(0,0),s),1e-6)
gx,gz=np.meshgrid(np.arange(X0,X1+1,4.),np.arange(Z0,Z1+1,4.)); F=sample(blur(1.6),gx,gz); C=sample(blur(3.2),gx,gz); has=sample(W,gx,gz)>.02
o4=cv2.resize(old,None,fx=2,fy=2,interpolation=cv2.INTER_LINEAR)[:385,:769]; oi=cv2.remap(old,((gx-X0)/8).astype(np.float32),((gz-Z0)/8).astype(np.float32),cv2.INTER_LINEAR)
off=np.median((F-oi)[has]); print('nodes without DGM1',(~has).sum(),'offset old/new',off,'abs diff pct',np.percentile(abs(F-oi)[has],[50,90,99,100]))
# strips without data: old relief shifted to meet the new one
if (~has).any():
    d=np.where(has,F-oi,0).astype(np.float32); w=has.astype(np.float32)
    for r in range(has.shape[0]):
        k=np.where(has[r])[0]; m=np.where(~has[r])[0]
        for i in m: j=k[abs(k-i).argmin()]; F[r,i]=C[r,i]=oi[r,i]+(F[r,j]-oi[r,j])
# ---- buildings
L=lambda t: re.sub('{.*}','',t) if isinstance(t,str) else ''
def rings(s):
    R=[]
    for r in s.iter():
        if L(r.tag)=='LinearRing':
            v=[]
            for p in r.iter():
                if L(p.tag) in('posList','pos') and p.text: v+=list(map(float,p.text.split()))
            q=[(v[i]-E0,v[i+2],N0-v[i+1]) for i in range(0,len(v),3)]; R.append(q[:-1] if q[0]==q[-1] else q)
    return R
def parse(b,fn=None):
    d={'roof':[],'wall':[],'ground':[],'fn':fn}; subs=[]
    def walk(e):
        for c in e:
            k=L(c.tag)
            if k=='consistsOfBuildingPart': subs.extend(q for q in c if L(q.tag)=='BuildingPart')
            elif k in('RoofSurface','WallSurface','GroundSurface'): d[{'R':'roof','W':'wall','G':'ground'}[k[0]]]+=rings(c)
            elif k=='function' and c.text: d['fn']=c.text
            elif k=='roofType' and c.text: d['rt']=c.text
            else: walk(c)
    walk(b); return ([d] if d['roof'] else [])+[r for s in subs for r in parse(s,d['fn'])]
PK=RT+'lod2/parts.pkl'
if os.path.exists(PK): B=pickle.load(open(PK,'rb'))
else:
    B=[]
    for ev,b in etree.iterparse(RT+'lod2/Glashuetten-LoD2.gml',events=('end',),huge_tree=True,resolve_entities=False,no_network=True):
        if L(b.tag)=='cityObjectMember':
            for q in b:
                ps=parse(q)
                if ps: x,y,z=np.mean([p for d in ps for r in d['roof'] for p in r],axis=0)
                if ps and X0+12<x<X1-12 and Z0+12<z<Z1-12: B.append(ps)
            b.clear()
            while b.getprevious() is not None: del b.getparent()[0]
    pickle.dump(B,open(PK,'wb'))
fp=lambda d:unary_union([p.buffer(0) for p in (Polygon([(a[0],a[2]) for a in r]) for r in (d['ground'] or d['roof']) if len(r)>2)])
dop=np.vstack([np.hstack([cv2.imread(RT+f'dop/{i}_{j}.jpg') for i in range(4)]) for j in (0,1)])
lut=[np.clip((np.arange(256)/255)**g*k*255,0,255).astype(np.uint8) for g,k in ((1.02,.97),(.97,1.0),(.93,1.03))]; dop=cv2.merge([cv2.LUT(c,l) for c,l in zip(cv2.split(dop),lut)])
def colour(g):
    i=g.buffer(-.8); g=g if i.is_empty else i; a,b,c,d=g.bounds; x0,y0=int((a-X0)*2)-1,int((b-Z0)*2)-1; m=np.zeros((int((d-b)*2)+4,int((c-a)*2)+4),np.uint8)
    for q in getattr(g,'geoms',[g]): cv2.fillPoly(m,[np.array([(int((x-X0)*2)-x0,int((z-Z0)*2)-y0) for x,z in q.exterior.coords])],255)
    s=dop[max(0,y0):y0+m.shape[0],max(0,x0):x0+m.shape[1]]; m=m[:s.shape[0],:s.shape[1]]; p=s[m>0]; p=np.median(p,axis=0) if len(p) else (70,70,80); return '#%02x%02x%02x'%tuple(int(v) for v in p[::-1])
SKIP=[104,153,223,224,225,156,361,362,113,190]
def rect(b): c,s=math.cos(b[4]),math.sin(b[4]); return Polygon([(b[0]+u*b[2]/2*c+v*b[3]/2*s,b[1]-u*b[2]/2*s+v*b[3]/2*c) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))])
R=[rect(b) for b in D['b']]; FP=[unary_union([fp(d) for d in ps]) for ps in B]; keep=unary_union([R[i] for i in SKIP])
for i in SKIP: 
    for ps,g in zip(B,FP):
        a=g.intersection(R[i]).area
        if a>8: ys=[p[1] for d in ps for r in d['roof'] for p in r]; gy=min(p[1] for d in ps for r in d['wall'] for p in r); print('place',i,'fp',round(g.area),'overlap',round(a),'eave',round(min(ys)-gy,1),'ridge',round(max(ys)-gy,1),[d.get('rt') for d in ps],D['b'][i][:6])
use=[k for k,g in enumerate(FP) if g.area>6 and g.intersection(keep).area<.35*g.area]; U=unary_union([FP[k] for k in use])
bx=[i for i,r in enumerate(R) if i not in SKIP and r.intersection(U).area>.4*r.area]; print('buildings',len(B),'used',len(use),'rects',len(R),'replaced',len(bx),'left generic',len(R)-len(bx)-len(SKIP))
left=[i for i in range(len(R)) if i not in bx and i not in SKIP]; UA=unary_union(FP); print('left: touching LoD2',sum(R[i].intersection(UA).area>.05*R[i].area for i in left),'free',[(D['b'][i][:4],D['b'][i][7]) for i in left if R[i].intersection(UA).area<=.05*R[i].area and R[i].area>40][:40])
print('LoD2 not in b:',sum(1 for k in use if FP[k].intersection(unary_union([R[i] for i in STRtree(R).query(FP[k])] or [Point(0,0)])).area<.3*FP[k].area))
print('types of replaced',collections.Counter(D['b'][i][7] for i in bx),'church',[(i,D['b'][i]) for i in range(len(R)) if D['b'][i][7]==3])
cm=lambda v:int(round(v*100)); T=STRtree(R); out=[]; st=collections.Counter()
allp=[(k,j,fp(d)) for k in use for j,d in enumerate(B[k])]; PT=STRtree([a[2] for a in allp]); EH=[(lambda y:min(y)*.7+max(y)*.3)([p[1] for r in B[k][j]['roof'] for p in r]) for k,j,_ in allp]
for k in use:
    ps=B[k]; g=FP[k]; c=g.centroid; ox,oz=round(c.x,2),round(c.y,2); gy=min(p[1] for d in ps for r in d['wall']+d['ground']+d['roof'] for p in r); oy=round(gy,2)
    near=[i for i in T.query(g) if R[i].intersection(g).area>.3*min(R[i].area,g.area)]; near.sort(key=lambda i:-R[i].intersection(g).area)
    t=D['b'][near[0]][7] if near else (0 if g.area>45 else 1); fn=ps[0]['fn'] or ''
    if fn.startswith('51009'): t=5 # open canopy
    parts=[]
    for j,d in enumerate(ps):
        own=fp(d); W=[]
        for r in d['wall']:
            ys=[p[1] for p in r]; lo=min(ys)
            # base segment = extreme points along the wall direction
            P=np.array([(p[0],p[2]) for p in r]); dd=np.linalg.norm(P[:,None]-P[None],axis=2); a,b=np.unravel_index(dd.argmax(),dd.shape); a,b=P[a],P[b]; Ln=np.linalg.norm(b-a)
            if Ln<.05: continue
            u=(b-a)/Ln
            pts=[(float((q-a)@u),p[1]) for q,p in zip(P,r)]
            nx,nz=u[1],-u[0]; m=(a+b)/2
            if own.contains(Point(m[0]+nx*.06,m[1]+nz*.06)): nx,nz=-nx,-nz # outward normal
            # run left to right as seen from outside
            if nx*(-u[1])+nz*u[0]>0: pass
            if (u[0]*nz-u[1]*nx)<0: a,b=b,a; u=-u; pts=[(Ln-s,y) for s,y in pts]
            W.append([a,b,u,(nx,nz),lo,pts])
        # merge collinear neighbours with the same bottom, unless the roof line jumps between them
        def endtop(w,e): L_=np.linalg.norm(w[1]-w[0])*e; return max(y for s_,y in w[5] if abs(s_-L_)<.03)
        ch=True
        while ch:
            ch=False
            for i in range(len(W)):
                for q in range(len(W)):
                    if i==q: continue
                    A_,B_=W[i],W[q]
                    if np.linalg.norm(A_[1]-B_[0])<.03 and A_[2]@B_[2]>.9985 and abs(A_[4]-B_[4])<.05 and abs(endtop(A_,1)-endtop(B_,0))<.12:
                        La=np.linalg.norm(A_[1]-A_[0]); W[i]=[A_[0],B_[1],(B_[1]-A_[0])/np.linalg.norm(B_[1]-A_[0]),A_[3],A_[4],A_[5]+[(s+La,y) for s,y in B_[5]]]; W.pop(q); ch=True; break
                if ch: break
        ws=[]
        for a,b,u,n,lo,pts in W:
            Ln=np.linalg.norm(b-a); top={}; bot={}
            for s,y in pts: s=round(s,2); top[s]=max(top.get(s,-1e9),y); bot[s]=min(bot.get(s,1e9),y)
            mx=max(top); tp=[(s,y) for s,y in sorted(top.items()) if y>lo+.02 or s<.02 or s>mx-.02]
            # drop collinear points
            i=1
            while i<len(tp)-1:
                (s0,y0),(s1,y1),(s2,y2)=tp[i-1:i+2]
                if abs(y0+(y2-y0)*(s1-s0)/max(.01,s2-s0)-y1)<.04: tp.pop(i)
                else: i+=1
            if len(tp)<2: continue
            # how much of this wall is covered by a neighbour?
            cov=[]
            for f in(.2,.5,.8):
                q=a+(b-a)*f+np.array(n)*.35
                hs=[EH[z] for z in PT.query(Point(q)) if (allp[z][0],allp[z][1])!=(k,j) and allp[z][2].contains(Point(q))]; cov.append(max(hs) if hs else -1)
            cv_=sorted(cov)[1]; pk=max(y for s,y in tp); fl=(1 if cv_>pk-.8 else 0)|(4*max(0,cm(cv_-oy)) if cv_>0 else 0)|(2 if lo>gy+1.2 else 0); st['w%d'%(fl&3)+('c' if fl>3 else '')]+=1
            ws.append([cm(a[0]-ox),cm(a[1]-oz),cm(b[0]-ox),cm(b[1]-oz),cm(lo-oy),fl]+[v for s,y in tp for v in(cm(s),cm(y-oy))])
        rs=[[v for p in r for v in(cm(p[0]-ox),cm(p[1]-oy),cm(p[2]-oz))] for r in d['roof']]; st['roof']+=len(rs); parts.append([int(d.get('rt') or 0),ws,rs])
    out.append([ox,oy,oz,t,colour(g),round(g.area),parts,int(296 in near)])
print(st,'types',collections.Counter(b[3] for b in out))
print('church',[(b[:6],[p[0] for p in b[6]]) for b in out if b[3]==3])
# ---- fine tiles where people live
S=unary_union([Polygon(p).buffer(0) for p in D['sied']]); TX,TZ=16,8; fine=[]
P=[Point(b[0],b[2]) for b in out]
for j in range(TZ):
    for i in range(TX):
        q=box(X0+i*192,Z0+j*192,X0+i*192+192,Z0+j*192+192); n=sum(q.contains(p) for p in P)
        if n>=3 or q.intersection(S).area>.12*q.area: fine.append(j*TX+i)
print('fine tiles',len(fine)); fs=set(fine)
# coarse nodes: fine sampling inside the village, softer outside
H=np.where(cv2.GaussianBlur(np.kron(np.array([[1. if j*TX+i in fs else 0 for i in range(TX)] for j in range(TZ)],np.float32),np.ones((48,48),np.float32)),(0,0),3)[np.minimum(np.arange(385),383)][:,np.minimum(np.arange(769),767)]>.3,F,C)
h=np.round(H*100).astype(int); co=h[::2,::2]; hf=[]
def tri(i,j): # coarse surface at fine node (triangle split as in the game)
    a,b=j//2,i//2
    if j%2==0 and i%2==0: return co[a,b]
    if j%2==0: return (co[a,b]+co[a,b+1])/2
    if i%2==0: return (co[a,b]+co[a+1,b])/2
    return (co[a,b+1]+co[a+1,b])/2
for t in fine:
    j0,i0=t//TX*48,t%TX*48; v=[]
    nb=lambda di,dj:(0<=t%TX+di<TX and 0<=t//TX+dj<TZ and t+di+dj*TX in fs)
    for j in range(49):
        for i in range(49):
            if j%2==0 and i%2==0: continue
            edge=(i==0 and not nb(-1,0)) or (i==48 and not nb(1,0)) or (j==0 and not nb(0,-1)) or (j==48 and not nb(0,1))
            v.append(0 if edge else int(round(h[j0+j,i0+i]-tri(i0+i,j0+j))))
    hf.append(v)
hd=co.copy(); hd[:,1:]=np.diff(co,axis=1); hd[1:,0]=np.diff(co[:,0])
D['h']=hd.flatten().tolist(); D['hf']=[fine,hf]; D['B']=out; D['bx']=[-i-1 if any(b[3]==5 and FP[k].intersection(R[i]).area>.5*R[i].area for k,b in zip(use,out)) else i for i in bx]
json.dump(D,open('../../../game/data.json','w'),separators=(',',':')); print('MB',os.path.getsize('../../../game/data.json')/1e6,'h',co.min(),co.max(),'huhn',co[int((-605-Z0)/8),int((1166-X0)/8)])
