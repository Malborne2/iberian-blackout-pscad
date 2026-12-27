r"""P4b e-STATCOM checks on the B1 record (RUNLOG S36 sec 164): voltages r 50-55 against the control, absorbed Mvar from the law,
CAR - WAN, and the parameter differences of the built case against the control build.
usage: python statcom_b1_check.py --run v76p4ekb1 --build v76p4ek --ctl v76kb1 --ctl-build v76k
"""
import argparse, os, sys
import numpy as np
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser()
for n, d in (("run", "v76p4ekb1"), ("build", "v76p4ek"), ("ctl", "v76kb1"), ("ctl-build", "v76k")): ap.add_argument("--" + n, default=d)
A = ap.parse_args()
W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); R = os.environ.get("PSCAD_RUNS", os.path.join(W, "v2_runs"))
def users(b):
    root = ET.parse(os.path.join(W, b, "v2.pscx")).getroot(); out = {}
    for d in root.iter("Definition"):
        for u in (d.find("schematic") if d.find("schematic") is not None else []):
            if u.tag == "User": out[(d.get("name"), u.get("id"))] = {p.get("name"): p.get("value") for p in u.iter("param")}
    return out
x, y = users(A.build), users(A.ctl_build); diff = {}
for k in set(x) | set(y):
    a, b = x.get(k, {}), y.get(k, {})
    for n in set(a) | set(b):
        if a.get(n) != b.get(n): diff.setdefault(n, []).append((a.get("L", a.get("Name", k[1])), b.get(n), a.get(n)))
print("parameter differences against", A.ctl_build + ":", {n: len(v) for n, v in diff.items()})
for n in ("SQ", "SV1", "SV2"):
    print(" ", n, [(l, new) for l, old, new in diff.get(n, []) if new not in (None, "0.0") and (n == "SQ" and float(new) > 0 or n != "SQ" and new != old and old is not None)][:6])
def rec(name):
    t, c = load(os.path.join(R, name), "v2"); g = np.arange(50.0, 55.0, 0.005); out = {}
    for bus in ("CAR", "CYL", "SCE", "WAN"):
        p = pmu(t, *(c[f"V_{bus}[{k}]"] for k in (1, 2, 3)), cycles=3); out[bus] = float(np.interp(g, p["t"] - 12, p["V"]).mean())
    return out, t, c
(v, t, c), (v0, _, _) = rec(A.run), rec(A.ctl)
print("r 50-55 mean [kV]   run    control   diff")
for bus in v: print(f"  {bus}: {v[bus]:8.2f} {v0[bus]:8.2f} {v[bus]-v0[bus]:+6.2f}")
print(f"CAR - WAN: run {v['CAR']-v['WAN']:+.2f}, control {v0['CAR']-v0['WAN']:+.2f}, change {(v['CAR']-v['WAN'])-(v0['CAR']-v0['WAN']):+.2f} kV")
r = t - 12; w = (r >= 50) & (r < 55)
for u in x.values():
    if float(u.get("SQ", "0") or 0) <= 0: continue
    bus = u["CV"][3:]; vf = np.sqrt(sum(c[f"V_{bus}[{i}]"] ** 2 for i in (1, 2, 3))) / 400.0
    s, v1, v2 = float(u["SQ"]), float(u["SV1"]), float(u["SV2"])
    q = s * np.clip((vf - v1) / (v2 - v1), 0, 1) * vf
    print(f"  {u["L"][6:]} (reads VF_{bus}): rating {s:.0f} Mvar, start {v1*400:.1f} kV, full {v2*400:.1f} kV; law Q r50-55 = {q[w].mean():.0f} Mvar (VF {vf[w].mean()*400:.1f} kV)")
