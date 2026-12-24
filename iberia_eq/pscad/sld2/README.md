# Readable single-line-diagram (SLD) PSCAD case — `iberia_eq/pscad/sld2/` (claude-sld, RUNLOG Session 36-sld)

A generated PSCAD 5.1 case of a v2 chain stage that reads like the classic 39-bus PSCAD example: the network as a geographic
single-line diagram on Main, the control logic in labelled subsystem modules placed next to what they act on. Every component
keeps its id, definition and parameters; the result is proven equivalent before it is run.

## Layout
- **Main**: 33 busbars at the owner-approved geographic anchors (`geo.json`), 47 branches (pi sections, transformers, BRKFR, BRKMA)
  on orthogonal routes that never cross a busbar, equipment hanging under its busbar (units, RES plants, loads, shunts, frequency
  meters; pumps and E3 behind their breakers), DC rail by node labels RAILP / RAILN, and one block per module next to its zone
  with its inputs (left) and outputs (right) as named pins. Compact scale KX 32 / KY 42 px per geo unit (SLD_KX / SLD_KY).
- **Modules** (`classify.py`): SCENARIO, DEFENCE_PLAN, ZONE_NORTHWEST / NORTHEAST / CENTRE / SOUTH / PORTUGAL (per bus: load voltage
  dependence, DSO shedding, rooftop PV band), FRANCE_TIE, MOROCCO_TIE, RECORDERS. Inside: titled rows, one signal chain per line,
  the module's input ports (import) on the left, output ports (export) on the right. Labels sit on short stubs pointing away
  from the block, so PSCAD's centred label text never covers a symbol.
- Signals between pages go through the module pins (SLD_LINKMODE=ports, default), so PSCAD orders the calls by data flow. Radio
  links (SLD_LINKMODE=radio) read 0 at t = 0 when the transmitting page runs later, which changes the cold start.
- Channel names are unchanged (`legacy_out` strips `RECORDERS(0):`). Pages 59 / 64, NODES 192 (Educational limits 64 / 200).

## Make and check a readable case
```
python iberia_eq\pscad\sld2\make_stages.py C:\PSCAD_work\claude-sld a=src\v52A\v2.pscx b1=src\v67k\v2.pscx b2=src\v67kg\v2.pscx c=src\v67Y6k3e\v2.pscx
```
writes `sld_<stage>\v2.pscx` for every stage (same structure in all, union of the radio links, Main in the source build's node
order `node_order_v67.txt`), runs `verify.py` on each and the cross-stage structure check. Single case: `gen.py <src> <out>` with
env `SLD_NODEORDER` (and `SLD_LINKS` for a chain).

| check | tool | what it proves |
|---|---|---|
| offline equivalence | `verify.py <src> <readable>` | text outside Main / modules identical; same components and parameter lists; flattened nets of every port and parameter reference identical; drivers |
| verifier works | `mutate_test.py <src> <readable>` | four kinds of corruption are each detected |
| PSCAD build | `build_probe.py <work>` | 0 errors; lists messages with component ids |
| compiled network | `dta_compare.py <src build> <readable build>` | Main.dta identical after node renumbering; NODES / BRANCHES |
| PSCAD read-back | `pos_check.py <work>` | PSCAD keeps every component where the file puts it (a moved one loses its labels) |
| stage A of a build_rt chain | `stage_a_case.py <build log> <case> <out> --src <source>` | the cold-stage case, values restored from the build log |
| runs | `rec_compare.py A B --pair 2` | channel by channel; unit instances paired by their traces (instance numbers differ per build) |

## Traps (each found the hard way)
1. A module canvas of size 0 makes PSCAD move some components by one grid step on load: modules use canvas size 5.
2. A wire that crosses a Bus wire is spliced to it ("implied connection"): routes never cross a busbar; `pscx.py` models the splice.
3. Bus-voltage signals `V_*` of measuring node labels are 3-phase: their radio links have dim 3.
4. EMTDC numbers the nodes along the busbars in XML order; the order sets the network-matrix fill-in. Geographic order ran 1.65x
   slower; Main is therefore written in the source build's node order (speed as the source).

5. Radio links deliver 0 at the first time step if the receiving page runs first: use module ports (default).
6. PSCAD centres datalabel text on its point: put labels on stubs away from the symbol.
7. A block goes to DSOUT only if a DSOUT-only block feeds it on the same page; behind a module pin it falls into DSDYN.
   SLD_EXACT=1 puts a DSOUT pass-through (smpout) at such inputs.
8. A module's DSOUT code reads its pins as copied at its DSDYN call (one step old). DSOUT chains read the meter through a radio
   link; Main runs in manual sequence so each transmitter follows its meter (SLD_MAINSEQ, two-pass build in make_exact.py).
9. Module pages keep the source's loop break points only in manual sequence with the source's numbers (SLD_SEQ).
10. EMTDC numbers busbar nodes first (file order) and lists branches in component order: exact_order.py (stubs + source order).
    Check data flow with seq_compare.py, the network with cmp of the .dta files. Exact chain cases: make_exact.py.

## Pictures
`figs/pscad_*.png` are screenshots of the case in PSCAD (`shot.py`), `figs/preview_*.png` drawings from the file (`render.py`).
