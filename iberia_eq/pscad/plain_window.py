r"""Trip time of a relay WITHOUT hysteresis (timer resets below the level) against its level, on a recorded path (RUNLOG S34 sec 210).
usage: python iberia_eq\pscad\plain_window.py <run> <plant> <delay s> <kV from> <kV to> [--trel 0.04]
VMF = lag(VDF, Trel) from the record's start (r 76). Choose a level in the middle of the range that gives the wanted trip, not at its edge."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
run, pl, dl, a, b = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6]); trel = float(sys.argv[sys.argv.index("--trel") + 1]) if "--trel" in sys.argv else 0.04
bf = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); order = []
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
    if x not in order: order.append(x)
fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
i = {v.split(",")[2].strip()[2:]: q for q, v in zip(order, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S))}[pl]
t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; v = c[i + ":VDF"] * 400; f = np.empty_like(v); f[0] = v[0]; dt = float(np.median(np.diff(r)))
for k in range(1, len(v)): f[k] = f[k - 1] + (v[k] - f[k - 1]) * dt / trel
out = []
for th in np.arange(a, b + 1e-6, 0.2):
    run_ = 0.0; tr = None
    for k in range(len(f)):
        run_ = run_ + dt if f[k] > th else 0.0
        if run_ >= dl: tr = r[k]; break
    out.append(f"{th:.1f}:{tr:.2f}" if tr else f"{th:.1f}:-")
print(run, pl, f"delay {dl:g} s | level kV: trip r |", " ".join(out))
