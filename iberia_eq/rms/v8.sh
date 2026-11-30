#!/bin/sh
# S31 sec 59: fully emergent v7e-type run (no forced named trips; Granada --force3 only unless relay given). usage: sh v8.sh <tag> "<extra>" [unit-kiq]
K=${3:-G1=0.05,G6=0.2,G7=0.2}
B="--dg-ramp 55 --e2-ramp 4 --load-beta 6.0 --kiq-rt 20 --kiq-rt-units G4_N_thermal,G5_N_hydro,G6_SW_CCGT,G7_E_CCGT --unnamed A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A7b_SE_R12 --unnamed-late --rly-bus R5_Segovia=MAD R11_Cuenca=SCE --oos 120 --oos-bus MAD"
python twin_cascade_cal.py --run --jobs 1 --only --design ${DES:-v6j} ${NF3:+--no-force3} --unit-kiq $K --extra="$B $2" --case $1:0.020:1:200:0:300:0 > /dev/null 2>&1
echo "$1: $(grep -E 'relay R|out-of-step' sweep/cal_$1.log | sed -E 's/.*r +([0-9.]+) s\): (relay )?(R[0-9]+_[A-Za-z]+|out-of-step).*/\1 \3/' | tr '\n' ';')"
