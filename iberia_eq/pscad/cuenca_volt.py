import sys,re
KK=sys.argv[1]; src=open("chain_check.py",encoding="utf-8").read(); i=re.search(r"^t, c, U = read\(A\.run",src,re.M).start(); src=src[:i].replace("os.path.abspath(__file__)","r'C:/PSCAD_work/claude-main/w36/iberia_eq/pscad/chain_check.py'")
sys.argv=["x","--run",KK+"c","--case",KK,"--ref","x","--ref-case","x"]; exec(src)
t,c,U=read(KK+"c",KK); r=t-12
s=re.sub(r"&\s*\n\s*&","",open(os.path.join(W,KK,"v2.gf81_x86","Main.f"),encoding="latin-1").read()); calls=[]
for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n",s,flags=re.S):
    v=[y.strip() for y in x.split(",")]; calls.append(float(v[next(k for k,y in enumerate(v) if re.match(r"-?\d+\.\d",y))]))
infx=open(os.path.join(R,KK+"c","v2.infx"),encoding="latin-1").read(); ci={}
for q in re.finditer(r'name="[^"]*?(RES_Plant\(\d+\))[^"]*"[^>]*?index="(\d+)"',infx): ci[q[1]]=min(int(q[2]),ci.get(q[1],10**9))
nm=dict(zip(sorted(ci,key=ci.get),calls)); u=next(k for k,v in nm.items() if v==588.89)
v=np.hypot(c[u+":VD"],c[u+":VQ"]); dt=np.median(np.diff(t)); n=max(1,int(.02/dt)); v=np.convolve(v,np.ones(n)/n,"same")
w=lambda a,b:(r>=a)&(r<b); print(KK,"max before 77.5",v[w(76.4,77.5)].max().round(4),"at",r[w(76.4,77.5)][v[w(76.4,77.5)].argmax()].round(2))
for T in (77.6,77.65,77.7,77.75,77.8,77.85,77.9,78.0): print(T,np.interp(T,r,v).round(4),end=" | ")
print()
for th in (1.0845,1.0860,1.0875,1.089,1.0907):
    k=np.where((r>76.4)&(v>th))[0]; print(th,"first above r",r[k[0]].round(3) if len(k) else None,end=" ; ")
print()
