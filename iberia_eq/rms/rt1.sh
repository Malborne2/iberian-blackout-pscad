#!/bin/sh
# S31 sec 75: real-time replay (tw 1, t0 12) of the calibrated v10 design in the twin. Gains tuned under the 5x map
# rescaled (REPLAY_TIMING_PARAMS.md sec 4): Q-hold Kiq before r 76 / 5; after r 76 the same absolute values as v10
# (x100 on the new base for G4-G7). usage: sh rt1.sh <tag> <G1 Kiq> "<extra>"   (KQ = others' Kiq, default 0.0072)
R="--tw 1 --tend 96.5 --rly-dv R1_Granada=200 R9_Cadiz=26.6 --unnamed-scale 1.5 --split BAD-TS2:BAD:14:R3_Badajoz4b BAD-TS3:BAD:14:R7_BadajozTS3 --qhold-t 11.5 --rly-trel 0.15 --kiq-rt 100"
KQ=${KQ:-0.0072} OOS="--oos 120 --oos-bus MAD $OOS2" sh v8p.sh $1 "$R $3" "G1=$2,G6=0.072,G7=0.072"
