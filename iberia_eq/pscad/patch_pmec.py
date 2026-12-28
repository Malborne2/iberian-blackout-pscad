"""Sets the power trim Pmec of single units, found by P0 and by their start-angle bus (two units share P0 = 760) (RUNLOG sec 60, agent claude-paper).
usage: python iberia_eq/pscad/patch_pmec.py --pscx <case .pscx> --lf <load flow json the case holds now> --set 290.0@CYL=0.1,760.0@CYL=-0.1"""
import argparse, json, math, os, sys, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--lf", required=True); ap.add_argument("--set", required=True); a = ap.parse_args()
L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), a.lf))); t = ET.parse(a.pscx); n = 0; w = [x.replace("=", "@").split("@") for x in a.set.split(",")]
for u in t.getroot().iter("User"):
    if u.get("defn") != "v2:SyncUnit": continue
    p = {q.get("name"): q for q in u.iter("param")}
    for p0, b, v in w:
        if abs(float(p["P0"].get("value").split()[0]) - float(p0)) < .01 and abs(float(p["Ph0"].get("value").split()[0]) - math.radians(L[b]["va"])) < 2e-6: print(f"SyncUnit P0 {p0} at {b}: Pmec {p['Pmec'].get('value')} -> {v}"); p["Pmec"].set("value", v); n += 1
if n != len(w): sys.exit(f"STOP: {n} units found, {len(w)} expected; nothing written")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(t.getroot(), encoding="unicode")); print("written", a.pscx)
