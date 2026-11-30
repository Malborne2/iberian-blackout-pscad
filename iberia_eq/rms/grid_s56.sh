#!/bin/sh
# S31 sec 56: grid over per-unit Q-hold of the southern units and the load Q exponent (forced Table 3-1 sequence, relays off).
# usage: sh iberia_eq/rms/grid_s56.sh      (log grid_s56.txt; score with fit_score.py g_*)
OFF="--rly-dv R1_Granada=200 R2_Badajoz4a=200 R3_Badajoz4b=200 R4_Badajoz5b1=200 R5_Segovia=200 R6_Sevilla=200 R7_BadajozTS3=200 R8_Caceres=200 R9_Cadiz=200 R10_Malaga=200 R11_Cuenca=200"
F="--report-times --unnamed A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A7b_SE_R12 --dg-ramp 55 --e2-ramp 4 --kiq-rt 20 --kiq-rt-units G6_SW_CCGT,G7_E_CCGT $OFF"
n=0
for be in 4.1 6.0; do for g1 in 0.02 0.05 0.2; do for g6 in 0.05 0.2; do for g7 in 0.05 0.2; do
  tag="g_b${be}_1-${g1}_6-${g6}_7-${g7}"
  [ -f sweep/cal_$tag.npz ] && continue
  python twin_cascade_cal.py --run --jobs 1 --only --unit-kiq "G1=$g1,G6=$g6,G7=$g7" --extra="$F --load-beta $be" --case $tag:0.020:1:200:0:300:0 > /dev/null 2>&1 &
  n=$((n+1)); if [ $((n % 6)) -eq 0 ]; then wait; fi
done; done; done; done; wait
python fit_score.py $(ls sweep | grep '^cal_g_b.*npz' | sed 's/^cal_//; s/.npz$//') | sort -t'e' -k2 > grid_s56.txt
