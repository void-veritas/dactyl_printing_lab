import numpy as np,pickle,shapely,trimesh,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from shapely import affinity
from shapely.ops import unary_union
A,B=pickle.load(open('foot.pkl','rb'))
b=affinity.rotate(B,15,origin=(0,0));ab=A.bounds;bb=b.bounds
tx,ty=60-bb[0]+ab[0],-88-bb[1]+ab[1]
bt=affinity.translate(b,tx,ty)
U=A.union(bt);x0,y0,x1,y1=U.bounds
# center on bed 256 leave room
H=trimesh.load('holder_print.stl');Hp=shapely.Polygon(H.vertices[:,:2]).convex_hull
hb=shapely.MultiPoint(H.vertices[:,:2]).convex_hull
sx=(256-(x1-x0))/2-x0; sy=(256-(y1-y0))/2-y0
A2=affinity.translate(A,sx,sy);B2=affinity.translate(bt,sx,sy)
occ=A2.union(B2).buffer(8)
# find spots for 2 holders (33x34) inside bed margin 8
spots=[]
for x in np.arange(8,256-8-34,2):
  for y in np.arange(8,256-8-35,2):
    r=shapely.box(x,y,x+33,y+34)
    if not r.intersects(occ) and all(not r.buffer(8).intersects(s) for s in spots): spots.append(r)
    if len(spots)==2: break
  if len(spots)==2: break
print('A shift',sx,sy,'B rot15 shift',tx+sx,ty+sy,'holders',[s.bounds for s in spots])
pickle.dump(dict(sx=sx,sy=sy,tx=tx+sx,ty=ty+sy,spots=[s.bounds for s in spots]),open('layout.pkl','wb'))
fig,ax=plt.subplots(figsize=(6,6))
for g,c in [(A2,'C0'),(B2,'C1')]+[(s,'C2') for s in spots]:
  for p in getattr(g,'geoms',[g]): ax.fill(*p.exterior.xy,alpha=.5,color=c)
ax.plot([0,256,256,0,0],[0,0,256,256,0],'k');ax.set_aspect('equal');plt.savefig('layout.png',dpi=60)
