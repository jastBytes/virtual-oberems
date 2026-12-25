# Skyline and hills for the panorama board on the Huehnerberg, from open terrain tiles -> prints the line PANO in game/places.js.
# A hill is named when its top stands clear of the ground in front of it. Trees are not known beyond the map; within 300 m of the board 3 m of scrub are assumed.
import json,math,os,urllib.request,numpy as np
from PIL import Image
from pyproj import Transformer
T=Transformer.from_crs(25832,4326,always_xy=True); I=Transformer.from_crs(4326,25832,always_xy=True); Z=13; C={}
X,Y,EYE=936,-678,1.7 # the board, on the meadow 95 m north of the wooded top, which has no view; hills: name, longitude, latitude, height as in Wikidata (CC0)
HILLS=[('Judenkopf',8.42703,50.26631,614),('Pferdskopf',8.43472,50.2903,663),('Sängelberg',8.43436,50.25415,665),('Weilsberg',8.42944,50.23111,701),('Großer Feldberg',8.45728,50.23185,879),('Kleiner Feldberg',8.44583,50.22167,825),('Glaskopf',8.41722,50.21806,687),('Altkönig',8.48194,50.21222,798)]
def tile(x,y):
    p=f'dem/{Z}_{x}_{y}.png'; os.makedirs('dem',exist_ok=True)
    if not os.path.exists(p): open(p,'wb').write(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png',timeout=60).read())
    q=np.asarray(Image.open(p).convert('RGB')).astype(float); return q[:,:,0]*256+q[:,:,1]+q[:,:,2]/256-32768
def at(x,y):
    if (x//256,y//256) not in C: C[x//256,y//256]=tile(x//256,y//256)
    return C[x//256,y//256][y%256,x%256]
def H(x,z):
    lo,la=T.transform(x+457547.5,5565148.87-z); n=2**Z*256; u=(lo+180)/360*n-.5; v=(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n-.5; i,j=int(u),int(v); f,g=u-i,v-j
    return (at(i,j)*(1-f)+at(i+1,j)*f)*(1-g)+(at(i,j+1)*(1-f)+at(i+1,j+1)*f)*g
eye=H(X,Y)+EYE; up=lambda a,s,h=0:(H(X+math.sin(a)*s,Y-math.cos(a)*s)+h-s*s*.87/12742000-eye)/s # curved earth, light bent by the air
named=[]
for n,lo,la,e in HILLS:
    E,N=I.transform(lo,la); x,z=E-457547.5-X,5565148.87-N-Y; d=math.hypot(x,z); a=math.atan2(x,-z); top=(e-d*d*.87/12742000-eye)/d
    b=max((up(a,s,3 if s<300 else 0),s) for s in range(40,int(d-300),20)); print('#',n,round(math.degrees(a),1),'deg',round(d),'m, clear by',round((top-b[0])*d),'m, hidden behind',b[1])
    if top>b[0]: named.append([n,e,round(math.degrees(a),1),round(math.degrees(math.atan(top)),1)])
sky=[round(10*math.degrees(math.atan(max(up(math.radians(a),s) for s in range(300,9000,30))))) for a in range(0,131,2)]
print('const PANO =',json.dumps({'hills':named,'sky':sky},ensure_ascii=False)+';')
