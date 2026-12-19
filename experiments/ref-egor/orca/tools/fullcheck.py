import numpy as np, pickle, trimesh, json, subprocess, sys
from scipy.spatial import cKDTree
n=sys.argv[1]
w=trimesh.load('../repo/experiments/ref-egor/stl/ref_print.stl',process=False); band=np.load('zoneBand.npy')
P='/Users/egor_prokhodtsev/claude_projects/dactyl_sim/venv/bin/python'
import os; env=dict(os.environ,XSPLIT='130',SIDE='L')
res={}
for m in ['xsup_boss1','xsup_lipoh','zoneBand']:
    d=json.loads(subprocess.run([P,'-I','band_cov.py','../repo/experiments/ref-egor/stl/ref_print.stl',f'out/{n}/segs.pkl','-',m+'.npy'],capture_output=True,text=True,env=env).stdout)
    res[m]=(d['strict_pct'],d['loose_pct']); off=np.array(d['offset_xy'])
a,F=pickle.load(open(f'out/{n}/segs.pkl','rb')); inv={v:k for k,v in F.items()}; z=a[:,4]
L1=a[np.isclose(z,z.min())]
bf=band&(w.triangles_center[:,2]<0.6); bp=w.triangles[bf].reshape(-1,3); bp=bp[bp[:,2]<0.3][:,:2]+off
br=L1[L1[:,5]==inv['Brim']] if 'Brim' in inv else np.zeros((0,6))
res['brim_len_first_layer']=round(float(np.hypot(br[:,2]-br[:,0],br[:,3]-br[:,1]).sum())) if len(br) else 0
if len(br):
    t=cKDTree(np.r_[br[:,0:2],br[:,2:4]]); dd,_=t.query(bp); res['band_edge_to_brim_mm']=[round(float(dd.min()),2),round(float(np.median(dd)),2)]
print(n,json.dumps(res))
