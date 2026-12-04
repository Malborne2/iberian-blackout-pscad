#!/bin/bash
# S31 sec 111: start the oos-90 test once fewer than 7 EMTDC solvers run (every 'run ended early at t = None' failure so far
# started while 7 were running: shrF x6, F3, F4, shrEo90 -> apparent cap of 7 concurrent runs). Log sweep_s110.log
cd "$(dirname "$0")/../.."; L=iberia_eq/pscad/sweep_s110.log
until [ "$(tasklist //FI "IMAGENAME eq v2.exe" | grep -c v2.exe)" -lt 7 ]; do sleep 30; done
echo "$(date +%T) slot free, starting shrEo90" >> $L
python iberia_eq/pscad/make_stagec.py --base v18g2 --pre-from v18 --cpus 7 --spec iberia_eq/pscad/stagec_v18g2_oos.txt >> $L 2>&1
