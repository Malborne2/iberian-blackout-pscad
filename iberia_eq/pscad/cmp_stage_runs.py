r"""Compare two stage-C runs: VDF of A2_BAD vs its stage-2 / stage-3 thresholds and the BAD 400 kV PMU voltage (S31 sec 121).
usage: python iberia_eqpscad
p_stage_runs.py (run from iberia_eqpscad; runs r1a and n16_24 hard-coded)
"""
import sys; sys.path.insert(0,'.')
import numpy as np, re
from legacy_out import load, WORK
from pmu import pmu
def plants(work):
    bf=os.path.join(WORK, work, "v2.gf81_x86"); mp=open(os.path.join(bf, "v2.map"),encoding="latin-1").read(); order=[]
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):',mp):
        if x not in order: order.append(x)
    fs=re.sub(r"&\s*\n\s*&","",open(os.path.join(bf, "Main.f"),encoding="latin-1").read())
    cl=[[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n",fs,flags=re.S)]
    return {v[2][2:]:(i,float(v[16]),float(v[18])) for i,v in zip(order,cl)}
R={}
for run,work in (("v18g2c_r1ac","v18g2c_r1a"),("v18g2c_n16_24c","v18g2c_n16_24")):
    t,c=load(rf"C:\PSCAD_work\v2_runs\{run}","v2"); r=t-12; P=plants(work)
    q=pmu(t,c["V_BAD[1]"],c["V_BAD[2]"],c["V_BAD[3]"],cycles=3); R[run]=(r,c,P,q)
for x in (76.5,77.0,77.5,77.76,78.0,78.3,78.45,78.6):
    row=[]
    for run in R:
        r,c,P,q=R[run]; i,vt2,vt3=P["A2_BAD"]
        row.append(f"VDF {np.interp(x,r,c[i+':VDF']):.4f} (Vt2 {vt2:.4f} Vt3 {vt3:.4f}) BAD {np.interp(x,q['t']-12,q['V']):.1f}")
    print(f"r {x:5.2f} | r1a: {row[0]} | n16_24: {row[1]}")
