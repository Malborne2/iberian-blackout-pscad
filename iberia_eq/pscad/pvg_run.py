"""PREVIEW of final A (paper 2027-01-02): stage G from v112rkb1's r 55 snapshot as v112r4 (bk_run.py) but 4a 9.86 s, then stage C.
The delay is changed in a snapshot taken before 4a's timer starts (RUNLOG sec 476). Every relay value equals v112fa2's.
usage: python pvg_run.py <cpu>      (STAGE_CHECK_ONLY=1 builds and checks, no run)"""
import os, subprocess, sys
import v112_run as v
MID = (("1902.22", "0.05"), ("1541.67", "0.05"), ("3988.89", "0.4"), ("1536.67", "0.7"), ("1421.11", "0.95"), ("1497.78", "1.15"))   # as bk_run.py
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", "v112rk", "--from", "b2", "--name", "v112r4q", "--cpu", sys.argv[1], "--through", "--dur-c", "100",
     "--set", "RES_Plant|Sbase=646.67|Vt1=1.0731,Tt1=9.86", "--set", "RES_Plant|Sbase=394.44|Vt1=1.03141,Tt1=0.86"]
for sb, tt in MID: a += ["--set", f"RES_Plant|Sbase={sb}|Tt1={tt}"]
os.environ["PSCAD_COLLAPSE_STOP"] = "1"
os.chdir(v.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
