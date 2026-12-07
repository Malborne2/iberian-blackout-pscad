#!/bin/sh
# S32 sec 20 (claude-mac): twin runs for the Carmona bus calibration (em3.sh with the v18 settings).
# usage: sh tw_car.sh <tag> "<extra>"  (v18 pre-76 gains unless env overrides; cascade block = v18 stages)
cd "$(dirname "$0")"
export DES=${DES:-v6j_x16} G1=${G1:-0.003883} G6B=${G6B:-0.020288} KQ2=${KQ2:-0.010048} GRA=${GRA:-12.92} KRT=${KRT:-400} RAMP=${RAMP:-2.34}
export USET2="${USET2:-G6_SW_CCGT=Kdrp=1.269+G1_Almaraz_II=Kdrp=0.05}"
sh em3.sh $1 "${STAGES:-23.68:0.1092:2.947 28.50:0.2213:1.360 53.93:0.6695:0.219}" "--tend ${TEND:-92.5} --dt-quiet 0.002:1:55 --dg 456 --pv-dv 9 21 --drv-shape fig3-5 $2"
