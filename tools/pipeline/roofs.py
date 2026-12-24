# Reads solar panels, roof windows and chimneys from the 20 cm true orthophoto, per LoD2 roof plane. Adds colour per plane.
import json,math,collections,sys,numpy as np,cv2,os
D=json.load(open('../../../game/data.json')); C={}
def tile(i,j):
    if (i,j) not in C:
        f=f'd20/{i}_{j}.jpg'; C[i,j]=cv2.imread(f) if os.path.exists(f) else np.zeros((1600,1600,3),np.uint8)
    return C[i,j]
def patch(x0,z0,x1,z1):
    a,b=int((x0+1584)//320),int((z0+848)//320); c,d=int((x1+1584)//320),int((z1+848)//320)
    M=np.vstack([np.hstack([tile(i,j) for i in range(a,c+1)]) for j in range(b,d+1)]); return M,a*320-1584,b*320-848
S=.1; dbg=[]; st=collections.Counter(); out=[]
for bi,b in enumerate(D['B']):
    ox,oy,oz,t,rc,area,parts=b[:7]; R=[]
    for pi,p in enumerate(parts):
        for ri,F in enumerate(p[2]):
            P=np.array(F,float).reshape(-1,3)/100; n=np.zeros(3)
            for a,c in zip(P,np.roll(P,-1,0)): n+=np.cross(a,c)
            if n[1]<0: n=-n
            L=np.linalg.norm(n); 
            if L<.5: R.append(None); continue
            n/=L; A=L/2
            if n[1]<.15: R.append(None); continue
            # plane axes: u level, v uphill
            u=np.array([n[2],0,-n[0]]) if n[1]<.995 else None
            if u is None:
                e=max(((P[(k+1)%len(P)]-P[k]) for k in range(len(P))),key=np.linalg.norm); u=np.array([e[0],0,e[2]])
            u/=np.linalg.norm(u); v=np.cross(n,u); 
            if v[1]<0: v=-v; u=-u
            o=P[0]; U=(P-o)@u; V=(P-o)@v; u0,v0=U.min(),V.min(); w,h=int((U.max()-u0)/S)+1,int((V.max()-v0)/S)+1
            if w<6 or h<6 or w>800 or h>400: R.append(None); continue
            gu,gv=np.meshgrid(np.arange(w)*S+u0+S/2,np.arange(h)*S+v0+S/2); X=ox+o[0]+gu*u[0]+gv*v[0]; Z=oz+o[2]+gu*u[2]+gv*v[2]
            M,mx,mz=patch(X.min()-1,Z.min()-1,X.max()+1,Z.max()+1); I=cv2.remap(M,((X-mx)*5-.5).astype(np.float32),((Z-mz)*5-.5).astype(np.float32),cv2.INTER_LINEAR)
            m=np.zeros((h,w),np.uint8); cv2.fillPoly(m,[np.stack([(U-u0)/S,(V-v0)/S],1).round().astype(int)],1); k=I[cv2.erode(m,np.ones((5,5),np.uint8))>0]
            if len(k)<20 or k.max()==0: R.append(None); continue
            med=np.median(k,axis=0); f=I.astype(np.float32); lum=f.mean(2); sat=f[:,:,0]-f[:,:,2]
            slope=math.degrees(math.acos(n[1])); it=[]; pv=np.zeros((h,w),np.uint8)
            south=v[2]<.05 or n[1]>.97; tree=((f[:,:,1]>f[:,:,2]+9)&(f[:,:,1]>f[:,:,0]-14)&(lum<125))[m>0].mean()
            if A>12 and t!=5 and tree<.35:
                # module grid: thin bright lines, vertical and horizontal, in the rectified plane
                g=cv2.GaussianBlur(lum,(0,0),1); loc=cv2.blur(lum,(13,13)); d=g-loc; lv=cv2.blur(d,(1,15)); lh=cv2.blur(d,(15,1)); E=cv2.blur(np.minimum(np.abs(lv),9)+np.minimum(np.abs(lh),9),(25,25)); other=np.median(k,axis=0)
                blue=((sat>18)&(f[:,:,0]>f[:,:,1]+3)&(lum>58)&(lum<215)); q=((E>5.5)&(cv2.blur(sat,(9,9))>12))|(blue&(sat>27)); q=q.astype(np.uint8)*m
                q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); q=cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((13,13),np.uint8)); nc,lb,ss,_=cv2.connectedComponentsWithStats(q)
                for c in range(1,nc):
                    x,y,ww,hh,a=ss[c]
                    if a*S*S<5 or a<.6*ww*hh or min(ww,hh)*S<1.4: continue
                    z=lb==c; rest=(m>0)&(cv2.dilate(z.astype(np.uint8),np.ones((7,7),np.uint8))==0); so=float(np.median(sat[rest])) if rest.sum()>60 else 99; si=float(np.median(sat[z])); e=float(np.median(E[z])); no=float(cv2.blur(np.abs(cv2.Laplacian(g,cv2.CV_32F)),(5,5))[z].mean()); sd=float(cv2.blur(lum,(15,15))[z].std()); lm=float(np.median(lum[z]))
                    good=(e>5.3 and si>12 and sd<17) or (south and si>29 and si-so>12 and sd<12 and lm>50)
                    dbg.append([bi,pi,ri,round(e,1),round(si),round(si-so),round(sd),round(lm),round(a*S*S),int(good),cv2.resize(I[max(0,y-12):y+hh+12,max(0,x-12):x+ww+12],(150,110)),int(south),(x,y,ww,hh,h,w,float(u0),float(v0))])
                    if good: it.append(['p',x,y,ww,hh]); pv[y:y+hh,x:x+ww]=1
            # small things: skylights and chimneys
            if A>18 and t in(0,3) and slope<65 and tree<.2:
                bg=cv2.medianBlur(cv2.resize(I,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),19); bg=cv2.resize(bg,(w,h)).astype(np.float32).mean(2); d=lum-bg; inn=cv2.erode(cv2.copyMakeBorder(m,1,1,1,1,cv2.BORDER_CONSTANT),np.ones((9,9),np.uint8))[1:-1,1:-1]*(1-cv2.dilate(pv,np.ones((5,5),np.uint8)))
                for sg in(1,-1):
                    q=((d*sg>17)).astype(np.uint8)*inn; q=cv2.morphologyEx(q,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); nc,lb,ss,ce=cv2.connectedComponentsWithStats(q)
                    for c in range(1,nc):
                        x,y,ww,hh,a=ss[c]; ar=a*S*S
                        if .22<ar<2.2 and max(ww,hh)*S<2.3 and max(ww,hh)<2.6*min(ww,hh) and a>.5*ww*hh:
                            top=(h-(y+hh/2))*S; con=float(np.abs(d[lb==c]).mean()); con>23 and it.append(['c' if top<1.6 else 's',x,y,ww,hh,con])
            cen=lambda q:(q[1]*S+u0,q[2]*S+v0,q[3]*S,q[4]*S)
            col=(np.median(k[lum[cv2.erode(m,np.ones((5,5),np.uint8))>0]>np.percentile(lum[m>0],35)],axis=0) if not pv.any() else np.median(I[(m>0)&(cv2.dilate(pv,np.ones((5,5),np.uint8))==0)],axis=0) if ((m>0)&(cv2.dilate(pv,np.ones((5,5),np.uint8))==0)).sum()>30 else np.array((80,75,70)))
            R.append([pi,ri,'#%02x%02x%02x'%tuple(int(a) for a in col[::-1]),[[q[0]]+[round(a,2) for a in cen(q)]+[round(float(a),1) for a in q[5:6]] for q in it],[[round(float(a),3) for a in o],[round(float(a),4) for a in u],[round(float(a),4) for a in v],[round(float(a),4) for a in n]],round(float(A),1)])
    out.append([r for r in R if r])

