"""Second step after snap_transplant.py when XCc (exciter load compensation) of units has changed: moves the held voltage reference RT_7 of these units so that the
exciter sees the same error at the restart (RUNLOG sec 162, agent claude-paper). Screening only.
Compensated voltage as in IEEE 421.5: Vc = |V + j XCc I| with V, I of the unit from the snapshot (VIT = V, P/V, -Q/V); new RT_7 = RT_7 + Vc(new XCc) - Vc(old XCc).
The set-point is written to STOF AND to the hold block's own copy in STOR, which PSCAD uses at every step (sec 166).
usage: snap_droop_ref.py --orig <before the transplant>.snp --snp <after the transplant>.snp --case <v2.gf81_x86 of the old build> [--out out.snp] [--assume XCc]
--assume: dry test on the original alone, every unit with KA and XCc of an Iberian unit gets this XCc in the calculation (nothing may be written)."""
import argparse, sys, numpy as np
from snap_setpoint import R, sec, val, put, slots, stor
a = argparse.ArgumentParser(); a.add_argument("--orig", required=True); a.add_argument("--snp"); a.add_argument("--case", required=True); a.add_argument("--out"); a.add_argument("--assume", type=float); a = a.parse_args()
if a.assume is not None and a.out: sys.exit("REFUSED: --assume is a dry test")
O = R(a.orig); S = R(a.snp) if a.snp else O; so, nb, _ = slots(a.case); F, G = sec(O, "STOF"), sec(O, "STORF"); T = list(S); gs = np.array([val(O, p) for p in G]); bad = 0; n = 0; H, hs = stor(O, so)
if len(O) != len(S) or nb > len(F): sys.exit("REFUSED: other dimensions")
vc = lambda x, v, ip, iq: abs(v + 1j * x * (ip + 1j * iq))
print("unit                              XCc old new     V      P      Q    RT_7 old   new    exciter error old   new")
for (lab, i, v), q0 in zip(so, hs):
    if v != "RT_7" or not lab.startswith("SyncUnit"): continue
    b = i - 61; g = lambda L, k: val(L, F[b + k - 1]); x0, x1 = g(O, 21), (a.assume if a.assume is not None else g(S, 21)); V, ip, iq = (g(O, 135 + k) for k in (1, 2, 3)); r7, dv = g(O, 61), g(O, 116)
    if x0 == x1: continue
    if not (0.8 < V < 1.2) or g(S, 61) != r7: sys.exit(f"REFUSED: {lab}: V {V:.3f} or RT_7 not as in the original")
    hit = np.flatnonzero(gs == r7); d = vc(x1, V, ip, iq) - vc(x0, V, ip, iq); new = r7 + d; n += 1; bad += abs(r7 + dv - vc(x0, V, ip, iq) - (new + dv - vc(x1, V, ip, iq))) > 1e-9
    print(f"{lab[:32]:32s} {x0:5.3f} {x1:5.3f}  {V:.4f} {ip * V:+.3f} {-iq * V:+.3f}  {r7:.5f} {new:.5f}  {r7 + dv - vc(x0, V, ip, iq):+.5f} {new + dv - vc(x1, V, ip, iq):+.5f}  copies {len(hit)}")
    if a.out: put(T, F[i - 1], new); put(T, H[q0], new); [put(T, G[q], new) for q in hit]
print(f"units {n}, exciter error changed {bad}")
if bad: sys.exit("REFUSED: exciter error not kept")
if a.out: open(a.out, "wb").write("\r\n".join(T).encode("latin1")); print("written", a.out, "lines changed", sum(x != y for x, y in zip(S, T)))
