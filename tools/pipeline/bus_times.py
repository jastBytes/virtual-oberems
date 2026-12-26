# Departures of the buses in Oberems from the free GTFS feed of gtfs.de (CC BY 4.0, data: DELFI e.V.) -> table BUST in game/bus.js, printed here.
# Usage: bus_times.py nv_free.zip YYYYMMDD(working day) YYYYMMDD(Saturday) YYYYMMDD(Sunday). The feed covers the next 30 days; take a working day outside the school holidays.
# One list per kind of day: [minute at the first stop in Oberems, minute at "Am Pol" (0 = no departure there), line, destination, way].
# way: 1 = from Glashütten to the north end, -1 = the other way, 2 = turns at the north end. Trips that only touch the stop at the north end are left out.
import collections,csv,datetime,io,json,sys,zipfile
Z=zipfile.ZipFile(sys.argv[1]); DAYS=sys.argv[2:5]
SHORT={'Anspach':'Neu-Anspach','Rod a.d.Weil':'Rod a. d. Weil'}
def rows(f):
    with Z.open(f) as h: yield from csv.DictReader(io.TextIOWrapper(h,'utf-8-sig'))
names={r['stop_id']:r['stop_name'] for r in rows('stops.txt')}
def times(want,col):
    """stop_times.txt is large: look at one column first"""
    with Z.open('stop_times.txt') as h:
        t=io.TextIOWrapper(h,'utf-8-sig'); head=next(csv.reader([t.readline()])); i=head.index(col)
        for l in t:
            if l.split(',',i+1)[i].strip('"') in want: yield dict(zip(head,next(csv.reader([l]))))
OB={i for i,n in names.items() if n.startswith('Oberems ')}
hit={r['trip_id'] for r in times(OB,'stop_id')}; ST=collections.defaultdict(list)
for r in times(hit,'trip_id'): ST[r['trip_id']].append(r)
trips={r['trip_id']:r for r in rows('trips.txt') if r['trip_id'] in hit}; line={r['route_id']:r['route_short_name'] for r in rows('routes.txt')}
on=[set() for _ in DAYS]; week=['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
for r in rows('calendar.txt'):
    for k,d in enumerate(DAYS):
        if r['start_date']<=d<=r['end_date'] and r[week[datetime.date(int(d[:4]),int(d[4:6]),int(d[6:])).weekday()]]=='1': on[k].add(r['service_id'])
for r in rows('calendar_dates.txt'):
    for k,d in enumerate(DAYS):
        if r['date']==d: (on[k].add if r['exception_type']=='1' else on[k].discard)(r['service_id'])
mins=lambda r:int(r['departure_time'][:2])*60+int(r['departure_time'][3:5])
out=[set() for _ in DAYS]
for t,L in ST.items():
    L.sort(key=lambda r:int(r['stop_sequence'])); V=[(names[r['stop_id']].split(' ',1)[1],mins(r)) for r in L if r['stop_id'] in OB]
    pol=[m for n,m in V if n.startswith('Am Pol')]
    if not pol: continue
    way=1 if len(pol)==1 and V[0][0].startswith('Am Pol') else -1 if len(pol)==1 else 2
    end=names[L[-1]['stop_id']]; to=next((s for s in sorted(SHORT,key=len,reverse=True) if end.startswith(s)),end.split()[0]); to=SHORT.get(to,to)
    for k in range(len(DAYS)):
        if trips[t]['service_id'] in on[k]: out[k].add((V[0][1],0 if to=='Oberems' else pol[-1],line[trips[t]['route_id']],to,way))
print('const BUST = '+json.dumps([sorted(o) for o in out],ensure_ascii=False,separators=(',',':'))+';')
