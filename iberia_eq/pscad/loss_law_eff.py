"""Stage-1 settings for the area plants that carry the clock-timed loss, fitted to its EFFECTIVE size per plant (claude-paper, RUNLOG sec 238).
usage: PSCAD_RUNS=... python -X utf8 loss_law_eff.py <clock-loss record> <G record for the dormancy check>"""
import os,sys,warnings,numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.signal import lfilter
warnings.filterwarnings('ignore'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
SB={'GRA':1421.11,'BAD':1536.67,'WAN':1902.22,'CAC':1541.67,'SCE':3988.89,'SE':1497.78}; ALL=list(SB)+['VAL','CYL','ARA','PT_S']; TREL=.15; R=os.environ['PSCAD_RUNS']+'/'
def job(rec):
    t,c=load(R+rec,'v2'); r=np.asarray(t)-12; L=len(r); dt=float(np.median(np.diff(r))); k=int(.06/dt); s=lambda y:np.convolve(np.asarray(y,float)[:L],np.ones(k)/k,'same'); al=dt/(TREL+dt); w=(r>r[0]+.2)&(r<min(r[-1]-.2,78.2)); o={}
    B={b:s(np.sqrt(sum(np.asarray(c[f'V_{b}[{i}]'],float)[:L]**2 for i in(1,2,3))))/400 for b in ALL}
    for i in range(1,25):
        if f'RES_Plant({i}):VDF' not in c: continue
        x=np.asarray(c[f'RES_Plant({i}):VDF'],float)[:L]; b=min(ALL,key=lambda b:np.mean((s(x)[w]-B[b][w])**2)); g=np.asarray(c[f'RES_Plant({i}):STGSH'],float)[:L]
        if b in SB and g[int(np.argmin(abs(r-79.1)))]>.4 if r[-1]>79 else b in SB:
            y=lfilter([al],[1,al-1],x,zi=[x[0]*(1-al)])[0]; p=s(np.asarray(c[f'RES_Plant({i}):VD'],float)[:L]*np.asarray(c[f'RES_Plant({i}):ID'],float)[:L]+np.asarray(c[f'RES_Plant({i}):VQ'],float)[:L]*np.asarray(c[f'RES_Plant({i}):IQ'],float)[:L])/np.maximum(g,.05)
            o.setdefault(b,[]).append((y[::5],p[::5]))
    return r[::5],dt*5,o
def trip(r,dt,y,vt,tt):
    on=y>=vt; n=0
    for j in range(len(r)):
        n=n+1 if on[j] else 0
        if n*dt>=tt: return r[j]
    return 99.
if __name__=='__main__':
    with ProcessPoolExecutor(2) as ex: (r,dt,o),(rg,dg,og)=list(ex.map(job,sys.argv[1:3]))
    m=(r>76.05)&(r<80.2); r=r[m]; X=np.arange(77.9,79.81,.1); T=0; P0={}
    for b in SB: p=o[b][0][1][m]; P0[b]=float(np.interp(77.8,r,p)); T=T+(P0[b]-np.interp(X,r,p))*SB[b]
    print('effective loss',dict(zip(np.round(X[::3],1),np.round(T[::3]).astype(int)))); cum=0
    for b in ['WAN','CAC','SCE','BAD','GRA','SE']:
        d=.2*P0[b]*SB[b]; tgt=float(np.interp(cum+d/2,np.maximum.accumulate(T),X)); cum+=d; y=o[b][0][0][m]; best=None
        for vt in np.arange(1.075,1.14,.0005):
            up=np.flatnonzero((y>=vt)&(r>77.6)); 
            if not len(up): continue
            tt=round(max(.05,tgt-r[up[0]])/.05)*.05
            if abs(trip(r,dt,y,vt,tt)-tgt)>.06: continue
            tol=next((q/400 for q in np.arange(.25,8,.25) if any(abs(trip(r,dt,y,vt+e*q/400,tt)-tgt)>.2 for e in(-1,1))),.02)
            if best is None or tol>best[0]: best=(tol,vt,tt)
        if best is None: print(b,'no setting for',round(tgt,2)); continue
        tol,vt,tt=best; mx=max(float(z[0][(rg>56)].max()) for z in og.get(b,[])) if b in og else np.nan
        print(f'{b:4s} {d:4.0f} MW  Sbase {SB[b]}  Vt1 {vt:.4f}  Tt1 {tt:.2f}  trip {trip(r,dt,y,vt,tt):.2f} (target {tgt:.2f}), tolerance {tol*400:.2f} kV; highest before r 76 {mx:.4f}')
    print('sum',round(cum))
