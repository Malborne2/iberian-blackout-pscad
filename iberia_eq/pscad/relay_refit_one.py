# S33 sec 26 (claude-mac): find stage-1 settings (Vt1, Tt1) of ONE named relay that (a) never trip before r 76 on the stage-B
# records (relays held there) and (b) trip at the same time as in a stage-C record. Before that relay trips the path does not
# depend on its settings, so a setting that reproduces the trip time reproduces the run exactly, and the r 76 hold is no
# longer load-bearing for it. Reads each record with its own build folder (channel-map trap).
# usage: python relay_refit_one.py NAME VMIN stageC_rec:build stageB_rec:build [...]   VMIN = lowest allowed Vt1 (pu)
# env: TARGET (trip time to match instead of the record's, must be earlier), DV (Vt1 step, 0.0005), DT (Tt1 step, 0.02), TOL (trip-time tolerance s, 0.005), MARGIN (pu over the pre-76 max, 0.0005)
import os,re,sys,numpy as np
sys.path.insert(0,"iberia_eq/pscad"); from legacy_out import load
name,vmin=sys.argv[1],float(sys.argv[2]); root=os.environ.get("PSCAD_RUNROOT",r"C:\PSCAD_work\claude-main")
def vmf_of(rb):
    rec,bld=rb.split(":"); bf=os.path.join(root,bld,"v2.gf81_x86")
    mp=open(os.path.join(bf,"v2.map"),encoding="latin-1").read()
    fs=re.sub(r"&\s*\n\s*&","",open(os.path.join(bf,"Main.f"),encoding="latin-1").read())
    cl=[[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n",fs,flags=re.S)]
    order=[x for _,x in sorted((int(p),x) for p,x in re.findall(r'PGB\((\d+)\)[^\n]*Path="Main.0..(RES_Plant.\d+.):TRIP"',mp))]
    t,c=load(os.path.join(os.environ["PSCAD_RUNS"],rec),"v2"); r=t-12; dt=r[1]-r[0]
    for ch,v in zip(order,cl):
        if v[2][2:]==name:
            trel=float(os.environ.get("TRELV",v[28]));   # S35 sec 6: TRELV = stage-C measuring lag applied to every record
            vdf=np.asarray(c[ch+":VDF"],float); y=np.empty_like(vdf); y[0]=vdf[0]
            for k in range(1,len(vdf)): y[k]=y[k-1]+(vdf[k]-y[k-1])*dt/max(trel,dt)
            tr=c.get(ch+":TRIP"); return r,y,dt,float(v[14]),float(v[15]),(None if tr is None else np.asarray(tr,float))
    sys.exit(f"{name} not in {bld}")
def first_trip(r,y,dt,vt,td):
    run=0.0
    for k in range(len(r)):
        run=run+dt if y[k]>vt else 0.0
        if run>=td-1e-9: return r[k]
    return None
rc,yc,dtc,vt0,td0,trc=vmf_of(sys.argv[3]); t_now=first_trip(rc,yc,dtc,vt0,td0)
print(f"{name}: stage-C settings Vt1 {vt0:.4f} Tt1 {td0:.2f} -> trip r " + ("none (relay parked / forced; S36)" if t_now is None else f"{t_now:.4f}") + f" (record sample {dtc*1000:g} ms)")
if t_now is None: t_now = float(os.environ.get("TARGET", 1e9))   # S36 (claude-main): forced plant, fit to TARGET
if os.environ.get("TARGET"):   # S35 sec 6 (claude-mac): re-time to a target (report) time; exact while the relay is the next event on the record path
    tg=float(os.environ["TARGET"]); assert tg<=t_now+1e-9, "TARGET after the record trip: the record path past it is not this relay's"
    print(f"target trip r {tg:.4f} (env TARGET)"); t_now=tg
B=[vmf_of(x) for x in sys.argv[4:]]; mx=max(b[1][b[0]<76].max() for b in B); print(f"max VMF before r 76 (stage B): {mx:.4f}")
m=(rc>=76.0)&(rc<=t_now+1e-9); print(f"VMF r 76 -> {t_now:.2f}: min {yc[m].min():.4f} max {yc[m].max():.4f}")
DV,DT,TOL,MG=(float(os.environ.get(k,d)) for k,d in (("DV","0.0005"),("DT","0.02"),("TOL","0.005"),("MARGIN","0.0005")))
ok=[]
for vt in np.arange(max(vmin,mx+MG),yc[m].max(),DV):
    for td in np.arange(DT,3.01,DT):
        tt=first_trip(rc,yc,dtc,vt,td)
        if tt is not None and abs(tt-t_now)<=TOL and all(first_trip(b[0][b[0]<76],b[1][b[0]<76],b[2],vt,td) is None for b in B):
            ok.append((vt,td,tt))
ok.sort(key=lambda q:(abs(q[2]-t_now),-q[0]))
print(f"{len(ok)} settings reproduce the trip within {TOL*1000:g} ms with no trip before r 76 (best first)")
for vt,td,tt in ok[:15]: print(f"  Vt1 {vt:.4f}  Tt1 {td:.3f}  trip r {tt:.4f}  ({(tt-t_now)*1000:+.1f} ms)")
