# Houses compared with the surface model: heights, roof forms, dormers, roof colours, solar panels, missing sheds, two new houses, houses that are gone, from stages/houses.json.gz -> data.json.
# Run once in tools/pipeline/work, after fix.py and before stream.py. The colour of the two new houses at (305,572) and (291,567) is invented
import gzip,json,math,numpy as np
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
G='../../../game/data.json'; D=json.load(open(G)); E=json.load(gzip.open('../stages/houses.json.gz')); B,R=D['B'],D['R']; assert next(q['Y'] for q in E['missing'] if 'Y' in q) not in D['Y'],'already done'; cm=lambda v:int(round(v*100)); r4=lambda v:[round(float(a),4) for a in v]
arr=lambda F:np.array(F,float).reshape(-1,3)/100
def normal(P):
    n=np.zeros(3)
    for a,c in zip(P,np.roll(P,-1,0)): n+=np.cross(a-P[0],c-P[0])
    n=n if n[1]>0 else -n; return n/max(1e-9,np.linalg.norm(n))
def axes(P):   # as in roofs.py: u level, v uphill, item corner = o+u*a+v*b
    n=normal(P)
    if n[1]<.995: u=np.array([n[2],0,-n[0]])
    else: e=max((P[(k+1)%len(P)]-P[k] for k in range(len(P))),key=np.linalg.norm); u=np.array([e[0],0,e[2]])
    u/=np.linalg.norm(u); v=np.cross(n,u)
    if v[1]<0: v,u=-v,-u
    return P[0],u,v
def flat(parts): return [(pi,ri,arr(F)) for pi,p in enumerate(parts) for ri,F in enumerate(p[2])]
def move(i,new,reset=False):   # new geometry of a house: roof colours, panels, windows and chimneys go to the plane that now lies at their place
    old=flat(B[i][6]); nw=flat(new); po=[(k,Polygon(P[:,[0,2]]).buffer(0)) for k,(_,_,P) in enumerate(old)]; out=[]
    for pi,ri,P in nw:
        c=Polygon(P[:,[0,2]]).representative_point(); k=min(po,key=lambda q:q[1].distance(c))[0]; q=next((q for q in R[i] if q[:2]==list(old[k][:2])),None); out.append([pi,ri,B[i][4] if reset or not q else q[2]])
    if not reset:
        for q in R[i]:
            if len(q)<5 or not q[3]: continue
            o,u,v=[np.array(a,float) for a in q[4][:3]]
            for t,a,b,w,d in q[3]:
                m=o+u*(a+w/2)+v*(b+d/2); pt=Point(m[0],m[2]); hit=[(-P[:,1].mean(),k) for k,(_,_,P) in enumerate(nw) if Polygon(P[:,[0,2]]).buffer(.05).contains(pt)]
                if not hit: continue
                k=min(hit)[1]; P=nw[k][2]; o2,u2,v2=axes(P)
                if u2@u<0 and abs(u2@u)>.7 and normal(P)[1]>.995: u2,v2=-u2,-v2
                n=normal(P); m[1]=P[0,1]-((m[0]-P[0,0])*n[0]+(m[2]-P[0,2])*n[2])/n[1]; e=out[k]
                if len(e)<4: e+=[[],[r4(o2),r4(u2),r4(v2)]]
                o3,u3,v3=[np.array(a) for a in e[4]]; W,H=(d,w) if abs(u3@u)<.5 else (w,d); e[3].append([t,round(float((m-o3)@u3-W/2),2),round(float((m-o3)@v3-H/2),2),W,H])
    R[i]=out; B[i][6]=new
for q in E['roofcolor']:
    B[q['i']][4]=q['col']
    if q['i']==936:
        for r in R[936]: r[2]=q['col']
for q in E['panels']:
    L=R[q['i']]; e=next((r for r in L if r[:2]==[q['part'],q['plane']]),None)
    if e is None: e=[q['part'],q['plane'],B[q['i']][4]]; L.append(e)
    if len(e)<5: del e[3:]; e+=[[],q['axes']]
    e[3].append(q['item'])
