import numpy as np, sys, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
runs=[('a1_ref','как печаталось: порог 31°, от стола'),('a1_k1','K1: порог 31°, не только от стола'),('a1_t50','порог 50°, от стола'),('a1_t50_k1','порог 50°, не только от стола')]
S0=np.load('out/a1_ref/c0pts.npy'); xy=S0[:,:2]-S0[:,:2].mean(0); u=np.linalg.svd(xy,full_matrices=False)[2][0]
fig,axs=plt.subplots(1,4,figsize=(18,5.5),sharey=True)
for ax,(nm,t) in zip(axs,runs):
    S=np.load(f'out/{nm}/c0pts.npy'); c=S[:,3]>0; h=(S[:,:2]-S0[:,:2].mean(0))@u
    ax.scatter(h[~c],S[~c,2],s=4,c='#d62728',label='нет поддержки'); ax.scatter(h[c],S[c,2],s=4,c='#2ca02c',label='есть поддержка')
    ax.set_title(f'{nm}: {t}\nпод поддержкой {c.mean()*100:.0f}% площади кромки',fontsize=10); ax.set_xlabel('вдоль кромки, мм'); ax.set_aspect('equal'); ax.grid(alpha=.3)
axs[0].set_ylabel('высота над столом, мм'); axs[0].legend(loc='upper left',markerscale=3)
fig.suptitle('Обведённая кромка (нижний торец обода, 1760 мм², наклон 31–59° от горизонтали, в среднем 45°): где под ней есть поддержка в G-code',fontsize=11)
plt.savefig(sys.argv[1],dpi=130,bbox_inches='tight')
