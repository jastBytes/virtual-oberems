# Building period of the houses with an address -> `age` in data.json, one letter for each house of `B`:
#   a before 1919, b 1919-48, c 1949-78, d 1979-90, e 1991-2010, f since 2011, - not known (no address)
# Source: census 2022, buildings by year of construction in cells of 100 m (Statistische Aemter des Bundes und der Laender, dl-de/by-2-0).
# The census says how many houses of a cell are how old, not which. It leaves out small numbers and changes the others a little.
# So the share in a cell is right on the whole, which house gets which period is a guess: the oldest go to steep roofs near the old roads, the youngest to low, dark ones far from them.
# Start in tools/pipeline/work. Works on the finished data.json without chance, can be repeated; run it after houses.py and streets.py. Needs no other step.
import collections,colorsys,json,math,os,re,urllib.request,zipfile
from pyproj import Transformer
G='../../../game/data.json'; Z='census/baujahr.zip'; URL='https://www.destatis.de/static/DE/zensus/gitterdaten/Gebaeude_nach_Baujahr_in_Mikrozensus_Klassen.zip'
K='abcdef'
# known periods: listed houses and the old school of 1855 (paper 863/GV/XIX of the municipality), newer ones as seen on site, and the two houses that are younger than the house model
KNOWN={200:'a',803:'a',46:'a',568:'a',56:'a',23:'a',967:'a',709:'f',997:'f',998:'f'}
OLD=('Hauptstraße','Frankfurter Straße','Brunnenplatz','An der Linde','Forstgasse','Eckgasse','Mühlweg')   # streets of the old village
D=json.load(open(G)); B=D['B']; to=Transformer.from_crs(25832,3035,always_xy=True)
H=[i for i in map(int,D['A']) if i not in D['gone']]
def cell(i): x,y=to.transform(457547.5+B[i][0],5565148.87-B[i][2]); return int(x//100),int(y//100)
C=collections.defaultdict(list)
for i in sorted(H): C[cell(i)].append(i)
if not os.path.exists(Z): os.makedirs('census',exist_ok=True); urllib.request.urlretrieve(URL,Z)
want={(x+a,y+b) for x,y in C for a in(-1,0,1) for b in(-1,0,1)}; N={}
with zipfile.ZipFile(Z) as z, z.open(next(n for n in z.namelist() if n.endswith('100m-Gitter.csv'))) as f:
    head=f.readline().decode('utf-8-sig').strip().split(';'); assert head[3:]==['Insgesamt_Gebaeude','Vor1919','a1919bis1948','a1949bis1978','a1979bis1990','a1991bis2000','a2001bis2010','a2011bis2019','a2020undspaeter'],head
    for l in f:
        q=l.decode('utf-8').strip().split(';'); k=(int(float(q[1])//100),int(float(q[2])//100))
        if k in want: v=[int(t) if t.isdigit() else 0 for t in q[3:]]; N[k]=(v[0],[v[1],v[2],v[3],v[4],v[5]+v[6],v[7]+v[8]])
assert len(N)>40,len(N)
total=[sum(v[1][j] for v in N.values()) for j in range(6)]
def share(k):   # counts of the cell; what it leaves open follows the cells around it and, a little, the whole village
    n,v=N.get(k,(0,[0]*6)); near=[sum(N[q][1][j] for q in((k[0]+a,k[1]+b) for a in(-1,0,1) for b in(-1,0,1)) if q in N and q!=k)+3*total[j]/sum(total) for j in range(6)]
    rest=max(n-sum(v),0 if sum(v) else 1); s=[v[j]+rest*near[j]/sum(near) for j in range(6)]; return [t/sum(s) for t in s]
def pitch(i):   # steepest large plane of the roof in degrees
    best=(0,0)
    for p in B[i][6]:
        for F in p[2]:
            P=[F[j:j+3] for j in range(0,len(F),3)]; n=[0,0,0]
            for (ax,ay,az),(bx,by,bz) in zip(P,P[1:]+P[:1]): n[0]+=(ay-by)*(az+bz); n[1]+=(az-bz)*(ax+bx); n[2]+=(ax-bx)*(ay+by)
            L=math.hypot(*n) or 1; best=max(best,(abs(n[1]),math.degrees(math.acos(min(1,abs(n[1])/L)))))
    return best[1]
def young(i):   # larger = more likely a younger house
    x,_,z,_,col,area=B[i][:6]; _,l,s=colorsys.rgb_to_hls(*[int(col[j:j+2],16)/255 for j in(1,3,5)]); a=D['A'][str(i)]
    return min(math.hypot(x+60,z)/200,2)+(0 if re.sub(r' \d.*','',a) in OLD else .8)+max(0,45-pitch(i))/20+max(0,area-90)/120+(.6 if l<.45 and s<.12 else 0)+(.4 if re.search(r'\d+ ?[a-zA-Z]',a) else 0)
age=['-']*len(B); out=collections.Counter()
for k,L in sorted(C.items()):
    q=[t*len(L) for t in share(k)]
    for i in L:
        if i in KNOWN: age[i]=KNOWN[i]; q[K.index(KNOWN[i])]-=1
    free=sorted((i for i in L if i not in KNOWN),key=lambda i:(young(i),i)); q=[max(0,t) for t in q]; f=len(free)/(sum(q) or 1); q=[t*f for t in q]
    n=[int(t+1e-9) for t in q]
    for j in sorted(range(6),key=lambda j:(n[j]-q[j],j))[:len(free)-sum(n)]: n[j]+=1
    for i,c in zip(free,''.join(c*m for c,m in zip(K,n))): age[i]=c
    got=collections.Counter(age[i] for i in L); out+=got; print(k,'houses',len(L),'census',*N.get(k,('-','-')),'->',*(f'{c}{got[c]}' for c in K if got[c]))
for i,c in KNOWN.items(): age[i]=c
D['age']=''.join(age); json.dump(D,open(G,'w'),separators=(',',':'),ensure_ascii=False)
print('census',dict(zip(K,total)),'houses',dict(sorted(out.items())))
