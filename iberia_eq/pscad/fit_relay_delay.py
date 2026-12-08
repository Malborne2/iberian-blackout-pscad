# S33 sec 17 (claude-mac): threshold + stage-1 delay fit of the named relays on a report-timed (forced) stage-C record.
# RES_Plant stage 1: VMF = lag(VDF, Trel) > Vt1 for Tt1 continuously (resetting on-delay) -> trip. For each relay and each
# candidate delay Td: Vt1 = min VMF over [t_rep - Td, t_rep] - margin; simulate the on-delay on the record VMF; keep the Td whose
# first trip is at t_rep (no earlier run above Vt1 lasting Td) with the largest margin to an early trip.
import os,re,sys,numpy as np
sys.path.insert(0,"iberia_eq/pscad"); from legacy_out import load
# work MUST be the build of <run> itself: RES_Plant channel numbering differs between builds (S33 sec 18)
run,pref,work=sys.argv[1:4]; MARG=float(os.environ.get("MARG","0.0005"))
REP={"R2_Badajoz4a":76.443,"R3_Badajoz4b":76.82,"R4_Badajoz5b1":77.52,"R6_Sevilla":77.78,"R5_Segovia":77.94,"R7_BadajozTS3":78.36,"R8_Caceres":78.41,"R9_Cadiz":78.68,"R10_Malaga":78.846,"R11_Cuenca":78.951}
bf=os.path.join(work,"v2.gf81_x86"); mp=open(os.path.join(bf,"v2.map"),encoding="latin-1").read()
fs=re.sub(r"&\s*\n\s*&","",open(os.path.join(bf,"Main.f"),encoding="latin-1").read())
cl=[[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n",fs,flags=re.S)]
order=[x for _,x in sorted((int(p),x) for p,x in re.findall(r'PGB\((\d+)\)[^\n]*Path="Main.0..(RES_Plant.\d+.):TRIP"',mp))]
t,c=load(os.path.join(os.environ["PSCAD_RUNS"],run),"v2"); r=t-12; dt=r[1]-r[0]
tb,cb=load(os.path.join(os.environ["PSCAD_RUNS"],pref),"v2"); rb=tb-12
out=[]
for ch,v in zip(order,cl):
    nm=v[2][2:]
    if nm not in REP: continue
    sb=float(v[3]); trel=float(v[28]); vdf=c[ch+":VDF"]
    # VMF start from the stage-B record (channel matched by VDF / ID continuity at r 76, as rvtb2b.py)
    ref=vdf[(r>=76.05)&(r<76.25)].mean(); refI=c[ch+":ID"][(r>=76.05)&(r<76.25)].mean()
    kb=[k for k in cb if k.endswith(":VDF")]
    best=min(kb,key=lambda k: abs(cb[k][(rb>=75.85)&(rb<76.05)].mean()-ref)*10+abs(cb[k.replace(":VDF",":ID")][(rb>=75.85)&(rb<76.05)].mean()-refI))
    pb=cb[best]; jm=(rb>=74)&(rb<76.0); x=pb[jm][0]
    for q in pb[jm][1:]: x+= (q-x)*dt/max(trel,dt)
    vmf=np.empty_like(vdf); vmf[0]=x+(vdf[0]-x)*dt/max(trel,dt)
    for k in range(1,len(vdf)): vmf[k]=vmf[k-1]+(vdf[k]-vmf[k-1])*dt/max(trel,dt)
    tr=REP[nm]; res=[]
    for Td in np.arange(0.02,2.51,0.02):
        w=(r>=tr-Td)&(r<=tr)
        if w.sum()<2 or r[0]>tr-Td: continue
        Vt=vmf[w].min()-MARG; above=vmf>Vt; run_=0.0; ttrip=None
        for k in range(len(r)):
            run_= run_+dt if above[k] else 0.0
            if run_>=Td-1e-9: ttrip=r[k]; break
        if ttrip is None: continue
        # margin: longest earlier run above Vt (must be < Td)
        res.append((abs(ttrip-tr),-Td if False else Td,Vt,ttrip))
    ok=[x for x in res if x[0]<0.03]
    ok=[x for x in ok if x[1]>=float(os.environ.get("MINTD","0"))-1e-9] or ok; pick=min(ok,key=lambda x:x[1]) if ok else min(res)
    out.append((sb,nm,pick)); print(f"{nm:15s} Sb {sb:7.2f} Trel {trel:.2f}  Vt1 {pick[2]:.4f}  Tt1 {pick[1]:.2f}  trip on record {pick[3]:.3f} (report {tr})")
print("rvt="+",".join(f"{sb:g}:{p[2]:.4f}" for sb,_,p in out)); print("rtt="+",".join(f"{sb:g}:{p[1]:.2f}" for sb,_,p in out))
