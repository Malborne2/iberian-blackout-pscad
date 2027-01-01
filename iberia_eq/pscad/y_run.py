"""Stage C (r 76-88) with the C1 group delays (v112ge2Cy) from a built chain case's own r 76 snapshot (paper 2027-01-02):
CAC 0.05, SCE 0.30, BAD 0.60, GRA 0.85, SE 1.05 s (WAN stays 0.05). usage: python y_run.py <base case> <cpu>   (case <base>y)"""
import os, subprocess, sys
import v112_run as v
base, cpu = sys.argv[1], sys.argv[2]
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", base, "--from", "c", "--name", base + "y", "--cpu", cpu, "--dur-c", "100"]
for sb, tt in (("1541.67", "0.05"), ("3988.89", "0.3"), ("1536.67", "0.6"), ("1421.11", "0.85"), ("1497.78", "1.05")):
    a += ["--set", f"RES_Plant|Sbase={sb}|Tt1={tt}"]
os.environ["PSCAD_COLLAPSE_STOP"] = "1"
os.chdir(v.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
