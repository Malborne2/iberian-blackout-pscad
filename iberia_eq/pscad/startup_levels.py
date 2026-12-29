import re,glob,numpy as np
from concurrent.futures import ThreadPoolExecutor
R="C:/PSCAD_work/claude-main/v2_runs/"
def rd(run):
    t=open(R+run+"/v2.infx",encoding="latin1").read(); want={}
    for m in re.finditer(r'name="Main\(0\):(V_CAR|V_MAD|V_CAT|V_GRA|V_SE|PFR)" index="(\d+)"',t): want[m[1]]=[int(m[2])-1+k for k in range(1 if m[1]=="PFR" else 3)]
    for m in re.finditer(r'name="[^"]*?(SyncUnit\(\d+\)):(QOUT|POUT)" index="(\d+)"',t): want[m[1]+m[2]]=[int(m[3])-1]
    c={}; o={}
    for f in {i//10+1 for v in want.values() for i in v}:
        L=[]
        with open(f"{R}{run}/v2_{f:02d}.out") as h:
            next(h)
            for k,x in enumerate(h):
                if k%7==0: L.append(x)
        q=[x.split() for x in L]; w=max(map(len,q)); c[f]=np.array([x for x in q if len(x)==w],float)
    for n,v in want.items():
        y=[c[i//10+1][:,i%10+1] for i in v]; o[n]=y[0] if len(y)==1 else np.sqrt(sum(a*a for a in y))
    o["t"]=c[next(iter(c))][:,0]; return o
runs=["v97a","v98a","v99a","v97b1","v98b1","v99b1"]
with ThreadPoolExecutor(6) as p: D=dict(zip(runs,p.map(rd,runs)))
for k in runs:
    d=D[k]; t=d["t"]; e=np.linspace(t[0],t[-1],9); print(k,f"t {t[0]:.2f}-{t[-1]:.2f}")
    for n in ("V_CAR","V_CAT","V_GRA","PFR"):
        print("  ",n,[round(float(d[n][(t>=a)&(t<=b)].mean()),2) for a,b in zip(e[:-1],e[1:])])
s=lambda k,x:sum(v[-200:].mean() for n,v in D[k].items() if n.endswith(x))
