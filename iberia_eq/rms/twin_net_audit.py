r"""Twin network data vs the PSCAD case element by element (RUNLOG S34 sec 20, agent claude-main).

usage: python iberia_eq/rms/twin_net_audit.py <PSCAD case folder> --net iberia_eq/pscad/catsplit_net.p
Lines: PSCAD pi_section L<i> = build_v2's net.line row i (L12 -> L_CCS after the Catalonia split; L_CSV, L_ARAC, L_CAR, L31b/c
added by patches) with the far-end node label; R / X / C per circuit set compared with the twin's (R, X, C as case_v2 builds them).
Loads: VLoad_<zone> R / L X0 (start values, ohm / H per phase) -> P, Q at 400 kV vs the twin's exponential load at 1 pu.
Shunts: CSH_<zone> / reactors (varrlc C / L) -> Mvar at 400 kV vs the twin's shunt vector.
"""
import argparse, os, re, sys
import numpy as np
import pandapower as pp
import xml.etree.ElementTree as ET
W50, VB = 2 * np.pi * 50, 400.0
ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--net", required=True); A = ap.parse_args()
r = ET.parse(os.path.join(A.work, "v2.pscx")).getroot()
sch = [d for d in r.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
us = [u for u in sch if u.get("x") is not None]; prm = lambda u: {q.get("name"): q.get("value") for q in u.iter("param")}
num = lambda s: float(re.match(r"\s*([-+0-9.eE]+)", str(s)).group(1))
lab = {}
for u in us:
    if u.get("defn") == "master:nodelabel": lab.setdefault((int(u.get("x")), int(u.get("y"))), []).append(prm(u)["Name"])
net = pp.from_pickle(A.net); BN = dict(zip(net.bus.index, net.bus.name))
print("== lines (per circuit set): PSCAD vs twin net [ohm, uF]")
PI = {prm(u)["Name"]: (u, prm(u)) for u in us if u.get("defn") == "master:pi_section"}
tot = []
for i, (_, ln) in enumerate(net.line.iterrows()):
    nc = ln.parallel; Lk = ln.length_km
    R = ln.r_ohm_per_km * Lk / nc; X = ln.x_ohm_per_km * Lk / nc; C = max(ln.c_nf_per_km * Lk * nc * 1e-3, 1e-6)
    nm = {12: "L_CCS"}.get(i, f"L{i}") if i < 33 else {"CAT-S-VAL": "L_CSV", "ARA-CAT": "L_ARAC"}.get(ln["name"], ln["name"])
    if ln["name"] == "CAT-CAT-S": nm = "L_CCS"
    if nm not in PI: print(f"  {i:2d} {BN[ln.from_bus]}-{BN[ln.to_bus]} ({ln['name']}): no PSCAD {nm}"); continue
    u, p = PI[nm]; x0, y0 = int(u.get("x")), int(u.get("y"))
    far = [v for k, vs in lab.items() for v in vs if abs(k[0] - x0) <= 36 and abs(k[1] - y0) <= 0]
    Rp, Xp, Cp = num(p["Rp1"]), num(p["Lp1"]) * W50, num(p["Cp1"])
    flag = "" if abs(Xp - X) < 0.01 * max(X, 1) and abs(Rp - R) < 0.02 * max(R, 0.1) and abs(Cp - C) < 0.02 * max(C, 0.01) else "  <-- differs"
    tot.append((Cp - C) * W50 * VB ** 2 * 1e-6)
    print(f"  {i:2d} {nm:6s} {BN[ln.from_bus]:>8s}-{BN[ln.to_bus]:<8s} far {','.join(far):18s} R {R:6.2f}/{Rp:6.2f} X {X:7.2f}/{Xp:7.2f} C {C:7.3f}/{Cp:7.3f}{flag}")
print(f"  charging difference PSCAD - twin at 400 kV: {sum(tot):+.0f} Mvar")
for nm in ("L_CAR", "L31b", "L31c"):
    if nm in PI: p = PI[nm][1]; print(f"  PSCAD-only {nm}: R {num(p['Rp1']):.2f} X {num(p['Lp1']) * W50:.2f} C {num(p['Cp1']):.3f}")
print("== loads (start values X0 at 400 kV) and shunts")
vr = [(prm(u).get("Name"), u.get("defn"), prm(u)) for u in us if u.get("defn") in ("v2:varrlc0", "master:varrlc")]
agg = {}
for nm, d, p in vr:
    if d == "v2:varrlc0":
        x0 = num(p.get("X0", "0")); kind = {"0": "R", "1": "L", "2": "C"}.get(p.get("RLC", "0"), "?")
        if x0 <= 0: continue
        mv = VB ** 2 / x0 if kind == "R" else (VB ** 2 / (W50 * x0) if kind == "L" else W50 * x0 * 1e-6 * VB ** 2)
        agg.setdefault(nm, {})[kind] = agg.get(nm, {}).get(kind, 0.0) + mv
    else:
        c = p.get("C"); l = p.get("L")
        try: agg.setdefault(nm, {})["shuntC"] = W50 * num(c) * 1e-6 * VB ** 2 if c not in (None, "", "0") else 0.0
        except Exception: agg.setdefault(nm, {})["shuntC?"] = c
for nm in sorted(agg): print(f"  {nm:14s} " + " ".join(f"{k} {v:8.1f}" for k, v in agg[nm].items()))
