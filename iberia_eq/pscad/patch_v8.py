r"""Design v8 edits on a replay case built by make_replay + patch_drivers (S31 sec 63; twin form: rms/v8p.sh).

usage: python iberia_eq\pscad\patch_v8.py --pscx C:\PSCAD_work\<case>\v2.pscx [--t0 12 --tw 5] [--beta 6.0] [--dg 525 --dg-ramp 55]
                                          [--psum 20590] [--ps 12943] [--uscale 1.5] [--vlf-case C:\PSCAD_work\v6i]
Edits on the Main canvas (project must not be loaded, skill P12; cold start needed, the upramp is frozen in a snapshot):
  1 DGR upramp (patch_drivers): one ramp of --dg MW (317 event 1 + 208 events 2a/2b, [FR] p.122/p.126 "progressive
    disconnection", p.129 event 1 timing unknown) from t0 to t0 + dg_ramp / tw (was a 317 MW step).
  2 event 2a/2b step compares (labels EN*/ES*/EO*) disabled (X 1000): their MW are inside the DGR ramp.
  3 load Q exponent: x_power_y y -2.1 (= 2 - 4.1) -> 2 - beta on every inductive exponential-load branch, and its gain
    x vlf^(beta - 4.1) so the load Q at the load-flow voltage is unchanged ([FR] Table 4-23 industrial beta 6.0; SOURCES §15).
  4 Table 3-1 generation losses not on named plants (5a3, 5b2-5b4, 6a1, 6a2, 6a5, 6a6, 8a, 8b and the Spanish losses
    of 12a, 12b, 19, 21, 32; SOURCES §15) as compare steps at their report times on the RES group factor RF_S:
    RF_S = RF_S0 - uscale * sum(MW_i / ps * step_i). uscale 1.5 compensates that plants already tripped take no share of a
    group factor (twin calibration, RUNLOG S31 sec 63). The compares are live (snapshot-safe), the gains too.
Refuses to apply twice (label RF_S0 exists).
"""
import argparse, copy, os, sys
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--tw", type=float, default=5.0)
ap.add_argument("--beta", type=float, default=6.0); ap.add_argument("--dg", type=float, default=525.0); ap.add_argument("--dg-ramp", type=float, default=55.0)
ap.add_argument("--psum", type=float, default=20590.0); ap.add_argument("--ps", type=float, default=12943.0); ap.add_argument("--uscale", type=float, default=1.5)
ap.add_argument("--vlf-case", default=r"C:\PSCAD_work\v6i"); ap.add_argument("--late-rows", action="store_true", help="S34 sec 197: also the Table 3-1 PV / wind rows after r 82"); a = ap.parse_args()
def MT(r): return a.t0 + r / a.tw if r < 76 else a.t0 + 76 / a.tw + (r - 76)
UNNAMED = [(77.547, 33.73), (77.94, 94.0), (77.975, 37.5), (78.02, 71.9), (78.102, 3.0), (78.22, 20.0), (78.54, 63.0), (78.63, 25.7),
           (79.095, 150.0), (79.252, 364.0), (79.26, 70.0), (79.32, 0.71), (79.339, 11.17), (79.38, 6.21), (79.396, 509.0), (79.407, 63.3),
           (79.92, 72.0), (79.951, 12.0), (79.96, 22.3), (79.973, 24.6),
           (80.02, 313.0), (80.04, 50.3), (80.10, 48.9), (80.10, 165.0), (80.175, 75.8), (80.20, 305.0), (80.235, 139.5), (80.30, 35.0),
           (80.42, 131.0), (80.476, 212.4), (80.65, 167.7), (80.74, 89.0), (81.08, 170.67), (81.254, 129.0), (81.44, 26.0), (81.503, 140.0)]
