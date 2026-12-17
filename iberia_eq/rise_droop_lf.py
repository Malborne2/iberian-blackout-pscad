r"""Droop-aware quasi-static rise (RUNLOG S34 sec 133, claude-main). central_rise_lf.py held every unit PV, but the PSCAD
SyncUnits run an outer Q loop with droop: absorbing Q lets their terminal V rise (sec 130). Here each Spanish unit's voltage
setpoint follows V = V0 - D (Q - Q0) / 100 MVA (fixed point), D swept; units listed in --hold keep Q0 (PQ, = Q-hold runs).
Drivers as central_rise_lf (RES -1.1 GW at fixed PF, load +317 MW), scaled by --k. Output: rise per bus and shape ratios,
to compare with PSCAD r 1 -> 54 (fig_rise_qhold.py): base MAD/VAL/CAR/BAD +10.2/+10.9/+12.2/+15.6, q100 +15.7/+17.0/+15.9/+20.1.
usage: python iberia_eq\rise_droop_lf.py [--d 0,0.02,0.05,0.1] [--hold "G4 ,G5 ,G7 "]
"""
import argparse, copy, os, sys
import pandapower as pp
os.chdir(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument("--d", default="0,0.003,0.006,0.01,0.015"); ap.add_argument("--hold", default="")
ap.add_argument("--k", type=float, default=1.0)
ap.add_argument("--djson", nargs="*", default=[], help="sec 134: per-unit D from unit_droop.py (one case per file; D -> --d ignored)"); A = ap.parse_args() if __name__ == "__main__" else ap.parse_args(["--k", os.environ.get("RISE_K", "0.75")])
n0 = pp.from_pickle("cal_grats/base_grats_net.p"); pp.runpp(n0); N = dict(zip(n0.bus.index, n0.bus.name))
BUS = ("MAD", "VAL", "WAN", "BAD-TS", "GRA-TS", "GRA", "CYL", "CAC", "CAT")
def vk(n): return {N[i]: n.res_bus.vm_pu[i] * n.bus.vn_kv[i] for i in n.bus.index if N[i] in BUS}
v0 = vk(n0); SP = [i for i, g in n0.gen.iterrows() if g["name"].split()[0] in ("G1", "G2", "G3", "G4", "G5", "G6", "G7", "M1", "M2")]
print("droop units:", ", ".join(n0.gen.name[i].strip() for i in SP))
def run(D, hold, DU=None, sh=None, event=True, lx=None):
    """lx: {"A-B": x scale} on LF lines (sec 135: network levers; French side beyond the FR slack is not represented)"""
    n = copy.deepcopy(n0)
    for k, f in (lx or {}).items():
        a, b = k.split("-", 1) if k.count("-") == 1 else (k[:k.index("-")], k[k.index("-") + 1:])
        for i, l in n.line.iterrows():
            if {N[l.from_bus], N[l.to_bus]} == {a, b}: n.line.at[i, "x_ohm_per_km"] *= f
    q0 = n0.res_gen.q_mvar.copy(); vm0 = n0.gen.vm_pu.copy()
    for b, q in (sh or {}).items(): pp.create_shunt(n, [i for i in n.bus.index if N[i] == b][0], q_mvar=q, p_mw=0.0)
    for i in SP:
        if any(h and h in n.gen.name[i] for h in hold):
            pp.create_sgen(n, n.gen.bus[i], p_mw=n.gen.p_mw[i], q_mvar=q0[i]); n.gen.at[i, "in_service"] = False
    s = n.sgen[n.sgen.p_mw > 0]; k = 1 - (A.k if event else 0.0) * 1100.0 / s.p_mw.sum()
    n.sgen.loc[s.index, ["p_mw", "q_mvar"]] *= k; n.load["p_mw"] *= 1 + (A.k if event else 0.0) * 317.0 / n.load.p_mw.sum()
    for _ in range(300):
        pp.runpp(n, init="results" if _ else "auto", max_iteration=50, enforce_q_lims=False)
        new = {i: vm0[i] - (DU.get(n.gen.name[i].split()[0], D) if DU else D) * (n.res_gen.q_mvar[i] - q0[i]) / 100.0 for i in SP if n.gen.in_service[i]}
        dv = max([abs(new[i] - n.gen.vm_pu[i]) for i in new] + [0])
        for i, v in new.items(): n.gen.at[i, "vm_pu"] += 0.1 * (v - n.gen.vm_pu[i])   # damped fixed point
        if dv < 1e-5: break
    pp.runpp(n); v = vk(n); return {b: v[b] - v0[b] for b in v}
def rise(DU, lx=None, sh=None):
    """rise r 0 -> r 54 (k) with the lever applied to both states"""
    a = run(0.0, [], DU, sh, True, lx); b = run(0.0, [], DU, sh, False, lx); return {k: a[k] - b[k] for k in a}, b
if __name__ == "__main__":
    hold = [h for h in A.hold.split(",") if h]
    import json
    if A.djson:
        for f in A.djson:
            DU = {k: min(max(v, 0.0), 0.06) for k, v in json.load(open(f)).items() if v == v}; r = run(0.0, [], DU)
            print(f"k {A.k:.2f} {os.path.basename(f):24s} " + " ".join(f"{b} {r[b]:+5.1f}" for b in BUS if b in r) + f"  MAD/WAN {r['MAD'] / r['WAN']:.2f} BAD/WAN {r['BAD-TS'] / r['WAN']:.2f}")
        sys.exit()
    for D in map(float, A.d.split(",")):
        for lab, h in (("base", []), ("hold " + A.hold, hold)) if hold else (("base", []),):
            try: r = run(D, h)
            except Exception as e: print(f"D {D:5.3f} {lab:18s} no LF solution ({type(e).__name__})"); continue
            print(f"D {D:5.3f} {lab:18s} " + " ".join(f"{b} {r[b]:+5.1f}" for b in BUS if b in r) + f"  MAD/WAN {r['MAD'] / r['WAN']:.2f} BAD/WAN {r['BAD-TS'] / r['WAN']:.2f}")
