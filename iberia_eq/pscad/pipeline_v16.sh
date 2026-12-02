#!/bin/sh
# S31 sec 85: pipeline around v16. When v16's stage A snapshot exists: two B1-through brackets of the twin -> PSCAD Kiq
# calibration (1.5 and 2.2; v16 uses 1.8) on the free fast cores, and live watchers (twin e1a_full, kill on divergence)
# on v16 and both brackets. usage: sh iberia_eq/pscad/pipeline_v16.sh   (from the repository root; background)
cd "$(dirname "$0")"
until [ -f "/c/PSCAD_work/v2_runs/v16a/v16a.snp" ] && grep -q "launched v16b1" build_v16.log 2>/dev/null && [ $(tasklist | grep -ci "pscad.exe") -le 6 ]; do sleep 30; done   # AGENTS.md: <= 8 PSCAD runs
E="--g1 0.003314 --g6b 0.019717 --kq2 0.006 --kd6 1.474 --kd1 0.2 --gra 13.14"
python twin_to_bvariant.py --base v16 --name v16k15 --cpu 2 --cal 1.5 $E
python twin_to_bvariant.py --base v16 --name v16k22 --cpu 6 --cal 2.2 $E
python event_watch.py --work 'C:\PSCAD_work\v16' --tag v16b1 --twin e1a_full --kill --vtol 3 --ttol 0.75 --dt 300 &
until grep -q "launched v16k15b1" build_v16k15.log 2>/dev/null && grep -q "launched v16k22b1" build_v16k22.log 2>/dev/null; do sleep 30; done
python event_watch.py --work 'C:\PSCAD_work\v16k15' --tag v16k15b1 --twin e1a_full --kill --vtol 3 --ttol 0.75 --dt 300 &
python event_watch.py --work 'C:\PSCAD_work\v16k22' --tag v16k22b1 --twin e1a_full --kill --vtol 3 --ttol 0.75 --dt 300 &
wait
