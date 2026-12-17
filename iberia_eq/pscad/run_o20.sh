#!/bin/bash
# S34 sec 145 (claude-main): o20 = v44 point + CE governor 15 GW/Hz (sourced FCR, consistent CE response for a changed network) + timing of the stage-2 aggregate burst (Fig 3-7a: imbalance builds r 76-80; model: one 4.6 GW step at r 80.09); implementable as make_stagec t2z (after r 76 only).
# x1.25): levers not tried before (RES dip support frt, embedded load increase nli, Morocco tie / pump timing, CE governor and
# load response, HVDC voltage support, load exponent, RES UV trips). Targets left at v44: f49.5 / f49 0.2-0.3 s early, pre-dip
# level ~-9 kV, CAT rms.
cd /c/PSCAD_work/claude-main/repo/iberia_eq/pscad
export PSCAD_RUNS="C:\PSCAD_work\claude-main\v2_runs" PSCAD_WORK="C:\PSCAD_work\claude-main" SCO_P0TOL=0.06 SCO_LF=catsplit_lf_ls25.json
export OPT_FIX="catfr=1.15,lx.FR-N=0.29,frsplit=4,frl=50,xew=20,vrmax.A=9,ka.C=1.25,cegov=15"
export OPT_LEV='{"bspread":[1],"bshift":[-0.2,-0.1,0.1,0.2],"boff":[-0.2,-0.1,0.1],"emof":[50.2],"bfrz":[79.7,80.0],"bfrac":[0.5]}'
python -u dip_opt.py o20 --n2 100 --par 14 --run v38gk3ec > logs_s34/opt_o20_stdout.txt 2>&1
