r"""Start check for chains that add machines (S36 sec 83; paper session 2026-12-26, P4). SyncUnit torque holds the electrical power sampled at the
release from source mode (PMH in SyncUnit.f), so a new unit released with P != 0 keeps that power for ever and shifts every other unit's.
Mapping: the record's SyncUnit(k):POUT channels sorted by their v2.infx index follow the CALL SyncUnitDyn order of the build's Main.f
(checked by the paper session on v76p4a: 570, 1520, 600, 4033 MW and the two 50 GVA units). Values in MW / Mvar = pu x Sbase.
Pass: each NEW unit (Sbase in --new-sbase, or the units the control lacks) |P| < --pmax MW and |Q| < --qmax Mvar; every other unit's P within
--rel (0.5 %) of the control's unit with the same Sbase and P0 (or --pabs MW for small units).
usage: python iberia_eq\pscad\machine_check.py --rec v76p4t --build C:\PSCAD_work\claude-main\v76p4 --ctl v76a --ctl-build C:\PSCAD_work\claude-main\v76 --t 2.0:3.0
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
ap = argparse.ArgumentParser(); ap.add_argument("--rec", required=True); ap.add_argument("--build", required=True); ap.add_argument("--ctl", required=True); ap.add_argument("--ctl-build", required=True)
ap.add_argument("--t", default="2.0:3.0", help="absolute time window [s]"); ap.add_argument("--pmax", type=float, default=5.0); ap.add_argument("--qmax", type=float, default=25.0)
ap.add_argument("--rel", type=float, default=0.005); ap.add_argument("--pabs", type=float, default=3.0); a = ap.parse_args()
def units(rec, build):
    f = open(os.path.join(build, "v2.gf81_x86", "Main.f"), encoding="utf-8", errors="replace").read().replace("&\n     &", "")
    calls = [[x.strip() for x in m.group(1).split(",")] for m in re.finditer(r"CALL SyncUnitDyn\(([^)]*)\)", f)]
    inf = open(os.path.join(RUNS, rec, "v2.infx"), encoding="utf-8", errors="replace").read()
    ch = sorted((int(i), n) for n, i in re.findall(r'<Analog name="Main\(0\)\\(SyncUnit\(\d+\)):POUT" index="(\d+)"', inf))
    if len(ch) != len(calls): sys.exit(f"{rec}: {len(ch)} SyncUnit POUT channels, {len(calls)} SyncUnitDyn calls in {build}")
    t, c = load(os.path.join(RUNS, rec), "v2"); t0, t1 = map(float, a.t.split(":")); m = (t >= t0) & (t <= t1)
    if not m.any(): sys.exit(f"{rec}: no samples in t {a.t}")
    return [dict(S=float(k[1]), P0=float(k[6]), name=n, P=float(np.mean(c[n + ":POUT"][m])) * float(k[1]), Q=float(np.mean(c[n + ":QOUT"][m])) * float(k[1])) for (_, n), k in zip(ch, calls)]
U, C = units(a.rec, a.build), units(a.ctl, a.ctl_build); bad = 0
key = lambda u: (round(u["S"], 1), round(u["P0"], 1)); CK = {}
for u in C: CK.setdefault(key(u), []).append(u)                     # twins (same Sbase and P0): pair each unit with the closest control twin, once
def match(u):
    L = CK.get(key(u))
    if not L: return None
    r = min(L, key=lambda x: abs(x["P"] - u["P"])); L.remove(r); return r
print(f"machine_check {a.rec} vs {a.ctl}, t {a.t} s: {len(U)} units, control {len(C)}")
for u in U:
    r = match(u)
    if r is None:
        ok = abs(u["P"]) < a.pmax and abs(u["Q"]) < a.qmax; bad += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} NEW {u['name']:13s} S {u['S']:7.1f} P0 {u['P0']:6.1f}: P {u['P']:+8.1f} MW (< {a.pmax:g}), Q {u['Q']:+8.1f} Mvar (< {a.qmax:g})")
    else:
        lim = max(a.rel * abs(r["P"]), a.pabs); ok = abs(u["P"] - r["P"]) <= lim; bad += not ok
        print(f"  {'ok  ' if ok else 'FAIL'}     {u['name']:13s} S {u['S']:7.1f} P0 {u['P0']:6.1f}: P {u['P']:+8.1f} vs {r['P']:+8.1f} MW (diff {u['P'] - r['P']:+.1f}, limit {lim:.1f}), Q {u['Q']:+7.1f} vs {r['Q']:+7.1f}")
print("MACHINE CHECK " + ("PASS" if not bad else f"FAIL ({bad})")); sys.exit(1 if bad else 0)
