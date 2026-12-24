# Merges roof findings, addresses and cadastral building parts into data.json (run after lod2.py and roofs.py)
import json,re,collections
from lxml import etree
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
E0,N0=457547.5,5565148.87; L=lambda e:etree.QName(e).localname; P='../../../game/data.json'; D=json.load(open(P)); R=json.load(open('roofs.json')); B=D['B']; assert len(R)==len(B)
D['R']=[[[r[0],r[1],r[2],r[3],r[4][:3]] if r[3] else [r[0],r[1],r[2]] for r in q] for q in R]
fp=[]
for b in B:
    ps=[Polygon([(b[0]+F[i]/100,b[2]+F[i+2]/100) for i in range(0,len(F),3)]).buffer(0) for p in b[6] for F in p[2]]; u=ps[0]
    for q in ps[1:]: u=u.union(q)
    fp.append(u.buffer(0))
T=STRtree(fp); A={}; ext=[]; c=collections.Counter()
for g in etree.parse('alkis/GebaeudeBauwerk.xml',etree.XMLParser(resolve_entities=False,no_network=True)).iter():
    if not(isinstance(g.tag,str) and L(g)=='GebaeudeBauwerk'): continue
    d={L(q):q.text for q in g if q.text}; v=[float(a) for a in next(q.text for q in g.iter() if L(q)=='posList').split()]; q=Polygon([(v[i]-E0,N0-v[i+1]) for i in range(0,len(v),2)]).buffer(0); f=d['funktion']; a=d.get('lagebeztxt')
    if a and q.area>8:
        k=max(T.query(q),key=lambda i:fp[i].intersection(q).area,default=None)
        if k is not None and fp[k].intersection(q).area>.4*q.area: A[int(k)]=a
    if f in('Auskragender Geschossteil','Arkade'):
        near=min(range(len(B)),key=lambda i:fp[i].distance(q)); r=q.minimum_rotated_rectangle
        if q.area>1.2 and fp[near].distance(q)<1: ext.append([1 if f=='Arkade' else 0,int(near)]+[round(t,2) for xz in list(q.simplify(.1).exterior.coords)[:-1] for t in xz]); c[f]+=1
D['A']={str(k):v for k,v in A.items()}; D['X']=ext; print('addresses',len(A),c,ext[:4]); json.dump(D,open(P,'w'),separators=(',',':'))
