# Trees from the survey: surface minus ground (1 m) says where crowns stand and how high they are, the orthophoto (colour and infrared) tells crowns from roofs and
# conifers from broadleaf trees -> key `t` in data.json: [x, z, conifer, height, crown radius]. Needs survey.py and the finished houses, roads and fields; can be repeated.
# `trees.py -848` changes only the trees north of that line, `trees.py 688` or `1072` only those south of it.
# In the forest one tree stands for two or three real ones: the tallest crown of its surroundings. Its radius covers the canopy that belongs to it.
import json,math,os,sys,urllib.request,cv2,numpy as np
from PIL import Image
from survey import at,DGM,DOM,HERE,E0,N0,E1,N1,W,HT
GAME=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../game/'); X0,X1,Z0,Z1,M=-1584,1488,-1424,1648,8  # map, rim that is looked at as well
D=json.load(open(GAME+'data.json')); osm=json.load(open(GAME+'osm.json')); fields=json.load(open(GAME+'fields.json')); w,h=X1-X0+2*M,Z1-Z0+2*M
px=lambda x,z:(int(round((x-X0+M)*16-8)),int(round((z-Z0+M)*16-8)))                       # 1/16 cells for cv2, centre of cell 0 = 0.5 m
def fill(A,P,v=1): cv2.fillPoly(A,[np.array([px(*p) for p in P],np.int32)],v,shift=4)
gx,gz=np.meshgrid(np.arange(w)+X0-M+.5,np.arange(h)+Z0-M+.5); C=(at(DOM,gx,gz)-at(DGM,gx,gz)).astype(np.float32)
# orthophoto, 0.8 m, bands red green blue infrared
p=f'{HERE}/dop80.tif'
if not os.path.exists(p): open(p,'wb').write(urllib.request.urlopen(f'https://inspire-hessen.de/raster/dop20/ows?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID=he_dop20_4&SUBSET=E({E1},{E1+W})&SUBSET=N({N1},{N1+HT})&FORMAT=image/tiff',timeout=300).read())
I=np.array(Image.open(p),np.float32); u=((gx+E0-E1)*I.shape[1]/W-.5).astype(np.float32); v=((N1+HT-N0+gz)*I.shape[0]/HT-.5).astype(np.float32)
red,nir=(cv2.GaussianBlur(cv2.remap(I[:,:,k],u,v,cv2.INTER_LINEAR),(0,0),1.2) for k in (0,3)); ndvi=(nir-red)/(nir+red+1)
# no trees: houses, sheds, pylons and gantries
no=np.zeros((h,w),np.uint8)
for i,b in enumerate(D['B']):
    if i in D.get('gone',[]): continue
    for q in b[6]:
        for F in q[2]: fill(no,[(b[0]+F[k]/100,b[2]+F[k+2]/100) for k in range(0,len(F),3)])
for b in [b for i,b in enumerate(D['b']) if i not in D['bx'] and -i-1 not in D['bx']]+D.get('Y',[]):
    c,s=math.cos(b[4]),math.sin(b[4]); fill(no,[(b[0]+a*b[2]/2*c+e*b[3]/2*s,b[1]-a*b[2]/2*s+e*b[3]/2*c) for a,e in ((-1,-1),(1,-1),(1,1),(-1,1))])
no=cv2.dilate(no,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3)))
for x,z in osm['power']['line']+[g[:2] for g in osm['power']['portals']]: cv2.circle(no,px(x,z),7*16,1,-1,shift=4)
wood,air,field=(np.zeros((h,w),np.uint8) for _ in range(3))
for q in D['wood']: fill(wood,q)
for q in D['air']: fill(air,q)
for f in fields:
    fill(field,f['p'][0])
    for q in f['p'][1:]: fill(field,q,0)
C[(no>0)|(ndvi<.16)]=0
# crown tops: the tallest first, the next one at the distance its size asks for
g=cv2.GaussianBlur(C,(0,0),1.1); top=(g>=cv2.dilate(g,np.ones((3,3),np.uint8)))&(C>3); top[:M]=top[-M:]=False; top[:,:M]=top[:,-M:]=False
ys,xs=np.where(top); o=np.lexsort((xs,ys,-g[ys,xs])); G={}; T=[]; crown=cv2.dilate(C,np.ones((3,3),np.uint8))
WOOD,OUT=(3.2,.262),(2.4,.12)
for k in o:
    x,y=int(xs[k]),int(ys[k]); hh=float(crown[y,x]); a,b=WOOD if wood[y,x] else OUT; d=a+b*hh
    if any((x-p)**2+(y-q)**2<d*d for i in(-1,0,1) for j in(-1,0,1) for p,q in G.get((x//14+i,y//14+j),())): continue
    G.setdefault((x//14,y//14),[]).append((x,y)); T.append([x,y,hh])
# share of the canopy that belongs to each: the cells it is nearest to
seed=np.ones((h,w),np.uint8)
for x,y,hh in T: seed[y,x]=0
dist,lab=cv2.distanceTransformWithLabels(seed,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); hl=np.zeros(lab.max()+1,np.float32)
for x,y,hh in T: hl[lab[y,x]]=hh
A=np.bincount(lab[(C>np.maximum(2.2,hl[lab]*.35))&(dist<2+.45*hl[lab])],minlength=len(hl))
out=[]; n=dict(field=0,air=0,thin=0)
for x,y,hh in T:
    a=A[lab[y,x]]; r=math.sqrt(a/math.pi); X,Z=x-M+X0+.5,y-M+Z0+.5
    if not wood[y,x] and (hh<3.6 or a<7) or a<4: n['thin']+=1; continue                       # posts, bushes, clipped hedges
    if air[y,x]: n['air']+=1; continue
    if field[y,x]:                                                                             # at the rim of a field: beside it; further inside the game grows corn
        q=[(i*i+j*j,i,j) for i in range(-4,5) for j in range(-4,5) if not field[y+j,x+i]]
        if not q: n['field']+=1; continue
        X+=min(q)[1]; Z+=min(q)[2]
    e=slice(max(0,y-1),y+2),slice(max(0,x-1),x+2); con=int(nir[e].mean()<(196 if wood[y,x] else 186))  # needles are dark in infrared: about 175, beeches 220
    out.append([X,Z,con,round(min(hh,40),1),round(min(max(r,.13*hh+.5),.42*hh),1)])
out.sort(key=lambda t:(t[1]//64,t[0])); inw=[wood[int(t[1]-Z0+M),int(t[0]-X0+M)] for t in out]
print('trees',len(D['t']),'->',len(out),'in the forest',sum(map(int,inw)),'conifers',round(np.mean([t[2] for t in out]),3),'height',np.percentile([t[3] for t in out],[5,50,95]).round(1),'radius',np.percentile([t[4] for t in out],[5,50,95]),'left out',n)

if len(sys.argv)>1: v=float(sys.argv[1]); new=lambda t:t[1]<v if v<0 else t[1]>=v; out=[t for t in out if new(t)]+[t for t in D['t'] if not new(t)]
D['t']=out; json.dump(D,open(GAME+'data.json','w'),separators=(',',':'),ensure_ascii=False)
