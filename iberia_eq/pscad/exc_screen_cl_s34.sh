#!/bin/bash
# S34c sec 87 (claude-main): dip-fix screen with closed-loop named relays + zone aggregates (relay=1, rfix=1, rfixtol 0.3, aggcl=1)
# from r 76.1 on v36gu10c; RELAY_BASE = its plain replay over the same window. Dumps dumps/s34xc_<run>_<g>_*.npz.
cd "$(dirname "$0")"
export PSCAD_RUNS='C:\PSCAD_work\claude-main\v2_runs' PSCAD_WORK='C:\PSCAD_work\claude-main'
R=${1:-v36gu10c}; export RELAY_BASE=${2:-dumps/s34x4_pss0_base.npz}
CL="relay=1,rfix=1,rfixtol=0.3,aggcl=1"
run() { g=$1; shift; FULLNET_DUMP=dumps/s34xc_${R}_$g python fullnet_swing.py $R --from 76.1 --to 83.0 --quiet --var "$@" > logs_s34/s34xc_${R}_$g.txt 2>&1; }
run g1 "cl:$CL" "w2a:exc=1,pssw2.P=1.0,$CL" &
run g2 "w2b:exc=1,pssw2.P=2.0,$CL" "w1:exc=1,pssw.P=1.0,$CL" &
run g3 "lo02:exc=1,psslo.P=0.02,$CL" "lo0:exc=1,psslo.P=0.0,$CL" &
run g4 "rres0:rres=0,$CL" "vf03:pa=0.8,vfmin=0.3,$CL" &
run g5 "emof:emof=50.2,$CL" "w2rr:exc=1,pssw2.P=1.0,rres=0,$CL" &
wait
