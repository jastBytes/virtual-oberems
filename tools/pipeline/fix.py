# Last step: corrects building heights that the laser scan could not get right (evidence: 20 cm orthophoto).
#  - sheds below tree crowns, measured at crown height  - new buildings missing in the older laser scan (panels lay on the ground)
import json,math,numpy as np,sys
from shapely.geometry import Polygon,Point,LineString
from shapely.ops import unary_union,split
from shapely.strtree import STRtree
SRC=sys.argv[1]; D=json.load(open(SRC)); B=D['B']; cm=lambda v:int(round(v*100))
LOW={83:(4.4,6),84:(4.8,4.8),105:(3,3),232:(2.5,3.6),322:(2.6,4),414:(2.6,2.6),467:(2.4,3.4),497:(2.3,3.2),559:(4.3,5.3),586:(3.2,4.8),20:(2.6,4.2),583:(2.8,4.2),661:(3,4.6),674:(6.4,6.4),987:(2.3,3.2),988:(2.3,3.2),996:(2.3,3.2),982:(2.8,2.8),983:(2.8,2.8),868:None,468:(3,4.4),867:(3,3.8),319:None}
changed=set()
for i,t in LOW.items():
    if not t: continue
    b=B[i]; ys=[v for p in b[6] for F in p[2] for v in F[1::3]]; e,r=min(ys),max(ys); E,Rr=cm(t[0]),cm(t[1]); f=lambda y:int(round(y*E/e if y<=e else E+(y-e)*(Rr-E)/max(1,r-e)))
    for p in b[6]:
        for w in p[1]:
            for k in range(7,len(w),2): w[k]=f(w[k])
            if w[4]>50: w[4]=f(w[4])
        for F in p[2]:
            for k in range(1,len(F),3): F[k]=f(F[k])
    changed.add(i)
# 901: main block sits higher than the first survey knew; 820, 759: garage and kiosk-sized shed
def lift(i,pi,y):
    p=B[i][6][pi]; old=p[2][0][1]
    for w in p[1]:
        for k in range(7,len(w),2):
            if abs(w[k]-old)<12: w[k]=cm(y)
    for F in p[2]:
        for k in range(1,len(F),3): F[k]=cm(y)
    for R in D['R'][i]:
        if R[0]==pi and len(R)>4: R[4][0][1]=y
    changed.add(i)
lift(901,1,5.2); lift(820,0,2.6); lift(759,0,2.3)
# 304: new house with a gable roof, ridge along the long side, panels on the southern half
b=B[304]; F=b[6][0][2][0]; P=Polygon([(F[k]/100,F[k+2]/100) for k in range(0,len(F),3)]).simplify(.05); P=Polygon(list(P.exterior.coords)[::1])
mr=list(P.minimum_rotated_rectangle.exterior.coords); e=max(((mr[k],mr[k+1]) for k in range(4)),key=lambda s:math.dist(*s)); u=np.array(e[1])-e[0]; u/=np.linalg.norm(u); u=u if u[0]>0 else -u; v=np.array([-u[1],u[0]]) # v points south (z grows southwards)
C=np.array([P.minimum_rotated_rectangle.centroid.x,P.minimum_rotated_rectangle.centroid.y]); half=max(abs((np.array(q)-C)@v) for q in P.exterior.coords); EV,RG=4.5,7.4; h=lambda x,z:RG-(RG-EV)*abs((np.array([x,z])-C)@v)/half
rl=LineString([C-u*40,C+u*40]); parts=[g for g in split(P,rl).geoms]; roofs=[[t for x,z in list(g.exterior.coords)[:-1] for t in (cm(x),cm(h(x,z)),cm(z))] for g in parts]; W=[]
co=list(P.exterior.coords); area=P.exterior.is_ccw
for a,c in zip(co,co[1:]):
    a,c=np.array(a),np.array(c); L=np.linalg.norm(c-a)
    if L<.05: continue
    d=(c-a)/L; n=np.array([-d[1],d[0]]) # game convention: normal = (-uz, ux)
    if P.contains(Point(*((a+c)/2+n*.05))): a,c=c,a; d=-d
    T=[(0,h(*a))]; q=LineString([a,c]).intersection(rl)
    if not q.is_empty and .1<math.dist((q.x,q.y),a)<L-.1: T.append((math.dist((q.x,q.y),a),RG))
    T.append((L,h(*c))); W.append([cm(a[0]),cm(a[1]),cm(c[0]),cm(c[1]),0,0]+[s for t in T for s in (cm(t[0]),cm(t[1]))])
