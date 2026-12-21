import re,sys,numpy as np
S='/tmp/src/'
m=open(S+'3D/3dmodel.model').read()
def T(s):
    v=list(map(float,s.split()));M=np.eye(4);M[:3,:3]=np.array(v[:9]).reshape(3,3).T;M[:3,3]=v[9:12];return M
def mesh(path,oid):
    t=open(S+path.lstrip('/')).read()
    ob=re.search(r'<object id="%s".*?</object>'%oid,t,re.S).group(0)
    V=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',ob),float)
    F=np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',ob),int)
    P=re.findall(r'<triangle [^>]*?(paint_supports="[^"]*")',ob)
    return V,F,len(P)
items={i.group(1):T(i.group(2)) for i in re.finditer(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"',m)}
out={}
for oid in sys.argv[1:]:
    ob=re.search(r'<object id="%s"[^>]*>(.*?)</object>'%oid,m,re.S).group(1)
    comps=re.findall(r'p:path="([^"]+)" objectid="(\d+)"[^>]*transform="([^"]+)"',ob)
    for path,cid,ct in comps:
        V,F,np_=mesh(path,cid)
        M=items[oid]@T(ct)
        W=(np.c_[V,np.ones(len(V))]@M.T)[:,:3]
        print(oid,path,len(F),'paint',np_,'det',round(np.linalg.det(M[:3,:3]),3),'min',W.min(0).round(1),'max',W.max(0).round(1))
        np.savez(f'/tmp/work/obj{oid}.npz',V=W,F=F)
