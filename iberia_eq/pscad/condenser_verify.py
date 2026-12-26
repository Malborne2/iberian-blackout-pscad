r"""P4 pre-run check (S36 sec 88; paper session): the eight condensers in a case carry exactly the start state of the json (V0 / Ph0, 6 digits).
Reads the work case v2.pscx (the file that gets built) and, if given, the built Main.f. Exit 1 on any difference.
usage: python iberia_eq\pscad\condenser_verify.py --case C:\PSCAD_work\claude-main\v76p4 --state condenser_state_fit.json
"""
import argparse, json, os, re, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); B = ("SCE", "BAD", "SE", "VAL", "GRA", "CAC", "MAD", "CAT")
ap = argparse.ArgumentParser(); ap.add_argument("--case", required=True); ap.add_argument("--state", required=True); a = ap.parse_args()
S = json.load(open(os.path.join(HERE, a.state), encoding="utf-8")); bad = 0; B = [k for k in S if not k.startswith("_")]   # S36 sec 92: bus order = the json order = the layout order (P0 labels 0.1, 0.2, ...)
U = {}
for u in ET.parse(os.path.join(a.case, "v2.pscx")).getroot().iter("User"):
    if u.get("defn") == "v2:SyncUnit":
        p = {q.get("name"): q.get("value") for q in u.iter("param")}
        if float(p["P0"]) < 1.0 and float(p["Sbase"]) < 1000: U[round(float(p["P0"]), 1)] = p
mf = os.path.join(a.case, "v2.gf81_x86", "Main.f"); F = {}
if os.path.exists(mf) and os.path.getmtime(mf) > os.path.getmtime(os.path.join(a.case, "v2.pscx")):
    f = open(mf, encoding="utf-8", errors="replace").read().replace("&\n     &", "")
    for m in re.finditer(r"CALL SyncUnitDyn\(([^)]*)\)", f):
        k = [x.strip() for x in m.group(1).split(",")]
        if float(k[6]) < 1.0 and float(k[1]) < 1000: F[round(float(k[6]), 1)] = (float(k[8]), float(k[9]))
for i, b in enumerate(B):
    p0 = round(0.1 * (i + 1), 1); p = U.get(p0)
    if p is None: print(f"{b}: no condenser P0 {p0} in the case"); bad += 1; continue
    v, ph = float(p["V0"]), float(p["Ph0"]); ok = abs(v - S[b]["vm"]) < 5e-7 and abs(ph - S[b]["ph"]) < 5e-7; bad += not ok
    fs = f", Main.f {F[p0][0]:.6f} / {F[p0][1]:.6f}" if p0 in F else ""
    if p0 in F and (abs(F[p0][0] - S[b]["vm"]) > 5e-7 or abs(F[p0][1] - S[b]["ph"]) > 5e-7): ok = False; bad += 1
    print(f"{'ok  ' if ok else 'FAIL'} {b}: case V0 {v:.6f} Ph0 {ph:.6f}, json {S[b]['vm']:.6f} / {S[b]['ph']:.6f}{fs}")
if len(U) != len(B): print(f"case has {len(U)} condensers, json {len(B)}"); bad += 1
print("CONDENSER VERIFY " + ("PASS" if not bad else "FAIL")); sys.exit(1 if bad else 0)
