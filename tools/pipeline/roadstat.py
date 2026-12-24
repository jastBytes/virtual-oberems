import shapely,json,math,pickle,numpy as np
from shapely.geometry import LineString,Point
U=shapely.from_wkb(open('stages/roadarea.wkb','rb').read()); D=json.load(open('../../../game/data.json'))
for r in D['r']:
    if r['k'] not in 'ls': continue
    P=r['p']; o=[]
    for a,b in zip(P,P[1:]):
        l=math.dist(a,b); n=max(1,int(l/6))
        for i in range(n):
            t=(i+.5)/n; x=a[0]+(b[0]-a[0])*t; z=a[1]+(b[1]-a[1])*t; nx,nz=-(b[1]-a[1])/l,(b[0]-a[0])/l
            c=U.intersection(LineString([(x-nx*12,z-nz*12),(x+nx*12,z+nz*12)])); g=[q for q in getattr(c,'geoms',[c]) if q.length>1.5]
            if not g: continue
            q=min(g,key=lambda q:q.distance(Point(x,z))); s=[(p[0]-x)*nx+(p[1]-z)*nz for p in q.coords]; w=max(s)-min(s)
            if w<13: o.append(((max(s)+min(s))/2,w,x,z))
    if o and abs(r['p'][0][0])<700: m=[v[0] for v in o]; print(r['n'][:20],r['k'],r['w'],'n',len(o),'offset med %.1f max %.1f'%(np.median(m),max(m,key=abs)),'parcel w %.1f'%np.median([v[1] for v in o]),[round(v) for v in P[0]+P[-1]])
