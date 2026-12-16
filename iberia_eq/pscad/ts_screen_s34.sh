#!/bin/bash
# S34c sec 99 (claude-main): RES TS-node strength screen on v38gk3ec, closed loop (exc=1 with the base-network reference, relay=1,
# rfix, aggcl, cl=1). Target: BAD_TS rise r 76.44 -> 77.52 ~ +8 kV (report TS1-Badajoz 4a 435.0 -> 5b1 443.0 kV).
cd "$(dirname "$0")"
R=$1; export RELAY_BASE=$2
BASE="catls=0.25,ptdg=1073,ccl=165,xew=15"
CL="exc=1,relay=1,rfix=1,rfixtol=0.3,aggcl=1,cl=1,rpre=1"
export EXC_REF_DROP="lx.BAD-BADTS,lx.WAN-WANTS,lx.GRA-GRA-TS,lx.GRA-TS-SE,lx.BAD-CAC,lx.BAD-WAN,lx.BAD-PT-S,lx.SCE-WAN,lx.CAC-SCE" EXC_REF_SET="xew=15"
run() { n=$1; shift; FULLNET_DUMP=dumps/s34xs3_${R}_$n python fullnet_swing.py $R --from 76.1 --to 83.0 --quiet --var "$n:$BASE,$CL,$*" > logs_s34/s34xs3_${R}_$n.txt 2>&1; }
J=0
for v in "T1:lx.BAD-BADTS=0.5" "T2:lx.BAD-BADTS=0.3" "T3:lx.BAD-CAC=0.5,lx.BAD-WAN=0.5,lx.BAD-PT-S=0.5" \
         "T4:lx.BAD-BADTS=0.5,lx.BAD-CAC=0.5,lx.BAD-WAN=0.5,lx.BAD-PT-S=0.5" \
         "T5:lx.BAD-BADTS=0.5,lx.WAN-WANTS=0.5,lx.GRA-GRA-TS=0.5,lx.GRA-TS-SE=0.5" \
         "T6:lx.BAD-BADTS=0.5,lx.WAN-WANTS=0.5,lx.GRA-GRA-TS=0.5,lx.GRA-TS-SE=0.5,lx.BAD-CAC=0.7,lx.BAD-WAN=0.7,lx.BAD-PT-S=0.7,lx.SCE-WAN=0.7,lx.CAC-SCE=0.7"; do
  n=${v%%:*}; run $n ${v#*:} & J=$((J+1)); if [ $J -ge 5 ]; then wait -n; J=$((J-1)); fi
done; wait
