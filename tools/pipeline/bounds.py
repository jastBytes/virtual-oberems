# Fences, hedges and walls compared with the orthophoto by eye, from stages/bounds.json -> data.json: `fv` gets a 2 where the photo shows an open drive, yard or lawn instead of a fence, missing hedges go to `hg`, missing walls to `W`. Can be repeated. Start in tools/pipeline/work after streets.py and objects.py
import json,math
from shapely.geometry import LineString,Point
G='../../../game/data.json'; D=json.load(open(G)); M=json.load(open('../stages/bounds.json')); cut=[LineString([q[:2],q[2:]]) for q in M['open']]; n=0
for k,(x0,z0,x1,z1,*_) in enumerate(D['f']):
    c=[l for l in cut if l.distance(LineString([(x0,z0),(x1,z1)]))<.5]; v=list(D['fv'][k].replace('2','0'))
    for i in range(len(v)):
        t=(i+.5)/len(v); p=Point(x0+(x1-x0)*t,z0+(z1-z0)*t)
        if v[i]!='1' and any(l.distance(p)<.5 for l in c): v[i]='2'; n+=1
    D['fv'][k]=''.join(v)
D['hg']=[h for h in D['hg'] if h[:4] not in M['no_hedge']]
for a,L in (('hg',[h[:4]+[min(4.2,max(.7,h[4]))] for h in M['hedges']]),('W',M['walls'])): D[a]+=[q for q in L if q not in D[a]]
json.dump(D,open(G,'w'),separators=(',',':'),ensure_ascii=False); print(n,'pieces of fence opened,',len(D['hg']),'hedges,',len(D['W']),'walls')
