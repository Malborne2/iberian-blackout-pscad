r"""Pre-run check of a generated case (RUNLOG S34 sec 142, owner rule: verify every setting BEFORE a run starts).
Reads the .pscx as written and compares each expected value; exit 1 (and build_rt stops before stage A) on any mismatch.
Checks (all optional, comma list):  X.<pi_section>=ohm   (Lp1 x w50, tol 2 %)
                                    EFMX=<v>             (SyncUnit definition exciter ceiling, tol 1e-6)
                                    KA.<P0>=<v>          (SyncUnit instance with that P0)
                                    GRA_VT1=<pu>         (RES_Plant Sbase 394.44 Vt1, tol 1e-4)
                                    PAR.<defn>.<matchkey>=<matchval>.<key>=<v>  (any instance parameter)
usage: python iberia_eq\pscad\verify_case.py --pscx C:\PSCAD_work\<case>\v2.pscx --expect "X.L_CEW=64,X.L_CEWB=64,X.L_CEE=20,EFMX=9,KA.1045=100"
"""
import argparse, math, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--expect", required=True); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); W = 2 * math.pi * 50
defs = {d.get("name"): d for d in root.iter("Definition")}
main_ = defs["Main"].find("schematic").findall("User")
def params(u): return {q.get("name"): q.get("value") for q in u.iter("param")}
PI = {params(u)["Name"]: params(u) for u in main_ if u.get("defn") == "master:pi_section"}
INST = [(u.get("defn").split(":")[-1], params(u)) for u in main_]
bad = 0
def chk(label, got, want, tol):
    global bad
    ok_ = got is not None and abs(got - want) <= tol
    print(f"{'OK  ' if ok_ else 'FAIL'} {label}: built {got if got is not None else 'missing'}, expected {want}"); bad += not ok_
for kv in [x for x in a.expect.split(",") if x]:
    k, v = kv.rsplit("=", 1); v = float(v)
    if k.startswith("X."):
        p = PI.get(k[2:]); chk(k, round(float(p["Lp1"]) * W, 3) if p else None, v, 0.02 * abs(v))
    elif k == "EFMX":
        vals = [q.get("value") for q in defs["SyncUnit"].iter("param") if q.get("name") == "EFMX_1"]
        chk(k, float(vals[0]) if len(vals) == 1 else None, v, 1e-6)
    elif k.startswith("KA."):
        got = [float(p["KA"]) for d, p in INST if d == "SyncUnit" and abs(float(p.get("P0", "nan")) - float(k[3:])) < 1e-6]
        chk(k, got[0] if len(got) == 1 else None, v, 1e-6)
    elif k == "GRA_VT1":
        got = [float(p["Vt1"]) for d, p in INST if d == "RES_Plant" and abs(float(p.get("Sbase", "nan")) - 394.44) < 1e-6]
        chk(k, got[0] if len(got) == 1 else None, v, 1e-4)
    else: print(f"FAIL unknown check {k}"); bad += 1
print("verify_case:", "PASS" if not bad else f"{bad} FAILED"); sys.exit(1 if bad else 0)