ch=set(); upper=set()
for q in E['height']:
    new=[p for p in B[q['i']][6]]; new[q['part']]=q['fix']; move(q['i'],new); ch.add(q['i'])
for q in E['shape']:
    i=q['i']
    if 'B' in q: B[i][:6]=q['B'][:6]
    move(i,q['fix'],q.get('reset')); ch.add(i); upper|={(i,k) for k in q.get('upper') or []}
for q in E['missing']:
    if q.get('Y'): D['Y'].append(q['Y'])
    elif q.get('B'): B.append(q['B']); R.append(q['R']); ch.add(len(B)-1)
for q in E['gone']:
    if q['i'] not in D['gone']: D['gone'].append(q['i'])
D['gone'].sort()
rect=lambda b:Polygon([(b[0]+a*b[2]/2*math.cos(b[4])+c*b[3]/2*math.sin(b[4]),b[1]-a*b[2]/2*math.sin(b[4])+c*b[3]/2*math.cos(b[4])) for a,c in((-1,-1),(1,-1),(1,1),(-1,1))])
GF=unary_union([Polygon([(B[k][0]+F[t]/100,B[k][2]+F[t+2]/100) for t in range(0,len(F),3)]).buffer(0) for k in D['gone'] for p in B[k][6] for F in p[2]])
for t,i in enumerate(D['bx']):   # simple rectangles of houses that are gone are no obstacle any more (as in objects.py)
    if i>=0 and rect(D['b'][i]).intersection(GF).area>.5*D['b'][i][2]*D['b'][i][3]: D['bx'][t]=-i-1; print('outline',i,'gone')
# hidden walls (block at the end of fix.py); the walls of dormers ("upper") neither hide nor are hidden
allp=[(k,j,unary_union([Polygon([(b[0]+F[t]/100,b[2]+F[t+2]/100) for t in range(0,len(F),3)]).buffer(0) for F in p[2]])) for k,b in enumerate(B) for j,p in enumerate(b[6]) if (k,j) not in upper and k not in D['gone']]; T=STRtree([a[2] for a in allp])
EH=[B[k][1]+(lambda y:min(y)*.7+max(y)*.3)([v/100 for F in B[k][6][j][2] for v in F[1::3]]) for k,j,_ in allp]; own=unary_union([Polygon([(B[k][0]+F[t]/100,B[k][2]+F[t+2]/100) for t in range(0,len(F),3)]).buffer(0) for k in ch|{q['i'] for q in E['gone']} for p in B[k][6] for F in p[2]]).buffer(.6); m=0; near={allp[z][0] for z in T.query(own) if allp[z][2].intersects(own)}
for k in near|ch:
    b=B[k]
    for j,p in enumerate(b[6]):
        if (k,j) in upper: continue
        for w in p[1]:
            a=np.array([b[0]+w[0]/100,b[2]+w[1]/100]); c=np.array([b[0]+w[2]/100,b[2]+w[3]/100]); d=(c-a)/max(.01,np.linalg.norm(c-a)); n=np.array([-d[1],d[0]]); cov=[]
            for f in (.2,.5,.8):
                q=Point(*(a+(c-a)*f+n*.35)); hs=[EH[z] for z in T.query(q) if allp[z][:2]!=(k,j) and allp[z][2].contains(q)]; cov.append(max(hs) if hs else -1)
            cv=sorted(cov)[1]; pk=b[1]+max(w[7::2])/100; fl=(1 if cv>pk-.8 else 0)|(4*max(0,cm(cv-b[1])) if cv>0 else 0)|(w[5]&2); m+=fl!=w[5]; w[5]=fl
for q in R[917]: # what stands on this low roof in the slope is no chimney, it would end at the ground behind it
    if q[0]==3 and len(q)>4: q[3]=[s for s in q[3] if s[0]!='c']
print('houses changed',len(ch),'wall flags changed',m,'B',len(B),'Y',len(D['Y']),'gone',D['gone']); json.dump(D,open(G,'w'),separators=(',',':'),ensure_ascii=False)
