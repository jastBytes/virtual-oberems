# Marked hiking routes and the surface of the tracks from OpenStreetMap (ODbL) -> `routes` and `trk` in game/osm.json.
# routes: name, mark and pieces inside the map. trk: one character for each road of data.json in its order: a asphalt or paving, c gravel, e earth, g grass, . not known. A narrow path without an entry counts as earth.
# Narrow paths that carry a route and are missing in data.json are added there as roads of kind p, 1.2 m wide.
# Start in tools/pipeline/work after trails.py, needs paths.osm. Repeat after changes to the roads.
import collections,json,math,sys; sys.argv[1:]=['paths.osm']; from osm_load import N,W,r as ROOT
from shapely.geometry import LineString,Point,Polygon,box
from shapely.ops import linemerge,unary_union
from shapely.strtree import STRtree
P='../../../game/osm.json'; O=json.load(open(P)); D=json.load(open('../../../game/data.json')); MAP=box(-1580,-1420,1484,1644); ids={}
for w in ROOT.findall('way'): ids[w.get('id')]=[N[d.get('ref')] for d in w.findall('nd') if d.get('ref') in N]
# name in the game and mark: what OpenStreetMap says in osmc:symbol
MARK={'Hühnerstraße-Rennstraße-Pfaffenwald':('Pfaffenwald-Rundweg','mushroom'),'Taunusklub Route 008':('Taunusklub-Weg 8','ring'),'Taunusklub Route 027':('Taunusklub-Weg 27','bar'),'Taunusklub Route 031':('Taunusklub-Weg 31','frame'),'Taunusklub Route 042':('Taunusklub-Weg 42','dot'),'Taunusklub Route 009':('Taunusklub-Weg 9','arrow'),'Taunus Schinderhannes Steig':('Schinderhannes-Steig','green TSS'),'Buchfinkenland-Rundwanderweg Nieder-Oberrod':('Buchfinkenland-Rundweg','green Bfl'),'Limeswanderweg [Taunus]':('Limeswanderweg','tower'),'Zacken Beilstein Steig [Rotmilan]':('Zacken-Beilstein-Steig','kite'),'Rundwanderweg Milan Seelenberg':('Milanweg Seelenberg','redkite')}
geo=lambda g:[q for q in getattr(g,'geoms',[g]) if q.geom_type=='LineString' and q.length>5]
roads=[LineString(q['p']) for q in D['r']]
def on(p): # onto the road as the game draws it
    q=Point(p); b=min(((roads[i].distance(q),i) for i in T.query(q.buffer(9))),default=(99,0)); s=roads[b[1]]; c=s.interpolate(s.project(q)); return [round(c.x,1),round(c.y,1)] if b[0]<8 else [round(p[0],1),round(p[1],1)]
R=[]
for e in ROOT.findall('relation'):
    t={a.get('k'):a.get('v') for a in e.findall('tag')}; L=[ids[m.get('ref')] for m in e.findall('member') if m.get('type')=='way' and len(ids.get(m.get('ref'),[]))>1]
    if t.get('route')=='hiking' and L: R.append((t,[q for k in geo(linemerge([LineString(p) for p in L])) for q in geo(k.intersection(MAP))]))
new=0
for t,g in R:
    if not(t.get('name') in MARK or 'blue_upper' in t.get('osmc:symbol','')): continue
    for q in g:
        for l in geo(q.difference(unary_union([s.buffer(d['w']/2+3) for s,d in zip(roads,D['r'])]))):
            if l.length<20: continue
            c=[list(p) for p in l.simplify(.4).coords]; ends=[]
            for p in (c[0],c[-1]): # join the road where the path leaves it
                b=min(roads,key=lambda s:s.distance(Point(p))); o=b.interpolate(b.project(Point(p))); ends.append([o.x,o.y] if 1<Point(p).distance(o)<7 else None)
            c=[ends[0]]*bool(ends[0])+c+[ends[1]]*bool(ends[1]); c=[[round(x,1),round(z,1)] for x,z in c]; D['r'].append({'n':'Pfad','k':'p','w':1.2,'p':c}); roads.append(LineString(c)); new+=1
print(new,'paths added,',round(sum(l.length for l in roads[len(roads)-new:])),'m') if new else None
F=json.load(open('../../../game/fields.json')); G=[]; ways=unary_union([l.buffer(1.8) for l in roads[len(roads)-new:]]) if new else None # fields end beside them
for f in F:
    g=Polygon(f['p'][0],f['p'][1:]).buffer(0)
    if not new or not g.intersects(ways): G.append(f); continue
    g=g.difference(ways); G+=[{**f,'p':[[[round(x,1),round(z,1)] for x,z in q.coords[:-1]] for q in [k.exterior,*k.interiors]]} for k in getattr(g,'geoms',[g]) if k.area>400]
if new: json.dump(G,open('../../../game/fields.json','w'),separators=(',',':'),ensure_ascii=False); print('fields',len(F),'->',len(G))
T=STRtree(roads); json.dump(D,open('../../../game/data.json','w'),separators=(',',':'),ensure_ascii=False); out=[]
for t,g in R:
    if t.get('name') in MARK: n,s=MARK[t['name']]
    elif 'blue_upper' in t.get('osmc:symbol',''): n,s='Wanderweg '+t.get('ref','').replace('-',' – '),'node'
    else: print('left out',t); continue
    p=[[on(c) for c in q.segmentize(12).coords] for q in g]; p=[[a for i,a in enumerate(q) if not i or a!=q[i-1]] for q in p]; p=[[[round(x,1),round(z,1)] for x,z in LineString(q).simplify(.6).coords] for q in p if len(q)>1]
    if sum(LineString(q).length for q in p)>150: out.append({'n':n,'s':s,'p':p}); print(n,s,len(p),round(sum(LineString(q).length for q in p)))
# local knowledge where OpenStreetMap has no surface: a point on the track and its kind. Asphalt from the car park on Heuweg along the meadow and up to Hauptstraße
LOCAL=[((-80.2,-89.1),'a'),((-76.1,-195.7),'a'),((-18,-202.5),'a')]
S={'asphalt':'a','paved':'a','concrete':'a','paving_stones':'a','sett':'a','compacted':'c','fine_gravel':'c','gravel':'c','unpaved':'c','dirt':'e','ground':'e','grass':'g'}; Y=[(LineString(p),S[t['surface']]) for p,t in W if t.get('highway') and t.get('surface') in S and len(p)>1]; TY=STRtree([l for l,_ in Y]); trk=''
for q,l in zip(D['r'],roads):
    c=collections.Counter()
    for i in range(1,8):
        p=l.interpolate(i/8,normalized=True); b=min(((Y[j][0].distance(p),j) for j in TY.query(p.buffer(9))),default=(99,0))
        if b[0]<8: c[Y[b[1]][1]]+=1
    m=c.most_common(1); trk+=m[0][0] if q['k']=='p' and m and m[0][1]>3 else 'e' if q['n']=='Pfad' else '.'
for p,k in LOCAL: i=min((i for i,q in enumerate(D['r']) if q['k']=='p'),key=lambda i:roads[i].distance(Point(p))); trk=trk[:i]+k+trk[i+1:]
O['routes'],O['trk']=out,trk; json.dump(O,open(P,'w'),separators=(',',':'),ensure_ascii=False); print(collections.Counter(c for c,q in zip(trk,D['r']) if q['k']=='p'),len(json.dumps(out)),'bytes')