LATE_ROWS = [(82.160, 55.0), (82.330, 54.0), (82.460, 52.0), (82.470, 114.0), (82.600, 117.5), (82.860, 57.0), (82.900, 170.5), (83.140, 125.0),
             (83.260, 57.0), (83.360, 117.5), (83.360, 167.5), (83.400, 380.0)]   # [FR] Table 3-1 rows 38a-43b, Spain (S34 sec 195)
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
labs = [u for u in us if u.get("defn") == "master:datalabel"]; LAB = {}
for l in labs: LAB.setdefault(xy(l), []).append(l)
def name_at(x, y): return [pv(l)["Name"].get("value") for l in LAB.get((x, y), [])]
if any("RF_S0" in name_at(*xy(l)) for l in labs): raise SystemExit("already patched (label RF_S0 exists)")
# 1 DGR ramp
dgr = [u for u in us if u.get("defn") == "master:upramp" and "DGR" in name_at(xy(u)[0] + 2, xy(u)[1])]
if len(dgr) != 1: raise SystemExit(f"{len(dgr)} DGR upramps (run patch_drivers.py first)")
p = pv(dgr[0]); p["X2"].set("value", f"{a.t0 + a.dg_ramp / a.tw:g}"); p["Y2"].set("value", f"{a.dg / a.psum:.6f}")
print(f"DGR: ramp {a.dg:g} MW from {a.t0:g} to {a.t0 + a.dg_ramp / a.tw:g} s (Y2 {a.dg / a.psum:.6f})")
# 2 E2 steps off
es = [u for u in us if u.get("defn") == "master:compare" and any(n and n[:2] in ("EN", "ES", "EO") and n[2:].isdigit() for n in name_at(xy(u)[0] + 2, xy(u)[1]))]
for u in es: pv(u)["X"].set("value", "1000.000")
print(f"{len(es)} event 2a/2b step compares disabled")
if len(es) != 11: raise SystemExit("expected 11 E2 steps")
# 3 load Q exponent
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rms")); from case_v2 import load_case
VLF = load_case(a.vlf_case)["Vlf"]; nb = 0
for u in [u for u in us if u.get("defn") == "master:x_power_y" and pv(u)["y"].get("value") == "-2.1000"]:
    out = [n for n in name_at(xy(u)[0] + 2, xy(u)[1]) if n and n.startswith("XL")]
    if len(out) != 1: raise SystemExit(f"x_power_y at {xy(u)}: output label {name_at(xy(u)[0] + 2, xy(u)[1])}")
    sig = out[0][1:]; bus = sig[len("LLoad_"):].replace("_", "-"); bus = bus if bus in VLF else bus.replace("-", "_")
    if bus not in VLF: raise SystemExit(f"no load-flow V for {sig} ({bus})")
    gains = [g for g in us if g.get("defn") == "master:gain" and out[0] in name_at(xy(g)[0] - 2, xy(g)[1])]
    if len(gains) != 1: raise SystemExit(f"{len(gains)} gains read {out[0]}")
    pv(u)["y"].set("value", f"{2 - a.beta:.4f}"); gq = pv(gains[0])["G"]; g0 = float(gq.get("value")); gq.set("value", f"{g0 * VLF[bus] ** (a.beta - 4.1):.6g}"); nb += 1
print(f"load Q exponent 4.1 -> {a.beta:g} on {nb} branches (gain x vlf^{a.beta - 4.1:.1f})")
# 4 unnamed Table 3-1 losses on RF_S
rfs = [u for u in us if u.get("defn") == "master:gain" and "RF_S" in name_at(xy(u)[0] + 2, xy(u)[1])]
if len(rfs) != 1: raise SystemExit(f"{len(rfs)} RF_S gains")
for l in LAB[(xy(rfs[0])[0] + 2, xy(rfs[0])[1])]:
    if pv(l)["Name"].get("value") == "RF_S": pv(l)["Name"].set("value", "RF_S0")
cmpT = es[0]; gT = rfs[0]; sjT = [u for u in us if u.get("defn") == "master:sumjct" and pv(u)["F"].get("value") == "1" and pv(u)["D"].get("value") == "1"][0]; lT = labs[0]
ymax = max(xy(u)[1] for u in us); nid = [1_398_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
acc = None
if a.late_rows: UNNAMED = UNNAMED + LATE_ROWS                      # S34 sec 197: gain set at stage C (patch_unscale); 0 with --uscale 0
for j, (rr, mw) in enumerate(UNNAMED):
    x = 10 + (j % 4) * 26; y = ymax + 10 + (j // 4) * 6
    put(cmpT, x, y, X=f"{MT(rr):.3f}"); put(lT, x - 2, y, Name="TR"); put(lT, x + 2, y, Name=f"UN{j}")
    put(gT, x + 8, y, G=f"{-a.uscale * mw / a.ps:.6g}"); put(lT, x + 6, y, Name=f"UN{j}"); put(lT, x + 10, y, Name=f"UNw{j}")
    if acc is None: acc = f"UNw{j}"; continue
    put(sjT, x + 16, y); put(lT, x + 14, y, Name=acc); put(lT, x + 16, y + 2, Name=f"UNw{j}"); put(lT, x + 18, y, Name=f"UNs{j}"); acc = f"UNs{j}"
y = ymax + 10 + (len(UNNAMED) // 4 + 1) * 6
put(sjT, 20, y); put(lT, 18, y, Name="RF_S0"); put(lT, 20, y + 2, Name=acc); put(lT, 22, y, Name="RF_S")
print(f"{len(UNNAMED)} Table 3-1 losses ({sum(m for _, m in UNNAMED):.0f} MW x {a.uscale:g}) on RF_S, from {MT(UNNAMED[0][0]):.3f} to {MT(UNNAMED[-1][0]):.3f} s")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
