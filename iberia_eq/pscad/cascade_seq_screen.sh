#!/bin/bash
# S34c sec 96 (claude-main): alternative RES trip sequences on v37k3ec, closed loop (exc=1, rfix, aggcl, cl=1), stages forced
# with at<q>.<aggregate>=r (diagnostic forcing; the physical mechanism is derived afterwards). Dumps dumps/s34xq_<name>_*.npz.
cd "$(dirname "$0")"
export PSCAD_RUNS='C:\PSCAD_work\claude-main\v2_runs' PSCAD_WORK='C:\PSCAD_work\claude-main' SCO_P0TOL=0.06 SCO_LF=catsplit_lf_ls25.json
export RELAY_BASE=dumps/s34x15_v37k3ec_v37.npz
V="exc=1,catls=0.25,ptdg=1073,ccl=165,relay=1,rfix=1,rfixtol=0.3,aggcl=1,cl=1"
S3D="at3.A2_BAD=79.3,at3.A3_CAC=79.3,at3.A4_SCE=79.3,at3.A8_PTS=79.3"
S2D="at2.A2_BAD=81.5,at2.A3_CAC=81.5,at2.A4_SCE=81.5,at2.A8_PTS=81.5"
S3X="at3.A2_BAD=81.5,at3.A3_CAC=81.5,at3.A4_SCE=81.5,at3.A8_PTS=81.5"
run() { n=$1; shift; FULLNET_DUMP=dumps/s34xq_$n python fullnet_swing.py v37k3ec --from 76.1 --to 83.0 --quiet --var "$n:$*" > logs_s34/s34xq_$n.txt 2>&1; }
run S0 "$V" &
run S1 "$V,$S3D" &
run S2 "$V,$S2D" &
run S3 "$V,$S3D,$S2D" &
run S4 "$V,$S3X,$S2D" &
run S5 "$V,at3.A2_BAD=79.0,at3.A3_CAC=79.0,at3.A4_SCE=79.4,at3.A8_PTS=79.4,$S2D" &
wait
