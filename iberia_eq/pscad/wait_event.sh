#!/usr/bin/env bash
# One-shot waiter for the agent (RUNLOG S34 sec 132): exits with the first new queue/guard event line, so a background task
# notifies the agent with no 30-min monitor expiry. The agent restarts it after each event.
# usage: bash iberia_eq/pscad/wait_event.sh   (run in background)
cd "$(dirname "$0")"
P="DEVIATES|end +[^ ]+ exit [0-9]+|retry |queue finished|RUN FAILED|stopped unexpectedly|Traceback"
F="logs_s34/queue_watch.log run_guard.log"
n0=$(cat $F 2>/dev/null | wc -l)
k=0
while sleep 30; do
  k=$((k + 1))
  if [ $((k % 2)) -eq 0 ]; then   # daemon liveness (sec 133): a dead guard must wake the agent, not stay silent
    up=$(powershell -NoProfile -c "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \$_.CommandLine }" 2>/dev/null)
    for d in queue_runner run_guard affinity_guard; do
      echo "$up" | grep -q "$d.py" || { echo "DAEMON DOWN: $d"; exit 0; }
    done
  fi
  n=$(cat $F 2>/dev/null | wc -l)
  if [ "$n" -gt "$n0" ]; then
    hit=$(cat $F 2>/dev/null | tail -n $((n - n0)) | grep -E "$P")
    [ -n "$hit" ] && { echo "$hit"; exit 0; }
    n0=$n
  fi
done
