import struct, numpy as np, sys
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[80:84])[0]
    return np.array([struct.unpack('<9f',b[84+50*i+12:84+50*i+48]) for i in range(n)]).reshape(-1,3,3)
T=load(sys.argv[1])
n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(n,axis=1)/2; n=n/np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]
c=T.mean(1)
down=(n[:,2]< -np.cos(np.radians(59))) & (c[:,2]>0.3)   # needs support at 31deg threshold
print('mesh bbox',T.reshape(-1,3).min(0).round(2),T.reshape(-1,3).max(0).round(2))
# connected components of down faces by shared vertices
idx=np.where(down)[0]
V={}
key=lambda p:tuple(np.round(p,3))
parent=list(range(len(idx)))
def f(i):
    while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
    return i
for k,t in enumerate(idx):
    for p in T[t]:
        kk=key(p)
        if kk in V: parent[f(k)]=f(V[kk])
        else: V[kk]=k
comp={}
for k,t in enumerate(idx): comp.setdefault(f(k),[]).append(t)
cl=sorted(comp.values(),key=lambda l:-a[l].sum())
out=[]
for i,l in enumerate(cl[:15]):
    P=T[l].reshape(-1,3)
    print(i,'area %.0f mm2'%a[l].sum(),'n',len(l),'min',P.min(0).round(1),'max',P.max(0).round(1),'mean nz %.2f'%n[l,2].mean())
np.save('down_clusters.npy',np.array([np.array(l) for l in cl[:15]],dtype=object),allow_pickle=True)
