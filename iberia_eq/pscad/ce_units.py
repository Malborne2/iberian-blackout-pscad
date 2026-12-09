r"""CE equivalent units one by one in a PSCAD record (RUNLOG S34 sec 3, agent claude-main): what drives each CE machine's speed.

usage: python iberia_eq\pscad\ce_units.py <run> [--at 76.0 77 78 79 79.6 80 80.2 80.4 80.6 80.8 81]
Per CE unit (CEW, CEE: SyncUnits of Sbase 50 GVA; buses from the build's Main.f via slip_centre_op): speed [Hz], electrical P
POUT, mechanical P TMECH x speed, governor output DPGOV (if recorded), all in MW, as change since --at[0]; the accelerating power
Pm - Pe and the inertia term 2 H S / f0 df/dt [MW] (H from Main.f). Also the CE centre of inertia (COI) speed and the speed of a
point between them, vs the report's Bassecourt (CH) frequency (Fig 1-10 f_CE, [FR] p.16).
"""
import argparse, csv, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(os.path.dirname(HERE))
from legacy_out import load, WORK
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", nargs="+", type=float,
                                                                   default=[76.0, 77.0, 78.0, 79.0, 79.6, 80.0, 80.2, 80.4, 80.6, 80.8, 81.0])
A = ap.parse_args()
work = os.path.join(os.environ.get("PSCAD_WORK", WORK), re.sub(r"(c|c1|c2)$", "", A.run))
sys.argv = ["slip_centre_op.py", A.run, "--work", work, "--at", "79.6", "--lf2"]
import importlib; S = importlib.import_module("slip_centre_op")
t, c = S.t, S.c; r = t - 12.0
fs = open(os.path.join(work, "v2.gf81_x86", "Main.f"), encoding="latin-1").read()
ce = [(i, b, sb) for i, d, p0, sb, b in S.units if b in ("CEW", "CEE")]
H = {}
for i, b, sb in ce:                                               # H of the CE units: from the module call (Sbase 50000)
    H[i] = None
rows = list(csv.DictReader(open(os.path.join(ROOT, "data", "targets_fig1-10.csv"), encoding="utf-8")))
pts = sorted((float(x["t_sim_s"]), float(x["f_CE_Hz"])) for x in rows if x["f_CE_Hz"] and x["t_sim_s"])
fb = lambda x: float(np.interp(x, [p[0] for p in pts], [p[1] for p in pts]))
n = 20; sm = lambda x: np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
ch = lambda i, q: sm(c[f"{i}:{q}"]) if f"{i}:{q}" in c else None
print(f"{A.run}: CE units {[(b, round(sb)) for i, b, sb in ce]}; channels of {ce[0][0]}: {sorted(k.split(':')[1] for k in c if k.startswith(ce[0][0] + ':'))}")
k0 = int(np.searchsorted(r, A.at[0]))
for i, b, sb in ce:
    w = ch(i, "Wspd") / (2 * np.pi); pe = ch(i, "POUT") * sb; pm = ch(i, "TMECH") * ch(i, "Wspd") / (2 * np.pi * 50.0) * sb if ch(i, "TMECH") is not None else None
    gv = ch(i, "DPGOV"); print(f"\n{b}: f [Hz] | Pe change [MW] | Pm change [MW] | DPGOV change [pu] | Pm - Pe [MW]")
    for x in A.at:
        k = int(np.searchsorted(r, x))
        print(f"  r {x:6.2f} | {w[k]:7.3f} | {pe[k] - pe[k0]:+8.0f} | " + (f"{pm[k] - pm[k0]:+8.0f}" if pm is not None else "     n/a")
              + " | " + (f"{gv[k] - gv[k0]:+7.4f}" if gv is not None else "   n/a") + " | " + (f"{pm[k] - pe[k]:+8.0f}" if pm is not None else "n/a"))
print("\nCE speeds vs Bassecourt (Fig 1-10 f_CE)")
ws = {b: ch(i, "Wspd") / (2 * np.pi) for i, b, sb in ce}
for x in A.at:
    k = int(np.searchsorted(r, x)); print(f"  r {x:6.2f} | CEW {ws['CEW'][k]:7.3f} | CEE {ws['CEE'][k]:7.3f} | mean {np.mean([ws['CEW'][k], ws['CEE'][k]]):7.3f} | Bassecourt {fb(x):7.3f}")
