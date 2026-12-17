#!/usr/bin/env bash
# One-shot waiter for the agent (RUNLOG S34 sec 132/133/142): exits with the first new queue / guard event line, or
# "DAEMON DOWN: <name>" when queue_runner / run_guard / affinity_guard is missing. Each log is tracked on its own (sec 142 fix:
# the first version read the tail of the concatenated logs and missed new queue lines). Restart it after each event.
# usage: bash iberia_eq/pscad/wait_event.sh   (run in background)
cd "$(dirname "$0")"
P="DEVIATES|end +[^ ]+ exit [0-9]+|retry |queue finished|RUN FAILED|stopped unexpectedly|Traceback"
F=(logs_s34/queue_watch.log run_guard.log)
declare -A N0; for f in "${F[@]}"; do N0[$f]=$(wc -l < "$f" 2>/dev/null || echo 0); done
k=0
while sleep 30; do
  k=$((k + 1))
  for f in "${F[@]}"; do
    n=$(wc -l < "$f" 2>/dev/null || echo 0)
    if [ "$n" -gt "${N0[$f]}" ]; then
      hit=$(tail -n $((n - N0[$f])) "$f" | grep -E "$P")
      [ -n "$hit" ] && { echo "$hit"; exit 0; }
      N0[$f]=$n
    fi
  done
  if [ $((k % 2)) -eq 0 ]; then
    up=$(powershell -NoProfile -c "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \$_.CommandLine }" 2>/dev/null)
    for d in queue_runner run_guard affinity_guard; do
      echo "$up" | grep -q "$d.py" || { echo "DAEMON DOWN: $d"; exit 0; }
    done
  fi
done
