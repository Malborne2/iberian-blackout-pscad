"""Identity of two PSCAD records whose module order differs: pair the module channels by content before 11.49 s, then list the first differences.
Used for v78a against v78qa (RUNLOG claude-paper sec 33). usage: python iberia_eq/pscad/mitigation/part2/identity_by_content.py <run A> <run B>"""
import sys,os,collections; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
import numpy as np; from legacy_out import load
R=os.environ.get('PSCAD_RUNS','C:/PSCAD_work/claude-main/v2_runs')+'/'; t,a=load(R+sys.argv[1],'v2'); _,b=load(R+sys.argv[2],'v2')
G=lambda c:{k:np.asarray(v).ravel() for k,v in c.items() if ':' in k and '(' in k}; a,b=G(a),G(b); m=(t<11.49); s=lambda k:(k.split('(')[0],k.split(':')[1]); A=collections.defaultdict(list)
for k in a: A[s(k)].append(k)
used=set(); out=[]; nom=[]
for k,y in b.items():
    c=[(np.abs(a[q][m][::25]-y[m][::25]).max(),q) for q in A[s(k)] if q not in used]
    if not c: nom.append(k); continue
    e,q=min(c); used.add(q); sc=max(1e-9,np.abs(y[m]).max())
    if e>1e-5*sc: nom.append((k,q,round(float(e),5),round(float(sc),4)))
    d=np.abs(a[q]-y); n=np.flatnonzero(d>1e-5*sc); 
    if len(n): out.append((round(float(t[n[0]]),3),k,q,float(a[q][n[0]]),float(y[n[0]]),float(d[m].max()),float(d.max()),float(a[q][-1]),float(y[-1])))
print('no exact partner before 11.49:',len(nom),nom[:12]); out.sort(); print(len(out)); [print(*[round(x,4) if isinstance(x,float) else x for x in o]) for o in out if o[0]>11.4][:0]
for o in [o for o in out if o[0]>11.4][:16]: print(*[round(x,4) if isinstance(x,float) else x for x in o])

