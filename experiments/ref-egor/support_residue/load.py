import re,numpy as np,trimesh
def load(path,T):
    s=open(path).read()
    V=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',s),float)
    tris=re.findall(r'<triangle ([^/]*)/>',s)
    F=np.array([[int(re.search(r'\bv%d="(\d+)"'%k,t).group(1)) for k in (1,2,3)] for t in tris])
    ps=[ (re.search(r'paint_supports="([^"]*)"',t).group(1) if 'paint_supports' in t else '') for t in tris]
    M=np.array(T.split(),float); A=M[:9].reshape(4,3)[:3].T if False else None
    m=M.reshape(4,3)  # 3mf: m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32 (row vectors)
    R=m[:3]; t=m[3]
    W=V@R+t
    if np.linalg.det(R)<0: F=F[:,::-1]
    return trimesh.Trimesh(W,F,process=False),ps
items=[('/tmp/v3/3D/Objects/cygnus_3x5_top FULL (outer wall 25, overhangs 15 and 10)_5.model',"-0.132130233 -0.501031009 0.855283303 -0.991232365 0.066794832 -0.114003723 -9.10443152e-06 -0.86284783 -0.505463769 98.157371 143.344858 70.227688"),
('/tmp/v3/3D/Objects/cygnus_3x5_top MIRROR FULL (outer wall 25, overhangs 15 and 10)_6.model',"0.0582666704 -0.514874223 0.855283303 0.990469362 -0.0772890298 -0.114003723 -0.124801595 -0.853774525 -0.505463769 174.968366 142.811757 70.2276876")]
