import sys,warnings,numpy as np
warnings.filterwarnings('ignore'); sys.path.insert(0,'C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad'); from legacy_out import load
t,c=load('C:/PSCAD_work/claude-main/v2_runs/v112kgb','v2'); r=np.asarray(t)-12; dt=np.median(np.diff(r)); k=int(.15/dt); g=lambda y:np.convolve(y,np.ones(k)/k,'same')[k:-k]
V={b:g(np.sqrt(sum(np.asarray(c[f'V_{b}[{i}]'],float)[:len(r)]**2 for i in(1,2,3))))/400 for b in('GRA','WAN','BAD','CAC','SCE','VAL','SE')}
for i in range(1,25):
    if f'RES_Plant({i}):VDF' in c:
        y=g(np.asarray(c[f'RES_Plant({i}):VDF'],float)[:len(r)]); e=min((np.sqrt(np.mean((y-V[b])**2))*400,b) for b in V); print(i,e[1],'err %.1f kV'%e[0],'highest r 55-76 %.4f'%y.max(), 'last 1 s %.4f'%y[-int(1/dt):].mean())
