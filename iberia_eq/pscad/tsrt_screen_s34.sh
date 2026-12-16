#!/bin/bash
# S34c sec 104 (claude-main): TS-strength variants with the named relays at the Table 3-3 report times (what approach B's refit
# gives after a rebuild), aggregates closed loop, rpre=1, on v38gk3ec.
cd "$(dirname "$0")"
R=v38gk3ec
BASE="catls=0.25,ptdg=1073,ccl=165,xew=15"
CL="exc=1,relay=1,rfix=1,rfixtol=0.3,aggcl=1,cl=1,rpre=1"
RT="rt.R2_Badajoz4a=76.443,rt.R3_Badajoz4b=76.82,rt.R4_Badajoz5b1=77.52,rt.R6_Sevilla=77.78,rt.R5_Segovia=77.94,rt.R7_BadajozTS3=78.36,rt.R8_Caceres=78.41,rt.R9_Cadiz=78.68,rt.R10_Malaga=78.846,rt.R11_Cuenca=78.951"
export EXC_REF_DROP="lx.BAD-BADTS,lx.WAN-WANTS,lx.GRA-GRA-TS,lx.GRA-TS-SE,lx.BAD-CAC,lx.BAD-WAN,lx.BAD-PT-S,lx.SCE-WAN,lx.CAC-SCE" EXC_REF_SET="xew=15"
S5="lx.BAD-BADTS=0.5,lx.WAN-WANTS=0.5,lx.GRA-GRA-TS=0.5,lx.GRA-TS-SE=0.5"
run() { n=$1; shift; FULLNET_DUMP=dumps/s34xr_${R}_$n python fullnet_swing.py $R --from 76.1 --to 83.0 --quiet --var "$n:$BASE,$CL,$RT,$*" > logs_s34/s34xr_${R}_$n.txt 2>&1; }
J=0
for v in "R0:xew=15" "T1:lx.BAD-BADTS=0.5" "T3:lx.BAD-CAC=0.5,lx.BAD-WAN=0.5,lx.BAD-PT-S=0.5" \
         "T4:lx.BAD-BADTS=0.5,lx.BAD-CAC=0.5,lx.BAD-WAN=0.5,lx.BAD-PT-S=0.5" "T5:$S5" \
         "T6:$S5,lx.BAD-CAC=0.7,lx.BAD-WAN=0.7,lx.BAD-PT-S=0.7,lx.SCE-WAN=0.7,lx.CAC-SCE=0.7" \
         "T5a:lx.BAD-BADTS=0.3,lx.WAN-WANTS=0.3,lx.GRA-GRA-TS=0.3,lx.GRA-TS-SE=0.3" \
         "T5b:lx.BAD-BADTS=0.7,lx.WAN-WANTS=0.7,lx.GRA-GRA-TS=0.7,lx.GRA-TS-SE=0.7"; do
  n=${v%%:*}; run $n ${v#*:} & J=$((J+1)); if [ $J -ge 8 ]; then wait -n; J=$((J-1)); fi
done; wait
