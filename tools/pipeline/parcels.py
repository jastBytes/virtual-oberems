# Parcel boundaries and street areas from ALKIS (HVBG) -> fence lines and real street widths. No parcel ids are kept.
import json,math,re,numpy as np,collections
from lxml import etree
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union,linemerge
from shapely.strtree import STRtree
E0,N0=457547.5,5565148.87; G='{http://www.opengis.net/gml/3.2}'
def feats(f):
    for m in etree.parse(f,etree.XMLParser(resolve_entities=False,no_network=True)).getroot().iter('{http://www.opengis.net/wfs/2.0}member'):
        e=m[0]; p={re.sub('{.*}','',c.tag):(c.text or '').strip() for c in e if len(c)==0}; P=[]
        for q in e.iter(G+'Polygon',G+'PolygonPatch'):
            R=[]
            for r in q.iter(G+'LinearRing',G+'Ring'):
                v=[float(t) for pl in r.iter(G+'posList') for t in pl.text.split()]; c=[(v[i]-E0,N0-v[i+1]) for i in range(0,len(v),2)]
                if len(c)>3: R.append(c)
            if R: P.append(Polygon(R[0],R[1:]).buffer(0))
        if P: yield p,unary_union(P)
N=list(feats('alkis/Nutzung.xml')); print(collections.Counter(p.get('nutzart') for p,_ in N).most_common(30))
F=list(feats('alkis/Flurstueck.xml')); B=[g for p,g in feats('alkis/GebaeudeBauwerk.xml')]
print(len(F),len(B),{k:v for k,v in F[0][0].items() if k in('flaeche','lagebeztxt')} and 'ok')
S=lambda f: unary_union([g for p,g in N if f(p.get('nutzart',''))])
street=S(lambda n:'Straßenverkehr' in n or n=='Platz'); way=S(lambda n:n=='Weg'); live=S(lambda n:'Wohn' in n or 'gemischt' in n)
print('street',round(street.area),'live',round(live.area))
bt=STRtree(B); pub=unary_union([street,way]).buffer(.4)
lines=[]; seen=set(); par=[]
for p,g in F:
    if g.geom_type!='Polygon': g=max(g.geoms,key=lambda q:q.area)
    if g.intersection(live).area<g.area*.6 or g.area>4000 or g.area<120: continue
    if not any(B[i].intersection(g).area>25 for i in bt.query(g)): continue
    par.append(g); c=[(round(x,2),round(z,2)) for x,z in g.exterior.coords]
    for a,b in zip(c,c[1:]):
        k=tuple(sorted((a,b)))
        if a==b or k in seen: continue
        seen.add(k); l=LineString([a,b]); s=1 if l.interpolate(.5,normalized=True).within(pub) else 0
        lines.append([round(a[0],1),round(a[1],1),round(b[0],1),round(b[1],1),s,len(par)-1])
print('parcels',len(par),'lines',len(lines),'street side',sum(l[4] for l in lines))
d=json.load(open('../../../game/data.json')); d['f']=lines
ch=0; st=street.buffer(.05); bd=st.boundary
for r in d['r']:
    if r['k'] not in('s','l'): continue
    L=LineString(r['p']); D=[]
    for t in np.linspace(.08,.92,max(3,int(L.length/5))):
        q=L.interpolate(t,normalized=True)
        if st.contains(q): D.append(bd.distance(q))
    if len(D)<3: continue
    tot=2*np.median(D); w=float(np.clip(tot-(2.2 if tot>7 else .9),3,6.6 if r['k']=='l' else 5.6))
    if abs(w-r['w'])>.15: ch+=1
    r['w']=round(w,1)
print('street widths updated',ch,collections.Counter(r['w'] for r in d['r'] if r['k']=='s').most_common(8))
json.dump(d,open('../../../game/data.json','w'),separators=(',',':'))
import pickle; pickle.dump((street,way,par),open('parcels.pkl','wb'))
