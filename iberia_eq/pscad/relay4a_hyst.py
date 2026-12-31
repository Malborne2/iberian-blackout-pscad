"""Badajoz 4a relay over the joined records G + C: operating time with and without hysteresis from the start, and a new limit with hysteresis (claude-paper, RUNLOG sec 240).
usage: PSCAD_RUNS=... python -X utf8 relay4a_hyst.py <G record> <C record>"""
import os,sys,warnings,numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.signal import lfilter
warnings.filterwarnings('ignore'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
def rd(rec):
    t,c=load(os.environ['PSCAD_RUNS']+'/'+rec,'v2'); r=np.asarray(t)-12; k=[i for i in range(1,25) if f'RES_Plant({i}):VDF' in c]; L=len(r)
    b=np.sqrt(sum(np.asarray(c[f'V_BAD_TS[{i}]'],float)[:L]**2 for i in(1,2,3)))
    return r,{i:np.asarray(c[f'RES_Plant({i}):VDF'],float)[:L] for i in k},{i:np.asarray(c[f'RES_Plant({i}):STGSH'],float)[:L] for i in k}
def op(r,y,dt,vt,tt,hy):
    n=0; on=False
    for j in range(len(r)):
        on=y[j]>=vt*(1-hy*on); n=n+1 if on else 0
        if n*dt>=tt: return float(r[j])
    return 99.
if __name__=='__main__':
    with ProcessPoolExecutor(2) as ex: (rg,vg,_),(rc,vc,sc)=list(ex.map(rd,sys.argv[1:3]))
    i4=next(i for i in sc if sc[i].min()<.01 and abs(rc[int(np.argmax(sc[i]<.01))]-76.57)<.03)
    i0=int(np.argmin(abs(rc-76.03))); v=lambda R,V,i,x,h=.02:V[i][(R>=x-h)&(R<=x+h)].mean(); dt=.002; r=np.arange(rg[0]+.5,77.2,dt); best=[]
    for i in vg:                                     # the signal is the one whose plain relay (built setting) operates when PSCAD did (76.57)
        d=abs(vg[i][-20:].mean()-vc[i4][:20].mean())*400; y=np.where(r<rg[-1],np.interp(r,rg,vg[i]),np.interp(r,rc,vc[i4])); al=dt/(.15+dt); f=lfilter([al],[1,al-1],y,zi=[y[0]*(1-al)])[0]
        best.append((abs(op(r,f,dt,1.0703,11,0)-76.57),round(d,2),i,op(r,f,dt,1.0703,11,0),f))
    best.sort(key=lambda z:z[:2]); print('channel C',i4,'| best G signals (miss s, step kV, channel, plain trip):',[(round(z[0],2),)+z[1:3]+(round(z[3],2),) for z in best[:4]])
    f=best[0][4]; print('built setting with hysteresis from the start:',round(op(r,f,dt,1.0703,11,.05),2))
    for vt in np.arange(1.066,1.094,.002):
        j=np.flatnonzero((f>=vt)&(r>58))
        if len(j) and r[j[0]]<76.3: tt=round(76.45-r[j[0]],2); print('   Vt1 %.4f picks up %.2f, Tt1 %.2f; trip at limit -1/-.5/0/+.5/+1 kV'%(vt,r[j[0]],tt),[round(op(r,f,dt,vt+d/400,tt,.05),2) for d in(-1,-.5,0,.5,1)])
