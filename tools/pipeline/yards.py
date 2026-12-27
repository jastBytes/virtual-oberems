# Drives and car parks compared with the orthophoto by eye, from stages/yards.json: colours in the ground maps that were blurred or grass, rows of parking places `ps` and paved places where a car may stand `pk` in data.json. Start in tools/pipeline/work after streets.py, bounds.py and yard.py.
# The maps are JPEG and lose a little with each run: take them from the last commit first
import json,cv2,shapely,numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
G='../../../game/'; D=json.load(open(G+'data.json')); O=json.load(open(G+'osm.json')); M=json.load(open('../stages/yards.json'))
def paint(f,x0,z0,w):
    I=cv2.imread(f); k=I.shape[1]/w; a=I.astype(np.float32); any_=False
    for hexa,p in M['paint']:
        P=(np.array(p)-(x0,z0))*k
        if P[:,0].max()<0 or P[:,1].max()<0 or P[:,0].min()>I.shape[1] or P[:,1].min()>I.shape[0]: continue
        m=np.zeros(I.shape[:2],np.uint8); cv2.fillPoly(m,[(P*16).astype(np.int32)],255,cv2.LINE_AA,4); m=(cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),.5*k) if k>1 else m/255.)[...,None].astype(np.float32)
        c=np.array([int(hexa[i:i+2],16) for i in(5,3,1)],np.float32); g=a.mean(2,keepdims=True); g=g-cv2.GaussianBlur(g,(0,0),3*k)[...,None]; a=a*(1-m)+(c+np.clip(g,-12,12)*.5)*m; any_=True # a little of the old grain stays
    if any_: cv2.imwrite(f,np.clip(a,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,88])
for i in range(4):
    for j in(0,1): paint(G+f'p{i}{j}.jpg',-1584+768*i,-848+768*j,768)
paint(G+'v.jpg',-448,-704,832); paint(G+'map.jpg',-1584,-1424,3072)
# asphalt of the painted car parks, without what streets.py lays already. Triangles, clockwise seen from above
rest=unary_union([Polygon(p) for p in M['lots']]).buffer(.3).buffer(-.3).difference(unary_union([Polygon(list(zip(t[::2],t[1::2]))) for T,_ in D['jn'] for t in T]).buffer(.01)).buffer(-.4).buffer(.4,join_style='mitre'); lot=[]
for g in getattr(rest,'geoms',[rest]):
    if g.area>2: lot+=[[[round(v,2) for v in p] for p in shapely.geometry.polygon.orient(t,1).exterior.coords[:3]] for t in shapely.constrained_delaunay_triangles(g.simplify(.1)).geoms if t.area>.02]
D['ps'],D['pk'],D['lot']=M['rows'],M['places'],lot; O['bays']=[b for b in O['bays'] if b[:2] not in M['no_bay']]
pr=O['props']; at=lambda k,x,z:next((q for q in pr if q[0]==k and abs(q[1]-x)<.2 and abs(q[2]-z)<.2),None)
for old,new in M['props']: # street furniture that stands a little elsewhere in the photo
    q=at(*old) if old else None
    if q: pr[pr.index(q)]=new
    elif not old and new not in pr: pr.append(new)
O['bins']=M['bins']; O['stops']=[[*q[:3],0] if q[:2]==[-98.7,-5.2] else q for q in O['stops']] # the canopy of the town hall is the shelter
json.dump(D,open(G+'data.json','w'),separators=(',',':'),ensure_ascii=False); json.dump(O,open(G+'osm.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(M['paint']),'areas,',len(D['ps']),'rows,',len(D['pk']),'places')
