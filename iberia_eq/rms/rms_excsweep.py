r"""Exciter / PSS fit of the v5 design to the event's small-signal behaviour (S30 sec 45; owner: parameters are [fit],
chosen so the system matches the report and is stable like the event).

usage: python iberia_eq\rms\rms_excsweep.py --ma-ka 10 25 80 --ma-kf 0.03 0.15 --ib-ka 25 80 --ib-kf 0.03 0.1 --kpss 0 15
                                            [--h 1] [--pssoff] [--flow 0] [--jobs 12] [--tag stage1]
Each combination: rms_modes.py C:\PSCAD_work\v4b --design v5 --eq locked (exact equilibrium) with
  Morocco KA / KF (--uset), all other non-CE units KA / KF (--set), the design's CCGT PSS gain (--pssp Kpss),
  Spanish SG inertia x h (--hscale), PSS off (--pssoff: Kpss 0, [FR] Table 4-12 case), CE tie flow P_t (--flow, MW
  change from 500).
Parsed per run: number of eigenvalues with positive real part; the inter-area mode (0.15-0.26 Hz, largest CE speed
participation): f, damping; the Morocco-Iberia mode (0.35-0.70 Hz, Morocco among the top participants): f, damping;
the minimum damping of all electromechanical modes found.
Score (lower = better; unstable runs are reported, not scored): |zeta_IA - 0.28| + |f_IA - 0.20| x 100
  + penalty if the Morocco mode damping is outside 2-10 % ([FR] p.~240: Morocco-Iberia mode ~0.5 Hz, lightly damped [inf]).
Output: iberia_eq/rms/rms_excsweep_<tag>.txt (one line per run, sorted by score).
"""
import argparse, itertools, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
ap = argparse.ArgumentParser()
for k, d in (("--ma-ka", [10, 25, 80]), ("--ma-kf", [0.03, 0.15]), ("--ib-ka", [25, 80]), ("--ib-kf", [0.03, 0.1]), ("--kpss", [0, 15])):
    ap.add_argument(k, nargs="+", type=float, default=d)
ap.add_argument("--h", nargs="+", type=float, default=[1.0]); ap.add_argument("--flow", nargs="+", type=float, default=[0.0])
ap.add_argument("--pssoff", action="store_true"); ap.add_argument("--jobs", type=int, default=12); ap.add_argument("--tag", default="stage1")
a = ap.parse_args()
env = dict(os.environ, OMP_NUM_THREADS="2", OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2")
combos = list(itertools.product(a.ma_ka, a.ma_kf, a.ib_ka, a.ib_kf, a.kpss, a.h, a.flow)); procs, outs = [], {}
for c in combos:
    mka, mkf, ika, ikf, kp, h, fl = c
    out = os.path.join(HERE, "sweep", f"m{mka:g}_{mkf:g}_i{ika:g}_{ikf:g}_p{0 if a.pssoff else kp:g}_h{h:g}_f{fl:g}.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True); outs[c] = out
    if os.path.exists(out): continue                                   # reuse finished runs (same settings = same result)
    cmd = [sys.executable, os.path.join(HERE, "rms_modes.py"), r"C:\PSCAD_work\v4b", "--design", "v5", "--eq", "locked", "--tset", "12",
           "--fmax", "3", "--set", f"KA={ika:g}", f"KF={ikf:g}", "--uset", f"Morocco=KA={mka:g}", f"Morocco=KF={mkf:g}",
           "--pssp", f"Kpss={0 if a.pssoff else kp:g}", "--hscale", f"{h:g}", "--out", out]
    if fl: cmd += ["--ce", f"P_t={500 + fl:g}"]
    while len([p for p in procs if p.poll() is None]) >= a.jobs: time.sleep(2)
    procs.append(subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
for p in procs: p.wait()
rows = []
for c, out in outs.items():
    try: txt = open(out, encoding="utf-8").read()
    except FileNotFoundError: rows.append((9e9, f"{c}: no output")); continue
    nun = int(re.search(r"positive real part: (\d+)", txt).group(1))
    modes = [(float(l.split()[0]), float(l.split()[1]), l) for l in txt.splitlines() if re.match(r"\s+\d\.\d+\s+-?\d", l)]
    ia = [m for m in modes if 0.15 < m[0] < 0.26 and "CE-" in m[2].split("%")[-1][:80]]
    mo = [m for m in modes if 0.35 < m[0] < 0.70 and "Morocco" in m[2][40:110]]
    zmin = min((m[1] for m in modes), default=float("nan"))
    fi, zi = (ia[0][0], ia[0][1]) if ia else (float("nan"), float("nan"))
    fm, zm = (mo[0][0], mo[0][1]) if mo else (float("nan"), float("nan"))
    sc = abs(zi - 0.28) + abs(fi - 0.20) * 100 + (0 if 2 <= zm <= 10 else min(abs(zm - 2), abs(zm - 10))) if nun == 0 else 1e6 + nun
    rows.append((sc, f"Morocco KA {c[0]:g} KF {c[1]:g} | Iberia KA {c[2]:g} KF {c[3]:g} | Kpss {0 if a.pssoff else c[4]:g} | H x{c[5]:g} | flow {c[6]:+g}: "
                     f"unstable {nun}; inter-area {fi:.3f} Hz {zi:.2f} %; Morocco mode {fm:.3f} Hz {zm:.2f} %; min damping {zmin:.2f} %; score {sc:.2f}"))
rows.sort(); txt = "\n".join(r for _, r in rows); print(txt)
open(os.path.join(HERE, f"rms_excsweep_{a.tag}.txt"), "w", encoding="utf-8").write(txt + "\n")
