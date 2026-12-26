r"""Part II P4 (S36 sec 88 / 93): one correction step of a condenser's start state (V0, Ph0) from its measured source-mode power.
In source mode a condenser and its neighbours are stiff sources in parallel, so its power follows the voltage error linearly:
S(V0, Ph0) ~ S + k (dV - j V0 dPh), k = dS/dV0 (MW per pu; the angle sensitivity is -j V0 k). The step solves S + k (dV - j V0 dPh) = 0.
k comes from --k (estimate) or from two runs: --prev <json> --sprev P,Q (the same bus in an earlier run), k = (S - Sprev) / (dV - j V0 dPh).
usage: python iberia_eq\pscad\condenser_correct.py --state condenser_state_p4n.json --bus NW --s 28.3,72.2 --k 366042,-138852 --out condenser_state_p4n2.json
"""
import argparse, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--state", required=True); ap.add_argument("--bus", required=True); ap.add_argument("--s", required=True)
ap.add_argument("--k", default=""); ap.add_argument("--prev", default=""); ap.add_argument("--sprev", default=""); ap.add_argument("--out", required=True)
ap.add_argument("--note", default=""); a = ap.parse_args()
cx = lambda t: complex(*map(float, t.split(",")))
J = json.load(open(os.path.join(HERE, a.state), encoding="utf-8")); b = J[a.bus]; V0, P0 = b["vm"], b["ph"]; S = cx(a.s)
if a.prev:
    q = json.load(open(os.path.join(HERE, a.prev), encoding="utf-8"))[a.bus]; d = (V0 - q["vm"]) - 1j * V0 * (P0 - q["ph"])
    k = (S - cx(a.sprev)) / d; src = f"two runs ({a.prev} -> {a.state})"
else:
    k = cx(a.k); src = "estimate"
x = -S / k; dV, dP = x.real, -x.imag / V0
b["vm"], b["ph"] = round(V0 + dV, 6), round(P0 + dP, 6)
J["_note"] = J.get("_note", "") + f"; S36 sec 93: {a.bus} corrected from S {S.real:+.1f}{S.imag:+.1f}j with k {k.real:.0f}{k.imag:+.0f}j ({src}): dV {dV:+.6f}, dPh {dP:+.6f} rad" + (f"; {a.note}" if a.note else "")
json.dump(J, open(os.path.join(HERE, a.out), "w", encoding="utf-8"), indent=1)
print(f"{a.bus}: k {k.real:.0f}{k.imag:+.0f}j ({src}); V0 {V0:.6f} -> {b['vm']:.6f}, Ph0 {P0:.6f} -> {b['ph']:.6f} rad; written {a.out}")
