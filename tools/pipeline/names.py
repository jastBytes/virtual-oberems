# Field names from the land register (ALKIS parcels, text of their location; HVBG, Zero 2.0) -> `fn` in game/data.json: [name, x, z of the label, outlines].
# Parcels of the same name are merged, numbers and boundaries of parcels are not kept. Streets and house addresses are left out.
# Start in tools/pipeline/work, needs alkis/parcels.xml from download.sh. Can be repeated.
import collections,json,re
from lxml import etree
from shapely.geometry import Polygon,box
from shapely.ops import unary_union,polylabel
P='../../../game/data.json'; D=json.load(open(P)); E0,N0=457547.5,5565148.87; G='{http://www.opengis.net/gml/3.2}'; MAP=box(-1584,-1424,1488,1648)
streets={r['n'] for r in D['r']}|{'Ortsbering','Privatweg','Berg','Friedhof'}; A=collections.defaultdict(list)
for f in etree.parse('alkis/parcels.xml',etree.XMLParser(resolve_entities=False,no_network=True,huge_tree=True)).iter('{*}Flurstueck'):
    t=next((c.text for c in f if etree.QName(c).localname=='lagebeztxt'),None)
    if not t: continue
    n=t.split(';')[0].strip()
    if n in streets or re.search(r'\d|[Ss]traße|[Gg]asse|[Ww]eg$|pfad$|[Bb]ach$|^Die Weil$',n) and not n.startswith('In der'): continue
    for r in f.iter(G+'exterior'): v=[float(q) for l in r.iter(G+'posList') for q in l.text.split()]; A[n].append(Polygon([(v[i]-E0,N0-v[i+1]) for i in range(0,len(v),2)]).buffer(0))
o=[]
for n,L in sorted(A.items()):
    g=unary_union([q.buffer(3) for q in L]).buffer(-3).intersection(MAP); g=[q for q in getattr(g,'geoms',[g]) if q.geom_type=='Polygon' and q.area>1500]
    if not g: continue
    b=max(g,key=lambda q:q.area); c=polylabel(b,5); o.append([n,round(c.x),round(c.y),[[[round(x),round(z)] for x,z in Polygon(q.exterior).simplify(4).exterior.coords[:-1]] for q in g]])
D['fn']=o; json.dump(D,open(P,'w'),separators=(',',':'),ensure_ascii=False); print(len(o),'names',len(json.dumps(o)),'bytes'); print(', '.join(q[0] for q in o))
