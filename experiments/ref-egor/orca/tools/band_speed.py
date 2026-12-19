# outer-wall feedrate on the band: share of outer-wall length near band samples printed at each speed
import re, numpy as np, sys, json
from scipy.spatial import cKDTree
g, bandpts, off = sys.argv[1], np.load(sys.argv[2]), np.array(json.loads(sys.argv[3]))
rx=re.compile(r'([XYZEF])(-?[\d.]+)'); x=y=z=0.0; F=0.0; feat=''; rows=[]; fan=0.0
for l in open(g):
    if l.startswith('; FEATURE:'): feat=l[10:].strip(); continue
    if l.startswith('M106') and (' P' not in l.split(';')[0] or ' P1 ' in l.split(';')[0]+' '):
        m=re.search(r'S(\d+(?:\.\d+)?)',l.split(';')[0]); fan=float(m.group(1))/255*100 if m else fan
    if l.startswith('G1 '):
        d=dict(rx.findall(l.split(';')[0])); nx=float(d.get('X',x)); ny=float(d.get('Y',y)); nz=float(d.get('Z',z)); F=float(d.get('F',F))
        if feat=='Outer wall' and float(d.get('E',0))>0 and (nx!=x or ny!=y): rows.append(((x+nx)/2,(y+ny)/2,nz,np.hypot(nx-x,ny-y),F/60,fan))
        x,y,z=nx,ny,nz
R=np.array(rows); S=bandpts[:,:3].copy(); S[:,:2]+=off
t=cKDTree(np.c_[R[:,0],R[:,1],R[:,2]*3]); near=np.zeros(len(R),bool)
for i in t.query_ball_point(np.c_[S[:,0],S[:,1],S[:,2]*3],0.8):
    near[i]=True
L=R[near,3]; v=R[near,4]
out={b:round(float(L[(v>lo)&(v<=hi)].sum()/L.sum()*100),1) for b,(lo,hi) in {'<=5':(0,5.01),'<=25':(0,25.01),'5-10':(5.01,10.01),'10-20':(10.01,20.01),'20-40':(20.01,40.01),'>40':(40.01,1e9)}.items()}
fanw=float((R[near,5]*L).sum()/L.sum())
print(json.dumps({'band_fan_pct_lenweighted':round(fanw,1),'band_outer_wall_len_mm':round(float(L.sum())),'speed_share_pct':out}))
