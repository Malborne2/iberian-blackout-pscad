# Grid-forming (GFM) plant for measure P11: design and stand-alone tests

2026-12-25, agent: claude-paper. Status: control checked in a phasor model only; the PSCAD module is not built. No network run before gate A passes.

## 1. Question
Does grid forming add anything beyond voltage control? Same plants, dispatch, relays, rating and current limit in every case.
**Every plant has its own limit**, in pu of its own rating; plants never share one. "Total" below means active and reactive current of that one plant
together, sqrt(id^2 + iq^2):

| Case | Converter control | Current limit |
|---|---|---|
| a | fixed power factor (event) | as today |
| b | grid following with voltage control (P1) | 1.1 pu total |
| c | grid forming | 1.1 pu total |
| d | b and c again | 1.2 pu total |

b minus a = value of voltage control; c minus b = value of grid forming. For this, the steady Q(V) slope of b must equal the measured slope of c.

## 2. What exists today
- `RES_Plant` limits only the active-current reference to +/-1.1 pu; there is no limit on the total current. Cases b and c need one.
- `Qmode = 2` regulates voltage but keeps the PLL angle, so it is not grid forming (RUNLOG Session 21 sec 56-59, old IEEE 39-bus case `ib4hv`).
- Real angle droop was tried three times in the network (Session 21 sec 60-62): the bus fell to 0.03, 0.22 and 0.19 pu, with the current references at the limit.
  Recorded causes: no virtual impedance of useful size (0.06 pu), no total-current limiter or anti-windup, never tested alone (the bench was broken).
  Also noticed here: `Vset` was 1.0 while the bus was at 1.056 pu.
- So build a separate definition `RES_GFM`; do not extend `RES_Plant` again.

## 3. Control
Values are in pu of the plant rating. "Design" = chosen here and checked in the phasor model; the other limits come from the sources in sec 6.

1. **Angle, no PLL in operation:** `dw = LPF[ MP (P* - Pu) ]`, `d(delta)/dt = w0 dw`; MP 0.02, filter 0.1 s (H = 2.5 s equivalent) (design).
2. **Voltage source:** `E = E0 + NQ (Q0 - Q)`, NQ 0.05, 50 ms filter (design). E0, delta and Q0 come from the plant's own pre-event V, P, Q.
3. **Virtual admittance, no voltage PI (nothing to wind up):** `i_unlimited = (E - v) / (Rv + j Xv)`, Rv 0.06, Xv 0.30 (design). Total impedance up to the
   connection point, transformer included, at most 0.50 pu; at the medium-voltage unit terminals at most 0.35 pu.
4. **Current limit:** `i_ref = i_unlimited x min(1, Imax / |i_unlimited|)`: the whole vector is scaled, no active or reactive priority. Imax 1.1; 1.2 in case d.
5. **Keep synchronism while limited:** `Pu` in step 1 is the power of `i_unlimited` (virtual power), and `P*` falls with the voltage below 0.9 pu.
6. **No storage (PV):** power cap. When P exceeds the available power, an integrator (0.2 per s, plus gain 0.01) lowers the internal frequency; range 0 to -6 Hz.
   Without it the plant sits at its current limit when the grid frequency keeps falling (sec 5). Lower cap: P not below 0 (still to be added and tested).
7. **Start:** the PLL sets the first angle only and is then disconnected; no angle or voltage jump at release.
8. **Kept from `RES_Plant`:** switching bridge, filter, inner current loop, overvoltage relay, gate blocking, ramp limit, ideal DC side. After a trip the
   integrators are held.

Assumption for the paper: the DC side is ideal. The plant can reduce power at once but not raise it above the available power. A case with storage is separate.

## 4. Gate A: one plant alone
Grid: source with controllable magnitude, angle and frequency behind an impedance. P 0.9, Q as the event (absorbing), relay off except in A9.
Run the same tests on the fixed-power-factor and voltage-control plants for comparison.

| Test | Event | Pass |
|---|---|---|
| A1 start | release, 5 s | P, Q, V within 1 % of set values; no oscillation; same operating point as `RES_Plant` |
| A2 voltage step | +/-5, +/-10, +15 % | current reaches 90 % of the expected change within 10 ms (positive-sequence reactive current: 30 ms), settles in 60 ms |
| A3 phase jump | +/-10, +/-30 deg | active current change of at least 50 % of the expected value within 10 ms; stays in synchronism |
| A4 frequency ramp | +/-1 and -2 Hz/s; -1 Hz/s to 47 Hz | stays in synchronism, not stuck at the current limit, P back to available power |
| A5 **loss of the grid** | open the source, local load 0.8 and 1.0 of P | holds voltage and frequency on its droop |
| A6 weak and strong grid | SCR 20, 5, 3, 1.5 | A2-A4 stable; power oscillation damping at least 5 % |
| A7 fault | 3-phase, 150 ms, 0 and 0.3 pu left; also 1-phase | current within Imax after at most 40 ms; stays connected; returns to pre-fault P, Q, V |
| A8 overvoltage | 1.10, 1.15, 1.20 pu for 5 s | absorbs reactive power up to the limit, stable, no trip (relay off) |
| A9 relay | relay on, A8 again | trips at its set level and delay, gates blocked, no current afterwards |
| A10 event replay | source follows the recorded Badajoz substation voltage and angle of the best run, r 70-84 | stable until the grid splits; current within Imax |

A3 and A5 are the proof of grid forming. The two grid-following plants should fail A5; if they pass, the test is too easy and must be corrected.

## 5. Phasor check (done)
`python -X utf8 iberia_eq/pscad/mitigation/gfm/gfm_bench_rms.py` (2 s). 54 cases: SCR 20 / 5 / 3 / 1.5, phase jumps, voltage steps, ramps, faults, islanding.
- Imax 1.1 and 1.2: 54 of 54 stable.
- Without the power cap (`--no-pmax`): 46 of 54; all eight falling-frequency ramps end at the current limit.
- Angle loop on delivered instead of virtual power (`--no-virtual-power`): 53 of 54.
- Not covered: switching, filter resonance, unbalance, the first milliseconds, several plants together, P below 0 at high frequency (+1 Hz gives P -0.1).

## 6. After gate A
1. Gate B: two plants on one bus, then all 21 replaced in the network, 6 s, no event: pre-event state as the control chain, no new oscillation.
2. Same model in the RMS twin, compared with gate A curves; use it to screen shares.
3. Network runs on the control chain, base B, from r 0 (about 8 h each): 100 % of the plants first. If it prevents the collapse, search the smallest share by
   whole plants (no added nodes; 200-node limit), then southern plants only.

Sources (SOURCES.md sec 24): ENTSO-E, *Grid forming capability of power park modules*, final 3 Oct 2025, pp. 20-24 and 30-32 (impedance limits, response times,
proportional current limiting, 40 ms clipping, 5 % damping); NERC, *Grid Forming Functional Specifications for BPS-Connected BESS*, Sept 2023, pp. 4-8
(loss of the last synchronous machine). The 150 ms fault time is a design choice until the Spanish requirement is checked.
