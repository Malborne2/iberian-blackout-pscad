# v38gk3ec: the best run before the overshoot fix (archived 2026-12-22, claude-mac)

v38gk3ec was the best run before the transformer-core saturation fix (RUNLOG S34 sec 194-195), which removed the post-r 81
overshoot (Carmona max 517 kV, plateau RMS 33 kV against Fig 3-7b). Its PSCAD case and record folders on the PC were deleted
in the S35 sec 13 clean-up (owner request: keep only the figures and the data needed to redraw them).

- `overlay_v38gk3ec.png`, `overlay_v38gk3ec_z.png`: report overlays (as made by report_overlay.py).
- `v38gk3ec_main_channels.csv`: r 76.0-84.5 s at 1 ms. Column `r_s` = report time (t - 12 s), then 106 channels: zone
  voltages V_* (3 phases), 400 kV maximum, frequencies, France flow PFR, AMC, BRKFR / BRKMA, PMU power, named-relay (T_R*) and
  zone-aggregate (T_A*) trip flags.
- Full record (all 770 channels): `data/records/v38gk3ec.npz` (legacy_out.load reads it when the run folder is missing).
- Build files the tools need (unit identity, relay settings): `data/pscad_work/v38gk3e/v2.gf81_x86/`. A slim copy of these
  five files stays on the PC in C:\PSCAD_work\claude-main\v38gk3e because bench_twin.py (best_chain.json best_twin) uses this run.
