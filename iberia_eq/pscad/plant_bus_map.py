import re,sys,warnings,numpy as np
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings('ignore'); sys.path.insert(0,'C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad'); from legacy_out import load
R='C:/PSCAD_work/claude-main/v2_runs/'
def f(rec):
    t,c=load(R+rec,'v2'); r=np.asarray(t)-12; g=np.arange(76.1,80.9,.02); k=max(1,int(.06/np.median(np.diff(r)))); s=lambda y:np.interp(g,r,np.convolve(y,np.ones(k)/k,'same'))
    B=[q[2:-3] for q in c if q.startswith('V_') and q.endswith('[1]')]; V={b:s(np.sqrt(sum(np.asarray(c[f'V_{b}[{i}]'],float)[:len(r)]**2 for i in(1,2,3))))/400 for b in B}; o=[]
    for i in range(1,25):
        if f'RES_Plant({i}):VDF' not in c: continue
        y=s(np.asarray(c[f'RES_Plant({i}):VDF'],float)[:len(r)]); e=sorted((np.sqrt(np.mean((y-V[b])**2))*400,b) for b in V)[:3]
        q=np.asarray(c[f'RES_Plant({i}):STGSH'],float)[:len(r)]; w=np.flatnonzero(np.abs(np.diff(q))>.01)
        o.append((i,[f'{b} {x:.1f}' for x,b in e],[(round(float(r[j+1]),2),round(float(q[j+1]),2)) for j in w[:3]]))
    return rec,o
if __name__=='__main__':
    with ProcessPoolExecutor(2) as p:
        for rec,o in p.map(f,['v105ge2Cc','v112kgCc']): print(rec); [print('  ',*x) for x in o]
