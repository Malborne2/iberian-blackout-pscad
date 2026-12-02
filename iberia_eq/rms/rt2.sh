#!/bin/sh
# S31 sec 75: real-time twin replay with explicit gains (G7=<gain> env overrides G7, sec 77). usage: sh rt2.sh <tag> <G1> <G6=G7> <others KQ> <kiq-rt factor> "<extra>"
R="--tw 1 --tend 96.5 --rly-dv R1_Granada=200 R9_Cadiz=26.6 --unnamed-scale 1.5 --split BAD-TS2:BAD:14:R3_Badajoz4b BAD-TS3:BAD:14:R7_BadajozTS3 --qhold-t 11.5 --rly-trel 0.15 --kiq-rt $5"
KQ=$4 OOS="--oos 120 --oos-bus MAD $(echo "$OOS2" | tr _ " ")" sh v8p.sh $1 "$R $6" "G1=$2,G6=$3,G7=${G7:-$3}"
