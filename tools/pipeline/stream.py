# Streams and finer ground from the terrain model -> data.json: w (open water), wp (ends of pipes), hs (1 m ground in the cells that need it)
# Run in tools/pipeline (work or not) after roads.py: python3 stream.py [data.json]. Reads only h, hf, r, B, sied and never its own keys, so it can be repeated at any time
import json,sys,heapq,numpy as np,cv2
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
from survey import at,DGM
P=sys.argv[1] if len(sys.argv)>1 else __file__.replace('tools/pipeline/stream.py','game/data.json'); D=json.load(open(P)); X0,Z0,NX,NZ=-1584,-1424,768,768
# Rough courses, downstream: OpenStreetMap (Emsbach, Dattenbach, brook from the north), basemap.de and ALKIS water areas for the others. A None starts a pipe, the next point is its end (OSM tunnels; the one at the farm track south of the village shows in the heights)
EMS=[(1463,1629),(1459,1617),(1450,1605),(1437,1594),(1421,1590),(1407,1580),(1398,1567),(1390,1550),(1383,1530),(1377,1510),(1372,1492),(1372,1478),(1370,1460),(1370,1445),(1366,1428),(1356,1415),(1345,1403),(1330,1395),(1316,1382),(1309,1372),(1307,1360),(1300,1350),(1291,1338),(1281,1322),(1272,1312),(1266,1296),(1263,1282),(1256,1262),(1247,1251),(1238,1247),(1218,1245),(1203,1238),(1200,1222),(1199,1208),(1190,1197),(1183,1187),(1170,1180),(1158,1168),(1143,1162),(1120,1155),(1103,1149),(1090,1138),(1079,1127),(1062,1116),(1045,1106),(1033,1105),(987,1091),(972,1052),(959,1029),(953,1016),(940,1006),(935,993),(919,972),(897,971),(857,935),(837,911),(778,892),(765,886),(692,853),(677,823),(670,809),(690,788),(674,761),(676,750),(613,697),(591,674),(591,666),(583,661),(580,645),(566,634),(568,621),(551,608),(531,601),(527,590),(505,588),(457,553),(431,533),(399,493),(356,422),(337,402),None,(329,391),(327,379),(305,362),(291,361),(277,351),(278,343),(252,313),(236,316),(208,303),(192,270),(182,250),(166,243),(152,238),(144.5,237.5),None,(141.5,226),(133,218),(122,206),(117,198),(125,179),(126,168),(124,159),(114,150),(107,144),(91,129),(74,119),(56,109),(46,104),(24,103),None,(2,64),(-5,63),(-19,61),(-28,59),(-38,52),(-42,46),None,(-75.1,-13.4),(-76,-15),(-82,-27),None,(-91,-45),(-116,-96),(-128,-126),(-192,-203),(-206,-218),(-236,-300),(-360,-423),(-381,-443),(-400,-454),(-429,-471),(-442,-478),(-470,-510),(-481,-520),(-492,-529),(-511,-529),(-528,-535),(-551,-543),(-566,-544),(-584,-552),(-605,-586),(-633,-602),(-743,-585),(-761,-590),(-787,-606),(-799,-615),(-813,-613),(-824,-619),(-832,-644),(-837,-661),(-848,-669),(-847,-676),(-844,-681),(-845,-685),(-847,-687),(-850,-684),(-861,-690),(-871,-701),(-872,-706),(-867,-715),(-880,-728),(-892,-725),(-897,-724),(-917,-714),(-944,-732),(-1022,-801),(-1024,-812),(-1024,-830),(-1017,-837),(-1015,-844),(-1018,-847),(-1021,-854),(-1017,-859),(-1021,-863),(-1017,-875),(-1025,-884),(-1023,-895),(-1044,-912),(-1032,-917),(-1041,-926),(-1037,-932),(-1025,-962),(-1039,-973),(-1049,-988),(-1047,-1007),None,(-1046,-1017),(-1045,-1031),(-1063,-1055),(-1055,-1076),(-1063,-1146),(-1064,-1156),(-1039,-1225),(-1069,-1261),(-1094,-1276),(-1135,-1328),(-1139,-1350),(-1156,-1356),(-1174,-1374),(-1188,-1380),(-1199,-1394),(-1194,-1420)]
DAT=[(-741,600),(-833,534),None,(-842,527),(-867,511),(-872,505),(-876,496),(-879,486),(-879,477),(-876,460),(-877,451),(-880,444),(-915,404),(-944,392),(-973,372),(-1019,366),(-1089,382),(-1137,386),(-1186,377),(-1238,360),(-1260,346),(-1285,331),(-1367,247),None,(-1374,241),(-1417,204),(-1430,195),(-1538,139),(-1552,134),(-1630,120)]
SIDE=[[(-386,-833),(-397,-817),(-412,-795),(-429,-771),(-436,-758),(-450,-739),(-464,-720),(-475,-702),(-479,-682),(-487,-655),(-492,-631),(-500,-600),(-504,-575),(-516,-560),(-530,-540)],[(-30.7,-490.8),(-110,-448),(-131.5,-439.4),(-186,-404.5)],[(-1209.5,-700.7),(-1185.6,-721.3),(-1155.3,-778.1),(-1123.7,-811.4),(-1068,-846),None,(-1049,-859),(-1026,-873)],
    [(-444,-1351),(-509,-1286),(-572,-1240),(-630,-1180),(-669,-1173),None,(-694,-1179),(-769,-1193),None,(-786,-1210),(-820,-1245),(-849,-1244),(-907,-1280),(-934,-1269),(-959,-1277),(-1006,-1280),None,(-1020,-1281),(-1080,-1282),(-1094,-1276)]]
