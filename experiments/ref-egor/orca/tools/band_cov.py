# band (face mask) coverage by support extrusions; loose (1.0 mm XY / 0.8 mm below) and strict (0.5 / 0.5)
import numpy as np, struct, pickle, sys, json
from scipy.spatial import cKDTree
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[80:84])[0]
    return np.array([struct.unpack('<9f',b[84+50*i+12:84+50*i+48]) for i in range(n)]).reshape(-1,3,3)
mesh,segs,rotf,maskf=sys.argv[1:5]
T=load(mesh)
if rotf!='-':
    R=np.loadtxt(rotf); T=T@R[:,:3].T; T[...,2]-=T[...,2].min()
    if np.linalg.det(R[:,:3])<0: T=T[:,[0,2,1]]   # mirror: keep outward normals
mask=np.load(maskf)
a,F=pickle.load(open(segs,'rb')); inv={v:k for k,v in F.items()}; fe=a[:,5]
ow=a[fe==inv['Outer wall']]; V=T.reshape(-1,3)
G=[];M=[]
for zc in np.linspace(V[:,2].max()*0.1,V[:,2].max()*0.9,9):
    G.append(ow[(ow[:,4]>zc-0.3)&(ow[:,4]<zc+0.3)][:,2:4]); M.append(V[(V[:,2]>zc-0.3)&(V[:,2]<zc+0.3)][:,:2])
G=np.vstack(G); M=np.vstack(M); d=(G.min(0)+G.max(0))/2-(M.min(0)+M.max(0))/2
for it in range(15):
    dist,ix=cKDTree(G).query(M+d); ok=dist<3; d+=np.median(G[ix[ok]]-(M[ok]+d),axis=0)
dist,_=cKDTree(G).query(M+d)
sup=a[np.isin(fe,[inv.get('Support',-9),inv.get('Support interface',-9)])]
pts=[]
for s in sup:
    L=np.hypot(s[2]-s[0],s[3]-s[1]); k=max(1,int(L/0.25)); t=np.linspace(0,1,k+1)
    pts.append(np.c_[s[0]+(s[2]-s[0])*t, s[1]+(s[3]-s[1])*t, np.full(k+1,s[4])])
P=np.vstack(pts); zr=np.round(P[:,2],3); zl=np.unique(zr); trees={zz:cKDTree(P[zr==zz][:,:2]) for zz in zl}
def cov(p,r,win):
    for zz in zl[(zl<=p[2]+0.01)&(zl>=p[2]-win)]:
        if trees[zz].query_ball_point(p[:2]+d,r): return True
    return False
n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); area=np.linalg.norm(n,axis=1)/2; nn=n/np.maximum(2*area,1e-12)[:,None]
l=np.where(mask)[0]; rng=np.random.default_rng(0); N=3000
pick=rng.choice(l,size=N,p=area[l]/area[l].sum()); u=rng.random((N,2)); m=u.sum(1)>1; u[m]=1-u[m]
S=T[pick,0]+u[:,:1]*(T[pick,1]-T[pick,0])+u[:,1:]*(T[pick,2]-T[pick,0])
ang=np.degrees(np.arccos(np.clip(-nn[pick,2],-1,1)))
L=np.array([cov(p,1.0,0.8) for p in S]); St=np.array([cov(p,0.5,0.5) for p in S])
zb=np.linspace(S[:,2].min(),S[:,2].max(),6)
out={'offset_xy':d.round(2).tolist(),'align_median_mm':round(float(np.median(dist)),3),'band_area_mm2':round(float(area[l].sum())),
 'band_z':[round(float(S[:,2].min()),1),round(float(S[:,2].max()),1)],
 'overhang_area_needing_support_at_31':round(float(area[l][(np.degrees(np.arccos(np.clip(-nn[l,2],-1,1)))<59)].sum())) ,
 'loose_pct':round(float(L.mean()*100),1),'strict_pct':round(float(St.mean()*100),1),
 'strict_by_z':[f'{zb[i]:.0f}-{zb[i+1]:.0f}:{St[(S[:,2]>=zb[i])&(S[:,2]<=zb[i+1])].mean()*100:.0f}%' for i in range(5)]}
if len(sys.argv)>5: np.save(sys.argv[5],np.c_[S,L,St])
print(json.dumps(out))
