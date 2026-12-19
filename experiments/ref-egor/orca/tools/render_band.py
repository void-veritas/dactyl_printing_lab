import numpy as np, sys, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
runs=[('a1_ref','как печаталось'),('a1_k1','K1'),('a1_t50','порог 50°'),('a1_paintband','покраска полосы, от стола'),('a1_paintband_k1','покраска полосы + K1')]
S0=np.load('out/a1_ref/bandpts.npy'); xy=S0[:,:2]-S0[:,:2].mean(0); u=np.linalg.svd(xy,full_matrices=False)[2][0]
fig,axs=plt.subplots(1,5,figsize=(22,5),sharey=True)
for ax,(nm,t) in zip(axs,runs):
    S=np.load(f'out/{nm}/bandpts.npy'); c=S[:,4]>0; h=(S[:,:2]-S0[:,:2].mean(0))@u
    ax.scatter(h[~c],S[~c,2],s=3,c='#d62728',label='нет поддержки'); ax.scatter(h[c],S[c,2],s=3,c='#2ca02c',label='есть (≤0.5 мм)')
    ax.set_title(f'{nm}: {t}\nпод поддержкой {c.mean()*100:.0f}%',fontsize=10); ax.set_xlabel('вдоль полосы, мм'); ax.set_aspect('equal'); ax.grid(alpha=.3)
axs[0].set_ylabel('высота над столом, мм'); axs[0].legend(loc='upper left',markerscale=3)
fig.suptitle('Оранжевая полоса (zoneBand, 1895 мм²): поддержка под ней в G-code, A1 mini, строгий критерий (≤0.5 мм по XY и ≤0.5 мм ниже)',fontsize=11)
plt.savefig(sys.argv[1],dpi=120,bbox_inches='tight')
