# Catalonia loss of synchronism — state, evidence and options (handover, 2026-12-05)

Written by claude-main for the owner and the next agent. Sources: RUNLOG S31 §103–§122. Every number below is in RUNLOG with its
command line. No PSCAD run is in progress.

## 1. The problem in one paragraph

In every v18g2 stage-C run (r 76 → 84.5 from `v18g2b.snp`), the Catalan generators (G2 1,045 MW and G3 1,692 MW nuclear, and
E3-CAT 535 MW embedded) leave Iberia during the first Iberia–continental-Europe (CE) slip at r ≈ 80.2–80.6 and run to 52–64 Hz.
In the report ([FR] Fig 3-10, 3-15) Catalonia stays with Iberia:
- Can Jardi (Barcelona) brakes *faster* than the rest of Spain at r 80.0–80.5.
- Vic–Baixas swings from −2,550 MW import to **+2,180 MW export** at r 80.55.
- The Catalan nuclear units trip later on under-frequency (r 82.7 / 83.5).

The run that fits the report's timing best (r1a) hits it only through compensating errors. Its f < 49.5 / 49 Hz crossings
(80.13 / 80.72) are close to the report, but only because a 5 GW RES burst at r 80.09 stands in for the 5.4 GW back-swing export
the model never has (Catalonia is already gone).

## 2. What is established (validated)

| Item | Evidence | Where |
|---|---|---|
| Static network model matches PSCAD (±5 kV, ±0.3°) after three fixes (RES Q sign, plant identity, netted loads / HVDC law) | slip_centre_op `--lf2` | §118 |
| Whole-network swing model `fullnet_swing.py` predicts lever effects on Catalonia correctly, slightly pessimistic | 4 / 4 PSCAD checks: tv803, tv805, np, npt4 | §118–§120 |
| Geometry: with Iberia rigid, the slip centre is at the French hub, as in the report | rigid CE rotation | §118 |
| Catalonia is lost dynamically in r 80.0–80.5: its voltage collapses, the Catalan load and the Vic transfer vanish, and G2/G3 keep turbine power and accelerate (positive feedback) | fullnet, PSCAD | §118 |
| G3 PSS (PSSK 25, a damping [fit] from S30 §26) contradicts the report (East nuclear "NO PSS", [FR] p.~67 table). It saturates in the frequency decline, so G3 absorbs ~700 Mvar while Catalonia sags | record; PSCAD np: the excursion halves | §118, §120 |
| Catalonia stays in step only if G2/G3 turbine power is removed by r 80.3 (r 80.4 with the G3 PSS fixed); no realistic protection acts that early | PSCAD tv803, npt4 | §120 |
| With Catalonia in step, the report timing falls out (f < 49 at 80.58–80.61, France 81.37–81.39) | tv803, npt4 | §120 |
| The model needs ~2× the report's RES loss for the report's frequency path (r1a 5.5 GW vs report ≥3.8 GW lost since r 76.2 by r 79.5). Inertia is not why: 117.9 GWs vs [FR] Table 2-4 119.5 GWs | `res_budget.py` | §122 |
| Named RES relays fire 0.4–1.6 s late in the model; moving them to the report times makes the whole cascade ~1.7 s early (aggregate stages over-amplify) | PSCAD rc1–rc7 | §120, §122 |
| A changed RES cascade cannot be predicted offline: stage-timer resets depend on millisecond swings at each trip | `fullnet_dyn.py` cross-validation | §121 |

## 3. Levers tested and rejected (fullnet, CE-slip criterion: Catalonia must hold *and* Iberia must still slip from CE)

| Group | Levers |
|---|---|
| Network | Catalan corridors ×0.5 / ×0.3, single corridors, CAT-FR ×0.5 / ×2, FR-N ×2, CE line ×0.5–×3, French hub split Baixas / Argia (± French link), Vic border node with the HVDC at the border |
| Machines | Catalan H ×1.5, Iberian H ×1.5, Catalan EMF ×1.1 / ×1.2, extra field forcing, embedded AVR (E3), xd 0.3 / 0.4, damper torque |
| HVDC | constant P at 1.1 / 2.2 pu current, AC voltage support 1–2 Gvar |
| Load | P exponent 0 / 1 / 2 / 2.5, clamp 0.3 / 0.7 (constant P at CAT makes it worse) |
| Protection / timing | RES under-voltage trips, embedded over-frequency trip, turbine valve closing (power-load unbalance 0.2–0.5 pu, over-speed 102–103 %), Morocco tie at report time, pump trips staged, NE RES trips, named relays at report times |
| Cascade | stage-2 burst moved / spread / shrunk: holds Catalonia only when the CE slip also disappears |

The best realistic stack (G3 no PSS + embedded AVR + Catalan load dropping with V² + forcing + staged pumps) gives 263–302°,
just past one pole slip. Topology changes at the border give at most 10 %.

