import numpy as np, struct, sys, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
def load(f):
    b=open(f,'rb').read();n=struct.unpack('<I',b[80:84])[0]
    return np.array([struct.unpack('<9f',b[84+50*i+12:84+50*i+48]) for i in range(n)]).reshape(-1,3,3)
T=load(sys.argv[1]); cl=np.load('down_clusters.npy',allow_pickle=True)
cols=['red','orange','gold','lime','cyan','blue','magenta','brown','pink','purple']
fc=np.full((len(T),4),[0.75,0.75,0.75,1.0])
for i,l in enumerate(cl[:10]): fc[np.array(l,dtype=int)]=matplotlib.colors.to_rgba(cols[i])
n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-12)[:,None]
fig=plt.figure(figsize=(20,11))
for k,(el,az) in enumerate([(20,100),(20,150),(-30,100),(5,60)]):
    ax=fig.add_subplot(2,2,k+1,projection="3d",computed_zorder=True)
    sh=0.55+0.45*np.abs(n@np.array([0.3,-0.5,0.8])/np.linalg.norm([0.3,-0.5,0.8]))
    c=fc.copy(); c[:,:3]*=sh[:,None]
    ax.add_collection3d(Poly3DCollection(T,facecolors=c,edgecolors='none'))
    ax.set_xlim(-20,60);ax.set_ylim(30,140);ax.set_zlim(0,80);ax.set_box_aspect((80,110,80));ax.view_init(el,az);ax.set_title(f'el {el} az {az}')
    ax.set_axis_off()
fig.legend(handles=[matplotlib.patches.Patch(color=cols[i],label=f'{i}') for i in range(10)],loc='lower center',ncol=10)
plt.savefig(sys.argv[2],dpi=110,bbox_inches='tight')
