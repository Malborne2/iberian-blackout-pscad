"""Granada: relay setting, trip time and how often its measured voltage crosses the limit before the trip. usage: python granada_margin.py <case> (stages <case>b1, <case>b)"""
import sys,re,numpy as np
for p in('pscad','audit'): sys.path.insert(0,'C:/PSCAD_work/claude-paper/repo/iberia_eq/'+p)
from legacy_out import load; import rec_order
W='C:/PSCAD_work/claude-main/'; x=sys.argv[1]
fs=re.sub(r"&\s*\n\s*&","",open(W+x+'/v2.gf81_x86/Main.f',encoding='latin-1').read()); cl=[[v.strip() for v in z.split(',')] for z in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n",fs,flags=re.S)]
out=[]
for st in('b1','b'):
    rec=W+'v2_runs/'+x+st; od=list(dict.fromkeys(re.findall(r'(RES_Plant\(\d+\)):',rec_order.mp(rec,W+x)))); u=[a for a,z in zip(od,cl) if z[2]=='T_R1_Granada'][0]
    t,c=load(rec,'v2'); r=np.asarray(t)-12; q=np.asarray(c[u+':STGSH'],float)[:len(r)]; j=np.flatnonzero(np.abs(np.diff(q))>.01); out.append((st,'trip',round(float(r[j[0]+1]),3) if len(j) else None))
    if st=='b':
        k=[n for n in c if n.startswith(u+':VDF')][0]; v=np.asarray(c[k],float)[:len(r)]; m=(r>55.3)&(r<56.9); out.append((k,'mean %.5f max %.5f min %.5f'%(v[m].mean(),v[m].max(),v[m].min())))
        for L in(1.0303,1.0313,1.0314): out.append((L,'upward crossings',[round(float(z),3) for z in r[1:][(v[1:]>=L)&(v[:-1]<L)&(r[1:]<57.3)][-6:]]))
par=re.search(r'<User [^>]*?defn="v2:RES_Plant"[^>]*>(?:(?!</User>).)*?value="394\.44".*?</User>',open(W+x+'/v2.pscx',encoding='utf-8',errors='ignore').read(),re.S)
print(x,{k:v for k,v in re.findall(r'<param name="(Vt1|Tt1|Hys\w*)" value="([^"]*)"',par[0])} if par else '',out)
