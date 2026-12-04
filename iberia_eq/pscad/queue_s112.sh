#!/bin/bash
# S31 sec 112: start the short Catalonia tests (r 80-82.5) once the e3c r 80 snapshot exists and fewer than 7 solvers run.
cd "$(dirname "$0")/../.."; L=iberia_eq/pscad/sweep_s112.log
until [ -f /c/PSCAD_work/v2_runs/v18g2c_e3cc1/v18g2c_e3cc1.snp ] && grep -q "c1 done" iberia_eq/pscad/build_v18g2c_e3c.log 2>/dev/null; do sleep 30; done
until [ "$(tasklist //FI "IMAGENAME eq v2.exe" | grep -c v2.exe)" -le 1 ]; do sleep 30; done
echo "$(date +%T) snapshot ready, starting k0-k5" >> $L
python iberia_eq/pscad/make_stagec.py --base v18g2 --pre-from v18 --from c2 --snapbase v18g2c_e3c --cpus 1,2,3,4,5,6 --spec iberia_eq/pscad/stagec_v18g2_cat2.txt >> $L 2>&1
echo "$(date +%T) k batch done" >> $L
