import re,sys,warnings,numpy as np
warnings.filterwarnings('ignore'); sys.path.insert(0,'C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad'); from legacy_out import load
C='C:/PSCAD_work/claude-main/'; case='v112kg'
S={3988.89:(1.0915,.15),2015.56:(1.0821,1.75),1902.22:(1.0936,.65),1541.67:(1.1268,.65),1536.67:(1.1286,.75),1497.78:(1.0603,1.4),1421.11:(1.0966,1.4)}
mp=open(C+case+'/v2.gf81_x86/v2.map',encoding='latin-1').read(); od=list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(RES_Plant\(\d+\)):',mp)))
x=open(C+case+'/v2.pscx',encoding='utf-8',errors='ignore').read(); sb=[float(dict(re.findall(r'<param name="([^"]*)" value="([^"]*)"',u[0]))['Sbase']) for u in re.finditer(r'<User [^>]*?defn="v2:RES_Plant"[^>]*>.*?</User>',x,re.S)]
t,c=load(C+'v2_runs/v112kgb','v2'); r=np.asarray(t)-12
for s,(vt,td) in S.items():
    y=np.asarray(c[od[[abs(q-s)<.02 for q in sb].index(True)]+':VDF'],float)[:len(r)]; k=int(.04/np.median(np.diff(r))); y=np.convolve(y,np.ones(k)/k,'same')[k:-k]; q=r[k:-k]; on=y>vt; n=m=0
    for v in on: n=n+1 if v else 0; m=max(m,n)
    print(s,'limit %.4f highest %.4f at r %.1f, longest above %.2f s of %.2f'%(vt,y.max(),q[y.argmax()],m*np.median(np.diff(r)),td))
