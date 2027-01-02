"""v112r stages G and C (r 55-88) from v112rk's own r 55 snapshot with the retuned Badajoz 4a and the final group delays (paper's rule, RUNLOG sec 459).
usage: python r2_run.py <name> <Vt1> <Tt1> <cpu> [base case] [Granada Vt1]      (STAGE_CHECK_ONLY=1 builds and checks, no run)"""
import os, subprocess, sys
import v112_run as v
MID = (("1902.22", "0.05"), ("1541.67", "0.05"), ("3988.89", "0.4"), ("1536.67", "0.7"), ("1421.11", "0.95"), ("1497.78", "1.15"))   # final group delays (paper 2027-01-02)
name, vt, tt, cpu = sys.argv[1:5]; base, gra = (sys.argv[5] if len(sys.argv) > 5 else "v112rk"), (sys.argv[6] if len(sys.argv) > 6 else None)
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", base, "--from", "b2", "--name", name, "--cpu", cpu, "--through", "--dur-c", "100",
     "--set", f"RES_Plant|Sbase=646.67|Vt1={vt},Tt1={tt}"]
for sb, t1 in MID: a += ["--set", f"RES_Plant|Sbase={sb}|Tt1={t1}"]
if gra: a += ["--set", "RES_Plant|Sbase=394.44|Vt1=" + gra]
os.environ["PSCAD_COLLAPSE_STOP"] = "1"
os.chdir(v.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