KRO=[(-736,1131),(-760,1132),(-779,1134),(-790,1145),(-797,1155),(-820,1162),(-850,1170),(-930,1178),(-1008,1187),(-1040,1198),(-1110,1205),(-1190,1214),(-1220,1228),(-1260,1258),(-1300,1283),(-1340,1303),(-1370,1302),(-1400,1290),(-1435,1279),(-1480,1282),(-1530,1289),(-1565,1280),(-1589,1255)]
RUN=[(-833,1603),(-842,1580),(-855,1555),(-866,1533),(-870,1523),(-855,1517),(-840,1506),(-826,1498),(-827,1480),(-829,1462),(-833,1445),(-840,1428),(-850,1416),(-857,1403),(-862,1390),(-872,1375),(-885,1348),(-892,1335),(-905,1300),(-925,1275),(-940,1255),(-955,1240),(-985,1205),(-1008,1187)]
WEIL=[(1338,-890),(1304,-954),(1294,-999),None,(1303,-1035),(1332,-1076),(1343,-1109),(1355,-1127),(1358,-1131),(1358,-1158),(1367,-1177),(1366,-1205),(1373,-1210),(1372,-1230),(1378,-1241),(1376,-1254),(1386,-1267),(1385,-1283),(1399,-1319),(1410,-1362),(1430,-1399),(1439,-1414)]

# what is left of the Limes in the ground, seen in the terrain model: the wall beside the track, mounds of the watch posts 3/43 and 3/43a, the ditch and wall at the latter, the glass furnaces. Line and distance to it
RELIC=[([(150,1649),(190,1640),(235,1628),(270,1620),(318,1608)],6),([(1200,1494),(1201,1494)],8),([(1352,1462),(1353,1462)],12),([(1190,1473),(1270,1460),(1340,1450),(1358,1446)],6),([(1413,1530),(1421,1540)],13)]

