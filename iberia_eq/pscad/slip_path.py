r"""Electrical distances that place the slip centre (RUNLOG S34 sec 3, agent claude-main).

usage: python iberia_eq\pscad\slip_path.py <run> --work <build> [--at 80.0] [--xd 0.25]
On the network state of slip_centre_op (recorded voltages, EMFs behind --xd, loads by the built law, RES as currents) at r --at:
  - Thevenin reactance seen from the French hub FR into CE (CE side only: FR-CEW line + CE machines) and into Iberia (Iberian side
    only: ties, Spanish network, Iberian EMFs behind xd, loads);
  - the same from CAT and from MAD;
  - series reactance of the border elements (CAT-FR, FR-N, FR-CEW) and of the Catalan internal lines.
For two EMF groups of equal magnitude, the voltage zero at 180 deg (the slip centre) lies where the accumulated reactance from the
Iberian EMFs equals half the total; a bus whose reactance to the centre is small sees a near-zero voltage once per slip cycle.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--work", required=True); ap.add_argument("--at", type=float, default=80.0)
ap.add_argument("--xd", type=float, default=0.25); A = ap.parse_args()
sys.argv = ["slip_centre_op.py", A.run, "--work", A.work, "--at", str(A.at), "--xd", str(A.xd), "--lf2"]
import importlib; S = importlib.import_module("slip_centre_op")
net, BI, Ya, idx, ice, iib, ires, Vm, src, nres, rsrc = S.state({"lf2": 1.0, "mz": 1.0})
SB, VB = S.SB, S.VB; ZB = VB ** 2 / SB
n = len(Ya); names = {idx(b): b for b in BI}
CE = {idx("CEW"), idx("CEE")}                                      # CE buses sit after the pandapower buses (build)
def split(cut_from, cut_to_set):
    """Ya with every branch between bus cut_from and buses in cut_to_set removed."""
    Y = Ya.copy()
    for j in cut_to_set:
        y = -Y[cut_from, j]
        if abs(y) == 0: continue
        Y[cut_from, j] += y; Y[j, cut_from] += y; Y[cut_from, cut_from] -= y; Y[j, j] -= y
    return Y
fr = idx("FR"); nb_fr = [j for j in range(n) if j != fr and abs(Ya[fr, j]) > 0]
ce_nb = [j for j in nb_fr if j in CE]; ib_nb = [j for j in nb_fr if j not in CE]
def zth(Y, b):                                                  # driving-point impedance at bus b of the network Y [ohm]
    keep = [j for j in range(n) if np.isfinite(Y[j, j]) and abs(Y[j, j]) > 0]
    Z = np.linalg.inv(Y[np.ix_(keep, keep)]); k = keep.index(b); return Z[k, k] * ZB
Yce = split(fr, ib_nb); Yib = split(fr, ce_nb)
# CE side: only buses connected to FR through CE; Iberian side: the rest. Driving point at FR in each half
zce, zib = zth(Yce, fr), zth(Yib, fr)
print(f"{A.run} r {A.at}: Thevenin at the French hub FR: into CE {zce.imag:6.1f} ohm, into Iberia {zib.imag:6.1f} ohm (xd {A.xd})")
tot = zce.imag + zib.imag
print(f"  slip centre (equal EMFs) at {zce.imag / tot:.2f} of the total from the CE EMFs, i.e. "
      + (f"{(zib.imag - tot / 2):.1f} ohm on the Iberian side of FR" if zib.imag > tot / 2 else f"{(tot / 2 - zib.imag):.1f} ohm on the CE side of FR"))
for b in ("CAT", "CAT-S", "N", "ARA", "MAD"):
    if b not in BI: continue
    j = idx(b); y = -Ya[fr, j]
    xs = (1 / y).imag * ZB if abs(y) > 0 else np.nan
    print(f"  FR - {b:6s}: direct line X {xs:7.1f} ohm" if np.isfinite(xs) else f"  FR - {b:6s}: no direct line")
print("  driving-point X of the whole network: " + ", ".join(f"{b} {zth(Ya, idx(b)).imag:5.1f}" for b in ("FR", "CAT", "CAT-S", "N", "ARA", "MAD") if b in BI) + " ohm")
lines = []
for _, ln in net.line.iterrows():
    fb, tb = net.bus.name[ln.from_bus], net.bus.name[ln.to_bus]
    if {fb, tb} & {"CAT", "CAT-S", "FR", "VIC", "FRW"}: lines.append(f"{ln['name'] or fb + '-' + tb} {ln.x_ohm_per_km * ln.length_km / ln.parallel:.1f}")
print("  lines at CAT / CAT-S / FR [X ohm]: " + "; ".join(lines))
pl = {net.bus.name[ld.bus]: 0.0 for _, ld in net.load.iterrows()}
for _, ld in net.load.iterrows(): pl[net.bus.name[ld.bus]] += ld.p_mw
print("  load on CAT / CAT-S / N / ARA [MW]: " + ", ".join(f"{b} {pl.get(b, 0):.0f}" for b in ("CAT", "CAT-S", "N", "ARA")))
