import shapely,json,math,re,sys,collections,numpy as np,pickle
from lxml import etree
from shapely.geometry import Polygon,LineString,Point,MultiPolygon
from shapely.ops import unary_union
E0,N0=457547.5,5565148.87; L=lambda e:etree.QName(e).localname
c=collections.Counter(); st=[]
for g in etree.parse('alkis/Nutzung.xml',etree.XMLParser(resolve_entities=False,no_network=True)).iter():
    if not(isinstance(g.tag,str) and L(g)=='Nutzung'): continue
    na=next((q.text for q in g if L(q)=='nutzart'),''); bz=next((q.text for q in g if L(q)=='bez'),''); c[na,bz]+=1
    if na and re.search('Straßen|Weg|Platz',na):
        R=[]
        for r in g.iter():
            if L(r)=='posList': v=list(map(float,r.text.split())); R.append([(v[i]-E0,N0-v[i+1]) for i in range(0,len(v),2)])
        st.append(Polygon(R[0],R[1:]).buffer(0))
print(c.most_common(14)); U=unary_union(st); open('stages/roadarea.wkb','wb').write(shapely.to_wkb(U)); print('area',U.area,U.bounds)
