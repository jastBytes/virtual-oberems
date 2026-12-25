# The meadow of the substation was dry and brown when the aerial photo was taken, so paint.py took it for paving. Turns it green in the committed ground maps. Run once, after paint.py.
import cv2,numpy as np
YARD=[(-660,-92),(-651,-126),(-548,-134),(-495,-83),(-495,-74),(-568,-76),(-573,-81),(-588,-81),(-588,-76),(-641,-82)]
DRIVE=[(-592,-86.5),(-545,-86),(-532,-86),(-532,-79.5),(-570,-79.5),(-566,-70),(-588,-70),(-584,-80)]
def fix(f,x0,z0,w):
    I=cv2.imread(f); k=I.shape[1]/w; M=np.zeros(I.shape[:2],np.uint8); P=lambda L:np.array([[int((x-x0)*k*16),int((z-z0)*k*16)] for x,z in L])
    cv2.fillPoly(M,[P(YARD)],255,cv2.LINE_AA,4); cv2.fillPoly(M,[P(DRIVE)],0,cv2.LINE_AA,4); m=cv2.GaussianBlur(M.astype(np.float32)/255,(0,0),k)
    a=I.astype(np.float32); grey=np.clip((a[:,:,2]*1.0-a[:,:,1]*.93)/8,0,1) # what is green already stays
    t=np.array((78,152,132),np.float32); b=a.mean(2,keepdims=True)/152*t; q=(m*cv2.GaussianBlur(grey,(0,0),k))[...,None]
    cv2.imwrite(f,np.clip(a*(1-q)+b*q,0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,Q]) if q.max()>.05 else print('unchanged',f)
import os; Q=88; G=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../game/')
fix(G+'map.jpg',-1584,-848,3072)
for j in (0,1): fix(G+f'p1{j}.jpg',-816,-848+768*j,768)
