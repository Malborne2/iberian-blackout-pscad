#!/usr/bin/env bash
# Start the Part II campaign and keep it running (restarts the driver if it crashes; state is on disk). At most one copy.
#   nohup bash iberia_eq/pscad/mitigation/part2/part2_start.sh > /dev/null 2>&1 &
# Stop: touch iberia_eq/pscad/mitigation/part2/STOP  (runs in progress finish; no new ones start). Remove STOP to start again.
H="$(cd "$(dirname "$0")" && pwd)"; cd "$H/../../../.." || exit 1
R=${PART2_MAIN:-C:/PSCAD_work/claude-main}                       # the agent folder whose queue, runs and guards are used
W=${R//\//\\}
export PSCAD_RUNROOT="$W" PSCAD_RUNS="$W\\v2_runs" PSCAD_WORK="$W" PYTHONIOENCODING=utf-8
export PSCAD_QUEUE="${PSCAD_QUEUE:-$R/repo/iberia_eq/pscad/queue.d}" PART2_DAEMONS="${PART2_DAEMONS:-$R/repo/iberia_eq/pscad/start_queue_watch.sh}"
[ -d "$PSCAD_QUEUE" ] || { echo "no queue folder $PSCAD_QUEUE"; exit 1; }
if [ "$1" = "--dry" ]; then exec python iberia_eq/pscad/mitigation/part2/part2_campaign.py --dry; fi
mkdir "$H/.lock" 2>/dev/null || { p=$(cat "$H/.lock/pid" 2>/dev/null); [ -n "$p" ] && kill -0 "$p" 2>/dev/null && { echo "already running (pid $p)"; exit 0; }; }
echo $$ > "$H/.lock/pid"; trap 'rm -rf "$H/.lock"' EXIT
n=0
while [ ! -e "$H/STOP" ]; do
  t=$SECONDS; python -u iberia_eq/pscad/mitigation/part2/part2_campaign.py >> "$H/driver.log" 2>&1 & p=$!
  while kill -0 $p 2>/dev/null; do [ -e "$H/STOP" ] && kill $p; sleep 5; done
  [ -e "$H/STOP" ] && break
  [ $((SECONDS - t)) -lt 300 ] && n=$((n + 1)) || n=0
  echo "$(date '+%m-%d %H:%M') $([ $n -ge 3 ] && echo WAKE || echo info) driver stopped, restarted ($n): $(tail -1 "$H/driver.log" | cut -c1-200)" >> "$H/events.log"
  sleep $((n >= 3 ? 600 : 20))
done
