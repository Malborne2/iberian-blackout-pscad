# Validation suite of fullnet_swing.py model settings (RUNLOG S34 sec 2, agent claude-main). Run from the repository root:
#   bash iberia_eq/pscad/fns_validate.sh "<settings>" <tag>      e.g.  bash iberia_eq/pscad/fns_validate.sh "resp=1,rescap=2,xd=0.25" x25
# settings "" = the old default (xd 0.6, RES constant current). Each case: base replay of a PSCAD record plus lever predictions
# whose PSCAD outcome is known (S31 sec 120, S33 sec 31). Output: dumps/val_<tag>.txt (criterion lines) and fns_score.py tables.
S="$1"; T="$2"; P=iberia_eq/pscad; D=$P/dumps; mkdir -p $D; O=$D/val_$T.txt; : > $O
c() { [ -n "$S" ] && echo "$1:$S${2:+,$2}" || echo "$1:${2:-xd=0.6}"; }
run() {   # run work vars...
  local run=$1 work=$2; shift 2
  echo "== $run" >> $O
  FULLNET_DUMP=$D/val_${T}_$run python $P/fullnet_swing.py $run --work "$work" --from 79.6 --to 81.4 --quiet --var "$@" 2>/dev/null \
    | grep -E "^[a-zA-Z0-9]+ +: G2" | cut -c1-190 >> $O
}
# v18 cases (C:\PSCAD_work\v2_runs, default root): r1a slips; r1a + turbine off at r 80.3 in step (PSCAD tv803c), at 80.5 one slip
# (tv805c); np (G3 PSS off) slips; np + turbine off at 80.4 in step (npt4c)
PSCAD_RUNS='C:\PSCAD_work\v2_runs' PSCAD_WORK='C:\PSCAD_work' run v18g2c_r1ac 'C:\PSCAD_work\v18g2c_r1a' "$(c m)" "$(c t803 tvc=80.3)" "$(c t805 tvc=80.5)"
PSCAD_RUNS='C:\PSCAD_work\v2_runs' PSCAD_WORK='C:\PSCAD_work' run v18g2c_npc 'C:\PSCAD_work\v18g2c_np' "$(c m)" "$(c t804 tvc=80.4)"
PSCAD_RUNS='C:\PSCAD_work\v2_runs' PSCAD_WORK='C:\PSCAD_work' run v18g2c_tv803c 'C:\PSCAD_work\v18g2c_tv803' "$(c m)"
# v26 cases (claude-main root): c4t in step with a CE slip at r 81.11 (record, CE - G1 +180 deg); c4s in step; r6 in step
for r in v26c4tc v26c4sc v26r6c; do
  w=${r%c}; PSCAD_RUNS='C:\PSCAD_work\claude-main\v2_runs' PSCAD_WORK='C:\PSCAD_work\claude-main' run $r "C:\\PSCAD_work\\claude-main\\$w" "$(c m)"
done
cat $O
for r in v18g2c_r1ac v18g2c_npc v18g2c_tv803c v26c4tc v26c4sc v26r6c; do echo "-- $r"; python $P/fns_score.py $D/val_${T}_$r --win 79.6 80.5 80.5 81.4; done