dbg.sort(key=lambda d:(-d[9],-d[3])); T=[]
for i,d in enumerate(dbg):
    c=np.zeros((140,150,3),np.uint8); c[:110]=d[10][::-1]; cv2.putText(c,f'{i} {"P" if d[9] else "-"} e{d[3]} s{d[4]}/{d[5]}',(2,122),0,.36,(0,255,0) if d[9] else (120,120,255),1); cv2.putText(c,f'sd{d[6]} l{d[7]} A{d[8]} {"S" if d[11] else "N"}',(2,136),0,.36,(255,255,255),1); T.append(c)
print(len(T),sum(d[9] for d in dbg)); n=11
while len(T)%n: T.append(np.zeros((140,150,3),np.uint8))
for k in range(0,len(T),n*11): cv2.imwrite(f'preview/c{k//(n*11)}.png',np.vstack([np.hstack(T[i:i+n]) for i in range(k,min(len(T),k+n*11),n)]))
# solar fields confirmed by eye on the contact sheets; optional box = share of the crop actually covered (x0,x1,top,bottom)
OK={i:None for i in [0,1,2,3,5,6,7,11,15,18,19,23,24,28,30,31,36,42,45,55,58,59,66,82,88,94,95,105,111,118,126,134,139,140,141,142,146,147,152,155,156,157,161,165,170,172,174,183,264]}
OK.update({56:(0,.55,.4,.72),60:(.2,.85,.42,.85),64:(.45,1,.6,.92),70:(.27,.85,.38,.78),108:(.17,.78,.25,.85),149:(.15,.5,.45,.9),160:(.1,.58,.15,.62)})
PV=collections.defaultdict(list)
for i,c in OK.items():
    d=dbg[i]; x,y,ww,hh,h,w,u0,v0=d[12]
    if c: X,Y=max(0,x-12),max(0,y-12); CW,CH=min(w,x+ww+12)-X,min(h,y+hh+12)-Y; x,ww=X+c[0]*CW,(c[1]-c[0])*CW; y,hh=Y+(1-c[3])*CH,(c[3]-c[2])*CH
    PV[tuple(d[:3])].append(['p']+[round(a,2) for a in (x*S+u0,y*S+v0,ww*S,hh*S)])
