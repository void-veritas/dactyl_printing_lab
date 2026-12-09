# Coverage of mesh down-facing clusters by support extrusions in a sliced G-code.
import numpy as np, struct, pickle, sys, json
from scipy.spatial import cKDTree
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[80:84])[0]
    return np.array([struct.unpack('<9f',b[84+50*i+12:84+50*i+48]) for i in range(n)]).reshape(-1,3,3)
mesh, segs, *rest = sys.argv[1:]
rot = np.loadtxt(rest[0]) if rest and rest[0]!="-" else None
T=load(mesh); cl=np.load('down_clusters.npy',allow_pickle=True)
if rot is not None: T=T@rot[:,:3].T; T[...,2]-=T[...,2].min()
a,F=pickle.load(open(segs,'rb')); inv={v:k for k,v in F.items()}
z=a[:,4]; fe=a[:,5]
# --- align mesh XY to gcode: outer-wall points vs mesh vertices within a z band (translation only)
ow=a[fe==inv['Outer wall']]
V=T.reshape(-1,3)
def band(z0,z1):
    g=ow[(ow[:,4]>z0)&(ow[:,4]<z1)][:,2:4]; m=V[(V[:,2]>z0)&(V[:,2]<z1)][:,:2]; return g,m
zs=np.linspace(V[:,2].max()*0.1,V[:,2].max()*0.9,9); G=[];M=[]
for zc in zs:
    g,m=band(zc-0.3,zc+0.3); G.append(g); M.append(m)
G=np.vstack(G); M=np.vstack(M)
d=(G.min(0)+G.max(0))/2-(M.min(0)+M.max(0))/2
for it in range(15):
    tr=cKDTree(G); dist,ix=tr.query(M+d); ok=dist<3
    d+=np.median(G[ix[ok]]-(M[ok]+d),axis=0)
dist,_=cKDTree(G).query(M+d)
res={'offset_xy':d.round(3).tolist(),'align_median_mm':float(np.median(dist)),'align_p90_mm':float(np.percentile(dist,90))}
# --- support points sampled along segments, binned per layer z
sup=a[np.isin(fe,[inv.get('Support',-9),inv.get('Support interface',-9)])]
pts=[]
for s in sup:
    L=np.hypot(s[2]-s[0],s[3]-s[1]); k=max(1,int(L/0.5))
    t=np.linspace(0,1,k+1); pts.append(np.c_[s[0]+(s[2]-s[0])*t, s[1]+(s[3]-s[1])*t, np.full(k+1,s[4])])
P=np.vstack(pts) if pts else np.zeros((0,3))
zl=np.unique(np.round(P[:,2],3)); trees={zz:cKDTree(P[np.round(P[:,2],3)==zz][:,:2]) for zz in zl}
def covered(p, r=1.0, win=0.8):
    for zz in zl[(zl<=p[2]+0.01)&(zl>=p[2]-win)]:
        if trees[zz].query_ball_point(p[:2]+d, r): return True
    return False
rng=np.random.default_rng(0)
n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); area=np.linalg.norm(n,axis=1)/2
out=[]
for ci,l in enumerate(cl[:10]):
    l=np.array(l,dtype=int); w=area[l]/area[l].sum(); N=min(1500,max(200,int(area[l].sum()/1.0)))
    pick=rng.choice(l,size=N,p=w); u=rng.random((N,2)); m=u.sum(1)>1; u[m]=1-u[m]
    S=T[pick,0]+u[:,:1]*(T[pick,1]-T[pick,0])+u[:,1:]*(T[pick,2]-T[pick,0])
    cv=np.array([covered(p) for p in S])
    if ci==0 and len(sys.argv)>4: np.save(sys.argv[4],np.c_[S,cv])
    zb=np.linspace(S[:,2].min(),S[:,2].max(),6)
    prof=[f'{zb[i]:.0f}-{zb[i+1]:.0f}:{cv[(S[:,2]>=zb[i])&(S[:,2]<=zb[i+1])].mean()*100:.0f}%' for i in range(5)]
    out.append({'cluster':ci,'area_mm2':round(float(area[l].sum())),'z':[round(float(S[:,2].min()),1),round(float(S[:,2].max()),1)],'covered_pct':round(float(cv.mean()*100),1),'by_z':prof})
res['clusters']=out; print(json.dumps(res,indent=0))
