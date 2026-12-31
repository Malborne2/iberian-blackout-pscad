import sys,re,json,warnings,numpy as np
warnings.filterwarnings('ignore'); sys.path.insert(0,'C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad'); from legacy_out import load
S='C:/Users/Ibrahim/AppData/Local/Temp/claude/s/523541424886/scratchpad/'; R='C:/PSCAD_work/claude-main/v2_runs/'
rec,case,lbv=sys.argv[1:4]; MWA={'A1_WAN':(1902.22,1712*.967),'A2_BAD':(1536.67,1383*.969),'A3_CAC':(1541.67,1387.5*.976),'A4_SCE':(3988.89,3590*.948),'A5_GRA':(1421.11,1279*.953),'A7b_SE':(1497.78,1348*.970),'A7_VAL':(2015.56,1814*.960)}
mp=open(f'C:/PSCAD_work/claude-main/{case}/v2.gf81_x86/v2.map',encoding='latin-1').read(); od=list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):',mp)))
x=open(f'C:/PSCAD_work/claude-main/{case}/v2.pscx',encoding='utf-8',errors='ignore').read(); sb=[dict(re.findall(r'<param name="([^"]*)" value="([^"]*)"',u[0]))['Sbase'] for u in re.finditer(r'<User [^>]*?defn="v2:RES_Plant"[^>]*>.*?</User>',x,re.S)]
t,c=load(R+rec,'v2'); r=np.asarray(t)-12; g=np.arange(76.05,84,.01); dt=.01
VP={}
for n,(s,p) in MWA.items():
    u=od[[abs(float(q)-s)<.02 for q in sb].index(True)]; y=np.asarray(c[u+':VDF'],float)[:len(r)]; k=max(1,int(.02/np.median(np.diff(r)))); y=np.interp(g,r,np.convolve(y,np.ones(k)/k,'same'))
    z=y.copy(); a=1-np.exp(-dt/.04)
    for i in range(1,len(z)): z[i]=z[i-1]+a*(y[i]-z[i-1])
    VP[n]=z*400
w=json.load(open(S+'aud/lbw.json')); W=sum(w.values()); z=np.load(S+'aud/'+lbv+'.npz'); gb=z['g']; H={}; B0={}
for b in w:
    V=z[b]; h=np.min([np.interp(gb-k*.25,gb,V) for k in range(5)],0); q=gb>57.5; h[~q]=h[q][0]; h=np.maximum.accumulate(h); B0[b]=h[np.searchsorted(gb,76.)]; H[b]=np.interp(g-.05,gb,h)
if len(sys.argv)>4:   # use the rises of this run on the levels of another run before r 76.3, cascade later by SH s
    rec2,case2,lb2,SH=sys.argv[4],sys.argv[5],sys.argv[6],float(sys.argv[7])
    mp2=open(f'C:/PSCAD_work/claude-main/{case2}/v2.gf81_x86/v2.map',encoding='latin-1').read(); od2=list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):',mp2)))
    x2=open(f'C:/PSCAD_work/claude-main/{case2}/v2.pscx',encoding='utf-8',errors='ignore').read(); sb2=[dict(re.findall(r'<param name="([^"]*)" value="([^"]*)"',u[0]))['Sbase'] for u in re.finditer(r'<User [^>]*?defn="v2:RES_Plant"[^>]*>.*?</User>',x2,re.S)]
    t2,c2=load(R+rec2,'v2'); r2=np.asarray(t2)-12; m2=(r2>76.1)&(r2<76.28); m1=(r>76.1)&(r<76.28)
    for n,(s_,p_) in MWA.items():
        a1=np.mean(np.asarray(c[od[[abs(float(q)-s_)<.02 for q in sb].index(True)]+':VDF'],float)[:len(r)][m1])*400; a2=np.mean(np.asarray(c2[od2[[abs(float(q)-s_)<.02 for q in sb2].index(True)]+':VDF'],float)[:len(r2)][m2])*400
        VP[n]=np.interp(g-SH,g,VP[n])+a2-a1; print(n,'level %.1f -> %.1f kV'%(a1,a2))
    z2=np.load(S+'aud/'+lb2+'.npz')
    for b in w:
        V=z2[b]; g2=z2['g']; h=np.min([np.interp(g2-k*.25,g2,V) for k in range(5)],0); h=h[(g2>57.5)&(g2<76)].max(); H[b]=np.interp(g-SH,g,H[b])+h-B0[b]; B0[b]=h
tgt=3430*np.clip((g-77.94)/1.5,0,1); Q=(g>77)&(g<79.9)
def band(off,wd,mw=4447): return sum(mw*w[b]/W*np.clip((H[b]-B0[b]-off)/wd,0,1) for b in w)
def sett(v,t0,tol=.12):   # widest threshold band for a trip at t0
    best=None
    for td in np.arange(.1,2.,.05):
        n=int(round(td/dt)); lo=np.lib.stride_tricks.sliding_window_view(v,n+1).min(1); M=np.maximum.accumulate(lo); f=lambda q:M[np.clip(np.searchsorted(g,q)-n,0,len(M)-1)]
        hw=.5*(f(t0+tol)-f(t0-tol)); vt=.5*(f(t0+tol)+f(t0-tol))
        if hw>.15 and vt>v[g<76.3].max()+1 and (best is None or hw>best[0]): best=(hw,td,vt)
    return best
import itertools
res=[]; TT=np.arange(77.9,79.7,.1); ok={n:{round(x,1):sett(VP[n],x) for x in TT} for n in VP}
sh=.2
for off in np.arange(.5,7,.5):
    for wd in (3,4,6,8,10,12,15):
        b=band(off,wd); e=tgt-b; L=b.copy(); ch={}
        for n in sorted(VP,key=lambda n:-MWA[n][1]):
            c0=[(np.sum((e[Q]-sh*MWA[n][1]*(g[Q]>=x))**2),x) for x,s in ok[n].items() if s]
            c0.append((np.sum(e[Q]**2),None)); m=min(c0,key=lambda q:q[0]); ch[n]=m[1]
            if m[1]: e=e-sh*MWA[n][1]*(g>=m[1])
        res.append((np.sqrt(np.mean(e[Q]**2)),off,wd,ch,e))
res.sort(key=lambda q:q[0])
f=lambda y,x:float(np.interp(x,g,y))
for q in res[:4]:
    L=tgt-q[4]; print('rms %.0f MW off %.1f width %g'%q[:3],'loss at 77.5/78/78.5/79/79.5/80:',[round(f(L,x)) for x in(77.5,78,78.5,79,79.5,80)],q[3])
print('clock:',[round(f(tgt,x)) for x in(77.5,78,78.5,79,79.5,80)])
q=res[0]
for n,x in q[3].items():
    if x: s=ok[n][x]; print(n,'trip %.1f: Vt1 %.4f pu, Tt1 %.2f s, tolerance +-%.1f kV'%(x,s[2]/400,s[1],s[0]))
print('band v0',','.join(f'{b}:{B0[b]+q[1]:.2f}' for b in w)); np.savez(S+'pb/fit_'+rec+'.npz',g=g,tgt=tgt,L=tgt-q[4],band=band(q[1],q[2]))