for bi,R in enumerate(out):
    ch=[]
    for r in R:
        sk=sorted((q for q in r[3] if q[0]=='s'),key=lambda q:-q[5])[:3]; ch+=[(q[5],r,q) for q in r[3] if q[0]=='c']; pv=PV.get((bi,r[0],r[1]),[])
        r[3]=pv+[q[:5] for q in sk if not any(a[1]-.3<q[1]<a[1]+a[3]+.3 and a[2]-.3<q[2]<a[2]+a[4]+.3 for a in pv)]
    ch.sort(key=lambda c:-c[0]); used=[]
    for _,r,q in ch:
        o,u,v=[np.array(a) for a in r[4][:3]]; w=o+u*(q[1]+q[3]/2)+v*(q[2]+q[4]/2)
        if len(used)<2 and all(np.linalg.norm(w-a)>2 for a in used): used.append(w); r[3].append(q[:5])
    for r in R:
        for q in r[3]: st[q[0]]+=1
print(st); json.dump(out,open('roofs.json','w'))
# overlay
def show(x,z,w,fn):
    M,mx,mz=patch(x-w/2,z-w/2,x+w/2,z+w/2); u,v=int((x-w/2-mx)*5),int((z-w/2-mz)*5); I=cv2.resize(M[v:v+w*5,u:u+w*5],None,fx=800/(w*5),fy=800/(w*5),interpolation=cv2.INTER_CUBIC); k=800/w
    for b,r in zip(D['B'],out):
        if abs(b[0]-x)>w or abs(b[2]-z)>w: continue
        for q in r:
            o,a,c,_=[np.array(s) for s in q[4]]
            for it in q[3]:
                T=[o+a*(it[1]+i*it[3])+c*(it[2]+j*it[4]) for i,j in((0,0),(1,0),(1,1),(0,1))]; cv2.polylines(I,[np.array([[(b[0]+p[0]-x+w/2)*k,(b[2]+p[2]-z+w/2)*k] for p in T]).astype(int)],True,{'p':(0,255,255),'c':(0,0,255),'s':(0,255,0)}[it[0]],2)
    return I
cv2.imwrite('preview/z.png',np.vstack([np.hstack([show(-100,10,80,0),show(80,-450,80,0)]),np.hstack([show(150,-60,80,0),show(-20,-260,80,0)])]))
