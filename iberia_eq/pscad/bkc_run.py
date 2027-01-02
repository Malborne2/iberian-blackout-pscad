"""Granada backup, stage C (r 76-88) from v112r4's own r 76 snapshot, everything else as v112r3 stage C (paper 2027-01-02).
Case v112r4z = v112r4; the one --set repeats 4a's present value. usage: python bkc_run.py <cpu>   (STAGE_CHECK_ONLY=1: no run)"""
import os, subprocess, sys
import v112_run as v
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", "v112r4", "--from", "c", "--name", "v112r4z", "--cpu", sys.argv[1], "--dur-c", "100",
     "--set", "RES_Plant|Sbase=646.67|Vt1=1.0731,Tt1=9.9"]
os.environ["PSCAD_COLLAPSE_STOP"] = "1"
os.chdir(v.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
