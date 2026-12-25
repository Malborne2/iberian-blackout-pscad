r"""RES_GFM against the open NREL grid-forming model at half load (NREL_COMPARISON.md): figure and agreement numbers.
usage: python -X utf8 iberia_eq/pscad/mitigation/gfm/nrel_fig.py --out <png> [--root C:/PSCAD_work/claude-main/gfm] [--lib <folder with legacy_out.py>]
P and Q at the PCC breaker (delivered positive), 20 ms trailing mean. V: terminal voltage of both (NREL: Vg, behind its coupling reactor).
Internal frequency: Freq_Ang_Int (NREL), GF_DF (RES_GFM). The NREL event is at 4.0 s and is shifted to 0; RES_GFM's is at 2.0 s.
"""
import argparse,os,sys,numpy as np
from concurrent.futures import ProcessPoolExecutor
ap=argparse.ArgumentParser(); ap.add_argument('--out',required=True); ap.add_argument('--root',default='C:/PSCAD_work/claude-main/gfm')
ap.add_argument('--lib',default=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); a_=ap.parse_args(); sys.path.insert(0,a_.lib); from legacy_out import load
SB=394.44; PL=(('n1q0','NREL, as published','#8a8f98',1.2),('n2f','NREL, matched settings','#1f6fb4',1.5),('gfmtv4q0','ours (4 ms filter)','#c0392b',1.6),('gfmw','ours, NREL power filter','#e39b2d',1.2))
def get(a):
    T,p=a; t,c=load(f'{a_.root}/{T}_{p}/gfmb.gf81_x86','gfmb'); t=np.asarray(t); t=t-(4.0 if p[0]=='n' else 2.0); n=int(round(.02/np.median(np.diff(t)))); g=lambda k:np.asarray(c[k],float)
    s=lambda y:np.convolve(np.pad(y,(n-1,0),mode='edge'),np.ones(n)/n,'valid'); d=lambda k:next(x for x in c if x.endswith(':'+k))
    if p[0]=='n': V=np.hypot(g(d('Vg_d')),g(d('Vg_q')))/326598.6; f=g(d('Freq_Ang_Int'))/2/np.pi
    else: V=np.hypot(g(d('VD')),g(d('VQ'))); f=50*(1+g(d('GF_DF')))
    return a,dict(t=t,P=s(-g('BPCC')/SB),Q=s(-g('BQCC')/SB),V=s(V),f=f)
if __name__=='__main__':
    TT=('A2p05L5','A2m05L5','A3p10L5','A3m10L5','A4m1L5')
    with ProcessPoolExecutor(4) as e: D=dict(e.map(get,[(T,p[0]) for T in TT for p in PL]))
    for T in TT:
        for p,*_ in PL:
            s=D[T,p]; t=s['t']; m=lambda k,a,b:float(s[k][(t>=a)&(t<b)].mean()); z={k:m(k,-.15,-.005) for k in 'PQVf'}; w=(t>0)&(t<min(1,t[-1]-.02)); q=t[-1]
            dP=s['P'][w]-z['P']; i=np.abs(dP).argmax(); df=s['f'][w]-z['f']; j=np.abs(df).argmax(); print(f"{T:8s} {p:9s} pre P {z['P']:.3f} Q {z['Q']:+.3f} V {z['V']:.3f} f {z['f']:.3f} | peak dP {dP[i]:+.3f} at {t[w][i]*1e3:.0f} ms, df {df[j]:+.3f} Hz at {t[w][j]*1e3:.0f} ms | end ({q:.2f} s) P {m('P',q-.15,q-.02):.3f} Q {m('Q',q-.15,q-.02):+.3f} V {m('V',q-.15,q-.02):.4f} f {m('f',q-.15,q-.02):.3f}"+(f" dQ/dV {(m('Q',q-.15,q-.02)-z['Q'])/(m('V',q-.15,q-.02)-z['V']):+.2f}" if T[1]=='2' else ''))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; plt.rcParams.update({'font.family':'serif','font.size':9.5})
    C=(('Grid voltage steps up 5 %','A2p05L5',.4),('Grid angle jumps by 10°','A3p10L5',.8),('Grid frequency falls 1 Hz/s to 49 Hz','A4m1L5',2.4)); F,A=plt.subplots(4,3,figsize=(11.5,8.6),sharex='col')
    for j,(ti,T,te) in enumerate(C):
        A[0,j].set_title(ti)
        for i,(k,l) in enumerate((('P','P (p.u.)'),('Q','Q (p.u.)'),('V','Voltage (p.u.)'),('f','Internal frequency (Hz)'))):
            x=A[i,j]; lo,hi=9e9,-9e9
            for p,n,c,lw in PL:
                s=D[T,p]; m=(s['t']>-.1)&(s['t']<min(te,s['t'][-1]-.02)); x.plot(s['t'][m],s[k][m],color=c,lw=lw,label=n,zorder=3 if p=='gfmtv4q0' else 2); lo,hi=min(lo,s[k][m].min()),max(hi,s[k][m].max())
            g=max(.08*(hi-lo),.01); x.set_ylim(lo-g,hi+g); x.set_xlim(-.1,te); x.grid(alpha=.3); x.axvline(0,color='.6',lw=.7); x.ticklabel_format(useOffset=False)
            if j==0: x.set_ylabel(l)
        A[3,j].set_xlabel('Time after the event (s)')
    h,l=A[0,0].get_legend_handles_labels(); F.legend(h,l,loc='upper center',ncol=4,frameon=False); F.tight_layout(rect=(0,0,1,.965)); F.savefig(a_.out,dpi=140)
