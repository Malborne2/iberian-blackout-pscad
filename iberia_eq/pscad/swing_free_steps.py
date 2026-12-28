"""swing_free.py with the trips given: named plants at the report times (Table 3-3), Badajoz and Caceres areas stage 2 at r 79.20 / 79.40, no other area trip. The losses after r 80 are the
clock-driven steps already in the build (unlate), so they are not counted twice as with sched=1 (RUNLOG sec 54). usage: swing_free_steps.py <run> "a:key=val,.." ["b:.." ...]"""
import sys, numpy as np, swing_free as sf
from concurrent.futures import ProcessPoolExecutor
from relay_precal import REP
AR = [(79.20, "A2_BAD", .45), (79.40, "A3_CAC", .45)]
def one(a):
    run, s = a; n, kv = s.split(":", 1); D = sf.prep(run); D["STEP"] = sorted([(t, k, 0.0) for k, t in REP.items()] + AR); q = sf.simulate(D, {k: float(v) for k, v in (z.split("=") for z in kv.split(",") if z)}, 81.4)
    if "o" not in q: return n + " " + str(q)[:200]
    o = q["o"]; return sf.line(n, sf.marks(o[:, 0], o[:, 1], {b: o[:, sf.COL.index(b)] for b in ("WAN", "MAD", "CAT", "N", "FR")}), o[:, 2], o[:, 0])
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        for l in ex.map(one, [(sys.argv[1], s) for s in sys.argv[2:]]): print(l)
