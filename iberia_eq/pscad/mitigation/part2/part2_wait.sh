#!/usr/bin/env bash
# One-shot waiter for the agent that watches the campaign: silent until something needs it, then prints the WAKE lines and the
# status table and exits. Run it in the background, act on what it prints, start it again. Nothing else needs polling.
cd "$(dirname "$0")" || exit 1
touch events.log .read; n0=$(cat .read); n0=${n0:-0}
while :; do
  hit=$(tail -n +$((n0 + 1)) events.log | grep " WAKE ")
  qc=$(python ../../queue_check.py) || { sleep 60; qc=$(python ../../queue_check.py) || { echo "$qc"; echo "$(date '+%m-%d %H:%M') WAKE queue job file unreadable (see QUEUE ALERT lines)" >> events.log; hit=$(tail -n +$((n0 + 1)) events.log | grep " WAKE "); }; }
  [ -n "$hit" ] && sleep 60 && break                               # events that come together are reported together
  [ -e state.json ] && [ $(($(date +%s) - $(stat -c %Y state.json))) -gt 900 ] && [ ! -e STOP ] && { echo "DRIVER DOWN: state.json is older than 15 min"; exit 0; }
  sleep 30
done
n1=$(wc -l < events.log); tail -n +$((n0 + 1)) events.log | head -n $((n1 - n0)) | grep " WAKE "; echo "$n1" > .read; echo; cat STATUS.md
