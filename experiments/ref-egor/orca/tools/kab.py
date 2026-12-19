import struct, numpy as np
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[80:84])[0]
    return np.array([struct.unpack('<9f',b[84+50*i+12:84+50*i+48]) for i in range(n)]).reshape(-1,3)
A=load('exp/obj_2_cygnus_3x5_top (1).stl'); R0=load('../repo/experiments/ref-egor/stl/ref_print.stl'); K=load('../repo/experiments/ref-egor/stl/k2_print.stl')
def kab(P,Q):
    pc,qc=P.mean(0),Q.mean(0); H=(P-pc).T@(Q-qc); U,S,Vt=np.linalg.svd(H); d=np.sign(np.linalg.det(Vt.T@U.T))
    R=Vt.T@np.diag([1,1,d])@U.T; t=qc-R@pc; return R,t,np.abs((P@R.T+t)-Q).max()
for nm,(P,Q) in {'exp->ref':(A,R0),'ref->k2':(R0,K),'exp->k2':(A,K)}.items():
    R,t,e=kab(P,Q); print(nm,'maxerr %.4f det %.3f'%(e,np.linalg.det(R)))
    if nm=='ref->k2': np.save('R_ref_k2.npy',np.hstack([R,t[:,None]])); print(np.round(R,4))