## 4. Node and page budget (PSCAD 5.1 Educational: 200 nodes, 64 module pages)

- v17g (Catalonia one bus): **180 nodes**. v18 / v18g2 (CAT + CAT_S split): **183 nodes**, 49 pages.
- The CAT split cost **3 nodes**: a 3-phase bus = 3 nodes; lines between buses cost none. Reversing it gives back only 3.
- Headroom today: **17 nodes ≈ 5 new 3-phase buses**, and 15 pages (every module instance is a page).
- Series meters and breakers cost +3 nodes each. A breaker that *replaces* a series meter costs 0.
- **Candidates to free nodes** (verify each in the build's v2.map / Main.f before planning on it):
  - The 9 unit-transformer "term" buses (G1–G8, Morocco). Folding the step-up reactance into the machine source impedance could
    free up to 3 nodes each, but it changes the machine terminal (AVR, Q) behaviour. Check which ones exist as separate PSCAD
    buses: the build reports only 4 xfmr components.
  - The 3 pump buses PS-CYL / PS-ARA / PS-PT: attach the pump motors via their transformer reactance folded in.
  - BAD-TS / WAN-TS: relay-site buses for named relays. Needed for relay voltages; folding them costs fidelity of 4a / 4b / Sevilla.
  - MA-B (Morocco tie bus with the BRKMA breaker): probably needed.
- A realistic detailed Catalonia needs about **+4 buses (12 nodes)**: Vic (border + HVDC Santa Llogaia / Baixas side),
  Barcelona load ring (today's CAT), Vandellós / Tarragona, Ascó (near Aragón), plus an Aragón-east bus (Mequinenza / Escatrón)
  if ARA is split. That fits the 17-node headroom without freeing anything.

## 5. Options

### Option A — Recalibrate the RES cascade to the report's loss budget (values only, PSCAD from the snapshot)
- **Why:** the current cascade is fitted with compensating errors: late named relays, then a 5 GW burst at r 80.09. It drives
  both the CE slip and the Catalan slip. Fidelity needs this regardless of Catalonia.
- **Targets** (all in SOURCES / data): named relays at Table 3-3 times (`relay_report_thr.py` gives the thresholds); cumulative
  RES loss vs Fig 3-7a (`data/targets_fig3-7a.csv`, `res_budget.py`); then f crossings 80.18 / 80.60 / 82.04, France 81.40,
  Morocco 80.47, AC import peak 4.6 GW at 79.62.
- **First, explain the "2× loss" gap offline** (no PSCAD; records in `C:\PSCAD_work\v2_runs`). Decompose the r1a power balance
  per second: RES lost, load change (voltage dependence at 1.05–1.12 pu, rooftop PV factor), governor response, pump / LFDD
  shedding, tie import, Morocco. Find which term supplies ~1.5–5 GW the report does not have. Candidates: load voltage
  dependence (P ∝ V^0.8 at overvoltage raises load), governor gains, the import.
- **Then:** batches of 7 stage-C runs (~55 min each) on aggregate stage shares / delays with the relays on report times, scored
  by `night_summary.py` + `res_budget.py` + `slip_check.py`. Use `slip_check.py`, not night_summary's dcatmax (a bus PMU metric
  that fails once the CAT bus collapses, §122).
- **Note:** a changed cascade cannot be pre-screened offline (§121). Use the short-stage trick (`--from c1 / c2`, §112) to cut
  run time where the change starts after r 80.
- **Cost:** 2–4 batches (~4 h of machine time), no rebuild. **Risk:** Catalonia may still slip, but the cascade becomes honest
  and the next options are judged on the right deficit.

### Option B — More detailed Catalonia / NE network (rebuild, 5 h cold chain)
- **Why:** in the model the slip boundary lies inside Spain. Whenever Iberia slips from CE, Catalonia goes with CE. The lumped
  CAT bus puts the Barcelona load, the border and (via CAT_S) the nuclear units within 8.6 Ω of each other.
- **Plan:**
  1. Re-reduce the full OSM network (`reduce_fullnet.py --open`, which already has `--cat-split`) keeping Vic, Barcelona,
     Vandellós, Ascó and Aragón-east as separate buses. Check the reduced impedances against Table 2-12 (lines open for
     voltage control at 12:33, e.g. Pierola–Sentmenat 2, Fuendetodos–Mezquita, Mezquita–Morella 1).
  2. Screen offline first with `fullnet_swing.py` (new passive buses work; extend `slip_centre_op.build()` as was done for
     `vic` / `frsplit`). Pass = Catalonia holds with the CE slip kept, on r1a *and* np records.
  3. Only if it passes: patch the case (`patch_catsplit.py` pattern), cold chain `build_rt.py` (~5 h). Check the pre-event load
     flow (France tie, CAT voltage) after stage A (§104 lesson), then stage C.
- **Offline evidence so far is weak:** Vic node + HVDC at the border gives −10 %; corridor scalings do not hold. Option B is
  promising only if the re-reduction finds much stronger Catalonia–Aragón / Valencia coupling than today's fit.
- **Cost:** 1–2 days. **Node budget:** fits (≤ 12 nodes).

### Option C — Generator and excitation fidelity in Catalonia (mixed: some values only, some rebuild)
- G3 PSS off: **sourced**, PSSK is LIVE (snapshot-valid). Keep it in every future run.
- Embedded units E1–E3 run KA 2 (a fixed field: damping [fit] S30 §26; the report says cogeneration has "NO PSS", not "no
  AVR"). KA is FROZEN in the snapshot, so this needs a cold chain. Offline proxy (eavr) gave only a small gain.
- E3-CAT (535 MW at the Barcelona bus) runs to 64 Hz: no governor, no frequency protection. Interface over-frequency protection
  is real but did not matter offline.
- Cost: small in values; a cold chain if KA changes. Expected effect: margin, not a fix on its own (§119).

### Option D — RES dynamic behaviour in dips (definition change, rebuild)
- RES_Plant is grid-following with fixed PF (Qmode 0) and no FRT. Spanish codes require reactive current injection in dips for
  wind (P.O. 12.3). The Nordex paper shows PF control until 12:33:20. The offline FRT test was numerically invalid at V → 0.
- Needs: a source for which plant groups had FRT injection, a RES_Plant change (`stage3/build_resplant.py --update`), a bench,
  then a cold chain. **High effort, uncertain sourcing.**

### Option E — Documented emulation (last resort)
- Remove the Catalan nuclear turbine power at r 80.3 (`trip=1045/-0.855,1692/-0.789@80.3`). This is a pure stage-C value
  (validated tv803) that keeps Catalonia and gives report-like timing (f < 49 at 80.58, France 81.39).
- Evidence by analogy: [FR] p.175, valves of a French nuclear unit closed twice within 1 s from this swing.
- It is not a protection the model can trigger at that time: label it [fit] and state it. It lets prevention work (P1–P7)
  start on a run that reproduces the report's timeline, if the owner accepts the limitation.

## 6. Recommended order
1. **A, offline part first:** the power-balance decomposition (why 2× loss). Cheap, no PSCAD, and it decides whether the
   cascade or the frequency-response model is wrong.
2. **A, PSCAD batches** with the relays on report times and G3 PSS off, until the loss curve and frequency match.
3. Re-check Catalonia on the recalibrated runs with `slip_check.py`. If it still slips, **B** (re-reduction → offline screening →
   cold chain), adding **C** (embedded KA) in the same chain.
4. **E** only if the owner accepts it to unblock prevention studies; **D** later, if sources allow.

## 7. Tools (all committed in `iberia_eq/pscad`)

| Tool | Use |
|---|---|
| `slip_centre_op.py --lf2` | static network at a recorded state, CE rotation, levers |
| `fullnet_swing.py` | whole-network swing replay r 79.6–81.4, lever screening (network, machines, HVDC, loads, protection, retiming); criterion G2/G3 vs G1 + CE slip; `--fig` |
| `fullnet_dyn.py` | delta-mode dynamic cascade model (governors, UFLS, RES stages); valid only for unchanged cascades (§121) |
| `slip_check.py` | the same criterion on PSCAD records |
| `res_budget.py` | RES loss vs Fig 3-7a |
| `relay_report_thr.py` | named-relay thresholds for the report times (make_stagec `rvt=`) |
| `tie_flows.py` | per-tie flows vs Fig 3-15 |
| `cat_split_fig.py` | f(CAT) vs f(MAD) figure |
| `make_stagec.py` | new keys `pss=`, `rvt=` |

## 8. What the next agent needs (no PSCAD on its side)
- Records are **not** in the repo: run folders `C:\PSCAD_work\v2_runs\<run>` (~0.17 GB each) and build folders
  `C:\PSCAD_work\<run>\v2.gf81_x86` (Main.f, v2.map) are on the owner's machine.
- The offline tools need, per run: the record and its build's Main.f / v2.map.
- Minimum set: v18g2c_r1ac, v18g2c_npc, v18g2c_tv803c, v18g2c_n16_24c, v18g2c_rc1c, and the build folders v18g2c_r1a,
  v18g2c_np, v18g2c_n16_24. The owner can export them (zip, ~1.5 GB, or a channel subset to .npz, ~30 MB per run) to a shared
  location.
- Without records, Option A's power-balance decomposition and Option B's re-reduction (OSM data + `reduce_fullnet.py`) can
  still be prepared as code.
- Rules: AGENTS.md (branch `agent/<name>/<topic>`, signed RUNLOG entries, SOURCES before numbers, no AI attribution in commits).
  PSCAD pre-flight (snap_gate, lever on the active path, written prediction): RUNLOG §113.
