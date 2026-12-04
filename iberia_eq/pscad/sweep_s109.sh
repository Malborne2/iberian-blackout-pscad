#!/bin/bash
# S31 sec 109: stage-share sweep on the v18g2 base (fast cores 0-7). Log sweep_s109.log
cd "$(dirname "$0")/../.."; L=iberia_eq/pscad/sweep_s109.log
echo "$(date +%T) start" >> $L
python iberia_eq/pscad/make_stagec.py --base v18g2 --pre-from v18 --cpus 0,1,2,3,4,5,6,7 --spec iberia_eq/pscad/stagec_v18g2_shr.txt >> $L 2>&1
echo "$(date +%T) done" >> $L
