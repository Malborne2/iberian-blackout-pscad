# Model changes (one line per accepted change; generated parameter lists: `<run>_params.csv`)

Columns: run | what changed | why | report page | effect on the scorecard | RUNLOG section.
Older history: RUNLOG.md. Parameter lists: `python iberia_eq\pscad\export_params.py <run>` (built cases of the run's chain).

| run | what changed | why | report page | scorecard effect | RUNLOG |
|---|---|---|---|---|---|
| v67Y6k3ec (accepted best 2026-12-23) | v58 set-up rebuilt as chain v67 (v52 restart -> v67k B1 -> v67kg B2 -> v67Y6k3e C), Moroccan PSS limit set from r 0 (no mid-run switch) | owner rule: settings act from r 0; replaces v58mY1k3ec, which switched mid-run | missing | beats v58mY1k3ec on 7 of 9 curve measures; trip-time mean error 0.11 -> 0.03 s; worse at r 83.0-83.7 (-9.2 kV) | S35 sec 26-27 |
| v68gw4S1Y6k3ec (accepted best 2026-12-23) | (1) rooftop-PV latch band 0-30 kV / 200 MW + DSG +80.6 MW (v68k); (2) Granada relay emergent, Vt1 1.0277 pu on its own VDF, Tt1 0.02, Trel 0.15 (was forced r 57.22); (3) Badajoz 4a relay emergent, Vt1 1.0775 pu, Tt1 6.77 s, built from B2 (was forced r 76.443); (4) zone levels +1.5 kV, Cuenca 1.0845, Malaga Tt1 1.11, Sevilla Tt1 1.08 for the emergent path; (5) UN23 (165 MW at r 80.1) removed, double count of the G7 CCGT trip | owner: no forced trips; [FR] Fig 4-80 PV trips; CCGT counted once | [FR] Fig 4-80 p.289; p.145-146; Table 3-1 | trips mean err 0.03 -> 0.05 s, all named relays emergent; Carmona dip / plateau / end 6.7 / 5.9 / 9.6 -> 5.9 / 5.3 / 3.7 kV; f 81.7-83.1 0.161 -> 0.138 Hz; worse: rise 1.9 -> 2.7 kV, f 80.4-81.7 0.096 -> 0.132 Hz, La Cereal 12.6 -> 13.5 kV | S36 sec 1, 7, 13, 17, 17b, 20 |

## Candidates in progress (not accepted)

| chain | change | why | report page | status | RUNLOG |
|---|---|---|---|---|---|
| v68 (accepted in v68gw4S1Y6k3ec) | rooftop-PV latch band 0-30 kV, 200 MW (was 9-21 kV, 66 MW/kV) + DSG staircase +80.6 MW to keep r 0-55 | the r 56-65 dip: the latch tripped 146 + 105 MW around Granada, report +77 / ~+20 MW | [FR] Fig 4-80 p.289 | B2 running | S36 sec 1, 3 |
| v68gv77 (accepted in v68gw4S1Y6k3ec) | Granada (event 3) relay emergent: own-node threshold Vt1 1.0277 pu, Tt1 0.02 s, Trel 0.15 s, nothing forced | owner: no forced trips; trips at r 57.25 (report 57.22) | [FR] p.145-146 (fitted threshold [fit]) | B2 running, stage C next | S36 sec 7 |
