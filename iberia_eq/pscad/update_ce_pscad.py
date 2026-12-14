r"""Update the CE equivalent of a case in place from a design file (S31 sec 30; the CE refit of rms_cefit6.py).

usage: python iberia_eq\pscad\update_ce_pscad.py --pscx C:\PSCAD_work\<case>\v2.pscx --params v6i [--work-src C:\PSCAD_work\v4b]
The case must already carry the CE equivalent (add_ce_pscad.py) and must not be loaded in PSCAD. Recomputes the CE
machines' initial conditions with ce_equiv.add_ce on the same load-flow case as add_ce_pscad.py (so the twin and PSCAD
start identically), then sets:
  pi_section L_CEW (X_IW) and L_CEE (X_EW): Rp1 1 % of X, Lp1 X / w, Rz1 3 %, Lz1 3 X / w (as add_ce_pscad.py)
  SyncUnit CE-West / CE-East (Sbase = S_W / S_E; CE-West = the one with P0 != 0): H, P0, Q0, V0, Ph0, Kgov, Tgov, GovLim,
  XmQ1, MTq01
Prints old -> new for every value.
"""
import argparse, json, math, os, re, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
W50 = 2 * math.pi * 50
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--params", required=True)
ap.add_argument("--work-src", default=r"C:\PSCAD_work\v4b")
ap.add_argument("--vscale", type=float, default=1.0, help="S34c sec 86: scale both CE source voltages V0 (pre-event France hub / Carmona level; default 1 = unchanged)")
a = ap.parse_args()
from case_v2 import load_case
from ce_equiv import add_ce
P = json.load(open(os.path.join(HERE, "..", "rms", f"{a.params}_params.json"), encoding="utf-8"))
ce = {k: v for k, v in P["ce"].items() if not k.startswith("_")}; up = P.get("unit_params", {})
C = load_case(a.work_src); add_ce(C, **ce); U = {u["name"]: u for u in C["units"]}
root = ET.parse(a.pscx).getroot(); main_ = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]
users = main_.find("schematic").findall("User")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}
def setp(u, tag, **kv):
    have = pv(u)
    for k, v in kv.items():
        if k not in have: raise SystemExit(f"{tag}: parameter {k} missing")
        old = have[k].get("value"); have[k].set("value", str(v))
        if old != str(v): print(f"  {tag} {k}: {old} -> {v}")
for nm, X in (("L_CEW", ce["X_IW"]), ("L_CEE", ce["X_EW"])):
    pi = [u for u in users if u.get("defn") == "master:pi_section" and pv(u).get("Name") is not None and pv(u)["Name"].get("value") == nm]
    if len(pi) != 1: raise SystemExit(f"{nm}: {len(pi)} pi sections")
    setp(pi[0], nm, Rp1=f"{0.01 * X:.6g}", Lp1=f"{X / W50:.6g}", Rz1=f"{0.03 * X:.6g}", Lz1=f"{3 * X / W50:.6g}")
num = lambda s: float(re.match(r"\s*([-+0-9.eE]+)", s).group(1))
cs = [u for u in users if (u.get("defn") or "").endswith(":SyncUnit") and abs(num(pv(u)["Sbase"].get("value")) - 50000.0) < 1]
if len(cs) != 2: raise SystemExit(f"{len(cs)} CE machines (Sbase 50000)")
for u in cs:
    nm = "CE-West" if abs(num(pv(u)["P0"].get("value"))) > 1.0 else "CE-East"; m = U[nm]; kv = up.get(nm, {})
    setp(u, nm, H=f"{m['H']:g}", P0=f"{m['P0']:.1f}", Q0=f"{m['Q0']:.1f}", V0=f"{m['V0'] * a.vscale:.5f}", Ph0=f"{m['Ph0']:.6f}",
         Kgov=f"{kv.get('Kgov', m['Kgov']):g}", Tgov=f"{kv.get('Tgov', m['Tgov']):g}", GovLim=f"{m['GovLim']:g}",
         XmQ1=f"{kv.get('Xq1', 0.228):g}", MTq01=f"{kv.get('Tq01', 0.85):g}")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
