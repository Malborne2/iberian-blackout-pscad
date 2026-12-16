#!/bin/bash
# Token-saving wait (RUNLOG S34c sec 106, claude-main): block until every given queue log says "queue finished", then print ONE
# summary line per log (jobs ended ok / failed). Run with run_in_background; it notifies once. usage: wait_queue.sh <log> [<log>...]
cd "$(dirname "$0")/../.."
alldone(){ for l in "$@"; do grep -qE "exit [1-9]" "$l" 2>/dev/null && return 0; done; for l in "$@"; do grep -q "queue finished" "$l" 2>/dev/null || return 1; done; }   # returns at the FIRST failure too
until alldone "$@"; do sleep 30; done
for l in "$@"; do echo "$(basename "$l"): ok $(grep -c 'exit 0' "$l"), failed $(grep -cE 'exit [1-9]' "$l") [$(grep -E 'exit [1-9]' "$l" | awk '{print $3}' | tr '\n' ' ')]"; done
