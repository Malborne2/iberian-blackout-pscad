#!/bin/sh
# S31 sec 58: run a v7 variant in the 4a-forced emergent mode. usage: sh v7.sh <tag> "<extra rms_replay options>" [unit-kiq]
K=${3:-G1=0.05,G6=0.2,G7=0.2}
B="--dg-ramp 55 --e2-ramp 4 --load-beta 6.0 --kiq-rt 20 --unnamed A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A7b_SE_R12 --report-times --rt-only R2_Badajoz4a --rly-dv R1_Granada=200 R2_Badajoz4a=200"
python twin_cascade_cal.py --run --jobs 1 --only --design ${DES:-v6j} --unit-kiq $K --extra="$B $2" --case $1:0.020:1:200:0:300:0 > /dev/null 2>&1
echo "$1: $(grep -E 'relay R' sweep/cal_$1.log | sed -E 's/.*r +([0-9.]+) s\): relay (R[0-9]+_[A-Za-z]+).*/\1 \2/' | tr '\n' ';')"
