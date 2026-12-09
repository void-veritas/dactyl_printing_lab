# bottom-60 mm preview of the main half: mesh (grey; Egor's lower paint = orange; band = light blue) + support extrusions from G-code
import numpy as np, pickle, trimesh, sys, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
w=trimesh.load('../repo/experiments/ref-egor/stl/ref_print.stl',process=False)
pl=np.load('paintLow.npy'); band=np.load('zoneBand.npy'); off=np.array([78.81,80.16])
T=w.triangles.copy(); T[...,:2]+=off; keep=T[...,2].min(1)<62
n=w.face_normals; sh=0.45+0.55*np.abs(n@np.array([0.3,-0.6,0.75])/np.linalg.norm([0.3,-0.6,0.75]))
fc=np.tile([0.78,0.78,0.78,0.55],(len(T),1)); fc[band]=[0.55,0.75,1.0,0.55]; fc[pl]=[1.0,0.55,0.1,0.9]; fc[:,:3]*=sh[:,None]
runs=[(sys.argv[1],'FULL (как было)'),(sys.argv[2],'FULL v2')]
fig=plt.figure(figsize=(18,13))
for r,(n_,title) in enumerate(runs):
    a,F=pickle.load(open(f'out/{n_}/segs.pkl','rb')); inv={v:k for k,v in F.items()}
    s=a[(a[:,4]<60)&(np.minimum(a[:,0],a[:,2])<130)]
    sup=s[s[:,5]==inv['Support']]; itf=s[s[:,5]==inv['Support interface']]
    for c,(el,az) in enumerate([(12,40),(12,-140),(-20,40)]):
        ax=fig.add_subplot(2,3,r*3+c+1,projection='3d',computed_zorder=False)
        ax.add_collection3d(Poly3DCollection(T[keep],facecolors=fc[keep],edgecolors='none',zorder=1))
        for seg,col in [(sup,'#1f4fbf'),(itf,'#d62728')]:
            m=(seg[:,0:2]+seg[:,2:4])/2
            ax.scatter(m[:,0],m[:,1],seg[:,4],s=0.4,c=col,depthshade=False,zorder=2)
        ax.set_xlim(70,130);ax.set_ylim(80,220);ax.set_zlim(0,60);ax.set_box_aspect((60,140,60));ax.view_init(el,az);ax.set_axis_off()
        ax.set_title(f'{title}, вид {c+1}',fontsize=11)
fig.text(0.5,0.02,'Нижние 60 мм основной половины. Оранжевое: нижняя покраска Егора (внутренняя кромка у стола), голубое: полоса (запрет опор). Синие точки: опоры ABS-GF, красные: интерфейс Support for ABS.',ha='center',fontsize=11)
plt.savefig(sys.argv[3],dpi=110,bbox_inches='tight')
