#!/bin/sh
# S31 sec 84: event 1 split. Forced driver --dg (event 1 + 2a/2b ramp) vs the voltage-dependent rooftop-PV band (--pv-dv) on the c5_g09_09 design.
# usage: sh ev1_sweep.sh <tag> <dg MW> <dv0> <dv1> ["<extra>"]
export GRA=${GRA:-13.2} DES=${DES:-v6j_x16} USET2=${USET2:-G6_SW_CCGT=Kdrp=1.5+G1_Almaraz_II=Kdrp=0.5}
sh em3.sh $1 "24.00:0.2292:2.460 31.09:0.0828:0.716 60.00:0.6880:0.349" "--nuc-uf 47.5:0.2:G2=47.896,G1=47.146,G3=47.146 --kiq-rt-ramp 4.00 --oos-delay 0.00 --dg $2 --pv-dv $3 $4 $5"
