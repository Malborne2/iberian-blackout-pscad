# closed loop: V_b(t) = V_without_loss(t) + k_b * loss(t - 1st-order lag); loss from 16 voltage steps on the held voltage
import numpy as np
S='C:/Users/Ibrahim/AppData/Local/Temp/claude/s/523541424886/scratchpad/aud/'
c=np.load(S+'lbv105.npz'); n=np.load(S+'lbv105n.npz'); g=c['g']; dt=g[1]-g[0]
T=77.94+1.5*(np.arange(16)+.5)/16; MW=3430/16; clock=MW*(g[:,None]>=T).sum(1)
def lag(x,tau):
    y=np.zeros_like(x,float)
    for i in range(1,len(x)): y[i]=y[i-1]+dt/tau*(x[i-1]-y[i-1])
    return y
def held(V,h):
    m=int(round(h/dt/4)); H=np.min([np.r_[np.full(k*m,V[0]),V[:len(V)-k*m]] for k in range(5)],0) if h else V; return H
q=(g>77.5)&(g<79.8)
for b in('BAD','CAC','SCE','WAN'):
    d=c[b]-n[b]; best=min((np.sqrt(np.mean((d[q]-(k:=float((lag(clock,tau)[q]@d[q])/(lag(clock,tau)[q]@lag(clock,tau)[q])))*lag(clock,tau)[q])**2)),tau,k) for tau in(.03,.06,.1,.2,.3,.5))
    print(b,'V difference with-without loss at 78/78.5/79/79.4/80:',[round(float(np.interp(x,g,d)),1) for x in(78,78.5,79,79.4,80)],'rms %.2f kV tau %.2f k %.2f kV per 1000 MW'%(best[0],best[1],best[2]*1000))
    tau,k=best[1],best[2]; lc=lag(clock,tau); Vn=c[b]-k*lc       # voltage without loss, consistent with the clock run
    for h in(0.,.25,.5,1.):
        Hc=held(c[b],h); s=g>57.5; Hm=np.where(s,Hc,-1); Hm=np.maximum.accumulate(Hm); th=np.interp(T-.04,g,Hm); base=Hm[np.searchsorted(g,76.)]
        th=np.maximum(th,base+.5)
        def sim(dth=0,kf=1.,noise=0.,shift=0.):
            Vb=np.interp(g-shift,g,Vn)+noise; V=Vb.copy(); L=0.; loss=np.zeros(len(g)); y=0.; m=int(round(h/dt/4)); N=0; mx=-1; i0=np.searchsorted(g,76.); sm=0; t1=[]
            for i in range(i0-100,len(g)):
                y+=dt/tau*(L-y); V[i]=Vb[i]+kf*k*y
                x=min(V[i-j*m] for j in range(5)) if h else V[i]
                mx=max(mx,x); 
                while N<16 and mx>=th[N]+dth: N+=1; t1.append(g[i]+.04)
                L=MW*N; loss[i]=L
            return t1
        f=lambda t:'%2d steps, first %.2f, 8th %s, last %s'%(len(t),t[0] if t else 0,'%.2f'%t[7] if len(t)>7 else '-','%.2f'%t[15] if len(t)>15 else '-')
        print('  hold %.2f  distinct %d'%(h,len(np.unique(np.round(th,2)))),'| exact:',f(sim()),'| +1 kV:',f(sim(1)),'| -1 kV:',f(sim(-1)),'| k-20%:',f(sim(0,.8)),'| k+20%:',f(sim(0,1.2)),'| cascade 0.2 s later:',f(sim(shift=.2)))
