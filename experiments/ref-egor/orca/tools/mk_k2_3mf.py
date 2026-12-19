# Re-orient plate 19's object (3MF build item objectid=4) into the K2 orientation, keeping its painted support enforcers.
import re, numpy as np, struct, sys
src='x/3D/3dmodel.model'; s=open(src).read()
m=re.search(r'(<item objectid="4" [^>]*transform=")([^"]+)(")',s); v=list(map(float,m.group(2).split()))
A=np.array(v[:9]).reshape(3,3).T; tr=np.array(v[9:])          # 3MF row-vector -> column-vector
Rt=np.load('R_ref_k2.npy'); R=Rt[:,:3]
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[80:84])[0]
    return np.array([struct.unpack('<9f',b[84+50*i+12:84+50*i+48]) for i in range(n)]).reshape(-1,3)
W=load('exp/obj_2_cygnus_3x5_top (1).stl')                    # world coords as placed on plate 19
c=(W.min(0)+W.max(0))/2
K=W@R.T; kc=(K.min(0)+K.max(0))/2
shift=np.array([c[0]-kc[0],c[1]-kc[1],-K.min(0)[2]])
A2=R@A; tr2=R@tr+shift
nv=list(A2.T.reshape(-1))+list(tr2)
s2=s[:m.start(2)]+' '.join('%.9g'%x for x in nv)+s[m.end(2):]
open(sys.argv[1],'w').write(s2); print('old',m.group(2)); print('new',' '.join('%.9g'%x for x in nv))
