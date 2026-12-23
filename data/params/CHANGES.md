# Model changes (one line per accepted change; generated parameter lists: `<run>_params.csv`)

Columns: run | what changed | why | report page | effect on the scorecard | RUNLOG section.
Older history: RUNLOG.md. Parameter lists: `python iberia_eq\pscad\export_params.py <run>` (built cases of the run's chain).

| run | what changed | why | report page | scorecard effect | RUNLOG |
|---|---|---|---|---|---|
| v67Y6k3ec (accepted best 2026-12-23) | v58 set-up rebuilt as chain v67 (v52 restart -> v67k B1 -> v67kg B2 -> v67Y6k3e C), Moroccan PSS limit set from r 0 (no mid-run switch) | owner rule: settings act from r 0; replaces v58mY1k3ec, which switched mid-run | missing | beats v58mY1k3ec on 7 of 9 curve measures; trip-time mean error 0.11 -> 0.03 s; worse at r 83.0-83.7 (-9.2 kV) | S35 sec 26-27 |

## Candidates in progress (not accepted)

| chain | change | why | report page | status | RUNLOG |
|---|---|---|---|---|---|
| v68 | rooftop-PV latch band 0-30 kV, 200 MW (was 9-21 kV, 66 MW/kV) + DSG staircase +80.6 MW to keep r 0-55 | the r 56-65 dip: the latch tripped 146 + 105 MW around Granada, report +77 / ~+20 MW | [FR] Fig 4-80 p.289 | B2 running | S36 sec 1, 3 |
| v68gv77 | Granada (event 3) relay emergent: own-node threshold Vt1 1.0277 pu, Tt1 0.02 s, Trel 0.15 s, nothing forced | owner: no forced trips; trips at r 57.25 (report 57.22) | [FR] p.145-146 (fitted threshold [fit]) | B2 running, stage C next | S36 sec 7 |
