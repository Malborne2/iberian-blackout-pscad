#!/bin/bash
# S34c sec 77 (claude-main): excitation lever screen with fullnet_swing exc=1 on v36gu10c, window r 78.0-83.0 (the replay from r 78
# matches its record: Madrid min 367 vs 366 kV). Dump prefix dumps/s34xs_<group>; score with fns_fidelity.py dumps/s34xs_*.
cd "$(dirname "$0")"
export PSCAD_RUNS='C:\PSCAD_work\claude-main\v2_runs' PSCAD_WORK='C:\PSCAD_work\claude-main'
R=${1:-v36gu10c}; X0=${2:-78.0}
run() { g=$1; shift; FULLNET_DUMP=dumps/s34xs_${R}_$g python fullnet_swing.py $R --from $X0 --to 83.0 --quiet --var "$@" > logs_s34/s34xs_${R}_$g.txt 2>&1; }
run g1 "pssoff:exc=1,pssk.P=0" "pssl05:exc=1,pssl.P=0.05" "pssl02:exc=1,pssl.P=0.02" &
run g2 "pssb95:exc=1,pssb.P=0.95" "pssb90:exc=1,pssb.P=0.90" "kiq0:exc=1,kiq.T=0" &
run g3 "qfz95:exc=1,qfz.A=0.95" "pbqf:exc=1,pssb.P=0.95,qfz.A=0.95" "vrmax9:exc=1,vrmax.A=9" &
run g4 "ka2T:exc=1,ka.T=2" "ka5E:exc=1,ka.E=5" "ka3C:exc=1,ka.C=3" &
run g5 "pbqfE:exc=1,pssb.P=0.95,qfz.A=0.95,ka.E=5" "offE9:exc=1,pssk.P=0,ka.E=5,vrmax.A=9" "pbka:exc=1,pssb.P=0.95,ka.T=2" &
wait
