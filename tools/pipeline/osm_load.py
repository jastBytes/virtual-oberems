import sys
from lxml import etree
from pyproj import Transformer
T=Transformer.from_crs(4326,25832,always_xy=True); r=etree.parse(sys.argv[1] if len(sys.argv)>1 else 'm.osm',etree.XMLParser(resolve_entities=False,no_network=True)).getroot()
N={};PT=[];W=[]
for n in r.findall('node'):
    e,no=T.transform(float(n.get('lon')),float(n.get('lat'))); p=(round(e-457547.5,1),round(5565148.87-no,1)); N[n.get('id')]=p; t={a.get('k'):a.get('v') for a in n.findall('tag')}
    if t: PT.append((p,t))
for w in r.findall('way'): W.append(([N[d.get('ref')] for d in w.findall('nd') if d.get('ref') in N],{a.get('k'):a.get('v') for a in w.findall('tag')}))
