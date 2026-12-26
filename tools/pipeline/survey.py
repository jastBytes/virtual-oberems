# Terrain (DGM1) and surface with trees and roofs (DOM1) of the state survey (HVBG, licence Zero 2.0) at 1 m, fetched from its open WCS and kept in survey/
# Use: from survey import at, DGM, DOM   at(DGM, x, z) = height at game coordinates, scalars or arrays (bilinear)
import os,urllib.request,numpy as np
from PIL import Image
E0,N0=457547.5,5565148.87; E1,N1,W,HT=455900,5563400,3150,3200      # south-west corner, size in metres
HERE=os.environ.get('SURVEY','survey')
def grid(kind,cov):
    os.makedirs(HERE,exist_ok=True); parts=[]
    for e in range(E1,E1+W,1050):
        p=f'{HERE}/{kind}_{e}.tif'
        if not os.path.exists(p):
            u=f'https://inspire-hessen.de/raster/{kind}/ows?SERVICE=WCS&VERSION=2.0.1&REQUEST=GetCoverage&COVERAGEID={cov}&SUBSET=E({e},{e+1050})&SUBSET=N({N1},{N1+HT})&FORMAT=image/tiff'
            d=urllib.request.urlopen(u,timeout=300).read(); open(p,'wb').write(d)
        parts.append(np.array(Image.open(p),np.float32))
    A=np.hstack(parts); assert A.shape==(HT,W); return A           # row 0 = north
def at(A,x,z):
    u=np.clip(np.asarray(x)+E0-E1-.5,0,W-1.001); v=np.clip(N1+HT-(N0-np.asarray(z))-.5,0,HT-1.001); i,j=u.astype(int),v.astype(int); a,b=u-i,v-j
    return (A[j,i]*(1-a)+A[j,i+1]*a)*(1-b)+(A[j+1,i]*(1-a)+A[j+1,i+1]*a)*b
DGM,DOM=grid('dgm1','he_dgm1'),grid('dom1','dom1')
if __name__=='__main__': print('DGM',DGM.min(),DGM.max(),'DOM-DGM pct',np.percentile(DOM-DGM,[1,50,90,99]))
