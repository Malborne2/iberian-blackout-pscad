#!/bin/bash
# S34c sec 99 (claude-main): topology / slip-electrical-centre screen, closed loop (exc=1 with the reference on the base network,
# relay=1, rfix, aggcl, cl=1). usage: topo_screen_s34.sh <run> <relay base dump> ; env as the v38 / v37 network (SCO_*).
cd "$(dirname "$0")"
R=$1; export RELAY_BASE=$2
BASE="catls=0.25,ptdg=1073,ccl=165,xew=15"
CL="exc=1,relay=1,rfix=1,rfixtol=0.3,aggcl=1,cl=1,rpre=1"
export EXC_REF_DROP="xew,cew,lx.FR-N,catfr,ccs" EXC_REF_SET="xew=15"
run() { n=$1; shift; FULLNET_DUMP=dumps/s34xt3_${R}_$n python fullnet_swing.py $R --from 76.1 --to 83.0 --quiet --var "$n:$BASE,$CL,$*" > logs_s34/s34xt3_${R}_$n.txt 2>&1; }
J=0
for v in "R0:" "A1:xew=30" "A2:xew=65" "A3:cew=0.5" "A4:cew=1.5" "B1:lx.FR-N=0.7" "B2:lx.FR-N=1.3" "B3:catfr=0.7" "B4:catfr=1.3" "B5:ccs=0.7" "B6:ccs=1.3"; do
  n=${v%%:*}; x=${v#*:}; run $n ${x:-xew=15} & J=$((J+1)); if [ $J -ge 6 ]; then wait -n; J=$((J-1)); fi
done; wait
