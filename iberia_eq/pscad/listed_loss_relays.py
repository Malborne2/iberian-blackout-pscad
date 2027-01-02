r"""Listed losses r 80.02-81.50 by relays instead of the clock, with stage 3 (25 % share) of plants that otherwise keep it to r 83 (values only; RUNLOG sec 259).
Replays stage 3 as built: plant voltage VDF >= Vt3, resets below 0.95 x Vt3, trips after Tt3. usage: python listed_loss_relays.py <case> <record> [...] [--fit]
--fit: last record is the collapse record; search Vt3 / Tt3 for the target times. env PSCAD_RUNS, PSCAD_CASES"""
import os, sys, re, warnings, numpy as np
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings("ignore"); H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "audit")]
from legacy_out import load; import rec_order
R = os.environ.get("PSCAD_RUNS", "C:/PSCAD_work/claude-main/v2_runs") + "/"; C = os.environ.get("PSCAD_CASES", "C:/PSCAD_work/claude-main") + "/"
TARGET = {"T_A5_GRA": 80.10, "T_A7b_SE_R12": 80.68, "T_A7_VAL": 81.07}   # mid-points of their part of the cumulative Table 3-1 rows (SE: 80.45 is not reachable, its voltage falls until 80.5)
NEW = {"T_A5_GRA": (1.1060, 2.16), "T_A7b_SE_R12": (1.1150, 0.05), "T_A7_VAL": (1.1120, 0.20)}
CHECK = ["T_A1_WAN", "T_A4_SCE", "T_A2_BAD", "T_A3_CAC"]
def hit(r, dt, x, vt, tt):
    lo = .95 * vt if tt >= .45 else vt; up = np.flatnonzero(x >= vt); i = 0; dn = np.flatnonzero(x < lo)
    while len(up):
        s = up[0]; e = dn[dn > s]; e = e[0] if len(e) else len(x)
        if (e - s) * dt >= tt: return float(r[s] + tt), float(r[s])
        up = up[up > e]
    return None, None
def job(a):
    case, rec, fit = a; fs = re.sub(r"&\s*\n\s*&", "", open(C + case + "/v2.gf81_x86/Main.f", encoding="latin-1").read())
    cl = [[v.strip() for v in z.split(",")] for z in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]; od = list(dict.fromkeys(re.findall(r"(RES_Plant\(\d+\)):", rec_order.mp(R + rec, C + case)))); nm = [x[2] for x in cl]
    t, c = load(R + rec, "v2"); r = np.asarray(t) - 12; L = len(r); dt = float(np.median(np.diff(r))); m = r > r[0] + .3; out = [f"{rec} (r {r[0]:.1f}-{r[-1]:.1f})"]; X = lambda n: np.asarray(c[od[nm.index(n)] + ":VDF"], float)[:L]
    for n in CHECK + list(NEW):
        x = X(n); q = cl[nm.index(n)]; vt, tt = float(q[18]), float(q[19]); g = np.asarray(c[od[nm.index(n)] + ":STGSH"], float)[:L]; j = np.flatnonzero(np.abs(np.diff(g) + .25) < .01); pre = (r > 1) & (r < 76) & m
        s = f"  {n}: as built {vt} / {tt}: replay {hit(r[m], dt, x[m], vt, tt)[0]}, record {[round(float(r[k+1]), 2) for k in j]}"
        if n in NEW:
            v, w = NEW[n]; h = hit(r[m], dt, x[m], v, w); s += f" | NEW {v} / {w}: trip {h[0] and round(h[0], 2)}, picks up {h[1] and round(h[1], 2)}, at -3 -2 -1 +1 +2 +3 kV {[(lambda z: z and round(z, 2))(hit(r[m], dt, x[m], v + k / 400, w)[0]) for k in (-3, -2, -1, 1, 2, 3)]}"
            if pre.any(): s += f"; highest before r 76 {x[pre].max():.4f} ({(x[pre].max() - v) * 400:+.1f} kV)"
        out.append(s)
        if fit and n in NEW:
            b = []
            for v, w in [(v, w) for v in np.arange(1.094, 1.136, .002) for w in ([round(TARGET[n] - r[u[0]], 2) for u in [np.flatnonzero((x >= v) & m & (r > 76.1))] if len(u)] if n == "T_A5_GRA" else (.02, .05, .1, .15, .2, .25, .3, .35, .4))]:
                if w < .45 and n == "T_A5_GRA" or hit(r[m], dt, x[m], v, w)[0] is None: continue
                z = [hit(r[m], dt, x[m], v + k / 400, w)[0] for k in (-3, -2, -1, 0, 1, 2, 3)]
                if None in z: continue
                b.append((max(abs(q - TARGET[n]) for q in z), round(float(v), 4), w))
            out.append("     best (worst time error within 3 kV, limit, delay): " + str([tuple(round(float(y), 4) for y in z) for z in sorted(b)[:5]]))
    return "\n".join(out)
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--fit"]; J = [(a[0], x, "--fit" in sys.argv and x == a[-1]) for x in a[1:]]
    with ProcessPoolExecutor(3) as p:
        for s in p.map(job, J): print(s, flush=True)
