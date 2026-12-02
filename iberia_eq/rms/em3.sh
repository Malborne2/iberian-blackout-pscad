#!/bin/sh
# S31 sec 80: k6_g with the zone aggregates as the 3 OV stages the PSCAD RES_Plant carries (Vt1-3, Tt1-3, Share1-3).
# usage: sh em3.sh <tag> "<dV1:share1:Tt1> <dV2:share2:Tt2> <dV3:share3:Tt3>" "<extra>"     (k6_g settings otherwise)
Z=A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A6_CYL,A7_VAL,A7b_SE_R12,A8_PTS,A9_ARA
ABS="--rly-abs R2_Badajoz4a=434.9 R3_Badajoz4b=438.6 R4_Badajoz5b1=442.9 R7_BadajozTS3=447.6 R6_Sevilla=436.5 R9_Cadiz=438.9 R8_Caceres=443.4 R5_Segovia=423.3 R10_Malaga=445.1 R11_Cuenca=441.3 --rly-bus R5_Segovia=CYL R11_Cuenca=VAL"
S=""; for st in $2; do S="$S $Z:$st"; done
X="$ABS --unnamed-scale 0 --agg$S --nuc-uf ${NUC:-47.5:0.2} --hvdc-uv CAT:200:0.1 --rly-dv R1_Granada=${GRA:-13.3} R9_Cadiz=26.6 --uel=${UEL:--0.45:2} --kiq-rt-ramp ${RAMP:-2.5} $3"
export NF3=1 USET2="${USET2:-G6_SW_CCGT=Kdrp=1.5}"
sh rt2.sh $1 ${G1:-0.0032} ${G6B:-0.0216} ${KQ2:-0.00216} ${KRT:-800} "$X"
