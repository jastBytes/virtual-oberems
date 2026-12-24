import json,sys,numpy as np,collections
D=json.load(open(sys.argv[1] if len(sys.argv)>1 else '../../../game/data.json'));print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in D.items()})
rows=[]
for i,b in enumerate(D['B']):
    ys=[v/100 for p in b[6] for r in p[2] for v in r[1::3]]
    rows.append((max(ys),min(ys),b[5],b[3],i,D['A'].get(str(i)),round(b[0]),round(b[2]),[p[0] for p in b[6]]))
rows.sort(reverse=True); h=np.array([r[0] for r in rows]); print('ridge pct',np.percentile(h,[5,25,50,75,90,95,99]))
for r in rows[:45]: print(*[round(q,1) if isinstance(q,float) else q for q in r])
print('small+tall');
for r in rows:
    if r[2]<45 and r[0]>5.5: print(*[round(q,1) if isinstance(q,float) else q for q in r])
