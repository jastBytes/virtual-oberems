# Facts from OpenStreetMap (ODbL) -> game/osm.json: pavements, lane marks, parking, stops, signs, street furniture. Run last.
import sys,json,math; from osm_load import PT,W
from shapely.geometry import Polygon
P='../../../game/data.json'; D=json.load(open(P)); inb=lambda p:abs(p[0])<640 and -720<p[1]<640
S=[]; surf=lambda t,s:{'paving_stones':2,'sett':2}.get(t.get(f'sidewalk:{s}:surface') or t.get('sidewalk:both:surface'),1)
for p,t in W:
    if t.get('highway') not in('secondary','tertiary','residential'): continue
    sw=t.get('sidewalk',''); L=surf(t,'left') if sw in('both','left') else 0; R=surf(t,'right') if sw in('both','right') else 0
    a=[L,R,1 if t.get('lane_markings')=='no' else 0,1 if t.get('lit')=='no' else 0,1 if t.get('surface')=='sett' else 0]
    if any(a) or sw: S+=[a+[q for c in (u,v) for q in c] for u,v in zip(p,p[1:]) if inb(u) or inb(v)]
zone=lambda t:t.get('maxspeed:type')=='DE:zone30'; signs=[]; ends={}
for p,t in W:
    if t.get('highway') in('secondary','tertiary','residential'): 
        for q in p: ends.setdefault(q,[]).append(t)
for p,t in W:
    if not zone(t): continue
    for q,n in ((p[0],p[1]),(p[-1],p[-2])):
        o=[u for u in ends[q] if not zone(u) and u.get('name') and u.get('surface')!='compacted']
        if o and inb(q): l=math.dist(q,n); signs.append(['z',*q,round((n[0]-q[0])/l,2),round((n[1]-q[1])/l,2)])
for p,t in PT:
    if t.get('traffic_sign')=='city_limit':
        w=min((w for w,u in W if p in w),key=len); i=w.index(p); c=[w[j] for j in(i-1,i+1) if 0<=j<len(w)]; n=min(c,key=lambda q:math.dist(q,(-10,-150))); 
        l=math.dist(p,n) or 1; u=[(n[0]-p[0])/l,(n[1]-p[1])/l]; k=1 if u[0]*(-10-p[0])+u[1]*(-150-p[1])>0 else -1; signs.append(['o',*p,round(k*u[0],2),round(k*u[1],2)])
signs+=[['3',-386.1,13.0,1,0],['3',-6,-204,0,1]] # 30 km/h on the main road starts here
st=[[*p,t['name'],int(t.get('shelter')=='yes')] for p,t in PT if t.get('highway')=='bus_stop' and inb(p)]
kind=lambda t:'bench' if t.get('amenity') in('bench','lounger') else 'books' if t.get('amenity')=='public_bookcase' else 'post' if t.get('amenity')=='post_box' else 'glass' if t.get('amenity')=='recycling' else 'map' if t.get('information')=='map' else 'bike' if t.get('amenity')=='bicycle_parking' else 'hydrant' if t.get('fire_hydrant:type')=='pillar' else 'memorial' if t.get('historic')=='memorial' else 'stand' if t.get('amenity')=='hunting_stand' else 'light' if t.get('highway')=='traffic_signals' else None
props=[[kind(t),*p] for p,t in PT if kind(t) and inb(p)]
def box(p): r=list(Polygon(p).minimum_rotated_rectangle.exterior.coords); a,b=math.dist(r[0],r[1]),math.dist(r[1],r[2]); i=0 if a>=b else 1; c=Polygon(p).centroid; l=max(a,b); return [round(c.x,1),round(c.y,1),round((r[i+1][0]-r[i][0])/l,3),round((r[i+1][1]-r[i][1])/l,3),round(l,1),round(min(a,b),1)]
bays=[box(p) for p,t in W if t.get('parking') in('street_side',) and t.get('access')!='private' and inb(p[0])]
for p,t in W:
    if t.get('leisure')=='pitch' and inb(p[0]): props.append([t['sport'],*box(p)])
    if t.get('leisure')=='playground' and p[0][1]<-400: props.append(['play',*box(p)])
    if t.get('amenity')=='shelter': props.append(['shelter',*box(p)])
json.dump({'license':'Open Database License (ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/','attribution':'© OpenStreetMap contributors, https://www.openstreetmap.org/copyright','s':S,'signs':signs,'stops':st,'props':props,'bays':bays},open('../../../game/osm.json','w'),separators=(',',':'),ensure_ascii=False)
print(len(S),signs,st,props,bays,sep='\n')
