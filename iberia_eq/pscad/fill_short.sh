#!/bin/bash
# 2026-12-31 (owner via paper): both v112 runs first, then short paused jobs while fewer than 6 solvers run (2 stay free for
# the paper's tuning runs). Every job must be able to end by 21:30. Run from iberia_eq/pscad in the background.
R=/c/PSCAD_work/claude-main/repo/iberia_eq/pscad; V=/c/PSCAD_work/claude-main/v2_runs; P=/c/PSCAD_work/solver_slots/PRIORITY
has() { grep -qs "solver slot taken\|health: t = " $V/$1/run.log; }
until has v112kgCvc; do sleep 15; done; sed -i 's/^v112kgCv$/v112kgCt/' $P; echo "$(date +%H:%M) voltage run has its solver"
until has v112kgCtc; do sleep 15; done; sed -i '/^v112kgCt$/d' $P; echo "$(date +%H:%M) clock run has its solver"
n=107
add() { # id, latest start HHMM, v112_run arguments
  until [ $(powershell.exe -NoProfile -Command "@(Get-CimInstance Win32_Process -Filter \"Name='v2.exe'\").Count" | tr -dc 0-9) -lt 6 ]; do sleep 60; done
  [ $(date +%H%M) -gt $2 ] && { echo "$(date +%H:%M) $1 not queued: too late"; return; }
  printf '%s\n' "# S36 sec 439: short paused job (2 solvers kept free)" "$1 | 1 | - | cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/v112_run.py $3 {cpu}" > n$n.txt
  python queue_check.py --add n$n.txt --name jobs_s36n$n && echo "$(date +%H:%M) queued $1 (jobs_s36n$n)"; rm -f n$n.txt; n=$((n+1)); sleep 600
}
add G112p2rF350b 1930 "g p2rF@350"
add G112p2rr250b 1930 "g p2r@250"
for s in 50 100; do
  until grep -qsE " end +G112p2rr$s exit" $R/jobs_s36n99.log; do sleep 60; done
  grep -qE " end +G112p2rr$s exit 0" $R/jobs_s36n99.log && add C0p2rr${s}b 1815 "c0 p2r@$s"
done
echo "$(date +%H:%M) short jobs all handled"
