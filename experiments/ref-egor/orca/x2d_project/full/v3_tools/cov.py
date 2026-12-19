import sys,numpy as np,trimesh
sys.path.insert(0,'/home/claude/dactyl_printing_lab/scripts')
import zone_support_check as z
from scipy.spatial import cKDTree
from load import *
S=z.parse('/home/claude/dactyl_printing_lab/experiments/ref-egor/orca/x2d_project/full/FULL_2up_v2_arc.gcode.gz')
S_=np.array([s[:5] for s in S]); T=np.array([s[6] for s in S])
print(set(T))
sup=np.isin(T,list(z.SUP)); ow=T=='Outer wall'
sp=z.densify([tuple(s)+(0,'') for s in S_[sup]],0.25)
np.save('sup_pts.npy',sp)
for k,(p,Tm) in enumerate(items):
    m,ps=load(p,Tm)
    # alignment residual: outer wall points near this object vs mesh surface
    o=z.densify([tuple(s)+(0,'') for s in S_[ow]],1.0)
    lo,hi=m.bounds; sel=(o[:,0]>lo[0]-2)&(o[:,0]<hi[0]+2)&(o[:,1]>lo[1]-2)&(o[:,1]<hi[1]+2)
    q=o[sel][::50]; cp,d,_=trimesh.proximity.closest_point(m,q)
    print('obj',k,'align median',np.median(d).round(3))
