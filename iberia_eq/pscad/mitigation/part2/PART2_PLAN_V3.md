# Part II, campaign 3.0: every scenario twice on the final best run (2027-01-02, agent: claude-paper; asked by the owner)

**Status: plan.** Only the 0-55 s stages of the eight measures that act from r 0 run now. Everything else starts when the owner has chosen the best run.

**Base:** the final best run (v112fa2 = A, or v112fg = G). All its relay settings act from r 0, including the six voltage-triggered group losses
(1,986 MW). No clock-timed loss in any run, reference included (owner's decision for Part II). Kiq of G1-G7 frozen from r 76 (owner).

**Two versions of each scenario**
- **E (emergent):** every trip comes from its own relay. Does the measure prevent the event?
- **F (forced):** Granada and Badajoz 4a trip at the report's times (57.27 s and 76.44 s), everything else on its own relay. Does the measure stop a cascade that has started?

Forcing replaces only these two relays. Both versions of a scenario use the same size, so that they can be compared.

| No | Code | Scenario | Size | Starts from | 2.0: E / F | Expected in 3.0: E / F |
|---|---|---|---|---|---|---|
| 0 | REF | No measure | - | r 76 | collapse / - | collapse / collapse |
| 1 | GFM | Grid-forming | 24 % | r 0 | prevented / prevented | same |
| 2 | GFM34 | Grid-forming outside the south | 34 % | r 0 | prevented / prevented | same; F is the closest to the limits |
| 3 | P1 | Voltage control, 2 %, 1 s | 24 % | r 0 | prevented / prevented | same |
| 4 | P4 | Synchronous condensers | 2,000 MVA | r 0 | prevented / prevented | same |
| 5 | P4e | e-STATCOM | 600 Mvar | r 0 | prevented / prevented | same |
| 6 | P10 | Lower starting voltage | 800 Mvar | r 0 | prevented / prevented | same |
| 7 | P3F | Synchronous units hold voltage more tightly | - | r 0 | prevented / collapse | same, F earlier |
| 8 | P7 | More inertia | +20 % | r 0 | collapse / - | collapse / collapse |
| 9 | P2r | One reactor at Granada | 150 Mvar | r 55 | prevented / collapse | same, F earlier |
| 10 | P5 | Higher trip limits, all plants and groups | 1.125 pu | r 55 | prevented / not settled | same |
| 11 | P2s | Reactors in the south after 1 s | 1,500 Mvar | r 76 | not settled / - | **open**: three groups (WAN, CAC, SCE) would now trip at 78.2-78.6 s |
| 12 | P2s | The same after 3 s | 1,500 Mvar | r 76 | collapse / - | collapse / collapse |
| 13 | P5c | Longer trip delay, all plants and groups | 5 s | **r 55** | not comparable (*) | **open** / collapse |
| 14 | P6a | HVDC absorbs reactive power | 1,200 Mvar | r 76 | collapse / - | collapse / collapse |
| 15 | P6b | HVDC reverses | 1,000 MW | r 76 | collapse / - | collapse / collapse |
| 16 | C1 | No load shedding | - | r 76 | collapse / - | collapse / collapse |
| 17 | C2 | Load shedding exactly as planned | - | r 76 | collapse / - | collapse / collapse |

18 scenarios, 36 runs. P8 is left out: small PV already rides through in the base. Estimate after the 0-55 s stages: about 130 solver hours, 16-18 h with 8 solvers.

## What changes against 2.0
Forecast with `law_forecast.py` on the 2.0 records (bus voltage against the six group limits; first pick-up only, no feedback):
- Six measures with both first trips forced (GFM, GFM34, P1, P4, P4e, P10): no group acts. Distance to the nearest limit 4.5 kV (GFM34) to 11 kV (P1).
- P3F and P2r forced, and P2s after 1 s: the groups act, so these results can change.
- P5 forced exceeds two of the old group limits by 1-2 kV, but P5 raises the group limits to 1.125 pu as well.

(*) In 2.0 the longer delay started at r 76, after Granada had tripped with its normal delay. A plant setting applies from the start, so the
2.0 result answers another question ("longer delay after the first trip") and is close to version F. 3.0 sets it at r 55, before any timer runs.

## Nearly equal pairs
In the base Granada trips at 57.27 s and 4a at 76.47 s by themselves. For REF, P7 and the scenarios from r 76 (no 0, 8, 11, 12, 14-17) E and F therefore differ by only about 0.03 s.
Their F runs are kept (owner: two runs each) but come last. They measure how sensitive a result is to a small change of the first trip.

## Order
1. REF E, alone in priority. It must collapse; otherwise stop and tell claude-paper.
2. No 1-7, 9, 10 and 13, E; short scenarios 8, 11, 12 and 14-17 E in the places that become free.
3. The same F: first 1-7, 9, 10 and 13, then the nearly equal pairs.
4. **Only when all 36 are finished and scored:** extra runs, at most two per scenario, if a result is not settled or disagrees strongly with 2.0.
   First candidates: P2s 2,500 Mvar; P2r forced 350 Mvar; GFM34 forced with another size if its margin is below 2 kV.

## Clock-timed events to switch off (found in the review of 2027-01-02)
The 0-55 s stages are copies of the best run, so they carry its listed events, all after r 80: 15 losses (2,773 MW), the gas unit of 330 MW that loses 165 MW (r 80.10) and the HVDC block (r 83.96).
They do nothing before r 80. Every stage from r 55 or r 76 must set: loss gains 0, Ttrip 1e9, HVDC block 99999. Also Kiq of G1-G7 = 0 from r 76, which the best run does not have.
Gate: `part2_case_audit.py <base case> <case ending in C>` must return 0 before the run starts. It fails if any of these is still on.

## Rules
- To r 130; a run stops 5 s after the collapse. Outcome with settled_check.py from the raw record. No run is stopped for a difference from the best run.
- Before each run: case_diff against the base, only the measure (and the two forced relays in F) may differ. After the 0-55 s stage: state at r 55 against the base.
- Plants with grid-forming or voltage control keep their trip relays; patch_ctltrip.py must be in GFM, GFM34 and P1.
- If G is chosen: 4a delay 9.88 s and the five shorter group delays are set at r 55, before those timers start. The 0-55 s stages stay valid (RUNLOG sec 251: dormant relay values do not change that stage).
- Results go into a new table, never mixed with 1.0 or 2.0.
