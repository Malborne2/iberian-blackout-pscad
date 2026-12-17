#!/bin/bash
# S34 sec 139 (claude-main): o18 = v42 physical point (o15 fix) + dip-only controls + French split, started when o16 ends.
cd /c/PSCAD_work/claude-main/repo/iberia_eq/pscad
until grep -qE "Traceback|^ *[0-9.]+ +[A-Z][0-9]+ " logs_s34/opt_o16_stdout.txt 2>/dev/null; do sleep 60; done
export PSCAD_RUNS="C:\PSCAD_work\claude-main\v2_runs" PSCAD_WORK="C:\PSCAD_work\claude-main" SCO_P0TOL=0.06 SCO_LF=catsplit_lf_ls25.json
export OPT_FIX="catfr=1.15,lx.FR-N=0.29,frsplit=4,frl=50"
export OPT_LEV='{"vrmax.C":[9,12,15],"vrmax.A":[9,12],"vrmax.T":[12],"ka.C":[1.25,1.5],"hvdc":[1],"frsplit":[4.5,5],"frl":[30,80],"xew":[10,20],"emof":[50.2],"pssk.P":[0,0.5]}'
python -u dip_opt.py o18 --n2 80 --par 16 --run v38gk3ec > logs_s34/opt_o18_stdout.txt 2>&1