# the drawn ground without refinement, as in world.js
co=np.array(D['h']).reshape(NZ//2+1,NX//2+1); co[:,0]=np.cumsum(co[:,0]); co=np.cumsum(co,axis=1)/100
G=np.zeros((NZ+1,NX+1)); G[::2,::2]=co; G[::2,1::2]=(co[:,1:]+co[:,:-1])/2; G[1::2,::2]=(co[1:]+co[:-1])/2; G[1::2,1::2]=(co[:-1,1:]+co[1:,:-1])/2
S=set(D['hf'][0]); own=lambda t,i,j:(i<48 or t%16==15 or t+1 not in S) and (j<48 or t>>4==15 or t+16 not in S)
for t,V in zip(*D['hf']):
    V=iter(V)
    for j in range(49):
        for i in range(49):
            if (i|j)&1:
                v=next(V)
                if own(t,i,j): G[(t>>4)*48+j,t%16*48+i]+=v/100
def tri(x,z):
    u,v=(x-X0)/4,(z-Z0)/4; i=np.minimum(u.astype(int),NX-1); j=np.minimum(v.astype(int),NZ-1); f,g=u-i,v-j; a,b,c,d=G[j,i],G[j,i+1],G[j+1,i],G[j+1,i+1]
    return np.where(f+g<1,a+f*(b-a)+g*(c-a),d+(1-f)*(c-d)+(1-g)*(b-d))
roads=[(LineString(r['p']),r['w']/2,r['k']) for r in D['r'] if len(r['p'])>1]
foot=[Polygon([(b[0]+q[k]/100,b[2]+q[k+1]/100) for q in o[1] for k in(0,2)]).convex_hull for b in D['B'] for o in b[6] if len(o[1])>1]; HT=STRtree(foot)

# ---- course: cheapest way through the 1 m heights, low ground costs nothing
def course(W,wide=6):
    L=LineString(W); a,b,c,d=L.bounds; x0,z0=np.floor(a-wide-6),np.floor(b-wide-6); s=.5; xs=np.arange(x0,c+wide+6,s); zs=np.arange(z0,d+wide+6,s); A=at(DGM,*np.meshgrid(xs,zs)).astype(np.float32)
    M=np.zeros(A.shape,np.uint8); px=lambda p:(int(round((p[0]-x0)/s)),int(round((p[1]-z0)/s))); cv2.polylines(M,[np.int32([px(p) for p in W])],False,1,int(wide*4)); A+=(M==0)*50
    lo=cv2.erode(A,np.ones((17,17))); C=.12+np.minimum(A-lo,1.5)*1.2; C[M==0]=50
    s0,e=px(W[0])[::-1],px(W[-1])[::-1]; best={s0:0}; prev={}; q=[(0,s0)]
    while q:
        g,n=heapq.heappop(q)
        if n==e: break
        if g>best[n]: continue
        for dj in(-1,0,1):
            for di in(-1,0,1):
                m=(n[0]+dj,n[1]+di)
                if m==n or not(0<=m[0]<A.shape[0] and 0<=m[1]<A.shape[1]): continue
                f=g+(C[n]+C[m])/2*np.hypot(dj,di)
                if f<best.get(m,1e9): best[m]=f; prev[m]=n; heapq.heappush(q,(f,m))
    o=[e]
    while o[-1]!=s0: o.append(prev[o[-1]])
    Q=np.array([(x0+i*s,z0+j*s) for j,i in o[::-1]]); n=7; k=np.exp(-.5*(np.arange(-n,n+1)/2.5)**2); k/=k.sum(); Q=np.vstack([[Q[0]]*n,Q,[Q[-1]]*n]); Q=np.column_stack([np.convolve(Q[:,i],k,'valid') for i in(0,1)]); Q[0],Q[-1]=W[0],W[-1]; return Q
def fall(y,w): # nearest series that never rises downstream (pooling)
    B=[]
    for a,b in zip(y,w):
        B.append([a*b,b,1])
        while len(B)>1 and B[-2][0]/B[-2][1]<B[-1][0]/B[-1][1]: c=B.pop(); B[-1]=[B[-1][i]+c[i] for i in range(3)]
    return np.concatenate([[v/w]*n for v,w,n in B])
# half = largest half width of the water; less than 0.7 m cannot be shown in ground with a node every metre
OPEN=[]; PIPE=[]; stat=[]
def stream(name,W,half,minhalf=.7):
    T=[[]]
    for p in W:
        if p is None: T.append([])
        else: T[-1].append(p)
    pts=[]
    for k,t in enumerate(T):
        Q=LineString(course(t)); n=max(1,round(Q.length)); pts+=[(Q.interpolate(i/n,normalized=True).coords[0],k) for i in range(n+1)]
    xy=np.array([p for p,_ in pts]); sec=np.array([k for _,k in pts]); nx=np.gradient(xy[:,0]); nz=np.gradient(xy[:,1]); l=np.hypot(nx,nz); nx,nz=-nz/l,nx/l
    cut=np.array([any(L.distance(Point(p))<w+(.2 if k=='p' else .95) for L,w,k in roads) for p in xy]) # under roads and tracks it runs in a pipe
    o=np.arange(-6,6.01,.5); A=np.array([at(DGM,xy[:,0]+nx*q,xy[:,1]+nz*q) for q in o]).T; m=len(o)//2; bed=A[:,m-2:m+3].min(1)
    for _ in range(4): c=cut|np.r_[False,sec[1:]!=sec[:-1]]|np.r_[sec[1:]!=sec[:-1],False]; cut|=(bed-fall(bed,np.where(cut,.02,1.))>.35)&(np.convolve(c,[1,1,1],'same')>0) # the dam above a pipe is part of it
    y=fall(bed,np.where(cut,.02,1.)); k=np.ones(9)/9; y=np.where(cut,y,np.convolve(np.pad(y,4,mode='edge'),k,'valid')); y=np.minimum.accumulate(y)
    if name in('brook','creek','gully','runlet'): # it meets the other one at the same height
        t=min((np.hypot(q[0]-xy[-1,0],q[1]-xy[-1,1]),q[2]) for p in OPEN for q in p)[1]+.02; y[-12:]=np.minimum(y[-12:],np.linspace(y[-12],t,12))
    bank=np.minimum(A[:,:m-3].max(1),A[:,m+4:].max(1)); deep=np.median(bank[~cut]-y[~cut]); wid=((A<y[:,None]+.12)[:,m-4:m+5]).sum(1)*.5; wid=np.convolve(np.pad(np.minimum(wid/2,half),7,mode='edge'),np.ones(15)/15,'valid'); side=np.array([min(L.distance(Point(p))-w for L,w,k in roads if k!='p') for p in xy]); hw=np.maximum(np.clip(wid,minhalf,half).clip(max=side-.15),minhalf)
    stat.append((name,len(xy),'m, in pipes',int(cut.sum()),'fall %.1f'%(y[0]-y[-1]),'banks above water: median %.2f, 90%% %.2f'%(deep,np.percentile(bank[~cut]-y[~cut],90)),'water width %.1f'%(2*np.median(hw)),'worst bed over water %.2f'%(bed-y)[~cut].max()))
    i=0
    while i<len(xy):
        if cut[i]: i+=1; continue
        j=i
        while j+1<len(xy) and not cut[j+1] and sec[j+1]==sec[i]: j+=1
        if j-i>=5:
            keep=sorted({i,j}|{i+q for q in range(0,j-i+1,2)}); OPEN.append([[round(float(xy[q,0]),1),round(float(xy[q,1]),1),round(float(y[q]),2),round(float(hw[q]),2)] for q in keep])
            for e,g in((i,1),(j,-1)):
                if 0<e<len(xy)-1 or e==0 and name in('Emsbach','Dattenbach','brook','ditch','Weil','runlet'): d=xy[e+g*3]-xy[e]; PIPE.append([round(float(xy[e,0]),1),round(float(xy[e,1]),1),round(float(y[e]),2),round(float(np.arctan2(*d)),2)]) # looks along the open water
        i=j+1
stream('Emsbach',EMS,1.1); stream('Dattenbach',DAT,.9); stream('brook',SIDE[0],.75); stream('ditch',SIDE[1],.7); stream('gully',SIDE[2],.75); stream('creek',SIDE[3],.75); stream('Weil',WEIL,1.1); stream('Kröftelbach',KRO,.9); stream('runlet',RUN,.75)

for p in OPEN: # beyond the map the course from the maps, the game lays it on its own ground there
    for e,t in(((-1194,-1420),[(-1193,-1424),(-1211,-1459)]),((1439,-1414),[(1440.3,-1416.3),(1440.8,-1424),(1461,-1461),(1479,-1478)]),((-1630,120),[(-1765,100),(-1909,74),(-1999,23)]),((-1589,1255),[(-1648,1256)])):
        if tuple(p[-1][:2])==e: p+=[[*q,p[-1][2],p[-1][3]] for q in t]

# ---- 1 m ground: difference to the drawn ground, nothing at house walls and under streets, both are placed on that ground
x,z=np.meshgrid(np.arange(X0,X0+4*NX+1.),np.arange(Z0,Z0+4*NZ+1.)); E=at(DGM,x,z)-tri(x,z)
def far(shapes,w=None,fill=False): # distance to shapes in metres
    M=np.ones(E.shape,np.uint8)
    for k,p in enumerate(shapes):
        q=np.int32([((a[0]-X0)*16,(a[1]-Z0)*16) for a in p])
        if fill: cv2.fillPoly(M,[q],0,8,4)
        else: cv2.polylines(M,[q],False,0,max(1,round(w[k])) if w else 1,8,4)
    return cv2.distanceTransform(M,cv2.DIST_L2,5)
rect=lambda b:[(b[0]+a*b[2]/2*np.cos(b[4])+c*b[3]/2*np.sin(b[4]),b[1]-a*b[2]/2*np.sin(b[4])+c*b[3]/2*np.cos(b[4])) for a,c in((-1,-1),(1,-1),(1,1),(-1,1))]; gone={i for i in D['bx'] if i>=0}
house=far([f.exterior.coords for f in foot]+[rect(b) for i,b in enumerate(D['b']) if i not in gone],fill=True); big=[r for r in D['r'] if r['k']!='p']; road=far([r['p'] for r in big],[r['w'] for r in big]); vill=far(D['sied'],fill=True)<1
E*=np.clip((house-1)/1.5,0,1)*np.clip((road-np.where(vill,1.8,.9))/1.5,0,1); water=far([p for p in OPEN]); track=far([r['p'] for r in D['r']])
def cells(M): return np.maximum.reduceat(np.maximum.reduceat(M[:-1,:-1],np.arange(0,4*NZ,4),0),np.arange(0,4*NX,4),1) # one value for each 4 m cell
relic=np.minimum.reduce([far([p])-r for p,r in RELIC]) # wall and mounds of the Limes, the furnaces
A=abs(E); V=cells(np.where(vill,A,0)); W=cells(np.where(track<7,A,0)); L=[(cells(-water)>-3.2)|(cells(np.where(water<14,A,0))>.25)|(cells(-relic)>-1),V>.5,W>.8]; had=np.zeros((NZ,NX),bool); had[0]=had[-1]=1; had[:,0]=had[:,-1]=1; hs=[]
# per group (stream, village, ways): the 4 m cells as gaps between their numbers, and one character per square metre: signed root of the height in cm, times 1.9 (rocks 1.5), + 79
# rocks near those that OpenStreetMap or basemap.de know (Beilstein, Kleiner and Grosser Zacken and some without a name): where the ground is steeper than a slope of earth can be, away from streets, houses and water. The game puts rock over these cells
ROCK=[(962,324),(1087,55),(1265,310),(1190,385),(1190,425),(1250,365),(1130,768),(1155,750),(1370,795),(1330,815),(1300,840),(1258,865)]
G1=at(DGM,x,z).astype(np.float32); sl=np.hypot(cv2.Sobel(G1,-1,1,0),cv2.Sobel(G1,-1,0,1))/8; ST=((sl>1.15)&(track>5)&(house>12)&(water>12)&~vill).astype(np.uint8); n,lab,st,ce=cv2.connectedComponentsWithStats(cv2.dilate(ST,np.ones((7,7),np.uint8))); ok=np.zeros(n,bool)
for i in range(1,n):
    if (m:=ST[lab==i].sum())>=25 and min(np.hypot(ce[i][0]+X0-a,ce[i][1]+Z0-b) for a,b in ROCK)<45 and sl[(lab==i)&(ST>0)].max()>1.8: ok[i]=1; q=(lab==i)&(ST>0); print('rock at',int(ce[i][0]+X0),int(ce[i][1]+Z0),'steep m2',int(m),'height %.0f'%(G1[q].max()-G1[q].min()),'largest step from the coarse ground %.1f'%A[q].max())
L.append((cells(np.where(cv2.dilate((ok[lab]&(ST>0)).astype(np.uint8),np.ones((7,7),np.uint8))>0,1.,0.))>0)&~L[0]) # last group, also for phones
for M,k in zip(L,(1.9,1.9,1.9,1.5)): # the rocks are up to 9 m off the coarse ground
    M=M&~had; had|=M; q=np.flatnonzero(M); T=''
    for c in q: j,i=c//NX*4,c%NX*4; v=E[j:j+4,i:i+4].ravel()*100; T+=''.join(chr(79+int(t)) for t in np.clip(np.round(np.sign(v)*np.sqrt(abs(v))*k),-47,47))
    hs.append([np.diff(q,prepend=0).tolist(),T])
print('cells',[len(a) for a,_ in hs]); D['w']=OPEN; D['wp']=PIPE; D['hs']=hs; json.dump(D,open(P,'w'),separators=(',',':'),ensure_ascii=False)
for s in stat: print(*s)
print(len(OPEN),'pieces',len(PIPE),'pipe ends',PIPE)
U=unary_union([LineString([q[:2] for q in p]) for p in OPEN]); near=sorted((round(f.distance(U),1),[round(v) for v in f.centroid.coords[0]]) for f in foot if f.distance(U)<2.5); print('houses close by',near)
