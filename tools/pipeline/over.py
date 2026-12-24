import shapely,sys,json,pickle,cv2,numpy as np; import look
from shapely.geometry import Polygon
from lxml import etree
U=shapely.from_wkb(open('stages/roadarea.wkb','rb').read()); D=json.load(open('../../../game/data.json')); O=json.load(open('stages/before_roads.json'))
x,z,w=map(float,sys.argv[1:4]); w=int(w); look.D={'B':D['B']}; I=cv2.resize(look.crop(x,z,w),(1100,1100),interpolation=cv2.INTER_CUBIC); k=1100/w; T=lambda P:np.array([((a-x+w/2)*k,(b-z+w/2)*k) for a,b in P]).astype(int)
for g in getattr(U,'geoms',[U]): cv2.polylines(I,[T(g.exterior.coords)],True,(255,120,0),2)
for r in O['r']: cv2.polylines(I,[T(r['p'])],False,(0,0,255),1)
for r in D['r']:
    if r['k'] in 'ls': cv2.polylines(I,[T(r['p'])],False,(0,255,0),2)
for s in sys.argv[4:]:
    a=list(map(float,s.split(','))); c,n=np.cos(a[4]),np.sin(a[4]); cv2.polylines(I,[T([(a[0]+u*a[2]/2*c+v*a[3]/2*n,a[1]-u*a[2]/2*n+v*a[3]/2*c) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))])],True,(255,0,255),2)
cv2.imwrite('preview/ov.jpg',I)
