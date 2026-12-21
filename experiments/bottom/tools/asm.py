import re,numpy as np,trimesh
S='/tmp/src/3D/Objects/'
def load(f,oid,off):
    t=open(S+f).read();ob=re.search(r'<object id="%s".*?</object>'%oid,t,re.S).group(0)
    V=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',ob),float)+off
    F=np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',ob),int)
    return trimesh.Trimesh(V,F,process=False)
top=load('object_20.model',3,[47.6387,27.0499,-7.2425])
bot=load('object_23.model',5,[47.6387,17.9682,-7.2425])
print('top bounds',top.bounds.round(2));print('bot bounds',bot.bounds.round(2))
print('watertight',top.is_watertight,bot.is_watertight)
# Y is up. bottom rim: vertices with y> 30
rim=bot.vertices[bot.vertices[:,1]>bot.bounds[1,1]-6]
cp,dist,_=trimesh.proximity.closest_point(top,rim)
inside=top.contains(rim) if top.is_watertight else None
print('rim verts',len(rim),'dist to top: min %.3f med %.3f p90 %.3f max %.3f'%(dist.min(),np.median(dist),np.percentile(dist,90),dist.max()))
if inside is not None: print('rim verts inside top solid',inside.sum())
# interference volume
try:
    i=trimesh.boolean.intersection([top,bot]);print('intersection vol',i.volume)
except Exception as e: print('bool fail',e)
np.save('rim_d.npy',np.c_[rim,dist])
