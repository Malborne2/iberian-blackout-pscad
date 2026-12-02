#!/bin/sh
# S31 sec 63: v8 in the form the PSCAD build can carry (twin prediction for the PSCAD v8 run).
# 525 MW (317 + 208, events 1 + 2a/2b) as one ramp 12:32:00-55, no E2 steps; Table 3-1 unnamed + late losses pro rata on
# RES group S (RF_S); BRKFR forced at 81.535 unless OOS="--oos 120 --oos-bus MAD"; Granada forced (Tforce).
# usage: [USET2="E2_SW_embedded_SCE=KA=10+G1_Almaraz_II=Kdrp=0.7" (+ separates settings)] sh v8p.sh <tag> "<extra>" [unit-kiq]     KD=<Kdrp, default 1> KQ=<Kiq of the other units> (default 0.020; S31 sec 73 calibration k x 0.020)
K=${3:-G1=0.043,G6=0.2,G7=0.2}
B="--ramp 500 --ramp-end 48 --dg 525 --dg-ramp 55 --e2scale 0 --load-beta 6.0 --kiq-rt 20 --kiq-rt-units G4_N_thermal,G5_N_hydro,G6_SW_CCGT,G7_E_CCGT --unnamed A1_WAN --unnamed-late --unnamed-group S --rly-bus R5_Segovia=MAD R11_Cuenca=SCE $OOS"
python twin_cascade_cal.py --run --jobs 1 --only --design ${DES:-v6j} ${NF3:+--no-force3} --unit-kiq $K ${USET2:+--uset2 $(echo "$USET2" | tr + " ")} --extra="$B $2" --case $1:${KQ:-0.020}:${KD:-1}:200:0:300:0 > /dev/null 2>&1
echo "$1: $(grep -E 'relay R|out-of-step' sweep/cal_$1.log | sed -E 's/.*r +([0-9.]+) s\): (relay )?(R[0-9]+_[A-Za-z]+|out-of-step).*/\1 \3/' | tr '\n' ';')"
