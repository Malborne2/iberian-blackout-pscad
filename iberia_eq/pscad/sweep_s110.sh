#!/bin/bash
# S31 sec 110: stage-3 batch on the shrE point (cores 0-5) + shrE on the pre-split v17g base (core 6). Log sweep_s110.log
cd "$(dirname "$0")/../.."; L=iberia_eq/pscad/sweep_s110.log; M=iberia_eq/pscad/make_stagec.py
echo "$(date +%T) start" >> $L
python $M --base v18g2 --pre-from v18 --cpus 0,1,2,3,4,5 --spec iberia_eq/pscad/stagec_v18g2_e3.txt >> $L 2>&1 &
sleep 60; python $M --base v17g --pre-from v17 --cpus 6 --spec iberia_eq/pscad/stagec_v17g_shrE.txt >> $L 2>&1 &
wait; echo "$(date +%T) batch done" >> $L
