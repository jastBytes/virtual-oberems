# Arable fields from ALKIS land use (HVBG) -> game/fields.json: outline, direction of the rows and crop of each field.
# The outlines are real. Which crop stands in which field is invented (small generator of its own, so it stays the same).
# `fields.py -848` adds the fields north of that line (alkis/north.xml) to the committed ones, `fields.py 688` those south of it (alkis/south.xml, `1072`: alkis/limes.xml), grown together with their other half.
# Reads alkis/NutzungAll.xml and the committed game data. No parcel numbers or ids are kept.
import json,math,os,re,sys,cv2,numpy as np
from lxml import etree
from shapely.geometry import Polygon,LineString,MultiPoint,box
from shapely.ops import unary_union
E0,N0=457547.5,5565148.87; X0,X1,Z0,Z1=-1584,1488,-1424,1648; TOP=float(sys.argv[1]) if len(sys.argv)>1 else None; G='{http://www.opengis.net/gml/3.2}'
GAME=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../game/')
d=json.load(open(GAME+'data.json')); osm=json.load(open(GAME+'osm.json')); I=cv2.imread(GAME+'map.jpg').astype(int)
def ring(r):
    v=[float(t) for pl in r.iter(G+'posList') for t in pl.text.split()]; return [(v[i]-E0,N0-v[i+1]) for i in range(0,len(v),2)]
A=[]
for e in etree.parse(('alkis/north.xml' if TOP<0 else 'alkis/south.xml' if TOP<1000 else 'alkis/limes.xml') if TOP else 'alkis/NutzungAll.xml',etree.XMLParser(resolve_entities=False,no_network=True)).iter('{*}Nutzung'):
    if not any(re.sub('{.*}','',c.tag)=='bez' and c.text=='Ackerland' for c in e): continue
    for q in e.iter(G+'Polygon',G+'PolygonPatch'): R=[ring(r) for r in q.iter(G+'LinearRing',G+'Ring')]; A.append(Polygon(R[0],R[1:]).buffer(0))
# what stays free: roads and tracks, forest, village, airfield with the runway, trees, buildings, streams, substation (buildPower in places.js)
P=lambda L:unary_union([Polygon(q).buffer(0) for q in L])
free=unary_union([LineString(r['p']).buffer(r['w']/2+1) for r in d['r']]+[LineString([q[:2] for q in w]).buffer(4) for w in d['w']]+[P(d['wood']).buffer(3),P(d['sied']).buffer(2),P(d['air']).buffer(6),LineString([(-130,-236),(-640,-712)]).buffer(45),box(-672,-147,-482,-60)]
    +[MultiPoint([t[:2] for t in d['t']]).buffer(3.2)]+[box(b[0]-b[2]/2-4,b[1]-b[3]/2-4,b[0]+b[2]/2+4,b[1]+b[3]/2+4) for b in d['b']])
sd=5
def rn():
    global sd; sd=sd*16807%2147483647; return sd/2147483647
out=[]
for g in sorted(A,key=lambda g:-g.area):
    g=g.intersection(box(X0-20,TOP if TOP and TOP>0 else Z0-20,X1+20,TOP if TOP and TOP<0 else Z1+20)).buffer(-.6).difference(free).buffer(-7).buffer(7)
    for q in (g.geoms if hasattr(g,'geoms') else [g]):
        if q.area<2500: continue
        # green in the painted map: used as a meadow, stays one
        M=np.zeros(I.shape[:2],np.uint8); px=lambda r:np.array([[(x-X0)/1.5,(z-Z0)/1.5] for x,z in r.coords]).astype(np.int32)
        cv2.fillPoly(M,[px(q.exterior)],1); [cv2.fillPoly(M,[px(h)],0) for h in q.interiors]; c=I[M>0]; green=float((c[:,1]>c[:,2]*.97).mean()) if len(c) else 1
        if TOP and TOP<0 and q.centroid.y<-1000: green=0 # sown fields in front of the lounger, seen on a photo taken from there
        if green>.55: print('meadow',[round(v) for v in q.centroid.coords[0]],round(green,2)); continue
        s=q.simplify(.8); s=Polygon(s.exterior,[h for h in s.interiors if Polygon(h).area>15]); m=list(s.minimum_rotated_rectangle.exterior.coords); a,b=max(zip(m,m[1:]),key=lambda e:math.dist(*e))
        w=dict.fromkeys('wbrh',1.); w['w']=1.5
        for o in out: # neighbours prefer something else
            if o['g'].distance(s)<25: w[o['c']]*=.15
        t=rn()*sum(w.values()); k=next(c for c in w if (t:=t-w[c])<=0 or c=='h')
        out.append({'g':s,'c':k,'a':round(math.atan2(b[0]-a[0],b[1]-a[1])%math.pi,3)})
print(len(out),'fields',{c:round(sum(o['g'].area for o in out if o['c']==c)/1e4,1) for c in 'wbrh'},'ha')
old=json.load(open(GAME+'fields.json')) if TOP else []
if TOP and TOP<0: old=[f for f in old if max(p[1] for p in f['p'][0])>TOP]
if TOP and TOP>0: # a field that ended at the old edge goes on
    old=[f for f in old if min(p[1] for p in f['p'][0])<TOP]
    for f in old:
        g=Polygon(f['p'][0],f['p'][1:]).buffer(0)
        if g.bounds[3]<TOP: continue
        g=g.intersection(box(X0-20,Z0-20,X1+20,TOP)); m=[o for o in out if o['g'].distance(g)<2]; g=unary_union([g.buffer(8.2)]+[o['g'].buffer(8.2) for o in m]).buffer(-8.2).simplify(.3); print('joined',f['c'],len(m),g.geom_type)
        if g.geom_type=='Polygon': f['p']=[[[round(x,1),round(z,1)] for x,z in r.coords[:-1]] for r in (g.exterior,*g.interiors)]; out=[o for o in out if o not in m]
R=lambda r:[[round(x,1),round(z,1)] for x,z in r.coords[:-1]]
json.dump(old+[{'c':o['c'],'a':o['a'],'p':[R(o['g'].exterior)]+[R(h) for h in o['g'].interiors]} for o in out],open(GAME+'fields.json','w'),separators=(',',':'))
