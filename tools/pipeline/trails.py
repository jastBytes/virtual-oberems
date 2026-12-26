# Signposts, benches, hunting stands, tables and crosses along forest and field paths from OpenStreetMap (ODbL) -> "trails" in game/osm.json.
# Whole map; osm.py already has those near the village, they are left out here. Run after osm.py, needs paths.osm.
# `trails.py -848` adds only what is north of that line, `trails.py 688` or `1072` only what is south of it.
import json,math,re,sys; V=float(sys.argv[1]) if len(sys.argv)>1 else None; new=lambda z:V is None or (z<V if V<0 else z>=V); sys.argv[1:]=['paths.osm']; from osm_load import PT,W
P='../../../game/osm.json'; D=json.load(open(P)); L=[p for p,t in W if t.get('highway') in('path','track','footway','bridleway','cycleway','service','unclassified')]
kind=lambda t:'guide' if t.get('information')=='guidepost' else 'table' if t.get('leisure')=='picnic_table' else 'lounge' if t.get('amenity')=='lounger' else 'crystal' if t.get('amenity')=='bench' and t.get('material')=='glass' else 'stone' if t.get('historic')=='boundary_stone' else 'bench' if t.get('amenity')=='bench' else 'stand' if t.get('amenity')=='hunting_stand' else 'cross' if t.get('historic')=='wayside_cross' else None
C={'north':0,'northeast':45,'east':90,'southeast':135,'south':180,'southwest':225,'west':270,'northwest':315}
def ways(p): # headings of the paths that leave a point (a junction of the map, else the nearest path), degrees from north
    def near(l):
        b=(99,0,0)
        for i,(a,c) in enumerate(zip(l,l[1:])):
            u,v=c[0]-a[0],c[1]-a[1]; s=max(0,min(1,((p[0]-a[0])*u+(p[1]-a[1])*v)/(u*u+v*v or 1))); b=min(b,(math.dist(p,(a[0]+u*s,a[1]+v*s)),i,s))
        return b
    o=set(); top=min(near(l)[0] for l in L)
    for l in L:
        d,i,s=near(l)
        if d>max(top+.5,1) or d>25: continue
        for q in ([l[i+1]] if s<1 else [l[i+2]] if i+2<len(l) else [])+([l[i]] if s>0 else [l[i-1]] if i else []): o.add(round(math.degrees(math.atan2(q[0]-p[0],p[1]-q[1])))%360)
    return sorted(o)
o=[]
for p,t in PT+[((round(sum(q[0] for q in w)/len(w),1),round(sum(q[1] for q in w)/len(w),1)),t) for w,t in W if kind(t)]:
    k=kind(t)
    if not k or not(-1580<p[0]<1484 and -1420<p[1]<1644 and new(p[1])) or any(math.dist(p,q[1:3])<6 for q in D['props']): continue
    e=[k,*p]
    if k=='guide': g=[[C[a[10:]],v] for a,v in t.items() if a[10:] in C and a.startswith('direction_')]; e+=[t.get('ref:naturpark',''),g or [[a,''] for a in ways(p)]]
    if k=='stone': e.append(t.get('inscription',''))
    if k=='bench' and re.fullmatch(r'\d+',t.get('direction','')): e.append(int(t['direction']))
    o.append(e)
if V is not None: o+=[q for q in D['trails'] if not new(q[2])]
if V==688: # the pitch of the football club, like those in osm.py: middle, direction, length, width
    from shapely.geometry import Polygon
    for w,t in W:
        if t.get('sport')=='soccer' and 688<w[0][1]<1072: r=list(Polygon(w).minimum_rotated_rectangle.exterior.coords); c=Polygon(w).centroid; a,b=sorted(zip(r[:2],r[1:3]),key=lambda e:-math.dist(*e)); l=math.dist(*a); D['props']=[q for q in D['props'] if q[0]!='soccer' or q[2]<688]+[['soccer',round(c.x,1),round(c.y,1),round((a[1][0]-a[0][0])/l,3),round((a[1][1]-a[0][1])/l,3),round(l,1),round(math.dist(*b),1)]]
D['trails']=sorted(o,key=lambda q:(q[0],q[1])); json.dump(D,open(P,'w'),separators=(',',':'),ensure_ascii=False); print(*D['trails'],sep='\n')
