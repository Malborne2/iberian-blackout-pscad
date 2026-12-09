# S33 sec 30 (claude-mac): zone-aggregate version of relay_prehold.py. Stage C sets the aggregate OV stages (agg1-3) at r 76;
# B1 / B2 ran with the build values. Would the stage-C stages trip anything before r 76 if active from r 0? Reads the stage
# records with their own builds; VMF = lag(VDF, Trel); stage k trips when VMF > (pre + dV_k) / 400 for >= Tt_k.
# usage: python agg_prehold.py "agg1" "agg2" "agg3" pre_from_build rec1:build1 [...]   (agg strings as in the spec, e.g. 36.00:0.5500:1.9)
import os,re,sys,numpy as np
sys.path.insert(0,"iberia_eq/pscad"); from legacy_out import load; import res_loss
a1,a2,a3,pre_from=sys.argv[1:5]
d1,_,t1=(float(x) for x in a1.split(":")); d2,_,t2=(float(x) for x in a2.split(":")); d3,t3=(float(x) for x in a3.split(":"))
blog=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),f"build_{pre_from}.log"),encoding="utf-8",errors="replace").read()
PRE={m.group(1):float(m.group(3)) for m in re.finditer(r"aggregate Sbase ([\d.]+) at (\S+): pre ([\d.]+)",blog)}
res={}
for rb in sys.argv[5:]:
    rec,bld=rb.split(":"); t,c=load(os.path.join(os.environ["PSCAD_RUNS"],rec),"v2"); r=t-12; dt=r[1]-r[0]
    bf=os.path.join(os.environ.get("PSCAD_RUNROOT",r"C:\PSCAD_work\claude-main"),bld,"v2.gf81_x86")
    fs=re.sub(r"&\s*\n\s*&","",open(os.path.join(bf,"Main.f"),encoding="latin-1").read())
    cl=[[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n",fs,flags=re.S)]
    trel={v[2][2:]:float(v[28]) for v in cl}
    for ch,nm,sb in res_loss.instances(bld):
        key=f"{sb:g}"
        if not nm.startswith("A") or key not in {f"{float(k):g}" for k in PRE}: continue
        pre=[PRE[k] for k in PRE if f"{float(k):g}"==key][0]
        vdf=np.asarray(c[ch+":VDF"],float); y=np.empty_like(vdf); y[0]=vdf[0]
        for k in range(1,len(vdf)): y[k]=y[k-1]+(vdf[k]-y[k-1])*dt/max(trel[nm],dt)
        m=r<76.0; o=res.setdefault(nm,[pre,0.0,{}])
        o[1]=max(o[1],y[m].max()*400)
        for st,(d,td) in {"s1":(d1,t1),"s2":(d2,t2),"s3":(d3,t3)}.items():
            ab=y[m]>(pre+d)/400; run=best=0.0
            for q in ab: run=run+dt if q else 0.0; best=max(best,run)
            o[2][st]=max(o[2].get(st,0.0),best)
print(f"stages: s1 +{d1:g} kV / {t1:g} s, s2 +{d2:g} kV / {t2:g} s, s3 +{d3:g} kV / {t3:g} s")
print(f"{'aggregate':12s} {'pre kV':>7s} {'max kV <76':>10s} {'rise':>6s} {'margin s3':>9s}  time above s1/s2/s3 (s)")
for nm,(pre,mx,ta) in sorted(res.items()):
    print(f"{nm:12s} {pre:7.1f} {mx:10.1f} {mx-pre:+6.1f} {pre+d3-mx:+9.1f}  {ta['s1']:.2f} / {ta['s2']:.2f} / {ta['s3']:.2f}")
