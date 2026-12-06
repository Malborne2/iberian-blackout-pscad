r"""France - Spain AC flows per tie in a PSCAD run, against the report's per-line PMU flows (S31 sec 118).

usage: python iberia_eq\pscad\tie_flows.py <run> [--from 76] [--to 81.6] [--dt 0.1] [--t0 12]
The run records only the total AC tie flow (PFR at FR). Per tie, P / Q are computed from the 3-cycle PMU phasors at both ends
through the series impedance of the PSCAD pi section (shunt C neglected): CAT-FR = L11 (3.604 + j 30.39 ohm, Vic - Baixas),
N-FR = L17 of the base net (Hernani + Arkale), P > 0 = Spain -> France at the Spanish end. Check: CAT-FR + N-FR against PFR.
The HVDC (resistor at CAT, sec 104) power is printed as P0 x (V_CAT / V_CAT at r 76.0)^2.
Report [FR] Fig 3-15 p.136 (read off the figure, +/- 100 MW): Vic-Baixas -650 MW (r 76), min -2,550 at r 79.85, +2,180 at r 80.55,
-2,580 at r 81.0, +2,380 at r 81.35; Hernani 400 -200 / -1,700 at 79.6 / +2,150 at 80.6 / -1,850 / +2,200; Arkale 220 -250 /
-530 at 79.4 / +450 at 80.4 / -580 at 81.0; HVDC 2 x ~500 MW, dips to ~2 x 300 at r ~80.3, back to 2 x 500.
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load, WORK
from pmu import pmu
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--from", dest="a", type=float, default=76.0)
ap.add_argument("--to", type=float, default=81.6); ap.add_argument("--dt", type=float, default=0.1); ap.add_argument("--t0", type=float, default=12.0)
ap.add_argument("--work", help="PSCAD case folder for the pi-section data (default C:\\PSCAD_work\\v18g2)"); A = ap.parse_args()
bx = open(os.path.join(A.work or os.path.join(WORK, "v18g2"), "v2.pscx"), encoding="utf-8").read()
def zline(nm):
    b = [x for x in re.findall(r'<User [^>]*defn="master:pi_section".*?</User>', bx, flags=re.S) if f'<param name="Name" value="{nm}"' in x][0]
    V = dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', b)); return float(V["Rp1"]) + 1j * 2 * np.pi * 50 * float(V["Lp1"])
Z = {"CAT-FR": zline("L11"), "N-FR": zline("L17")}
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), A.run), "v2"); r = t - A.t0
Q = {b: pmu(t, c[f"V_{b}[1]"], c[f"V_{b}[2]"], c[f"V_{b}[3]"], cycles=3) for b in ("CAT", "N", "FR")}
def ph(b, x):                                                    # complex phase-to-neutral voltage [kV]
    q = Q[b]; ok = np.isfinite(q["V"]) & np.isfinite(q["ang"]); tt = q["t"][ok] - A.t0
    return np.interp(x, tt, q["V"][ok]) / np.sqrt(3) * np.exp(1j * np.interp(x, tt, np.unwrap(q["ang"][ok])))
def m20(x, n=20): return np.convolve(np.pad(x, (n // 2, n - n // 2 - 1), mode="edge"), np.ones(n) / n, mode="valid")
pfr = m20(c["PFR"]); vcat0 = abs(ph("CAT", 76.0))
print(f"{A.run}: Z CAT-FR {Z['CAT-FR']:.2f}, N-FR {Z['N-FR']:.2f} ohm; P > 0 = Spain -> France [MW]")
print("    r   | CAT-FR (Vic)  N-FR (Hern+Ark) | sum   PFR rec | HVDC | V kV CAT   N    FR")
for x in np.arange(A.a, A.to + 1e-9, A.dt):
    row = []
    for tie, sp in (("CAT-FR", "CAT"), ("N-FR", "N")):
        vs, vf = ph(sp, x), ph("FR", x); i = (vs - vf) / Z[tie]; row.append(3 * (vs * np.conj(i)).real)
    hv = 1000.0 * (abs(ph("CAT", x)) / vcat0) ** 2
    print(f"  {x:6.2f} | {row[0]:8.0f}     {row[1]:8.0f}        | {sum(row):6.0f} {np.interp(x, r, pfr):6.0f} | {hv:4.0f} |"
          f" {abs(ph('CAT', x)) * np.sqrt(3):5.0f} {abs(ph('N', x)) * np.sqrt(3):5.0f} {abs(ph('FR', x)) * np.sqrt(3):5.0f}")
