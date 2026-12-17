#!/bin/bash
# S34 sec 143 (claude-main): o19 = broad twin round on the v44 point (v42 physical network + X_EW 20 + exciter ceiling 9 + Catalan KA
# x1.25): levers not tried before (RES dip support frt, embedded load increase nli, Morocco tie / pump timing, CE governor and
# load response, HVDC voltage support, load exponent, RES UV trips). Targets left at v44: f49.5 / f49 0.2-0.3 s early, pre-dip
# level ~-9 kV, CAT rms.
cd /c/PSCAD_work/claude-main/repo/iberia_eq/pscad
export PSCAD_RUNS="C:\PSCAD_work\claude-main\v2_runs" PSCAD_WORK="C:\PSCAD_work\claude-main" SCO_P0TOL=0.06 SCO_LF=catsplit_lf_ls25.json
export OPT_FIX="catfr=1.15,lx.FR-N=0.29,frsplit=4,frl=50,xew=20,vrmax.A=9,ka.C=1.25"
export OPT_LEV='{"frt":[0.5,1,2],"nli":[300,600],"tma":[80.3,80.47],"pkeep":[80.2,80.5],"cegov":[10,20],"cedl":[2,5],"hvq":[150,300],"pa":[0.5,1.2],"uvt":[0.85],"emof":[50.2],"hvdc":[1],"he":[4,8],"hw":[4,8]}'
python -u dip_opt.py o19 --n2 100 --par 14 --run v38gk3ec > logs_s34/opt_o19_stdout.txt 2>&1
