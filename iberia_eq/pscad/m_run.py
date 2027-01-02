"""MEASUREMENT, not a result: v112r stage G from v112rkb1's r 55 snapshot with Granada's Vt1 1.5 pu (cannot trip), to r 58.5
only, all else as v112r2b (paper 2027-01-02). Case v112rgma, tag v112rgmab: ends "ab", so run_guard does not judge this one
run's missing Granada trip. The case is built and checked by stage_variant, then run_v2 runs it. usage: python m_run.py <cpu>"""
import os, shutil, subprocess, sys
import v112_run as v
MID = (("1902.22", "0.05"), ("1541.67", "0.05"), ("3988.89", "0.4"), ("1536.67", "0.7"), ("1421.11", "0.95"), ("1497.78", "1.15"))   # as r2_run.py
cpu = sys.argv[1]; name, tag = "v112rgma", "v112rgmab"; runs = os.environ.get("PSCAD_RUNS", v.W + "/v2_runs")
snp = os.path.join(runs, "v112rkb1", "v112rkb1.snp"); assert os.path.exists(snp), snp
sets = ["RES_Plant|Sbase=646.67|Vt1=1.0731,Tt1=9.9", "RES_Plant|Sbase=394.44|Vt1=1.5"] + [f"RES_Plant|Sbase={sb}|Tt1={tt}" for sb, tt in MID]
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", "v112rk", "--from", "b2", "--name", name, "--cpu", cpu]
for s in sets: a += ["--set", s]
os.chdir(v.W + "/w36"); r = subprocess.run(a, env=dict(os.environ, STAGE_CHECK_ONLY="1")).returncode
if r: sys.exit(r)
shutil.copy(os.path.join(v.HERE, "build_v6j.out"), os.path.join(v.HERE, f"build_{tag}.out"))
raise SystemExit(subprocess.run([sys.executable, os.path.join(v.HERE, "run_v2.py"), tag, "--work", f"{os.environ.get('PSCAD_RUNROOT', v.W)}/{name}", "--from", snp, "--dur", "70.55",
                                 "--no-health", "--affinity", cpu, "--priority", "High", "--gui-affinity", "8-23"], cwd=v.HERE).returncode)
