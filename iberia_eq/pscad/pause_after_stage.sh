#!/bin/bash
# Pause a make_stagec chain right after one stage's outputs are saved (RUNLOG S34b sec 49, agent claude-main).
# usage: bash iberia_eq/pscad/pause_after_stage.sh <stage run name> <chain top PID> [<stage run name> <PID> ...]
# Waits until run_v2_<run>.out says "outputs copied" (snapshot + record in v2_runs\<run>), then kills the chain's process tree by PID
# (taskkill /T /F), before the next stage builds. The stage's own solver has already ended at that point.
RUNLOG_DIR="$(cd "$(dirname "$0")" && pwd)"
declare -A PIDS; for ((i=1; i<$#; i+=2)); do n=${!i}; j=$((i+1)); PIDS[$n]=${!j}; done
while [ ${#PIDS[@]} -gt 0 ]; do
  for n in "${!PIDS[@]}"; do
    if grep -q "outputs copied" "$RUNLOG_DIR/run_v2_$n.out" 2>/dev/null; then
      taskkill //T //F //PID ${PIDS[$n]} > /dev/null 2>&1
      echo "$(date +%H:%M:%S) $n saved ($(ls C:/PSCAD_work/claude-main/v2_runs/$n/*.snp 2>/dev/null)); chain PID ${PIDS[$n]} stopped"
      unset PIDS[$n]
    fi
  done
  sleep 5
done
echo "$(date +%H:%M:%S) all paused"
