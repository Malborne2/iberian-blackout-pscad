r"""Offline sizing queued behind a PSCAD stage-C batch (RUNLOG S32 sec 27, agent claude-mac).

usage: python iberia_eq/pscad/offline_after_batch.py --sc sc_cmU.txt --runs v23g2c_U1c,...,v23g2c_U6c [--jobs 8] [--k 0.9913]
Picks the batch's runs that keep Catalonia in step WITH an Iberia-CE slip (slip_check.py lines in --sc: "CE slip" not "-"
and "IN STEP"), the acceptance criterion of S32 sec 4 / 24, and runs offline_car.py on each (build folder = run name without
the trailing c) with the post-r 76 levers sized so far on slipping records (sec 23): fix 1 (dsoshed) and the net load increase
(nli 500 / 1000 / 1500 over r 77-79.6, and 1000 over 76.5-80). Then offline_fig.py for the replay, fix 1 and fix 1 + nli 1000.
Writes offline_car_<run>_sz.txt per run and offline_after_<sc stem>.txt (the list of runs used and why the others were not).
Burst levers (bfrz / boff) are left out: the batch changes the aggregate stages, so the burst plants and times differ.
"""
import argparse, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--sc", required=True); ap.add_argument("--runs", required=True)
ap.add_argument("--jobs", type=int, default=8); ap.add_argument("--k", default="0.9913"); a = ap.parse_args()
V = {"sz_b0": "D=50", "sz_dso": "dsoshed=1", "sz_dso_n05": "dsoshed=1,nli=500", "sz_dso_n10": "dsoshed=1,nli=1000",
     "sz_dso_n15": "dsoshed=1,nli=1500", "sz_dso_n10w": "dsoshed=1,nli=1000,nl0=76.5,nl1=80"}
lines = {}
for ln in open(os.path.join(HERE, a.sc), encoding="utf-8", errors="replace"):
    m = re.match(r"(\S+)\s+f<", ln)
    if m: lines[m.group(1)] = ln.rstrip()
use, rep = [], []
for run in a.runs.split(","):
    ln = lines.get(run)
    if ln is None: rep.append(f"{run}: no slip_check line (run failed?)"); continue
    ce = re.search(r"CE slip\s+(\S+)", ln).group(1); ok = "IN STEP" in ln
    if ce != "-" and ok: use.append(run); rep.append(f"{run}: used ({ln.split('|', 1)[1].strip()})")
    else: rep.append(f"{run}: skipped ({'no CE slip' if ce == '-' else 'Catalonia slips'})")
out = os.path.join(HERE, f"offline_after_{os.path.splitext(os.path.basename(a.sc))[0]}.txt")
open(out, "w", encoding="utf-8").write("\n".join(rep) + "\n"); print("\n".join(rep))
vs = ";".join(f"{k}={v}" for k, v in V.items())
for run in use:
    work = os.path.join(os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-mac"), run[:-1] if run.endswith("c") else run)
    subprocess.run([sys.executable, os.path.join(HERE, "offline_car.py"), run, "--work", work, "--from", "76.1", "--to", "83.7", "--jobs", str(a.jobs),
                    "--k", a.k, "--vars", vs, "--only", ",".join(V), "--out", os.path.join(HERE, f"offline_car_{run}_sz.txt")], cwd=HERE)
    subprocess.run([sys.executable, os.path.join(HERE, "offline_fig.py"), run, "sz_b0", "sz_dso", "sz_dso_n10", "--k", a.k,
                    "--vars", "sz_b0=replay of the PSCAD record;" + ";".join(f"{k}={V[k]}" for k in ("sz_dso", "sz_dso_n10"))], cwd=HERE)
    with open(out, "a", encoding="utf-8") as f: f.write(open(os.path.join(HERE, f"offline_car_{run}_sz.txt"), encoding="utf-8").read())
print("wrote", out)
