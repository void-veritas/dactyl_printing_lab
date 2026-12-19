import numpy as np, struct, re
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[80:84])[0]
    return np.array([struct.unpack('<9f',b[84+50*i+12:84+50*i+48]) for i in range(n)]).reshape(-1,3,3)
T=load('../repo/experiments/ref-egor/stl/ref_print.stl'); cl=np.load('down_clusters.npy',allow_pickle=True)
R=np.loadtxt('R_ref_k2.txt')[:,:3]
n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); A=np.linalg.norm(n,axis=1)/2; n/=np.maximum(2*A,1e-12)[:,None]
nk=n@R.T
# paint
s=open('x/3D/Objects/object_20.model').read()
tris=re.findall(r'<triangle ([^/]*)/>',s); print('triangles in object file',len(tris))
painted=np.array(['paint_supports' in t for t in tris])
# verify order: compare object-file vertex count geometry is local; check via edge lengths
vs=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',s),float)
tv=np.array([list(map(int,re.findall(r'v[123]="(\d+)"',t))) for t in tris])
L1=np.linalg.norm(vs[tv[:,1]]-vs[tv[:,0]],axis=1); L2=np.linalg.norm(T[:,1]-T[:,0],axis=1)
print('edge-length match (same triangle order):',np.abs(L1-L2).max() if len(L1)==len(L2) else 'diff count')
ov=lambda nz: np.degrees(np.arcsin(np.clip(-nz,-1,1)))  # angle of face below horizontal... overhang angle from horizontal = 90-angle(normal,-z)
for ci,l in enumerate(cl[:10]):
    l=np.array(l,int); w=A[l]
    need_ref=(n[l,2]<-np.cos(np.radians(59))); need_k2=(nk[l,2]<-np.cos(np.radians(59)))
    print(f'c{ci} area {w.sum():.0f}  ref: needs-support {w[need_ref].sum()/w.sum()*100:.0f}%  k2: needs-support {w[need_k2].sum()/w.sum()*100:.0f}% mean nz ref {np.average(n[l,2],weights=w):.2f} k2 {np.average(nk[l,2],weights=w):.2f}  painted {w[painted[l]].sum():.0f} mm2')
pa=painted
print('painted total area %.0f mm2; in top-10 clusters %.0f'%(A[pa].sum(), sum(A[np.array(l,int)][pa[np.array(l,int)]].sum() for l in cl[:10])))
c=T.mean(1)[pa]; print('painted centroid bbox',c.min(0).round(1),c.max(0).round(1))
