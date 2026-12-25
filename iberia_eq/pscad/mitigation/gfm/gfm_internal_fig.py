r"""Internal frequency and angle of the grid-forming plant (RES_GFM) in the gate A bench, with two independent checks.
usage: python -X utf8 iberia_eq/pscad/mitigation/gfm/gfm_internal_fig.py --out <png> [--root C:/PSCAD_work/claude-main/gfm]
 check 1: the recorded frequency is rebuilt from the recorded virtual power alone (droop, filter, power cap)
 check 2: the integral of the frequency is compared with the angle recovered from the phase-A voltage and its d/q values
The channel THETA_TR of RES_GFM is the PLL angle (terminal voltage), not the internal angle.
"""
import argparse,os,sys,numpy as np; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); from legacy_out import load
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ap=argparse.ArgumentParser(); ap.add_argument('--out',required=True); ap.add_argument('--root',default='C:/PSCAD_work/claude-main/gfm'); a_=ap.parse_args(); R=a_.root.rstrip('/')+'/'
def get(case):
    t,c=load(R+case+'/gfmb.gf81_x86','gfmb'); g=lambda n:np.asarray(c['RES_GFM(0):'+n],float); d=float(np.median(np.diff(t))); w=np.ones(200)/200
    sm=lambda y:np.convolve(np.pad(y,(100,99),mode='edge'),w,'valid')
    tr=lambda y:np.convolve(np.pad(y,(199,0),mode='edge'),w,'valid')    # trailing 20 ms mean, nothing moves before the event
    V=np.hypot(g('VD'),g('VQ')); P=g('VD')*g('ID')+g('VQ')*g('IQ'); Q=g('VD')*g('IQ')-g('VQ')*g('ID'); pu=g('GF_PU'); df=g('GF_DF'); th=np.unwrap(g('THETA_TR'))
    # rebuild the frequency from the recorded virtual power alone: droop 0.02, 0.1 s filter, power cap (Pav 0.9)
    y=cn=cp=0.; o=np.zeros_like(pu); k0=np.searchsorted(t,1.0); pav=0.9; vf=sm(V); full=np.zeros_like(pu)
    for k in range(k0,len(t)):
        x=pu[k]-pav; y+=d/.1*(.02*(pav*min(1,vf[k]/.9)-pu[k])-y)
        if x>0 or cn<0: cn=min(0,max(-.12,cn-d*.2*x))
        if pu[k]<0 or cp>0: cp=max(0,min(.12,cp-d*.2*pu[k]))
        o[k]=y+cn+cp; full[k]=o[k]-.01*max(0,x)+.01*max(0,-pu[k])
    dl=np.degrees(th-2*np.pi*50*t); j=np.searchsorted(t,1.95); dl-=dl[j]
    di=np.degrees(np.cumsum(full)*d*2*np.pi*50); di-=di[j]
    # the angle really used by the control, recovered from the phase-A voltage and its d/q values: VA = Re[(VD - jVQ) e^j(th)]
    base=2*np.pi*50*t+np.radians(di); best=None; va=g('VA_PU'); vd,vq=g('VD'),g('VQ'); q=(t>1.5)&(t<1.95)
    def fit(z,ph,m):                                                   # least squares over one cycle: VA = a Re(z e^jph) - b Im(z e^jph)
        u=z*np.exp(1j*ph); w1=np.ones(200); f=lambda y:np.convolve(y,w1,'same'); a,b=u.real,-u.imag
        aa,bb,ab,ya,yb=f(a*a),f(b*b),f(a*b),f(va*a),f(va*b); D=aa*bb-ab*ab; return (ya*bb-yb*ab)/D,(yb*aa-ya*ab)/D
    for sg in (1,-1):
        x,yy=fit(vd+1j*sg*vq,base,q); r_=np.std((np.unwrap(np.arctan2(yy,x)))[q])+abs(np.hypot(x,yy)[q].mean()-1)
        if best is None or r_<best[0]: best=(r_,sg,x,yy)
    _,sg,x,yy=best; er=np.degrees(np.unwrap(np.arctan2(yy,x))); er-=er[q].mean(); dm=di+er; mm=(t>1.7)&(t<t[-1]-.03)
    print(case,'sign',sg,'gain %.4f'%np.hypot(x,yy)[q].mean(),'internal angle: integral of f vs recovered from VA, max diff %.2f deg (range %.1f deg)'%(np.abs(er[mm]).max(),np.ptp(di[mm])))
    m=t>1.7; print(case,'f rebuilt vs recorded: max diff %.1f mHz, range %.1f mHz'%(np.abs(o-df)[m].max()*5e4,np.ptp(df[m])*5e4),'| PLL angle vs internal: max diff %.2f deg, range %.2f deg'%(np.abs(dl-di)[m].max(),np.ptp(dl[m])))
    return dict(t=t,P=tr(P),Q=tr(Q),V=tr(V),pu=sm(pu),f=50*(1+df),fo=50*(1+o),dl=dm,di=di,pll=dl)
C=[('Grid angle jumps by 10°',[('A3p10_gfm','+10°','#c0392b'),('A3m10_gfm','-10°','#1f6fb4')],2.6),('Grid is cut off, load 0.8',[('A5l08_gfm','grid cut','#c0392b')],3.0),('Grid voltage steps by 5 %',[('A2p05_gfm','+5 %','#c0392b'),('A2m05_gfm','-5 %','#1f6fb4')],2.6)]
if __name__=='__main__':
    plt.rcParams.update({'font.family':'serif','font.size':9}); F,A=plt.subplots(5,3,figsize=(11,10),sharex='col')
    for j,(ti,cs,te) in enumerate(C):
        for case,l,co in cs:
            s=get(case); 
            for i,k in enumerate(('P','Q','V','f','dl')):
                a=A[i,j]; a.plot(s['t'],s[k],color=co,lw=1.4,label=l)
                if k=='f': a.plot(s['t'],s['fo'],'k--',lw=.8,label='rebuilt from P' if case==cs[-1][0] else None)
                if k=='dl': a.set_xlim(1.9,te); a.plot(s['t'],s['di'],'k--',lw=.8,label='integral of f' if case==cs[-1][0] else None); a.plot(s['t'],s['pll'],color=co,lw=1,ls=':',label='terminal voltage (PLL)' if case==cs[-1][0] else None)
        A[0,j].set_title(ti); A[4,j].set_xlabel('Time (s), event at 2.0 s'); A[4,j].set_xlim(1.9,te)
    for i,l in enumerate(('P (p.u.)','Q (p.u.)','Voltage (p.u.)','Internal frequency (Hz)','Internal angle (deg)\nrelative to 50 Hz')): A[i,0].set_ylabel(l)
    for a in A.flat: a.grid(alpha=.3); a.axvline(2,color='.6',lw=.7)
    for j in range(3): A[0,j].legend(fontsize=7.5); A[3,j].legend(fontsize=7.5); A[4,j].legend(fontsize=7.5)
    for i in range(5):
        for j in range(3):
            v=[l.get_ydata()[(l.get_xdata()>1.9)&(l.get_xdata()<C[j][2]-.04)] for l in A[i,j].lines if len(l.get_xdata())>9]; lo=min(x.min() for x in v); hi=max(x.max() for x in v); mg=max(.08*(hi-lo),.01); A[i,j].set_ylim(lo-mg,hi+mg); A[i,j].set_xlim(1.9,C[j][2]-.04)
    F.tight_layout(); F.savefig(a_.out,dpi=140)