b[6]=[[3100,W,roofs]]; south=max(range(len(parts)),key=lambda k:(np.array(parts[k].centroid.coords[0])-C)@v); g=roofs[south]; sl=math.atan2(RG-EV,half)
U=np.array([-u[0],0,-u[1]]); Vv=np.array([-v[0]*math.cos(sl),math.sin(sl),-v[1]*math.cos(sl)]); N=np.cross(Vv,U); N=N if N[1]>0 else -N; o=np.array([g[0],g[1],g[2]])/100; pts=[(np.array(g[k:k+3])/100-o) for k in range(0,len(g),3)]; us=[p@U for p in pts]; vs=[p@Vv for p in pts]
col=D['R'][304][0][2]; it=[['p',round(min(us)+.7,2),round(min(vs)+.5,2),round(max(us)-min(us)-1.9,2),round((max(vs)-min(vs))*.62,2)]]
D['R'][304]=[[0,south,col,it,[[round(float(t),4) for t in q] for q in (o,U,Vv,N)]],[0,1-south,col]]; changed.add(304)
for i in changed-{304,901}: D['R'][i]=[r[:3] for r in D['R'][i]]
# chimneys and roof windows only on real houses, never on garages, decks and terraces
drop=0
for i,b in enumerate(B):
    hs=[v for p in b[6] for F in p[2] for v in F[1::3]]
    for r in D['R'][i]:
        if len(r)<5: continue
        F=b[6][r[0]][2][r[1]]; low=min(F[1::3])<230; n=len(r[3]); r[3]=[q for q in r[3] if q[0]=='p' or not (low or (b[5]<45 and str(i) not in D['A']) or max(hs)<350)]; drop+=n-len(r[3])
        if not r[3]: del r[3:]
print('changed',len(changed),'roof items dropped',drop)
# neighbours: which walls are hidden or partly covered (as in lod2.py)
allp=[(k,j,unary_union([Polygon([(b[0]+F[t]/100,b[2]+F[t+2]/100) for t in range(0,len(F),3)]).buffer(0) for F in p[2]])) for k,b in enumerate(B) for j,p in enumerate(b[6])]; T=STRtree([a[2] for a in allp])
EH=[B[k][1]+(lambda y:min(y)*.7+max(y)*.3)([v/100 for F in B[k][6][j][2] for v in F[1::3]]) for k,j,_ in allp]; own=unary_union([a[2] for a in allp if a[0] in changed]).buffer(.6); m=0
for k,b in enumerate(B):
    if k not in changed and not any(allp[z][0]==k for z in T.query(own) if allp[z][2].intersects(own)): continue
    for j,p in enumerate(b[6]):
        for w in p[1]:
            a=np.array([b[0]+w[0]/100,b[2]+w[1]/100]); c=np.array([b[0]+w[2]/100,b[2]+w[3]/100]); d=(c-a)/max(.01,np.linalg.norm(c-a)); n=np.array([-d[1],d[0]]); cov=[]
            for f in (.2,.5,.8):
                q=Point(*(a+(c-a)*f+n*.35)); hs=[EH[z] for z in T.query(q) if allp[z][:2]!=(k,j) and allp[z][2].contains(q)]; cov.append(max(hs) if hs else -1)
            cv=sorted(cov)[1]; pk=b[1]+max(w[7::2])/100; fl=(1 if cv>pk-.8 else 0)|(4*max(0,cm(cv-b[1])) if cv>0 else 0)|(w[5]&2); m+=fl!=w[5]; w[5]=fl
print('wall flags changed',m); json.dump(D,open('../../../game/data.json','w'),separators=(',',':'))
