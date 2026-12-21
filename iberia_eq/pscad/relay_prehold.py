# S33 sec 25 (claude-mac): would the stage-C named-relay settings (rvt / rtt of a spec line) have tripped any named relay
# before r 76, where B1 / B2 ran with the relays held? Reads each stage record with its OWN build folder (channel-map trap,
# S33 sec 18), rebuilds VMF = lag(VDF, Trel) and reports per relay: max VMF before r 76, the threshold, the longest continuous
# time above it before r 76 and the stage-1 delay. A relay "would trip early" if that time >= the delay.
# usage: python relay_prehold.py "<rvt>" "<rtt or ->" rec1:build1 [rec2:build2 ...]   (records in $PSCAD_RUNS, builds in run root)
import os,re,sys,numpy as np
sys.path.insert(0,"iberia_eq/pscad"); from legacy_out import load
rvt={float(a):float(b) for a,b in (x.split(":") for x in sys.argv[1].split(","))}
rtt={} if sys.argv[2]=="-" else {float(a):float(b) for a,b in (x.split(":") for x in sys.argv[2].split(","))}
root=os.environ.get("PSCAD_RUNROOT",r"C:\PSCAD_work\claude-main"); res={}
for rb in sys.argv[3:]:
    rec,bld=rb.split(":"); bf=os.path.join(root,bld,"v2.gf81_x86")
    mp=open(os.path.join(bf,"v2.map"),encoding="latin-1").read()
    fs=re.sub(r"&\s*\n\s*&","",open(os.path.join(bf,"Main.f"),encoding="latin-1").read())
    cl=[[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n",fs,flags=re.S)]
    order=[x for _,x in sorted((int(p),x) for p,x in re.findall(r'PGB\((\d+)\)[^\n]*Path="Main.0..(RES_Plant.\d+.):TRIP"',mp))]
    TRO={round(float(a),2):float(b) for a,b in (x.split(":") for x in os.environ.get("TREL","").split(",") if x)}  # S35 sec 3: stage-C Trel override, Sbase:s
    t,c=load(os.path.join(os.environ["PSCAD_RUNS"],rec),"v2"); r=t-12; dt=r[1]-r[0]
    for ch,v in zip(order,cl):
        sb=round(float(v[3]),2)
        if sb not in rvt: continue
        trel=TRO.get(sb,float(v[28])); vdf=np.asarray(c[ch+":VDF"],float); vmf=np.empty_like(vdf); vmf[0]=vdf[0]
        for k in range(1,len(vdf)): vmf[k]=vmf[k-1]+(vdf[k]-vmf[k-1])*dt/max(trel,dt)
        m=r<76.0; ab=vmf[m]>rvt[sb]; run=best=0.0; tf=None
        for k,a_ in enumerate(ab):
            run=run+dt if a_ else 0.0; best=max(best,run)
            if tf is None and sb in rtt and run>=rtt[sb]-1e-9: tf=r[m][k]
        o=res.setdefault(sb,[v[2][2:],0.0,0.0,None])
        o[1]=max(o[1],vmf[m].max()); o[2]=max(o[2],best); o[3]=o[3] if o[3] is not None else tf
print(f"{'relay':16s} {'Sbase':>7s} {'maxVMF<76':>9s} {'Vt1':>7s} {'margin':>7s} {'t_above':>7s} {'Tt1':>5s} {'trip_r':>6s}")
for sb,(nm,mx,ta,tf) in sorted(res.items(),key=lambda x:x[1][0]):
    print(f"{nm:16s} {sb:7.2f} {mx:9.4f} {rvt[sb]:7.4f} {rvt[sb]-mx:+7.4f} {ta:7.2f} {rtt.get(sb,float('nan')):5.2f} {'-' if tf is None else f'{tf:.2f}':>6s}")
