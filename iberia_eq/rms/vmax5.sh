#!/bin/sh
# S31 sec 75: pre-event voltage maximum study in the calibrated 5x twin (k 1.8), relays off. usage: [VMX="<extra rms_replay options, override B>"] sh vmax5.sh <tag> "<uset2 list>"
OFF="--rly-dv R1_Granada=200 R2_Badajoz4a=200 R3_Badajoz4b=200 R4_Badajoz5b1=200 R5_Segovia=200 R6_Sevilla=200 R7_BadajozTS3=200 R8_Caceres=200 R9_Cadiz=200 R10_Malaga=200 R11_Cuenca=200"
B="--ramp 500 --ramp-end 48 --dg 525 --dg-ramp 55 --e2scale 0 --load-beta 6.0 --kiq-rt 20 --kiq-rt-units G4_N_thermal,G5_N_hydro,G6_SW_CCGT,G7_E_CCGT --unnamed A1_WAN --unnamed-late --unnamed-group S --unnamed-scale 1.5 --split BAD-TS2:BAD:14:R3_Badajoz4b BAD-TS3:BAD:14:R7_BadajozTS3 --qhold-t 11.5 --rly-trel 0.15 --tend 28"
python twin_cascade_cal.py --run --jobs 1 --only --unit-kiq "G1=0.054,G6=0.36,G7=0.36" --extra="$B $OFF $VMX" ${2:+--uset2 $2} --case $1:0.036:1:200:0:300:0 > /dev/null 2>&1
