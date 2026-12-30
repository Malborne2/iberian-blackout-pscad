# Part II, second campaign: one run per question (2026-12-30, agent: claude-paper; asked by the owner)

**Base:** the best run of this evening (v102ge2 now; replaced only by a better run of v105, v107, v108 or v110). Every relay acts on its own, so the
bases A, B, D and "unforced" of the first campaign become one. No timed losses and no renewables ramp (owner's decision for Part II). Kiq of G1-G7 frozen from r 76 (owner, 2026-12-25).
**Length:** straight to r 130 where prevention is expected, no separate r 100 version. A run that has collapsed stops at once.
**Sizes** come from the first campaign (109 valid tests, PART2_RESULTS.md), chosen above the old limit. The old limits belong to the old model; they are not limits of the new one.

| No | Code | Case | Size | Start | Expected | Solver h | Question; report figure |
|---|---|---|---|---|---|---|---|
| 0 | REF | No measure | - | r 76 | collapse | 1.1 | does the event run by itself? Gate for all others |
| 1 | P2s | Reactors in the south after 1 s | 1,500 Mvar | r 76 | prevented | 3.8 | reactive absorption after the first trip |
| 2 | P2s | the same after 3 s | 1,500 Mvar | r 76 | collapse | 1.5 | how fast must it act? |
| 3 | P5c | Longer trip delay | 5 s | r 76 | collapse | 1.7 | delay alone |
| 4 | P6a | HVDC absorbs reactive power | 1,200 Mvar | r 76 | collapse | 1.0 | |
| 5 | P6b | HVDC reverses | 1,000 MW | r 76 | collapse | 1.0 | Fig 4-97, 4-98 |
| 6 | C1 | No load shedding | - | r 76 | collapse | 1.0 | Fig 4-116, 4-117 |
| 7 | C2 | Load shedding exactly as planned | - | r 76 | collapse | 1.0 | Fig 4-93, 4-94 |
| 8 | P7 | Inertia of the Iberian units | +20 % | r 76 | collapse | 1.1 | Fig 4-95, 4-96 |
| 9 | P2r | One reactor at Granada from r 55.5 | 150 Mvar | r 55 | prevented | 5.2 | Fig 4-113 |
| 10 | P5 | Higher trip thresholds, all plants | 1.125 pu | r 55 | prevented | 5.2 | |
| 11 | P8 | Small PV rides through | - | r 55 | collapse | 2.5 | |
| 12 | P1 | Renewables control voltage, grid code 2 % / 1 s | 24 % of plants | r 0 | prevented | 9.2 | |
| 13 | GFM | Grid-forming | 24 % of plants | r 0 | prevented | 9.2 | compare with 12 |
| 14 | GFM | Grid-forming only outside the south | 34 % of plants | r 0 | collapse | 7 | place or amount? |
| 15 | P4 | Condensers, official sites | 2,000 MVA | r 0 | prevented | 9.2 | Fig 4-114, 4-115 |
| 16 | P4e | Planned e-STATCOMs | 600 Mvar | r 0 | prevented | 9.2 | |
| 17 | P10 | Lower starting voltage | 1,200 Mvar | r 0 | prevented | 9.2 | |
| 18 | P3F | Synchronous units hold voltage more tightly | - | r 0 | collapse | 6.5 | Fig 4-112 |

Sum about 86 solver hours; 8 solvers, order below: about 12 h.

**Left out and why:** P2 and P4b (voltage-following reactors, generic STATCOM: same function as 1 and 16); P2d (all zones: the south alone needs less); P5a (contained in 10);
P3 (weaker than 18); half-size condensers; late Granada reactor; all size steps; all second versions with another base.
**Changed start:** P7 and P8 ran from r 0 before. Inertia has no effect in steady state, so r 76 is enough; P8 from r 55 only if no small PV trips before r 55 in the base record, otherwise from r 0.

## Order
1. No 0 alone, before everything else. It must collapse. If it does not, stop and tell claude-paper.
2. No 12-18 (seven long runs) and no 1 in the eighth slot.
3. Then 9, 10, 11, then 2-8 in the slots that become free.

## Rules
- Before a run: full diff against the base (only the measure and the frozen Kiq may differ); for no 9-18 also the state before the event against the base.
- A different outcome from the one expected, or "not settled": one follow-up with another size. At most four follow-ups in total.
- Scoring with settled_check.py from the raw records, new table in PART2_RESULTS.md. Results of the two campaigns are not mixed in one table.

## Changes after the executor's check (2026-12-30, 12:55)
- Nodes: no measure adds a node; all stay at 198 of 200.
- No 1 and 2 (P2s): the delay timers need storage, so they cannot be added at r 76. They go into the chain of v112 from r 0, dormant (0 Mvar); both delays then start at r 76. If v112 is not the base: one shared chain from r 0.
- No 8 (P7): inertia is frozen in the snapshot, so it runs from r 0 (about 6.5 h instead of 1.1 h).
- No 11 (P8): on v112 = the second small-PV band off from r 76 (stage C). Small PV trips before r 55 in the base (0.2-0.5 % of the load at two buses) stay.
- If v112 is the base, the small-PV voltage law is active in every run, the reference included (RUNLOG sec 196).
