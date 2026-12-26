# Which animals were seen in and around Oberems, by month, from GBIF (only NABU|naturgucker, CC BY 4.0) -> table SIGHT in game/ambient.js, printed here.
# Counts only: no names of observers, no dates and no places are kept. Can be started anywhere, needs the network.
import collections,json,urllib.request
Q='https://api.gbif.org/v1/occurrence/search?datasetKey=6ac3f774-d9fb-4796-b3e9-92bf6c81c084&license=CC_BY_4_0&hasCoordinate=true&decimalLongitude=8.383,8.427&decimalLatitude=50.2245,50.2475&limit=300&offset='
# voice or animal in the game: species that stand for it
KIND={'blackbird':['Turdus merula'],'tit':['Parus major','Cyanistes caeruleus','Periparus ater','Lophophanes cristatus','Poecile palustris','Poecile montanus'],'sparrow':['Passer domesticus','Passer montanus'],'finch':['Fringilla coelebs'],'robin':['Erithacus rubecula'],'nuthatch':['Sitta europaea'],'jay':['Garrulus glandarius'],'crow':['Corvus corone'],'drum':['Dendrocopos major'],'cuckoo':['Cuculus canorus'],'crane':['Grus grus'],'kite':['Milvus milvus'],'buzzard':['Buteo buteo'],'squirrel':['Sciurus vulgaris'],'fox':['Vulpes vulpes']}
R=[]
while True:
    d=json.load(urllib.request.urlopen(Q+str(len(R)),timeout=60)); R+=d['results']
    if d['endOfRecords']: break
of={s:k for k,L in KIND.items() for s in L}; C={k:[0]*12 for k in KIND}
for r in R:
    if r.get('species') in of and r.get('month'): C[of[r['species']]][r['month']-1]+=1
print(len(R),'records'); print('const SIGHT = { '+', '.join(f"{k}: {json.dumps(v,separators=(',',':'))}" for k,v in C.items())+' };')
