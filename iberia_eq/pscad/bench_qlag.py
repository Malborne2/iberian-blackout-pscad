r"""Bench of patch_qlag's block (S36 sec 139): compiles exactly patch_qlag.CODE with gfortran (PSCAD macros replaced), Kqv 15, Tqv 0.43 s, Qlim 0.30.
Steps of the voltage error at t = 2 s (switch at t = 1 s, step back at t = 6 s); plus the default case Tqv = Qlim = 0 against G * IN, bit for bit.
Traces: logs_s34\bench_qlag_*.csv (the second case, Kqv 9 / Tqv 8.7 s, is a last step to 62 s).
usage: python iberia_eq\pscad\bench_qlag.py
"""
import os, re, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from patch_qlag import CODE
body = "\n".join(l for l in CODE.splitlines() if not l.startswith(("#", "!")))
sub = {"$TQL": "TQL", "$QL": "QL", "$TS": "1.0d0", "$X0": "X0", "$IN": "XIN", "$G": "GK", "$OUT": "OUT", "STORF(NSTORF)": "STORF(NSTORF)"}
for k in sorted(sub, key=len, reverse=True): body = body.replace(k, sub[k])
F = f"""program b
  implicit none
  real*8 :: STORF(5), TQL, QL, X0, XIN, OUT, RVQ, TIME, DELT, dv, iq0, GK, TOFF, TEND
  integer :: NSTORF, k
  DELT = 50.0d-6; iq0 = -0.0917d0; X0 = iq0
  read(*,*) TQL, QL, dv, GK, TOFF, TEND
  STORF = 0.0d0
  do k = 0, nint(TEND/DELT)
    TIME = k*DELT; NSTORF = 1
    XIN = iq0/GK
    if (TIME >= 2.0d0 .and. TIME < TOFF) XIN = XIN - dv
{body}
    write(*,'(3ES25.17)') TIME, OUT, GK*XIN
  end do
end program
"""
d = tempfile.mkdtemp(); open(os.path.join(d, "b.f90"), "w").write(F.replace("RVQ, TIME", "RVQ, TIME").replace("MAX(-QL, MIN(QL, RVQ))", "MAX(-QL, MIN(QL, RVQ))"))
r = subprocess.run(["gfortran", "-O0", "-ffree-line-length-none", "-o", os.path.join(d, "b.exe"), os.path.join(d, "b.f90")], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr)
def run(tql, ql, dv, gk=15.0, toff=6.0, tend=10.0, name=None):
    o = subprocess.run([os.path.join(d, "b.exe")], input=f"{tql} {ql} {dv} {gk} {toff} {tend}\n", capture_output=True, text=True).stdout
    x = np.array(o.split(), float).reshape(-1, 3)
    if name: np.savetxt(os.path.join(HERE, "logs_s34", f"bench_qlag_{name}.csv"), x[::20], delimiter=",", header="t_s,out_pu,G_times_in_pu (every 20th 50 us sample)", comments="", fmt="%.10g")
    return x.T
iq0, bad = -0.0917, 0
for dv in (0.01, 0.05):
    t, y, _ = run(0.43, 0.30, dv, name=f"kqv15_dv{dv:.2f}"); want = max(-0.30, iq0 - 15 * dv); end = y[(t > 5.9) & (t < 6)].mean()
    t90 = t[np.argmax((t >= 2) & (np.abs(y - iq0) >= 0.9 * abs(want - iq0)))] - 2
    step = float(np.max(np.abs(np.diff(y)))); pre = float(np.max(np.abs(y[t < 2] - iq0)))
    back = t[np.argmax((t >= 6) & (np.abs(y - want) >= 0.1 * abs(want - iq0)))] - 6
    print(f"dv {dv:.2f}: end {end:+.4f} pu (want {want:+.4f}), 90 % after {t90:.3f} s, before the step off by {pre:.1e}, largest sample step {step:.1e}, 10 % of the way back after {back:.3f} s")
    bad += not (abs(end - want) < 1e-3 and 0.95 < t90 < 1.05 and pre < 1e-9 and y.min() >= -0.3 - 1e-12 and back < 0.1)
t, y, gx = run(0.0, 0.0, 0.05, name="defaults"); same = bool(np.array_equal(y, gx)); print(f"defaults (no lag, no limit): output equals G * IN bit for bit: {same}"); bad += not same
# P.O. 7.4 slow response (v78poS24): Kqv 9, Tqv 8.7 s, one small step
t, y, _ = run(8.7, 0.30, 0.01, gk=9.0, toff=1e9, tend=62.0, name="kqv9_dv0.01"); want = iq0 - 0.09
t90 = t[np.argmax((t >= 2) & (np.abs(y - iq0) >= 0.9 * 0.09))] - 2; pre = float(np.max(np.abs(y[t < 2] - iq0)))
print(f"Kqv 9, dv 0.01: at 60 s after the step {y[-1]:+.4f} pu (want {want:+.4f}), 90 % after {t90:.2f} s, before the step off by {pre:.1e}")
bad += not (abs(y[-1] - want) < 2e-4 and 19.5 < t90 < 20.5 and pre < 1e-9)
print("BENCH QLAG:", "PASS" if not bad else "FAIL")
