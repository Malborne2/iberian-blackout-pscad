import re,glob,numpy as np
R="C:/PSCAD_work/claude-main/v2_runs/"; W="C:/PSCAD_work/claude-main/"
def V(run):
    t=open(R+run+"/v2.infx",encoding="latin1").read(); o={}; tm=None
    for m in re.finditer(r'name="Main\(0\):(V_\w+|PFR)" index="(\d+)"[^>]*?(?:dim="(\d)")?[^>]*>',t):
        n=3 if m[1].startswith("V_") else 1; y=[]
        for i in range(int(m[2])-1,int(m[2])-1+n):
            f=glob.glob(f"{R}{run}/v2_{i//10+1:02d}.out")
            if not f: break
            with open(f[0],"rb") as h: h.seek(0,2); h.seek(-min(h.tell(),900000),2); L=[q.split() for q in h.read().decode().splitlines()[1:-1]]
            w=max(map(len,L)); L=[q for q in L if len(q)==w][-4000:]; y.append([float(q[i%10+1]) for q in L]); tm=(float(L[0][0]),float(L[-1][0]))
        if len(y)==n: o[m[1]]=float(np.sqrt((np.array(y)**2).sum(0)).mean()) if n==3 else float(np.mean(y))
    return o,tm
def G(c):
    t=open(W+c+"/v2.pscx",encoding="utf-8",errors="ignore").read(); return {m[1]:m[0] for m in re.finditer(r'<User [^>]*?id="(\d+)"[^>]*?>.*?</User>',t,re.S) if 'defn="master:gain"' in m[0]}
a,ta=V("v97b1"); b,tb=V("v99b1"); print("window t",ta,tb,"PFR",round(a.get("PFR",0),1),round(b.get("PFR",0),1))
ga,gb,g8=G("v97"),G("v99"),G("v98"); 
def g(s):
    try: return float(re.search(r'name="G" value="([^"]+)"',s)[1])
    except (ValueError,TypeError): return 0.0

fac={round(g(ga[i]),3):(g(gb[i])/g(ga[i]),(g(gb[i])/g(ga[i]))**(1/1.2)) for i in ga if i in gb and g(ga[i])>0 and abs(g(ga[i])-g(gb[i]))>1e-6}
names={113.463:"MAD",127.179:"SE",131.025:"ARA",145.35:"CYL",152.928:"GRA",145.654:"WAN",613.091:"BAD",919.649:"CAC",148.327:"SCE",63.758:"NW",54.745:"N",37.426:"CAT",79.47:"VAL",232.574:"PT_N",64.709:"PT_S",32.0:"MA"}
print("zone  V used for gain | V97 settled | V99 settled | v99 load power against v97 [%] (exponent 2.0 / 0.8)")
for k,(f,v) in sorted(fac.items()):
    z=names.get(k) or next((n for q,n in names.items() if abs(q-k)<.01),"?"); x,y=a.get("V_"+z),b.get("V_"+z)
    if x: print(f"{z:5s} {v:.4f} | {x:.4f} | {y:.4f} | {100*(y**2/f/x**.8-1) if False else 100*(f**-1*y**2/x**.8-1):+.2f}")
print("Carmona pu",round(a["V_CAR"],4),round(b["V_CAR"],4)) if "V_CAR" in a else None
