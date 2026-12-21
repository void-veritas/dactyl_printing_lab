import numpy as np,sys
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
import trimesh
d=np.load(sys.argv[1]);V,F=d['V'],d['F'];V=V-V.min(0)
tm=trimesh.Trimesh(V,F,process=False)
a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]
n=np.cross(b-a,c-a);A=np.linalg.norm(n,axis=1)/2;n/=np.maximum(2*A,1e-12)[:,None]
cen=(a+b+c)/3;zc=cen[:,2];ang=np.degrees(np.arccos(np.clip(-n[:,2],-1,1)))
s=(n[:,2]<-0.01)&(zc>0.1)&(ang<60)
idx=np.where(s)[0]
vf={};rows=[];cols=[]
for k,i in enumerate(idx):
    for v in F[i]: vf.setdefault(v,[]).append(k)
for l in vf.values():
    for j in l[1:]: rows.append(l[0]);cols.append(j)
m=coo_matrix((np.ones(len(rows)),(rows,cols)),shape=(len(idx),)*2)
nc,lab=connected_components(m,directed=False)
# exterior test: cast ray from face centroid along normal (outward of material); if it escapes to infinity without hitting mesh -> exposed to outside world sideways/down.
# "interior of case" = ray from face going horizontally outward (n_xy) hits mesh again
res=[]
for L in range(nc):
    f=idx[lab==L];ar=A[f].sum()
    if ar<15: continue
    o=cen[f]+n[f]*0.05
    dxy=n[f].copy();dxy[:,2]=0;dxy/=np.maximum(np.linalg.norm(dxy,axis=1),1e-9)[:,None]
    hit=tm.ray.intersects_any(o,dxy)
    P=np.r_[a[f],b[f],c[f]]
    w=A[f]/A[f].sum()
    print(f'area {ar:5.0f}  ang {np.average(ang[f],weights=A[f]):3.0f}  x {P[:,0].min():3.0f}-{P[:,0].max():3.0f} y {P[:,1].min():3.0f}-{P[:,1].max():3.0f} z {P[:,2].min():4.1f}-{P[:,2].max():4.1f}  horiz-ray-hits-case {np.sum(w*hit)*100:3.0f}%')
