r"""Pre-event driver shaped like the Spain export decline of [FR] Fig 3-5 (S31 sec 86; twin: rms_replay.py --drv-shape fig3-5).

usage: python iberia_eq\pscad\patch_drvshape.py --pscx C:\PSCAD_work\<case>\v2.pscx [--ramp 500] [--dg 456] [--r-full 57]
           [--seg 4] [--t0 12] [--tw 1] [--psum 20590]
Run after patch_drivers.py and patch_v8.py. The twin's shape: share s(r) = (P0 - P(r)) / (P0 - P(r_full)) of the Fig 3-5
export P (4 s moving mean on a 0.5 s grid, P0 = mean before r 12, running maximum, 0 at r <= 0, 1 after r_full); the RES
reduction is (ramp + dg) * s(r) pro rata on all RES (same totals as the linear RRAMP 500 MW to r 48 + DGR dg MW to r 55).
Edits (project not loaded; new blocks: a cold stage A, as every build_rt build):
  1 RRAMP upramp Y2 -> 0 and the DGR upramp Y2 -> 0 (parked); the DGR upramp's output label becomes DGR0;
  2 one upramp per --seg s segment [r_k, r_k+1]: X1 = t0 + r_k / tw, X2 = t0 + r_k+1 / tw, Y2 = (ramp + dg) / psum * (s_k+1 - s_k),
    input TR; their sum (sumjct chain from DGR0) is the label DGR, which RRAMPT = RRAMP + DGR already reads.
Prints the piecewise-linear share against the twin's share at r 10 / 20 / 30 / 40 / 50.
"""
import argparse, copy, csv, os
import numpy as np
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--ramp", type=float, default=500.0)
ap.add_argument("--dg", type=float, default=456.0); ap.add_argument("--r-full", type=float, default=57.0); ap.add_argument("--seg", type=float, default=4.0)
ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--tw", type=float, default=1.0); ap.add_argument("--psum", type=float, default=20590.0)
a = ap.parse_args()
# share, exactly as rms_replay.py --drv-shape
R = list(csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "targets_fig3-5.csv"), encoding="utf-8")))
t_ = np.array([float(x["t_sim_s"]) for x in R if x["P_exchange_MW"]]); p_ = np.array([float(x["P_exchange_MW"]) for x in R if x["P_exchange_MW"]])
g = np.arange(-4.0, a.r_full + 0.01, 0.5); ps = np.array([p_[(t_ >= x - 2) & (t_ < x + 2)].mean() for x in g])
p0 = ps[g < 12].mean(); sh = np.clip((p0 - ps) / (p0 - ps[-1]), 0, 1); sh = np.maximum.accumulate(sh); sh[g <= 0] = 0.0
bk = np.r_[np.arange(0.0, a.r_full, a.seg), a.r_full]; sk = np.interp(bk, g, sh); sk[-1] = 1.0
print("share at r 10/20/30/40/50: twin " + " / ".join(f"{np.interp(x, g, sh):.3f}" for x in (10, 20, 30, 40, 50))
      + "  PSCAD " + " / ".join(f"{np.interp(x, bk, sk):.3f}" for x in (10, 20, 30, 40, 50)))
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
labs = [u for u in us if u.get("defn") == "master:datalabel"]
lab_at = lambda x, y: [l for l in labs if xy(l) == (x, y)]
if any(pv(l)["Name"].get("value") == "DGR0" for l in labs): raise SystemExit("already patched (label DGR0 exists)")
def ramp(name):
    r = [u for u in us if u.get("defn") == "master:upramp" and any(pv(l)["Name"].get("value") == name for l in lab_at(xy(u)[0] + 2, xy(u)[1]))]
    if len(r) != 1: raise SystemExit(f"{len(r)} {name} upramps")
    return r[0]
rr, dg = ramp("RRAMP"), ramp("DGR")
pv(rr)["Y2"].set("value", "0.0"); pv(dg)["Y2"].set("value", "0.0")
for l in lab_at(xy(dg)[0] + 2, xy(dg)[1]):
    if pv(l)["Name"].get("value") == "DGR": pv(l)["Name"].set("value", "DGR0")
sj = [u for u in us if u.get("defn") == "master:sumjct" and pv(u).get("F") is not None and pv(u)["F"].get("value") == "1" and pv(u)["D"].get("value") == "1"][0]
ymax = max(xy(u)[1] for u in us); x0, y0 = 30, ymax + 12; nid = [1_599_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); e.set("orient", "0")
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
tot = (a.ramp + a.dg) / a.psum; acc = "DGR0"; n = len(bk) - 1
for k in range(n):
    y = y0 + 6 * (k // 8); x = x0 + 20 * (k % 8)
    put(dg, x, y, X1=f"{a.t0 + bk[k] / a.tw:g}", X2=f"{a.t0 + bk[k + 1] / a.tw:g}", Y2=f"{tot * (sk[k + 1] - sk[k]):.6f}")
    put(labs[0], x - 2, y, Name="TR"); put(labs[0], x + 2, y, Name=f"DSG{k}")
    out = "DGR" if k == n - 1 else f"DSA{k}"
    put(sj, x + 10, y); put(labs[0], x + 8, y, Name=acc); put(labs[0], x + 10, y + 2, Name=f"DSG{k}"); put(labs[0], x + 12, y, Name=out); acc = out
print(f"driver: {a.ramp:g} + {a.dg:g} MW shaped by Fig 3-5 in {n} segments of {a.seg:g} s to r {a.r_full:g}; RRAMP / DGR ramps parked; blocks at ({x0}, {y0})")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
