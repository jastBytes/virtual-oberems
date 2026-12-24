import json,cv2,numpy as np,os,sys
D=json.load(open('../../../game/data.json')); C={}
def tile(i,j):
    if (i,j) not in C:
        f=f'd20/{i}_{j}.jpg'; C[i,j]=cv2.imread(f) if os.path.exists(f) else np.zeros((1600,1600,3),np.uint8)
    return C[i,j]
def crop(x,z,w,ids=True):
    I=np.zeros((w*5,w*5,3),np.uint8); x0,z0=x-w/2,z-w/2
    a,b=int((x0+1584)//320),int((z0+848)//320); c,d=int((x0+w+1584)//320),int((z0+w+848)//320)
    M=np.vstack([np.hstack([tile(i,j) for i in range(a,c+1)]) for j in range(b,d+1)]); u,v=int((x0-(a*320-1584))*5),int((z0-(b*320-848))*5); I=cv2.resize(M[v:v+w*5,u:u+w*5],(480,480)); k=480/w
    for i,q in enumerate(D['B']):
        if abs(q[0]-x)>w or abs(q[2]-z)>w: continue
        for p in q[6]:
            for F in p[2]: cv2.polylines(I,[np.array([((q[0]+F[t]/100-x0)*k,(q[2]+F[t+2]/100-z0)*k) for t in range(0,len(F),3)]).astype(int)],True,(0,255,255),1)
        h=max(v for p in q[6] for F in p[2] for v in F[1::3])/100
        cv2.putText(I,f'{i}:{h:.1f}',(int((q[0]-x0)*k)-18,int((q[2]-z0)*k)),0,.45,(255,255,255),1)
    return I
if __name__=='__main__':
    L=[int(a) for a in sys.argv[2:]]; T=[crop(D['B'][i][0],D['B'][i][2],max(24,int(D['B'][i][5]**.5*2.2)) ) for i in L]
    while len(T)%4: T.append(np.zeros_like(T[0]))
    cv2.imwrite(sys.argv[1],np.vstack([np.hstack(T[k:k+4]) for k in range(0,len(T),4)]))
