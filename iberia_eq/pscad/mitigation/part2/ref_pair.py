"""Compare records after r 76: AC exchange, frequency, Carmona voltage (RUNLOG sec 227, agent claude-paper).
usage: PSCAD_RUNS=<dir> python ref_pair.py "<record>=<label_with_underscores>=<matplotlib format>" ..."""
import os,sys,numpy as np; sys.path.insert(0,'C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad'); from legacy_out import load
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
S='C:/Users/Ibrahim/AppData/Local/Temp/claude/s/523541424886/scratchpad/pb/'; f,a=plt.subplots(3,1,figsize=(11,9),sharex=True)
for rec,l,k in [x.split('=') for x in sys.argv[1:]]:
    t,c=load(os.environ['PSCAD_RUNS']+'/'+rec,'v2'); r=np.asarray(t)-12; n=len(r); q=lambda x:np.asarray(c[x],float)[:n]; m=max(1,int(round(.06/np.median(np.diff(r))))); s=lambda y:np.convolve(y,np.ones(m)/m,'same')
    p=s(q('PFR')); v=s(np.sqrt(sum(q(f'V_CAR[{j}]')**2 for j in(1,2,3)))); F=np.median([q(x) for x in c if x.endswith(':Wspd')],0)/6.2831853; w=(r>76)&(r<r[-1]-.1)
    for x,y in zip(a,(p,F,v)): x.plot(r[w],y[w],k,label=l.replace('_',' '))
    print(rec,'to r %.1f'%r[-1],' '.join('| r%.0f P%.0f f%.2f V%.0f'%(x,*[np.interp(x,r,y) for y in(p,F,v)]) for x in range(78,int(r[-1])+1)))
    print('  trips',sorted([(round(float(r[np.argmax(q(x)>.5)]),2),x[4:]) for x in c if x.startswith('T_R') and (q(x)>.5).any()]))
for x,l in zip(a,('AC exchange with France [MW]','Iberian frequency [Hz]','Carmona [kV]')): x.set_ylabel(l); x.grid(alpha=.3)
a[1].set_ylim(46,50.5); a[0].legend(); a[2].set_xlabel('Report time after 12:32:00 [s]'); f.tight_layout(); f.savefig(S+'refpair.png',dpi=110)
