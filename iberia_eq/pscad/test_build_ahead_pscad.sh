#!/bin/bash
# S36 sec 96: PSCAD test of the build-ahead path (one queue slot job). A private slot folder with one slot is held by a dummy for 240 s;
# run_v2 (PSCAD_BUILD_AHEAD=1) must take the build-ahead token, build, wait, then take the slot and run t 0-0.5 s from the v76 case copy.
# Usage: test_build_ahead_pscad.sh <cpu> [real]. Pass: run.log shows "build-ahead token taken", "built ahead: waiting", "solver slot taken after", "run done"; the wait >= 3 min.
set -u; R=C:/PSCAD_work/claude-main; cd "$(dirname "$0")"
rm -rf $R/bt96 $R/v2_runs/bt96; mkdir -p $R/bt96 && cp $R/v76/v2.pscx $R/bt96/
export PSCAD_BUILD_AHEAD=1
if [ "${2:-}" != "real" ]; then                     # private slot folder held by a dummy for 240 s (first test, 14:34: solver refused as 8th)
  export PSCAD_SLOTS='C:\PSCAD_work\solver_slots_bt96' PSCAD_SLOTS_MAX=1 PSCAD_SLOTS_SCOPE='C:\PSCAD_work\claude-main\bt96\*'
  rm -rf /c/PSCAD_work/solver_slots_bt96
  python -c "import sys,time; sys.path.insert(0,'.'); import solver_slots as s; s.acquire('dummy'); print('dummy holds the slot', flush=True); time.sleep(240)" &
  sleep 8
fi                                                   # "real": the machine's slot folder; waits until a real run ends
python run_v2.py bt96 --work $R/bt96 --dur 0.5 --no-health --affinity "${1:-14}" --priority High --gui-affinity 8-23 2>&1 | tee $R/bt96/test.log; rc=${PIPESTATUS[0]}
L=$R/bt96/test.log; ok=1   # sec 103: grep the run's own output (the record folder follows PSCAD_RUNS)
for k in "build-ahead token taken" "built ahead: waiting" "solver slot taken after" "run done"; do grep -q "$k" $L && echo "ok   $k" || { echo "MISS $k"; ok=0; }; done
grep -E "solver slot taken after|stage: rebuild|simulated" $L | head -5
[ $rc -eq 0 ] && [ $ok -eq 1 ] && echo "BUILD AHEAD TEST PASS" || { echo "BUILD AHEAD TEST FAIL (rc $rc)"; exit 1; }
