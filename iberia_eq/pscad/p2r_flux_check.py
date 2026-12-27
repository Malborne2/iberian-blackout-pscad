r"""P2r checks on the B2 record (RUNLOG S36 sec 123; paper condition): transformer flux below 1.25 pu on every Spanish / Portuguese bus up to
r 76 (t 88), no change against the control before the reactor ramps at t 67.5, and the reactor's effect on the Granada voltage after it.
Flux = (voltage pu of 400 kV) / (f / 50), both 40 ms means; V from the three phase channels V_<bus>, f from the angle of the same vector.
usage: python iberia_eq\pscad\p2r_flux_check.py [--rec v68limP2rGb] [--ctl v68gw4b]
"""
import argparse, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("--rec", default="v68limP2rGb"); ap.add_argument("--ctl", default="v68gw4b"); ap.add_argument("--ramp", type=float, default=67.5, help="t [s] at which the reactor starts to ramp: record = control before it"); A = ap.parse_args()
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
def read(tag):
    t, d = load(os.path.join(RUNS, tag), "v2"); k = {n.split(":")[-1]: d[n] for n in d}
    buses = sorted(m.group(1) for m in (re.match(r"V_(.+)\[1\]$", n) for n in k) if m and m.group(1) not in ("FR", "Morocco_term"))
    n = 40; mean = lambda x: np.convolve(x, np.ones(n) / n, "same")
    V, F = {}, {}
    for b in buses:
        a, bb, c = (k[f"V_{b}[{i}]"] for i in (1, 2, 3))
        al, be = (2 * a - bb - c) / 3, (bb - c) / np.sqrt(3)
        V[b] = mean(np.hypot(al, be) / (400 * np.sqrt(2 / 3)))
        F[b] = mean(np.gradient(np.unwrap(np.arctan2(be, al)), t) / (2 * np.pi))
    return t, V, F
t, V, F = read(A.rec); tc, Vc, _ = read(A.ctl)
if len(t) != len(tc) or np.max(np.abs(t - tc)) > 1e-3: sys.exit("record and control have different time axes")
w = (t >= t[0] + 0.05) & (t <= min(88.0, t[-1] - 0.05))          # ends trimmed: the 40 ms mean is not complete there
pre = (t >= t[0] + 0.05) & (t <= A.ramp - 0.05); post = (t >= A.ramp + 2.5) & w
print(f"{A.rec} vs {A.ctl}, t {t[w][0]:.2f}-{t[w][-1]:.2f}")
print("bus        flux max   at t    f min/max Hz   |dV| before ramp [kV]   dV mean after ramp [kV]")
worst = 0
for b in V:
    fl = V[b][w] / (F[b][w] / 50); i = int(np.argmax(fl)); worst = max(worst, fl[i])
    print(f"{b:9s}  {fl[i]:7.4f}  {t[w][i]:6.2f}   {F[b][w].min():.2f}/{F[b][w].max():.2f}   {400 * np.max(np.abs(V[b][pre] - Vc[b][pre])):8.3f}              {400 * np.mean(V[b][post] - Vc[b][post]):+7.3f}")
print(f"FLUX {'PASS' if worst < 1.25 else 'FAIL'}: highest {worst:.4f} pu (limit 1.25)")
