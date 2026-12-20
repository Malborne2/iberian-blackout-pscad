#!/bin/bash
# S34c sec 105 (claude-main): RES fast fault-current injection (Orden TED/749/2020 Annex I 2.3.1, key rfg) on v38gk3ec, closed loop,
# xew=15, rpre=1, named relays at the Table 3-3 times, aggregates closed loop. The exc reference runs without rfg.
cd "$(dirname "$0")"
R=v38gk3ec
BASE="catls=0.25,ptdg=1073,ccl=165,xew=15"
CL="exc=1,relay=1,rfix=1,rfixtol=0.3,aggcl=1,cl=1,rpre=1"
RT="rt.R2_Badajoz4a=76.443,rt.R3_Badajoz4b=76.82,rt.R4_Badajoz5b1=77.52,rt.R6_Sevilla=77.78,rt.R5_Segovia=77.94,rt.R7_BadajozTS3=78.36,rt.R8_Caceres=78.41,rt.R9_Cadiz=78.68,rt.R10_Malaga=78.846,rt.R11_Cuenca=78.951"
export EXC_REF_DROP="rfg,rfgn,rfgdv,rfgmax" EXC_REF_SET="xew=15"
run() { n=$1; shift; FULLNET_DUMP=dumps/s34xf_${R}_$n python fullnet_swing.py $R --from 76.1 --to 83.0 --quiet --var "$n:$BASE,$CL,$RT,$*" > logs_s34/s34xf_${R}_$n.txt 2>&1; }
J=0
for v in "F0:xew=15" "F1:rfg=3.5" "F2:rfg=2" "F3:rfg=6" "F4:rfg=3.5,rfgn=1" "F5:rfg=6,rfgn=1" "F6:rfg=3.5,rfgdv=0.05" "F7:rfg=3.5,rfgmax=0.5"; do
  n=${v%%:*}; run $n ${v#*:} & J=$((J+1)); if [ $J -ge 8 ]; then wait -n; J=$((J-1)); fi
done; wait
