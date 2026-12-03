#!/bin/bash
# S31 sec 108: unattended overnight batches (owner 2026-12-03: keep running, pick up in the morning).
# Batch 1: v17gc_s1fix (pre-split check) + 3 v19c variants; batch 2 after batch 1: 2 v19c + 2 v18g2 variants. Log overnight_s108.log
cd "$(dirname "$0")/../.."; L=iberia_eq/pscad/overnight_s108.log; M=iberia_eq/pscad/make_stagec.py
echo "$(date +%T) batch 1 start" >> $L
python $M --base v17g --pre-from v17 --cpus 6 --spec iberia_eq/pscad/stagec_v17g_s1fix.txt >> $L 2>&1 &
python $M --base v19c --cpus 16,17,18 --spec iberia_eq/pscad/stagec_v19c_s1a.txt >> $L 2>&1 &
wait; echo "$(date +%T) batch 1 done, batch 2 start" >> $L
python $M --base v19c --cpus 6,16 --spec iberia_eq/pscad/stagec_v19c_s1b.txt >> $L 2>&1 &
python $M --base v18g2 --pre-from v18 --cpus 17,18 --spec iberia_eq/pscad/stagec_v18g2_s1b.txt >> $L 2>&1 &
wait; echo "$(date +%T) batch 2 done" >> $L
