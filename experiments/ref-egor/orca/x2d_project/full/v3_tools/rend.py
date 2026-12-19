import numpy as np,trimesh,sys
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import matplotlib.patches as mp
from load import *
m,ps=load(*items[0]); ps=np.array(ps); frac=np.nan_to_num(np.load('frac0.npy'),nan=1)
V=m.vertices;F=m.faces;N=m.face_normals;C=m.triangles_center
ov=90-np.degrees(np.arccos(np.clip(-N[:,2],-1,1)))
blk=ps=='8'; enf=(ps!='')&~blk
uns=np.load('ledge0.npy')
supd=(ov>=30)&(frac>=0.5)
def view(ax,d,up,title):
  d=np.array(d,float);d/=np.linalg.norm(d); u=np.array(up,float);u-=d*(u@d);u/=np.linalg.norm(u); r=np.cross(u,d)
  X=np.c_[V@r,V@u]; depth=C@d; vis=(N@d)<0
  idx=np.flatnonzero(vis); idx=idx[np.argsort(-depth[idx])]
  sh=np.clip(-(N@d),0,1)*0.6+0.35
  col=np.c_[np.repeat(sh[:,None],3,1)*0.8,np.ones(len(F))]
  for msk,c in [(supd,[0.3,0.8,0.3]),(enf,[0.1,0.6,0.1]),(blk,[0.25,0.4,0.95]),(uns,[0.95,0.15,0.1])]:
    col[msk,:3]=np.array(c)*(0.55+0.45*sh[msk,None])
  ax.add_collection(PolyCollection(X[F[idx]],facecolors=col[idx],edgecolors='none'))
  ax.set_xlim(X[:,0].min(),X[:,0].max());ax.set_ylim(X[:,1].min(),X[:,1].max());ax.set_aspect('equal');ax.axis('off');ax.set_title(title,fontsize=12)
views=[([0.3,-0.6,0.75],[0,0,1],'снизу-спереди'),([0.0,0.6,0.8],[0,0,1],'снизу-сзади'),([1,0,0.3],[0,0,1],'сбоку'),([-1,0,0.3],[0,0,1],'с другого бока')]
fig,axs=plt.subplots(1,4,figsize=(24,9))
for ax,(d,u,t) in zip(axs,views): view(ax,d,u,t)
fig.legend(handles=[mp.Patch(color=c,label=l) for c,l in [((0.95,0.15,0.1),'внутренняя кромка вдоль полосы (сейчас без опоры)'),((0.25,0.4,0.95),'полоса (запрет опор)'),((0.1,0.6,0.1),'твоя покраска (опора есть)'),((0.3,0.8,0.3),'нависание с опорой')]],loc='lower center',ncol=4,fontsize=12)
plt.savefig(sys.argv[1],dpi=70,bbox_inches='tight')
