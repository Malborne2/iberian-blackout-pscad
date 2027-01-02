"""Run A's collapse stage (from its r 76 snapshot) with the 15 listed losses on relays instead of the clock (paper 2027-01-02,
RUNLOG sec 489; forecast: paper RUNLOG sec 259): stage 3 of three groups set, all listed-loss gains 0. Gas unit and HVDC block
stay as in run A. usage: python lr_run.py <cpu>   (case v112fa2L, record v112fa2Lc; STAGE_CHECK_ONLY=1 builds and checks, no run)"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SETS = ["RES_Plant|Sbase=1421.11|Vt3=1.1060,Tt3=2.16,Share2=0.3000,Share3=0.5000", "RES_Plant|Sbase=1497.78|Vt3=1.1150,Tt3=0.05",
        "RES_Plant|Sbase=2015.56|Vt3=1.1120,Tt3=0.20", "PATCH|patch_unscale.py|--uscale 0 --from 80.0"]
a = [sys.executable, os.path.join(HERE, "stage_variant.py"), "--base", "v112fa2", "--from", "c", "--name", "v112fa2L", "--cpu", sys.argv[1], "--dur-c", "100"]
for s in SETS: a += ["--set", s]
os.environ["PSCAD_COLLAPSE_STOP"] = "1"
os.chdir(os.path.dirname(os.path.dirname(HERE))); raise SystemExit(subprocess.run(a).returncode)
