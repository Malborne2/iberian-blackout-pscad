r"""Offline screen of P11 / P1 against no measure (run in iberia_eq/pscad; output folder = argument).
The o0 job compares the default results with an older fullnet_swing.py saved as _orig_swing.py; it is skipped when that file is absent."""
import os,subprocess,sys,numpy as np
sys.path.insert(0,'.'); from twin_cfg import BASE0,CL,RT,ENV,chain_keys
S=sys.argv[1]; r='v68gw4S1Y6k3ec'; B=f'{BASE0},{CL},{chain_keys(r)}'; O=f'{B},rt.R2_Badajoz4a=76.443'
J=[('_orig_swing.py','o0','cal',f'{B},{RT}','80.0'),('fullnet_swing.py','t3','p1',f'{O},vqc=2.67,rfixtol=0','82.0'),('fullnet_swing.py','t3','g',f'{O},gfm=1,rfixtol=0','82.0'),('fullnet_swing.py','t3','own',f'{O},rfixtol=0','82.0')]
P=[]; os.makedirs(S+'/t3',exist_ok=True)
if not os.path.exists('_orig_swing.py'): J=J[1:]
for f,d,k,v,end in J:
    e=dict(os.environ,**ENV,PYTHONDONTWRITEBYTECODE='1',FULLNET_DUMP=f'{S}/{d}',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    P.append((d,k,subprocess.Popen([sys.executable,'-X','utf8',f,r,'--from','76.1','--to',end,'--quiet','--var',f'{k}:{v}'],env=e,stdout=open(f'{S}/{d}_{k}.txt','w'),stderr=subprocess.STDOUT)))
for d,k,p in P: p.wait(); print(d,k,p.returncode)
if len(J)<4: sys.exit()
a,b=np.load(f'{S}/o0_cal.npz',allow_pickle=True),np.load(f'{S}/t2_cal.npz',allow_pickle=True)
bad=[n for n in a.files if n not in b.files or a[n].shape!=b[n].shape or (a[n].dtype!=object and not np.array_equal(a[n],b[n],equal_nan=a[n].dtype.kind=='f')) or (a[n].dtype==object and a[n].tolist()!=b[n].tolist())]
print('default unchanged' if not bad and set(a.files)==set(b.files) else 'DIFFERENT',len(a.files),bad[:8])
