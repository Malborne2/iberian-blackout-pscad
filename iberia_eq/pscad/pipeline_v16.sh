#!/bin/sh
# S31 sec 85-86: pipeline around v16. When v16's stage B1 starts: live watcher in drift mode (twin e1a_full; offset over
# the stage's first 2 s removed, sec 86) with kill; the same for B2 (v16b) when it starts.
# The Kiq-calibration brackets of sec 85 are dropped: v15e's PSCAD - twin difference was an offset (+1.5-2 kV at r 0)
# plus oscillation, no drift (twin_diff.py, sec 86).
# usage: sh iberia_eq/pscad/pipeline_v16.sh   (background)
cd "$(dirname "$0")"
until grep -q "launched v16b1" build_v16.log 2>/dev/null; do sleep 30; done
python event_watch.py --work 'C:\PSCAD_work\v16' --tag v16b1 --twin e1a_full --kill --drift --vtol 3 --ttol 0.75 --dt 300
until grep -q "launched v16b " build_v16.log 2>/dev/null || grep -q "launched v16b (" build_v16.log 2>/dev/null; do sleep 30; done
python event_watch.py --work 'C:\PSCAD_work\v16' --tag v16b --twin e1a_full --kill --drift --vtol 3 --ttol 0.75 --dt 300
