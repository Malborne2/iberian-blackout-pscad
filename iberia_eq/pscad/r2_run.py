"""v112r stages G and C (r 55-88) from v112rk's own r 55 snapshot with the retuned Badajoz 4a (paper's rule, RUNLOG sec 459).
usage: python r2_run.py <name> <Vt1> <Tt1> <cpu>      (STAGE_CHECK_ONLY=1 builds and checks, no run)"""
import os, subprocess, sys
import v112_run as v
name, vt, tt, cpu = sys.argv[1:5]
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", "v112rk", "--from", "b2", "--name", name, "--cpu", cpu, "--through", "--dur-c", "100",
     "--set", f"RES_Plant|Sbase=646.67|Vt1={vt},Tt1={tt}"]
os.environ["PSCAD_COLLAPSE_STOP"] = "1"
os.chdir(v.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
