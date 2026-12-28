r"""Live watch of the French export (PFR) of a running cold stage (paper 2026-12-28): prints PFR at t 4.9 s, then returns as soon as PFR swings by more
than 400 MW peak to peak after t 8 s, or the run ends. usage: python watch_export.py <case folder> <run folder>    (reads the live .out files; stops nothing)"""
import os, sys, time
from legacy_out import load
case, run = sys.argv[1], sys.argv[2]; shown = False
while True:
    end = os.path.exists(os.path.join(run, "run.log")) and any(s in open(os.path.join(run, "run.log"), errors="replace").read() for s in ("outputs copied", "RUN FAILED"))
    try:
        t, c = load(os.path.join(case, "v2.gf81_x86"), "v2"); n = min(len(t), len(c["PFR"])); t, p = t[:n], c["PFR"][:n]
    except Exception:
        t = p = None
    if t is not None and len(t):
        if not shown and t[-1] >= 4.95:
            m = (t >= 4.8) & (t <= 4.9); print(f"PFR at t 4.8-4.9 s: {p[m].mean():.0f} MW", flush=True); shown = True
            if len(sys.argv) > 3: sys.exit(0)
        m = t >= 8
        if m.any() and p[m].max() - p[m].min() > 400: print(f"EARLY WARNING: PFR {p[m].min():.0f} to {p[m].max():.0f} MW after t 8 s (t now {t[-1]:.1f})"); break
    if end and t is None: t, c = load(run, "v2"); p = c["PFR"][:len(t)]; t = t[:len(p)]       # outputs already moved to the run folder
    if end: print(f"run ended at t {t[-1]:.2f}; PFR after 8 s {p[t >= 8].min():.0f} to {p[t >= 8].max():.0f} MW"); break
    time.sleep(60)
