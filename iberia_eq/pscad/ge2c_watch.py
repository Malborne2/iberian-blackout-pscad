"""Waits for v102ge2C and v101ge2C to pass r 77 and prints the plant relay trips; leaves early if a record passes r 76.8 without a Badajoz 4a trip in 76.2-76.7."""
import glob, os, sys, time, warnings
warnings.filterwarnings("ignore")
W = "C:/PSCAD_work/claude-main"; os.environ["PSCAD_WORK"] = W; sys.path.insert(0, W + "/w36/iberia_eq/pscad")
from legacy_out import load
import numpy as np
done = {}
while len(done) < 2:
    for v in ("v102ge2C", "v101ge2C"):
        if v in done: continue
        for d in (f"{W}/{v}/v2.gf81_x86", f"{W}/v2_runs/{v}c"):
            if not glob.glob(d + "/v2_*.out"): continue
            try:
                t, c = load(d, "v2"); r = np.asarray(t, float) - 12
                trip = {k: round(float(r[np.argmax(np.asarray(x) > 0.5)]), 3) for k, x in c.items() if k.startswith("T_R") and np.max(x) > 0.5}
            except Exception: continue
            if r[-1] >= 77:
                b = trip.get("T_R2_Badajoz4a"); done[v] = 1
                print(f"{v}: record to r {r[-1]:.2f}; Badajoz 4a {b} ({'inside' if b and 76.2 <= b <= 76.7 else 'OUTSIDE'} 76.2-76.7); all {trip}", flush=True)
                if not (b and 76.2 <= b <= 76.7): sys.exit(1)
                break
    time.sleep(90)
