import numpy as np, struct, json, sys
from scipy.spatial.transform import Rotation as Rot
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[80:84])[0]
    return np.array([struct.unpack('<9f',b[84+50*i+12:84+50*i+48]) for i in range(n)]).reshape(-1,3,3)
T0=load('../repo/experiments/ref-egor/stl/ref_print.stl'); band=np.load('zoneBand.npy')
R=np.loadtxt('R_ref_k2.txt')[:,:3]; rv=Rot.from_matrix(R).as_rotvec(); ang=np.linalg.norm(rv); ax=rv/ang
axh=ax.copy(); axh[2]=0; axh/=np.linalg.norm(axh)
print('ref->K2: angle %.1f deg, axis %s (horizontal part %.2f)'%(np.degrees(ang),ax.round(3),np.linalg.norm(ax[:2])))
res=[]
def stats(name,Rm):
    T=T0@Rm.T; T=T-T.reshape(-1,3).min(0)
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); A=np.linalg.norm(n,axis=1)/2; n/=np.maximum(2*A,1e-12)[:,None]
    a=np.degrees(np.arccos(np.clip(-n[:,2],-1,1)))      # 0 = ceiling, 90 = vertical, 180 = floor-up
    wb=A[band]; ab=a[band]
    dist={f'{lo}-{hi}':round(float(wb[(ab>=lo)&(ab<hi)].sum())) for lo,hi in [(0,31),(31,45),(45,60),(60,90),(90,181)]}
    zmin=T[...,2].min(1)
    contact=float(A[(T[...,2].max(1)<0.05)&(n[:,2]<-0.99)].sum())   # flat faces lying on the bed
    up=n[:,2]>0; slope_up=np.degrees(np.arccos(np.clip(n[:,2],-1,1)))
    flat_up=float(A[up&(slope_up<15)&(T.mean(1)[:,2]>0.5)].sum())
    allover=float(A[(a<31)&(T.mean(1)[:,2]>0.3)].sum())
    r=dict(name=name,band_by_angle_from_horizontal=dist,band_needs_support_at_31=dist['0-31'],bed_contact_mm2=round(contact),
           upfacing_lt15deg_mm2=round(flat_up),part_faces_flatter_than_31_mm2=round(allover),height=round(float(T[...,2].max()),1))
    res.append(r); print(json.dumps(r))
    return T
stats('ref',np.eye(3))
for deg in [10,15,20,25,30]:
    stats(f'slerp{deg}',Rot.from_rotvec(ax*np.radians(deg)).as_matrix())
    stats(f'hor{deg}',Rot.from_rotvec(axh*np.radians(deg)).as_matrix())
stats('k2',R)
json.dump(dict(axis=ax.tolist(),axis_horizontal=axh.tolist(),total_deg=float(np.degrees(ang)),runs=res),open('tilt.json','w'),indent=1)
