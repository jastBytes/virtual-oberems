import sys,os,urllib.request,concurrent.futures as cf
def g(a):
    u,f=a
    if os.path.exists(f) and os.path.getsize(f)>500: return f,'ok'
    try: d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'oberems-game'}),timeout=120).read(); open(f,'wb').write(d); return f,len(d)
    except Exception as e: return f,str(e)[:60]
def run(L):
    with cf.ThreadPoolExecutor(8) as p: return [r for r in p.map(g,L) if not isinstance(r[1],int) and r[1]!='ok']
