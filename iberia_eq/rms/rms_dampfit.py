r"""Damping fit of the inter-area mode with the joint CE equivalent (S30 sec 39): PSS sets and a residual CE-East term.

usage: python iberia_eq\rms\rms_dampfit.py --sets ccgt nonnuc --kpss 10 30 --phase none lead --h 1 3 [--dce 0] [--jobs 12]
Runs rms_modes.py in parallel (one process per combination, 2 BLAS threads each) on C:\PSCAD_work\v4d with the joint CE
of sec 38 (X_IW 14, X_EW 120, H_W 2.03, H_E 4.82, Kgov_W 15, Kgov_E 3, Tgov 8, GovLim 0.06) and collects the inter-area
mode (0.15-0.24 Hz, Iberian participation) per combination. Unit sets:
  ccgt   = G6 SW CCGT, G7 E CCGT ([FR] Table 4-12: CCGT PSSs in service)
  nonnuc = all Iberian units except the nuclear G1-G3 ([FR] p.270: NPPs have no PSS) and Morocco
Phase: none (T1 = T2, T3 = T4) or lead (two stages T1/T2 = T3/T4 = 1.2 / 0.4 s, ~2 x 25 deg lead at 0.2 Hz).
--dce: CE-East governor gain as the residual equivalent damping term (sec 38: named a modal-fit parameter; 0 = none).
Targets: 0.28 % base, 1.21 % x2, 3.03 % x3 ([FR] Tables 4-12...4-15). Output appended to iberia_eq/rms/rms_dampfit.txt.
"""
import argparse, itertools, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
CEJ = ["X_IW=14", "X_EW=120", "X_inf=0", "H_W=2.03", "H_E=4.82", "S_W=50000", "S_E=50000", "Kgov_W=15", "Kgov_E=3", "Tgov=8", "GovLim=0.06"]
SETS = {"ccgt": ["G6 SW CCGT", "G7 E CCGT"],
        "nonnuc": ["G4 N thermal", "G5 N hydro", "G6 SW CCGT", "G7 E CCGT", "G8 PT conventional", "E1 N embedded NW", "E1 N embedded N",
                   "E1 N embedded CYL", "E2 SW embedded SCE", "E2 SW embedded BAD", "E2 SW embedded WAN", "E3 E embedded VAL", "E3 E embedded CAT"]}
PH = {"none": dict(T1=0.05, T2=0.05, T3=0.05, T4=0.05), "lead": dict(T1=1.2, T2=0.4, T3=1.2, T4=0.4)}
ap = argparse.ArgumentParser(); ap.add_argument("--sets", nargs="+", default=["ccgt", "nonnuc"]); ap.add_argument("--kpss", nargs="+", type=float, default=[10, 30])
ap.add_argument("--phase", nargs="+", default=["none", "lead"]); ap.add_argument("--h", nargs="+", type=float, default=[1, 3])
ap.add_argument("--dce", nargs="+", type=float, default=[None]); ap.add_argument("--kpod", type=float, default=0.4); ap.add_argument("--rescp", action="store_true"); ap.add_argument("--respl", action="store_true"); ap.add_argument("--noce", action="store_true"); ap.add_argument("--jobs", type=int, default=12); a = ap.parse_args()
combos = list(itertools.product(a.sets, a.kpss, a.phase, a.dce, a.h)); procs = []; res = {}
env = dict(os.environ, OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2")
def tag(c): return f"{c[0]}_k{c[1]:g}_{c[2]}_d{c[3]}_h{c[4]:g}_pod{a.kpod:g}{'_cp' if a.rescp else ''}{'_pl' if a.respl else ''}{'_noce' if a.noce else ''}"
for c in combos:
    uset = [f"{u}=Kpss={c[1]:g}" for u in SETS[c[0]]] + [f"{u}={k}={v}" for u in SETS[c[0]] for k, v in PH[c[2]].items()]
    if c[3] is not None: uset += [f"CE-East=Kgov={c[3]:g}", "CE-East=Tgov=0.2"]
    out = os.path.join(HERE, f"modes_df_{tag(c)}.txt")
    cmd = [sys.executable, os.path.join(HERE, "rms_modes.py"), r"C:\PSCAD_work\v4d", "--tset", "12", "--fmax", "0.45", "--hscale", f"{c[4]:g}",
           *([] if a.noce else ["--ce", *CEJ]), "--uset", *uset, "--kpod", f"{a.kpod:g}", *(["--rescp"] if a.rescp else []), *(["--respl"] if a.respl else []), "--out", out]
    while len([p for p in procs if p.poll() is None]) >= a.jobs:
        import time; time.sleep(2)
    procs.append(subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)); res[c] = out
for p in procs: p.wait()
lines = []
for c, out in res.items():
    try:
        txt = open(out, encoding="utf-8").read()
        m = [l for l in txt.splitlines() if re.match(r"\s+0\.(1[5-9]|2[0-4])\d*\s", l)]
        unst = re.search(r"positive real part: (\d+)", txt).group(1)
        f, z = (m[0].split()[0], m[0].split()[1]) if m else ("-", "-")
    except Exception as e:
        f, z, unst = "-", "-", f"error {e}"
    lines.append(f"KPOD {a.kpod:g}{' RES-CP' if a.rescp else ''}{' RES-PL' if a.respl else ''} {c[0]:7s} Kpss {c[1]:5g} {c[2]:5s} CE-East D-term {str(c[3]):5s} H x{c[4]:g}: f {f} Hz, damping {z} %, unstable eigenvalues {unst}")
print("\n".join(lines)); open(os.path.join(HERE, "rms_dampfit.txt"), "a", encoding="utf-8").write("\n".join(lines) + "\n")
