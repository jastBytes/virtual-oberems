# Downloads the CC0 source materials (Poly Haven, ambientCG) into raw/. Run inside raw/: python3 ../dl.py
import sys; sys.path.insert(0,'..')
from fetch import run
import json,urllib.request,zipfile,os,cv2,numpy as np
J=lambda u: json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'oberems-game'}),timeout=60))
Q=[]
for k in 'plastered_wall brown_planks_03 roof_slates_03 concrete_wall_008 brick_wall_10 clay_roof_tiles_03 roof_tiles_14 asphalt_04 concrete_pavers_02 forest_leaves_02 brown_mud_leaves_01 bark_brown_02 withered_grass rock_face_03 grass_ground leafy_grass'.split():
    f=J('https://api.polyhaven.com/files/'+k)
    for m,n in (('Diffuse','d'),('nor_gl','n'),('Rough','r')):
        if m in f: Q.append((f[m]['1k']['jpg']['url'],f'{k}_{n}.jpg'))
        else: print(k,'no',m,list(f)[:12])
for k in ('fir_tree_01','pine_tree_01','island_tree_01','island_tree_02','fir_sapling_medium','jacaranda_tree'):
    f=J('https://api.polyhaven.com/files/'+k); g=f['gltf']['1k']['gltf']; inc=g['include']; print(k,[(n.split('/')[-1],v['size']) for n,v in inc.items()])
    for n,v in inc.items():
        if any(w in n for w in('twig','leaf','leaves','branch')) and ('diff' in n or 'alpha' in n): Q.append((v['url'],f'm_{n.split("/")[-1]}'))
for k in 'Foliage001 Foliage002 Foliage003 Foliage004 Foliage006 Foliage008 LeafSet001 LeafSet005 LeafSet010 LeafSet016 LeafSet019 LeafSet022 LeafSet024 PineNeedles001 Grass001 Grass004'.split(): Q.append((f'https://ambientcg.com/get?file={k}_1K-JPG.zip',f'{k}.zip'))
Q.append(('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/kloofendal_48d_partly_cloudy_puresky_2k.hdr','sky.hdr'))
print(run(Q)); T=[]
for f in sorted(os.listdir('.')):
    a=None
    if f.endswith('.zip'):
        z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith('_Color.jpg')]; o=[x for x in z.namelist() if x.endswith('_Opacity.jpg')]
        for x in z.namelist():
            if x.endswith(('_Color.jpg','_Opacity.jpg','_NormalGL.jpg')): open(os.path.basename(x),'wb').write(z.read(x))
        if n: a=cv2.imread(os.path.basename(n[0]))
        if o and a is not None: a=(a*(cv2.imread(os.path.basename(o[0]))/255.)).astype(np.uint8)
    elif f.startswith('m_') and 'diff' in f: a=cv2.imread(f)
    if a is not None: a=cv2.resize(a,(300,300)); cv2.putText(a,f[:34],(3,16),0,.5,(0,255,255),1); T.append(a)
while len(T)%6: T.append(T[0]*0)
cv2.imwrite('preview/z.png',np.vstack([np.hstack(T[i:i+6]) for i in range(0,len(T),6)]))
