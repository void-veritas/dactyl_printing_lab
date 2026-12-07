import numpy as np,trimesh,sys
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import matplotlib.patches as mp
w=trimesh.load('/home/claude/ref3mf/work/ref_print.stl',process=False);P=np.load('/home/claude/ref3mf/work/P2U.npy')
V=w.vertices@P[:3,:3].T+P[:3,3]; F=w.faces
Cu=V[F].mean(1); Nu=w.face_normals@P[:3,:3].T; zp=w.triangles_center[:,2]-w.bounds[0,2]; H=w.bounds[1,2]-w.bounds[0,2]
C=np.load('zoneC.npy'); lip=np.load('zoneLip.npy'); nz=w.face_normals[:,2]
oh45=nz<-np.sin(np.radians(45))
boss1=C&~lip&oh45&(Cu[:,1]<20); boss2=C&~lip&oh45&(Cu[:,1]>70)&(Cu[:,1]<110)
top=zp>H-6; lipoh=lip&oh45
rim=np.load('zoneRim.npy')
def view(ax,d,up,title):
  d=np.array(d,float);d/=np.linalg.norm(d); u=np.array(up,float);u-=d*(u@d);u/=np.linalg.norm(u); r=np.cross(u,d)
  X=np.c_[V@r,V@u]; depth=Cu@d
  vis=(Nu@d)<0
  idx=np.flatnonzero(vis); idx=idx[np.argsort(-depth[idx])]
  shade=np.clip(-(Nu@d),0,1)*0.6+0.35
  col=np.c_[np.repeat(shade[:,None],3,1)*0.85,np.ones(len(F))]
  for m,c in [(rim,[0.1,0.75,0.2]),(top,[0.2,0.5,1]),(lipoh,[1,0.6,0]),(boss2,[0.6,0.1,0.8]),(boss1,[0.9,0.1,0.1])]:
    col[m,:3]=np.array(c)*(0.55+0.45*shade[m,None])
  ax.add_collection(PolyCollection(X[F[idx]],facecolors=col[idx],edgecolors='none'))
  ax.set_xlim(X[:,0].min(),X[:,0].max());ax.set_ylim(X[:,1].min(),X[:,1].max());ax.set_aspect('equal');ax.axis('off');ax.set_title(title,fontsize=13)
fig,axs=plt.subplots(1,3,figsize=(21,8))
view(axs[0],[0,0,-1],[0,1,0],'сверху (как смотришь на клавиатуру)')
view(axs[1],[1,0.3,0.8],[0,0,-1],'изнутри корпуса, смотрим на стенку верхнего ряда')
view(axs[2],[-0.2,0.3,-1],[1,0,0],'сверху, повернуто к верхнему ряду')
fig.legend(handles=[mp.Patch(color=c,label=l) for c,l in [((0.1,0.75,0.2),'5: верх стенки верхнего ряда (обод) — это та кромка?'),((0.9,0.1,0.1),'1: бобышка у края верхнего ряда (в твоём профиле без поддержки)'),((1,0.6,0),'2: внутренний бортик верхнего ряда, нависание 45–59° (поддержек нет ни в одном варианте)'),((0.2,0.5,1),'3: последние ~6 мм печати (слой 2–8 с)'),((0.6,0.1,0.8),'4: вторая бобышка (поддержана)')]],loc='lower center',ncol=2,fontsize=12)
plt.savefig(sys.argv[1],dpi=80,bbox_inches='tight')
