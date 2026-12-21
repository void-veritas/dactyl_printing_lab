import numpy as np,trimesh
from scipy.spatial import cKDTree
from load import load,items
P=np.load('pts.npy'); 
zs=np.unique(P[:,2]); print('layers',len(zs),zs[:5],zs[-3:])
part=P[P[:,4]==0]; sup=P[P[:,4]==1]; itf=P[P[:,4]==2]
def bylayer(A): return {L:cKDTree(A[A[:,2]==L,:2]) for L in np.unique(A[:,2])}
Ts=bylayer(sup); Ti=bylayer(itf)
res={}
for k,(p,Tm) in enumerate(items):
    m,ps=load(p,Tm); ps=np.array(ps)
    n=m.face_normals; ov=90-np.degrees(np.arccos(np.clip(-n[:,2],-1,1)))
    pts,fi=trimesh.sample.sample_surface_even(m,int(m.area*3))
    # below contact: support layer within (z-0.5, z] ; lateral: same layer +-0.13
    def near(T,pts,r,dzlo,dzhi):
        best=np.full(len(pts),9.0)
        for L,t in T.items():
            kk=(pts[:,2]-L>=dzlo)&(pts[:,2]-L<=dzhi)
            if kk.any():
                d,_=t.query(pts[kk,:2]); idx=np.flatnonzero(kk); best[idx]=np.minimum(best[idx],d)
        return best
    dI=near(Ti,pts,0.5,-0.13,0.5); dS=near(Ts,pts,0.5,-0.13,0.5)
    np.savez(f'cls{k}.npz',pts=pts,fi=fi,dI=dI,dS=dS,ov=ov[fi],ps=ps[fi],n=n[fi])
    print(k,len(pts))
