import sys,csv,warnings,numpy as np
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings('ignore'); D='C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad'; sys.path.insert(0,D); from legacy_out import load
rd=lambda f:list(csv.DictReader(open(f'{D}/../../data/{f}',encoding='utf-8')))
def col(f,a,b): return np.array(sorted((float(x[a]),float(x[b])) for x in rd(f) if x[a] and x[b])).T
def job(rec):
    t,c=load('C:/PSCAD_work/claude-main/v2_runs/'+rec,'v2'); r=np.asarray(t)-12; L=len(r); k=int(.06/np.median(np.diff(r))); s=lambda y:np.convolve(y,np.ones(k)/k,'same'); g=np.arange(76.1,86,.01)
    out={'pf':[q for q in c if 'PFR' in q.upper()][:6]}
    for b in('CAR','SCE','VAL','WAN'): out[b]=np.interp(g,r,s(np.sqrt(sum(np.asarray(c[f'V_{b}[{i}]'],float)[:L]**2 for i in(1,2,3)))))
    p=[q for q in c if q.upper() in('PFR','P_FR','PFR_AC')]; 
    if p: out['PFR']=np.interp(g,r,s(np.asarray(c[p[0]],float)[:L]))
    return rec,g,out
if __name__=='__main__':
    F=rd('targets_fig3-7b.csv'); print(list(F[0]),list(rd('targets_fig4-91.csv')[0]))
    with ProcessPoolExecutor(2) as ex: R=list(ex.map(job,['v112kgCvc','v105ge2Cc']))
    vx,vy=col('targets_fig3-7b.csv','t_sim_s','Vmax_400kV'); fx,fy=col('targets_fig4-91.csv','t_sim_s','P_pmu_MW')
    for rec,g,o in R:
        w=(g>76.4)&(g<83.6); q=lambda d:np.sqrt(np.mean((np.interp(g[w]+d,g,o['CAR'])-np.interp(g[w],vx,vy))**2))
        print(rec,o['pf'],'Carmona rms %.1f kV'%q(0))
        if 'PFR' in o:
            y=o['PFR']*(1 if np.abs(o['PFR']).max()>50 else 1000); y=y if y[330]<0 else -y; z=(g>76.5)&(g<81.5)
            e={round(d,2):np.sqrt(np.mean((np.interp(g[z]+d,g,y)-(np.interp(g[z],fx,fy)-1000))**2)) for d in np.arange(-.5,.51,.02)}; b=min(e,key=e.get); print('  exchange rms %.0f MW; best shift %.2f s -> %.0f MW'%(e[min(e,key=abs)],b,e[b]))
    a,b=R[0][2],R[1][2]; g=R[0][1]
    for x in(76.3,77,78,78.5,79,79.5,80,80.2,80.5,81): print(x,{k:round(float(np.interp(x,g,a[k])-np.interp(x,g,b[k])),1) for k in('CAR','SCE','VAL','WAN')})
