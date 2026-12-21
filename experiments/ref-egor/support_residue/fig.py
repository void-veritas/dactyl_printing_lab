import numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
L=np.load('L0.npy');n=np.load('nL0.npy');d=np.load('c2_0.npz')
Ib=d['Ib']<=0.4; Sb=(d['Sb']<=0.4)&~Ib; Sl=(d['Sl']<=0.6)&~Ib&~Sb
col=np.zeros((len(L),3))+0.82
col[Sl]=(1,.6,0); col[Sb]=(.85,0,0); col[Ib]=(0,.6,0)
A=1/3
for nm,m in [('face n_y>0.3',n[:,1]>0.3),('back n_y<-0.3',n[:,1]<-0.3),('walls |n_y|<=0.3',abs(n[:,1])<=0.3)]:
    print(nm,'area',round(m.sum()*A),'SfABS-below',round((Ib&m).sum()*A),'GF-below',round((Sb&m).sum()*A),'GF-side',round((Sl&m).sum()*A))
fig,ax=plt.subplots(1,2,figsize=(20,10))
for a,s,tt in [(ax[0],1,'Лицевая сторона (как на фото 3)'),(ax[1],-1,'Изнанка')]:
    vis=n[:,1]*s>-0.25
    o=np.argsort(L[:,1]*s); o=o[vis[o]]
    # draw grey first then colored on top
    g=o[~(Ib|Sb|Sl)[o]]; c=o[(Ib|Sb|Sl)[o]]
    xs=-L[:,0] if s>0 else L[:,0]
    a.scatter(xs[g],-L[g,2] if s>0 else L[g,2],c=col[g],s=0.4)
    a.scatter(xs[c],-L[c,2] if s>0 else L[c,2],c=col[c],s=1.2)
    a.set_aspect('equal');a.set_title(tt,fontsize=16);a.axis('off')
fig.legend([Line2D([],[],marker='o',ls='',color=c) for c in [(0,.6,0),(.85,0,0),(1,.6,0)]],
 ['опора через Support for ABS (отходит чисто)','ABS-GF опоры прямо под деталью, без интерфейса','ствол ABS-GF вплотную сбоку (≤0.6 мм)'],loc='lower center',ncol=3,fontsize=14)
plt.tight_layout(rect=(0,0.05,1,1));plt.savefig('contacts_v3.png',dpi=90)
