import sys; sys.path.insert(0,'C:/PSCAD_work/claude-main/w36/iberia_eq/pscad')
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from legacy_out import load
W='C:/PSCAD_work/claude-main/v2_runs/'
fig,ax=plt.subplots(2,1,figsize=(9,6),sharex=True)
for n,(recs,c) in {'No measure':(('v76kgb','v68limD0K_0c'),'#c0392b'),'P4: condensers, 2,000 MVA':(('v76p4nkgb','v76p4nkgDc'),'#1f6fb2')}.items():
    for i,x in enumerate(recs):
        t,d=load(W+x,'v2'); r=t-12; m=(r>=55.2)&(r<76) if i==0 else r>=76.05
        V=sum(d[f'V_GRA[{j}]']**2 for j in(1,2,3))**.5; w=max(1,int(.06/np.median(np.diff(t)))); s=lambda y:np.convolve(y,np.ones(w)/w,'same'); m[-w:]=False; m[:w]=False
        F=np.median([d[k] for k in d if k.endswith(':Wspd')],axis=0)/(2*np.pi)
        ax[0].plot(r[m],s(V)[m],c=c,lw=1.2,label=n if i==0 else None); ax[1].plot(r[m],s(F)[m],c=c,lw=1.2)
ax[0].set_ylabel('Granada voltage (kV)'); ax[1].set_ylabel('Frequency (Hz)'); ax[0].set_ylim(398,470); ax[1].set_ylim(48.5,50.2); ax[1].set_xlabel('Seconds after 12:32:00')
for a in ax:
    a.grid(alpha=.3)
    for q in(57.22,76.44): a.axvline(q,c='#777',ls=':',lw=1)
ax[0].text(57.5,464,'Granada trips'); ax[0].text(76.7,464,'Badajoz 4a trips'); ax[0].legend(loc='lower left',ncol=2); fig.tight_layout(); fig.savefig('p4_result.png',dpi=140)
