import sys,numpy as np,trimesh
sys.path.insert(0,'/home/claude/dactyl_printing_lab/scripts')
import zone_support_check as z
from shapely.geometry import LineString, Polygon, MultiPoint
from shapely.ops import unary_union
from scipy.spatial import cKDTree
g,meshf,zonef,dx,dy=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),float(sys.argv[5])
m=trimesh.load(meshf,process=False); m.apply_translation([dx,dy,0])
Z=np.load(zonef); pts,_=trimesh.sample.sample_surface_even(m.submesh([np.flatnonzero(Z)],append=True),20000)
S=z.parse(g); mod=[s for s in S if s[6] not in z.SUP and s[6] not in ('Brim','Skirt','Custom','?')]
by={}
for s in mod: by.setdefault(round(s[4],3),[]).append(s)
zs=sorted(by); tot=0;miss=0;rows=[]
for i,zz in enumerate(zs):
  if i%3 or i==0: continue
  near=pts[np.abs(pts[:,2]-(zz-0.06))<0.06]
  if len(near)<3: continue
  sec=m.section(plane_origin=[0,0,zz-0.06],plane_normal=[0,0,1])
  if sec is None: continue
  p2,_=sec.to_2D(to_2D=np.eye(4)); poly=unary_union(list(p2.polygons_full))
  roi=MultiPoint(near[:,:2]).buffer(1.5)
  A=poly.intersection(roi)
  D=unary_union([LineString([(a[0],a[1]),(a[2],a[3])]).buffer(a[5]/2,quad_segs=4) for a in by[zz]])
  M=A.difference(D)
  tot+=A.area;miss+=M.area;rows.append((zz,round(A.area,2),round(M.area,2)))
print(g.split('/')[-1],'rim-neighbourhood area',round(tot,1),'missing',round(miss,1),f'{100*miss/max(tot,1e-9):.1f}%')
r=np.array(rows); 
for lo in range(50,160,10):
  k=(r[:,0]>=lo)&(r[:,0]<lo+10)
  if k.any(): print(f' z{lo}-{lo+10}: {100*r[k,2].sum()/r[k,1].sum():.1f}% missing of {r[k,1].sum():.0f}')
