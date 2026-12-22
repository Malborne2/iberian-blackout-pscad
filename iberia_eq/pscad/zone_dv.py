# S35 sec 7 (claude-mac): zone-aggregate VMF rise over the pre-event value (kV) on a stage-C record; usage zone_dv.py run build [lag]
import os,re,sys,numpy as np
sys.path.insert(0,"iberia_eq/pscad"); from legacy_out import load
run,bld=sys.argv[1],sys.argv[2]; lag=float(sys.argv[3]) if len(sys.argv)>3 else 0.04
root=os.environ["PSCAD_RUNROOT"]; bf=os.path.join(root,bld,"v2.gf81_x86")
mp=open(os.path.join(bf,"v2.map"),encoding="latin-1").read()
fs=re.sub(r"&\s*\n\s*&","",open(os.path.join(bf,"Main.f"),encoding="latin-1").read())
cl=[[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n",fs,flags=re.S)]
order=[]
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):',mp):
    if x not in order: order.append(x)
t,c=load(os.path.join(os.environ["PSCAD_RUNS"],run),"v2"); r=t-12; dt=r[1]-r[0]
T=[77.0,77.5,78.0,78.5,78.8,79.0,79.2,79.4,79.6]
print("zone        Vt1  Vt2  Vt3 (pu) | dV kV over value at r 76.1, at r "+" ".join(f"{x:5.1f}" for x in T))
for ch,v in zip(order,cl):
    nm=v[2]
    if not nm.startswith("T_A"): continue
    vdf=np.asarray(c[ch+":VDF"],float); y=np.empty_like(vdf); y[0]=vdf[0]
    for k in range(1,len(vdf)): y[k]=y[k-1]+(vdf[k]-y[k-1])*dt/max(lag,dt)
    p0=y[np.searchsorted(r,76.1)]
    print(f"{nm[2:]:11s} {v[14]:>6s} | pre {p0*400:6.1f} kV | "+" ".join(f"{(y[np.searchsorted(r,x)]-p0)*400:5.1f}" for x in T))
