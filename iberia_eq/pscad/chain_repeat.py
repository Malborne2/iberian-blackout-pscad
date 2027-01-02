import sys,warnings,numpy as np
warnings.filterwarnings('ignore'); sys.path.insert(0,'C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad'); from legacy_out import load
B='C:/PSCAD_work/claude-main/v2_runs/'; T=[load(B+x,'v2') for x in sys.argv[1:3]]
r=[np.asarray(t)-12 for t,_ in T]; print([('%.2f..%.2f'%(q[0],q[-1]),len(q)) for q in r]); g=np.arange(1,54.9,.05); k=int(.15/np.median(np.diff(r[0])))
for b in('GRA','BAD','CAR','CAT'):
    if f'V_{b}[1]' not in T[0][1]: continue
    V=[np.interp(g,q,np.convolve(np.sqrt(sum(np.asarray(c[f'V_{b}[{i}]'],float)[:len(q)]**2 for i in(1,2,3))),np.ones(k)/k,'same')) for q,(_,c) in zip(r,T)]; d=V[0]-V[1]; f=np.flatnonzero(abs(d)>.01)
    print(b,'max diff %.3f kV at r %.1f; rms r50-55 %.3f, mean %.3f; first >0.01 kV at r %s'%(abs(d).max(),g[abs(d).argmax()],d[g>50].std(),d[g>50].mean(),'%.1f'%g[f[0]] if len(f) else 'never'))
