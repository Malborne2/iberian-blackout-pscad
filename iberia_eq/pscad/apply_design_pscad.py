r"""Write a twin design file's unit parameters into the instances of a PSCAD case (S31 sec 27).

usage: python iberia_eq\pscad\apply_design_pscad.py --case C:\PSCAD_work\<case> --design v6g
The case must not be loaded in PSCAD (skill P12). Units are found as iberia_eq/rms/case_v2.load_case finds them (build
log build_<case>.out + instance Sbase / P0 / V0 / Ph0), so the twin and PSCAD refer to the same instance. For every unit
of <design>_params.json unit_params the published SyncUnit / PumpUnit parameter is set (inserted if the instance does not
carry it yet):  KA->KA  TA->ExTA  KF->KF  TF->TF  Kpss->PSSK  T1..T4->PSST1..PSST4  Tw->PSSTw  Tq01->MTq01  Kgov->Kgov
Tgov->Tgov. CE-West / CE-East (not in the loader's unit list) are matched by Sbase 50000 and P0 (-P_t / 0). Other keys
(Xq1 ...) are reported and not applied. Afterwards the twin's design-vs-case check of this case must be empty; the
script runs it and exits 1 otherwise.
"""
import argparse, json, os, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); RMS = os.path.join(HERE, "..", "rms"); sys.path.insert(0, RMS)
PUB = dict(Kiq="Kiq", Kdrp="Kdrp", KA="KA", TA="ExTA", TB="ExTB", TC="ExTC", KF="KF", TF="TF", Kpss="PSSK", T1="PSST1", T2="PSST2", T3="PSST3", T4="PSST4", Tw="PSSTw",
           Tq01="MTq01", Kgov="Kgov", Tgov="Tgov")
ap = argparse.ArgumentParser(); ap.add_argument("--case", required=True); ap.add_argument("--design", required=True); a = ap.parse_args()
from case_v2 import load_case
C = load_case(a.case); P = json.load(open(os.path.join(RMS, f"{a.design}_params.json"), encoding="utf-8"))
pscx = os.path.join(a.case, "v2.pscx"); tree = ET.parse(pscx); root = tree.getroot()
key = lambda p: tuple(p.get(k) for k in ("Sbase", "P0", "V0", "Ph0"))
inst = {}
for u in root.iter("User"):
    if u.get("defn", "").endswith((":SyncUnit", ":PumpUnit")):
        p = {q.get("name"): q.get("value") for q in u.iter("param")}; inst.setdefault(key(p), []).append(u)
want = {}
for u in C["units"]: want[u["name"]] = key(u["prm"])
ce = [k for k in inst if k[0] in ("50000.0", "50000")]
for k in ce:
    nm = "CE-West" if abs(float(k[1])) > 1.0 else "CE-East"; want[nm] = k
n_set, skipped = 0, []
for nm, kv in P.get("unit_params", {}).items():
    if nm not in want: skipped.append(f"{nm}: no instance"); continue
    us = inst.get(want[nm], [])
    if len(us) != 1: raise SystemExit(f"{nm}: {len(us)} instances match {want[nm]}")
    u = us[0]; pe = u.find("paramlist") if u.find("paramlist") is not None else u.find("parameters")
    have = {q.get("name"): q for q in u.iter("param")}
    for k, v in kv.items():
        pk = PUB.get(k)
        if pk is None: skipped.append(f"{nm}.{k}"); continue
        val = f"{float(v):g}"
        if pk in have: have[pk].set("value", val)
        else:
            tmpl = next(iter(have.values())); q = ET.Element(tmpl.tag, dict(tmpl.attrib)); q.set("name", pk); q.set("value", val)
            (pe if pe is not None else u).append(q)
        n_set += 1
open(pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
print(f"{pscx}: {n_set} parameter values set from {a.design}; not applied: {', '.join(skipped) or 'none'}")
from design import apply_design_case
C2 = load_case(a.case); apply_design_case(C2, a.design)
d = [x for x in C2["design_vs_case"]]
print("design vs case:", "EMPTY (build matches the design)" if not d else f"{len(d)} differences"); [print("  " + x) for x in d]
sys.exit(1 if d else 0)
