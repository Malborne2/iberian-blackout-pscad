"""Exchange error (rms, r 76.5-81.45, against Fig 4-91 less 1,000 MW) and dips of swing_free variants of v80kgAE1c; usage: swing_free_score.py <dir that holds sf/> <variant> ...  (d0 must exist; RUNLOG sec 116)"""
import os,sys,csv,numpy as np
from legacy_out import load
S=sys.argv[1]; M=np.array([(float(x["t_sim_s"]),float(x["P_pmu_MW"])) for x in csv.DictReader(open("../../data/targets_fig4-91.csv",encoding="utf-8")) if x["P_pmu_MW"] not in("","nan")]).T; g=np.arange(76.5,81.45,.01)
t,c=load(os.path.join(os.environ["PSCAD_RUNS"],"v80kgAE1c"),"v2"); r=np.asarray(t)-12; n=int(round(.04/np.median(np.diff(r)))); p=np.interp(g,r,np.convolve(np.asarray(c["PFR"]),np.ones(n)/n,"same")); R=lambda a,b:np.sqrt(np.mean((a-b)**2))
o=lambda z:np.load(f"{S}/sf/v80kgAE1c_{z}.npy"); s=np.sign(np.corrcoef(p,np.interp(g,*M))[0,1]); m=s*np.interp(g,*M); q=lambda z:np.interp(g,o(z)[:,0],o(z)[:,1])
sg=np.sign(np.corrcoef(p,q("d0"))[0,1]); off=min((-2000,-1000,0,1000,2000),key=lambda k:R(p,m+k)); m=m+off; print("measured offset used",off,"| PSCAD AE1",round(R(p,m)),"| offline d0 vs PSCAD",round(R(sg*q("d0"),p)))
for z in sys.argv[2:]:
    a=o(z); w=lambda x,y,j:a[(a[:,0]>x)&(a[:,0]<y),j].min(); print(f"{z:9s} exchange error {R(sg*q(z),m):5.0f} MW | WAN {w(80.2,80.8,3):.0f} {w(81,81.42,3):.0f} | SE {w(80.2,80.8,8):.0f} {w(81,81.42,8):.0f}")
