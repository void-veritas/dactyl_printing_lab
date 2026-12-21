import numpy as np
from scipy.spatial import cKDTree
P=np.load('pts.npy'); sup=P[P[:,4]==1]; itf=P[P[:,4]==2]
def bylayer(A): return {float(L):cKDTree(A[A[:,2]==L,:2]) for L in np.unique(A[:,2])}
Ts=bylayer(sup); Ti=bylayer(itf)
def near(T,pts,dzlo,dzhi):
    best=np.full(len(pts),9.0)
    for L,t in T.items():
        kk=(pts[:,2]-L>dzlo)&(pts[:,2]-L<=dzhi)
        if kk.any():
            d,_=t.query(pts[kk,:2]); idx=np.flatnonzero(kk); best[idx]=np.minimum(best[idx],d)
    return best
for k in (0,1):
    d=dict(np.load(f'cls{k}.npz')); pts=d['pts']
    d['Ib']=near(Ti,pts,0.0,0.25); d['Sb']=near(Ts,pts,0.0,0.25)
    d['Il']=near(Ti,pts,-0.07,0.0); d['Sl']=near(Ts,pts,-0.07,0.0)
    np.savez(f'c2_{k}.npz',**d)
    ov=d['ov'];A=1/3
    Ib=d['Ib']<=0.4; Sb=(d['Sb']<=0.4)&~Ib; Sl=(d['Sl']<=0.6)&~Ib&~Sb; Il=(d['Il']<=0.6)
    for lo,hi in [(-90,0),(0,30),(30,45),(45,60),(60,91)]:
        m=(ov>=lo)&(ov<hi)
        print(k,f'ov {lo}..{hi}: area {m.sum()*A:.0f} I-below {(Ib&m).sum()*A:.0f} GF-below {(Sb&m).sum()*A:.0f} GF-side {(Sl&m).sum()*A:.0f} I-side {(Il&m).sum()*A:.0f}')
