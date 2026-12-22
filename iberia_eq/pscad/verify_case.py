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
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--expect", default="")
ap.add_argument("--root", default="", help="the case must lie under this folder (agent's own run root)")
ap.add_argument("--ref", default="", help="full diff: every parameter of every component in Main and in the SyncUnit / PumpUnit / "
                "RES_Plant definitions vs this case; a difference on a component not named in --allow fails")
ap.add_argument("--allow", default="", help="comma list: component names (Name param), defn:<definition>, new:<defn>, removed:<defn>, or <defn>.<param> (only that parameter may differ)")
ap.add_argument("--sets", action="append", default=[], help="'Defn|mkey=mval|k=v,k=v' (stage_variant --set form): every matching instance must carry it")
a = ap.parse_args()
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
import os
if a.root and not os.path.abspath(a.pscx).lower().startswith(os.path.abspath(a.root).lower() + os.sep):
    print(f"FAIL case {a.pscx} is not under the run root {a.root}"); bad += 1
for st in a.sets:
    d_, m_, kv_ = st.split("|"); mk, mv = m_.split("=")
    _kv = dict(x.split("=", 1) for x in kv_.split(","))
    if mk in _kv: mv = _kv[mk]                                    # S35 sec 18: the selector key itself is set (hvb / ptdg): match the new value
    def _eq(x, y):                                               # S34 sec 171: library defn with prefix (master:const) and text matches (Name=CT_SH)
        try: return abs(float(x) - float(y)) < 1e-6
        except ValueError: return str(x) == str(y)
    hits = [p for d, p in INST if d == d_.split(":")[-1] and p.get(mk) is not None and _eq(p[mk], mv)]
    if not hits: print(f"FAIL set {st}: no {d_} with {mk}={mv}"); bad += 1
    for kv in kv_.split(","):
        k, v = kv.split("=")
        for p in hits: chk(f"set {d_}[{mk}={mv}].{k}", float(p[k]) if k in p else None, float(v), 1e-6 * max(1, abs(float(v))))
if a.ref:
    def comps(r):
        dd = {d.get("name"): d for d in r.iter("Definition")}; out = {}
        for u in dd["Main"].find("schematic").findall("User"):
            pp = params(u); out[("Main", u.get("defn"), pp.get("Name", ""), u.get("x"), u.get("y"))] = (u.get("defn").split(":")[-1], pp.get("Name", ""), pp)
        for dn in ("SyncUnit", "PumpUnit", "RES_Plant"):
            if dn in dd:
                for u in dd[dn].iter("User"): out[(dn, u.get("defn"), u.get("x"), u.get("y"))] = (u.get("defn").split(":")[-1], f"defn:{dn}", params(u))
        return out
    R, C = comps(ET.parse(a.ref).getroot()), comps(root); AL = set(x for x in a.allow.split(",") if x); nd = 0
    for k in sorted(set(R) | set(C), key=str):
        if k not in C:                                           # S34 sec 202: removed:<defn> declares a removed part, as new:<defn> a new one
            ok_ = R[k][1] in AL or f"removed:{R[k][0]}" in AL; print(f"{'diff' if ok_ else 'FAIL'} removed {R[k][0]} {R[k][1]}"); bad += not ok_; nd += 1; continue
        if k not in R:
            ok_ = C[k][1] in AL or f"new:{C[k][0]}" in AL; print(f"{'diff' if ok_ else 'FAIL'} new {C[k][0]} {C[k][1]}"); bad += not ok_; nd += 1; continue
        dif = {q: (R[k][2].get(q), C[k][2].get(q)) for q in set(R[k][2]) | set(C[k][2]) if R[k][2].get(q) != C[k][2].get(q)}
        if dif:
            sel = [x for x in AL if x.startswith(C[k][0] + "[")]          # <defn>[mkey=mval].<param>: one instance, one parameter
            def inst_ok(q):
                for x in sel:
                    m_, par = x[len(C[k][0]) + 1:].split("].", 1); mk, mv = m_.split("=")
                    if par == q and C[k][2].get(mk) is not None and abs(float(C[k][2][mk]) - float(mv)) < 1e-6: return True
                return False
            ok_ = C[k][1] in AL or all(f"{C[k][0]}.{q}" in AL or inst_ok(q) for q in dif); nd += 1; bad += not ok_
            print(f"{'diff' if ok_ else 'FAIL'} {C[k][0]} {C[k][1]}: " + "; ".join(f"{q} {o} -> {n}" for q, (o, n) in sorted(dif.items())[:6]))
    print(f"full diff vs {a.ref}: {nd} components differ")
print("verify_case:", "PASS" if not bad else f"{bad} FAILED"); sys.exit(1 if bad else 0)
