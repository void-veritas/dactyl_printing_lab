import numpy as np,pickle,shapely
from shapely.ops import unary_union
from shapely import affinity
A,B=pickle.load(open('foot.pkl','rb'))
def first(npz):
    d=np.load(npz);V=d['V']-d['V'].min(0);F=d['F']
    z=V[F][:,:,2]
    tri=[shapely.Polygon(V[f][:,:2]) for f,zz in zip(F,z) if zz.max()<0.3]
    return unary_union([t.buffer(0.01) for t in tri if t.area>1e-6]).buffer(-0.01)
A1=first('obj6.npz');B1=first('obj10.npz');print('first layer areas',A1.area,B1.area)
best=None
for ra in range(0,360,15):
  a=affinity.rotate(A,ra,origin=(0,0));a1=affinity.rotate(A1,ra,origin=(0,0))
  for rb in range(0,360,15):
    b=affinity.rotate(B,rb,origin=(0,0));b1=affinity.rotate(B1,rb,origin=(0,0))
    ab=a.bounds;bb=b.bounds
    for dx in np.arange(-140,141,4):
      for dy in np.arange(-140,141,4):
        bt=affinity.translate(b,dx-bb[0]+ab[0],dy-bb[1]+ab[1])
        U=a.union(bt).buffer(5)  # brim margin approx
        x0,y0,x1,y1=U.bounds
        if x1-x0>254 or y1-y0>254: continue
        if a.distance(bt)<4: continue
        bt1=affinity.translate(b1,dx-bb[0]+ab[0],dy-bb[1]+ab[1])
        if a1.buffer(5).intersects(bt1.buffer(5)): continue
        sc=max(x1-x0,y1-y0)
        if best is None or sc<best[0]: best=(sc,ra,rb,dx,dy,(x1-x0,y1-y0))
  print(ra,best,flush=True) if ra%90==0 else None
print(best)
