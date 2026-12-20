r"""Sets the PSS washout time constant PSSTw of one SyncUnit instance (RUNLOG S34 sec 224). The instance carries only the parameters it was built with, PSSTw stays at its definition default (10 s) until it is written. Value only.
usage: python iberia_eq/pscad/patch_psstw.py --pscx <case>\\v2.pscx --p0 4033.4 --tw 1.0"""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--p0", type=float, required=True); ap.add_argument("--tw", type=float, required=True); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); d = [x for x in root.iter("Definition") if x.get("name") == "SyncUnit"][0]
if "PSSTw" not in [p.get("name") for p in d.iter("parameter")]: sys.exit("SyncUnit has no PSSTw")
m = [u for u in root.iter("User") if u.get("defn") == "v2:SyncUnit" and any(q.get("name") == "P0" and abs(float(q.get("value")) - a.p0) < 1e-6 for q in u.iter("param"))]
if len(m) != 1: sys.exit(f"{len(m)} units with P0 {a.p0:g}")
pl = m[0].find("paramlist"); q = [x for x in pl if x.get("name") == "PSSTw"]
if q: q[0].set("value", f"{a.tw:g}")
else: ET.SubElement(pl, "param", name="PSSTw", value=f"{a.tw:g}")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"PSSTw {a.tw:g} s on the unit P0 {a.p0:g}; written {a.pscx}")
