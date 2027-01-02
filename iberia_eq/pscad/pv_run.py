"""PREVIEW of final A (paper 2027-01-02): stage C from v112r4's r 76 snapshot as v112r4z, with 4a's delay 9.86 s instead of 9.9.
4a's timer is running in the snapshot. usage: python pv_run.py <cpu>      (STAGE_CHECK_ONLY=1: no run)"""
import os, subprocess, sys
import v112_run as v
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", "v112r4", "--from", "c", "--name", "v112r4p", "--cpu", sys.argv[1], "--dur-c", "100",
     "--set", "RES_Plant|Sbase=646.67|Vt1=1.0731,Tt1=9.86"]
os.environ["PSCAD_COLLAPSE_STOP"] = "1"
os.chdir(v.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
