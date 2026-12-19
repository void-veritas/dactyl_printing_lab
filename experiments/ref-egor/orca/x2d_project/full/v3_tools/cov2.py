import numpy as np,trimesh
from scipy.spatial import cKDTree
from load import *
sp=np.load('sup_pts.npy'); zs=np.unique(sp[:,2]); trees={L:cKDTree(sp[sp[:,2]==L,:2]) for L in zs}
def supported(pts,r=0.5,dz=0.5):
    ok=np.zeros(len(pts),bool)
    for L in zs:
        k=(pts[:,2]>L-1e-3)&(pts[:,2]<=L+dz)
        if k.any():
            d,_=trees[L].query(pts[k,:2]); ok[np.flatnonzero(k)[d<=r]]=True
    return ok
res={}
for k,(p,Tm) in enumerate(items):
    m,ps=load(p,Tm); ps=np.array(ps)
    n=m.face_normals; ov=90-np.degrees(np.arccos(np.clip(-n[:,2],-1,1)))
    a=m.area_faces
    cand=np.flatnonzero(ov>=30)
    sub=m.submesh([cand],append=True)
    pts,fi=trimesh.sample.sample_surface_even(sub,int(a[cand].sum()*4))
    face=cand[fi]; ok=supported(pts)
    fs=np.zeros(len(m.faces)); fc=np.zeros(len(m.faces))
    np.add.at(fs,face,ok); np.add.at(fc,face,1)
    frac=np.where(fc>0,fs/np.maximum(fc,1),np.nan)
    np.save(f'frac{k}.npy',frac)
    blk=ps=='8'; enf=ps!=''; enf&=~blk
    for nm,msk in [('band(blocker)',blk),('enforced',enf),('other',~blk&~enf)]:
        for lo in (30,45,60):
            s=msk&(ov>=lo)&(fc>0)
            A=a[s].sum(); U=(a[s]*(1-frac[s])).sum()
            print(k,nm,f'ov>={lo}',round(A),'unsupported',round(U))
