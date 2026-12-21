import zipfile,re,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
z=zipfile.ZipFile('cygnus_bottom_X2D_ABS-GF_2up_holders_A_fixed.3mf')
m=z.read('3D/3dmodel.model').decode()
tr={i:list(map(float,t.split()))[9:] for i,t in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]+)"',m)}
T=[]
for k in range(1,5):
    t=z.read(f'3D/Objects/object_{k}.model').decode()
    V=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',t),float)+tr[str(2*k)]
    F=np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',t),int);T.append(V[F])
T=np.concatenate(T);a,b,c=T[:,0],T[:,1],T[:,2]
n=np.cross(b-a,c-a);A=np.linalg.norm(n,axis=1)/2;n/=np.maximum(2*A,1e-12)[:,None]
zc=T[:,:,2].mean(1);ang=np.degrees(np.arccos(np.clip(-n[:,2],-1,1)));down=(n[:,2]<-0.01)&(zc>0.1)
base=np.array([0.35,0.35,0.37])
col=np.tile(base,(len(T),1))
col[down&(ang<31)]=[0.85,0.1,0.1];col[down&(ang>=31)&(ang<45)]=[1,0.5,0];col[down&(ang>=45)&(ang<55)]=[1,0.85,0.1]
ls=np.clip(n@np.array([0.3,-0.6,0.75])/1.0,0,1)*0.65+0.35
cc=np.c_[col*ls[:,None],np.ones(len(T))]
fig=plt.figure(figsize=(16,8))
for i,(el,az,t) in enumerate([(90,-90,'Стол X2D 256×256, вид сверху'),(25,-125,'Вид сбоку-спереди')]):
    ax=fig.add_subplot(1,2,i+1,projection='3d');ax.add_collection3d(Poly3DCollection(T,facecolors=cc,linewidths=0))
    ax.plot([0,256,256,0,0],[0,0,256,256,0],[0]*5,'k',lw=1)
    ax.set_xlim(0,256);ax.set_ylim(0,256);ax.set_zlim(0,256 if i==0 else 120);ax.set_box_aspect((1,1,0.02 if i==0 else 0.45));ax.view_init(el,az);ax.set_title(t);ax.set_axis_off()
fig.text(0.5,0.03,'Жёлтый: стенка нависает на 35–45° от вертикали; оранжевый: 45–59°; красный: почти горизонтальный низ (карманы на дне, мосты 1–1.5 мм)',ha='center')
plt.tight_layout();plt.savefig('/mnt/project-files/bottom/bottom_plate_preview.png',dpi=80)
