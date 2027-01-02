#!/bin/bash
# Dry build of one stage A, K, G and C (own and Part II) with every folder on the delete list hidden (claude-main 2027-01-02).
# Runs a copy of the code in claude-main/drycheck; no PSCAD, no run. usage: bash cleanup_dry.sh   (after cleanup_list.py)
W=/c/PSCAD_work/claude-main; SRC=$W/w36; D=$W/drycheck; C=$D/code/iberia_eq/pscad
rm -rf $D; mkdir -p $D/root $D/root_a $D/code
(cd $SRC && tar --exclude=figs --exclude='*.npz' --exclude='run_v2_*.out' -cf - iberia_eq data) | (cd $D/code && tar -xf -)
cp $SRC/iberia_eq/pscad/build_v6j.out $C/ ; cp $SRC/iberia_eq/pscad/build_v49.log $C/ 2>/dev/null
sed -i 's|PSCAD_RUNROOT=W)$|PSCAD_RUNROOT=os.environ["DRY_ROOT"])|' $C/night_common.py
(cd $D/code && git init -q && git add iberia_eq/pscad/mitigation/predictions && git -c user.name=dry -c user.email=dry@localhost commit -qm dry) 2>/dev/null   # measure_gate wants committed predictions
grep -q DRY_ROOT $C/night_common.py || { echo "night_common not patched"; exit 1; }
L=$SRC/logs_s36/cleanup_delete.tsv
for b in v112 v112rk v112ge2 v112p2r_75ge v112p2REF0ctl v52 v68k v68gw4 v68gw4S1Y6k3e; do
  cut -f2 $L | grep -qixF "C:\\PSCAD_work\\claude-main\\$b" && { echo "base $b is ON THE DELETE LIST"; exit 1; }
  mkdir -p $D/root/$b; (cd $W/$b && tar --exclude='*.out' --exclude='*.psout' -cf - .) | (cd $D/root/$b && tar -xf -); done
export PYTHONPATH="C:/PSCAD_work/claude-main/w36/iberia_eq/pscad/cleanup_hook" CLEANUP_LIST="C:/PSCAD_work/claude-main/w36/logs_s36/cleanup_delete.tsv"
export PSCAD_RUNS=C:/PSCAD_work/claude-main/v2_runs PSCAD_WORK=C:/PSCAD_work/claude-main PYTHONDONTWRITEBYTECODE=1 STAGE_CHECK_ONLY=1
step() { n=$1; root=$2; shift 2; export PSCAD_RUNROOT=C:/PSCAD_work/claude-main/drycheck/$root DRY_ROOT=C:/PSCAD_work/claude-main/drycheck/$root CLEANUP_TRACE=C:/PSCAD_work/claude-main/drycheck/trace_$n.tsv
  (cd $C && timeout 500 python "$@" > $D/$n.log 2>&1); echo "== $n: exit $?"; tail -n 3 $D/$n.log | cut -c1-220; }
step K root r_run.py fa2 0
step G root bk_run.py 0
step C root bkc_run.py 0
step C2 root v112_run.py c0 p2r@75 0
A=$(grep -h "^A112 " $W/repo/iberia_eq/pscad/queue.d/jobs_s36n41.txt | head -1 | sed 's/.*build_rt.py //; s/{cpu}/0/')
export PSCAD_RUNROOT=C:/PSCAD_work/claude-main/drycheck/root_a DRY_ROOT=C:/PSCAD_work/claude-main/drycheck/root_a CLEANUP_TRACE=C:/PSCAD_work/claude-main/drycheck/trace_A.tsv
echo "cd /c/PSCAD_work/claude-main/drycheck/code/iberia_eq/pscad && timeout 500 python build_rt.py $A --generate-only" > $D/a.sh; bash $D/a.sh > $D/A.log 2>&1; echo "== A: exit $?"; tail -n 3 $D/A.log | cut -c1-220; tail -n 2 $C/build_v112.log | cut -c1-220
echo "== folders touched"; cat $D/trace_*.tsv | cut -f1,2 | sort -u
