#!/bin/bash
# Generic offline closed-loop dip screen on a stage-C record (RUNLOG S34c sec 107, claude-main). Token-saving: writes the ranked
# table to logs_s34/dip_<tag>.txt and prints only its ranked rows. Setup as tsrt_screen_s34.sh (sec 104): xew=15, relays at the
# Table 3-3 times (approach B), aggregates closed loop, rpre=1.
# usage: dip_screen.sh <tag> "<name>:<keys>" ... (run v38gk3ec; RUN=<record> to change)
cd "$(dirname "$0")"; TAG=$1; shift; R=${RUN:-v38gk3ec}
BASE="catls=0.25,ptdg=1073,ccl=165,xew=15"; CL="exc=1,relay=1,rfix=1,rfixtol=0.3,aggcl=1,cl=1,rpre=1"
RT="rt.R2_Badajoz4a=76.443,rt.R3_Badajoz4b=76.82,rt.R4_Badajoz5b1=77.52,rt.R6_Sevilla=77.78,rt.R5_Segovia=77.94,rt.R7_BadajozTS3=78.36,rt.R8_Caceres=78.41,rt.R9_Cadiz=78.68,rt.R10_Malaga=78.846,rt.R11_Cuenca=78.951"
export EXC_REF_SET="xew=15"
P=dumps/ds_${TAG}_${R}
run() { n=$1; shift; FULLNET_DUMP=$P python fullnet_swing.py $R --from 76.1 --to 83.0 --quiet --var "$n:$BASE,$CL,$RT,$*" > logs_s34/$(basename $P)_$n.txt 2>&1; }
J=0; for v in "R0:xew=15" "$@"; do run ${v%%:*} ${v#*:} & J=$((J+1)); if [ $J -ge 8 ]; then wait -n; J=$((J-1)); fi; done; wait
python topo_rank.py $P > logs_s34/dip_${TAG}.txt 2>&1; grep -vE "^\s*$" logs_s34/dip_${TAG}.txt | tail -n 14
