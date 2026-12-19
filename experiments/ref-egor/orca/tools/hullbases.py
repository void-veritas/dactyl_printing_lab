import numpy as np, trimesh, json
from scipy.spatial.transform import Rotation as Rot
m=trimesh.load('../repo/experiments/ref-egor/stl/ref_print.stl'); band=np.load('zoneBand.npy')
T0=m.triangles; h=m.convex_hull
A0=m.area_faces
out=[]
for fi,(fa,nrm) in enumerate(zip(h.facets_area,h.facets_normal)):
    if fa<60: continue
    # rotation taking nrm to -z (minimal)
    r,_=Rot.align_vectors([[0,0,-1]],[nrm]); Rm=r.as_matrix()
    T=T0@Rm.T; T=T-T.reshape(-1,3).min(0)
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]
    a=np.degrees(np.arccos(np.clip(-n[:,2],-1,1)))
    wb=A0[band]; ab=a[band]
    contact=float(A0[(T[...,2].max(1)<0.05)].sum())
    tilt=np.degrees(np.arccos(np.clip(-nrm[2],-1,1)))
    allover=float(A0[(a<31)&(T.mean(1)[:,2]>0.3)].sum()); flatup=float(A0[(n[:,2]>np.cos(np.radians(15)))&(T.mean(1)[:,2]>0.5)].sum())
    out.append(dict(facet=fi,hull_facet_area=round(float(fa)),tilt_from_ref_deg=round(float(tilt),1),bed_contact_mm2=round(contact),
      band_lt31=round(float(wb[ab<31].sum())),band_31_45=round(float(wb[(ab>=31)&(ab<45)].sum())),band_45_60=round(float(wb[(ab>=45)&(ab<60)].sum())),band_ge60=round(float(wb[ab>=60].sum())),
      part_lt31_mm2=round(allover),upfacing_lt15_mm2=round(flatup),height=round(float(T[...,2].max()),1),rotvec_deg=(r.as_rotvec()*180/np.pi).round(2).tolist()))
out.sort(key=lambda r:r['tilt_from_ref_deg'])
for r in out: print(json.dumps(r))
json.dump(out,open('hullbases.json','w'),indent=1)
