r"""Would the relay settings of stage C have tripped a plant in the records before it? (RUNLOG sec 190, claude-paper)
usage: python relay_dormant.py <stage C case> <record>=<its own build> [...]     e.g. v102ge2C v102ge2b=v102ge2 v102kb1=v102k
Settings from the stage C calls, matched by trip signal; voltage VDF from the record with the unit order of the record's own build; lag Trel, reset on dip.
"off" = time at which the plant's current ID falls to zero in the record (checks the unit order)."""
import re, sys, numpy as np; from scipy.signal import lfilter; from legacy_out import load
W = "C:/PSCAD_work/claude-main"
def calls(b):
    bf = f"{W}/{b}/v2.gf81_x86"; fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
    cl = [[q.strip() for q in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    return cl, list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
final = {(a[2], a[0]): a for a in calls(sys.argv[1])[0]}; bad = 0
for s in sys.argv[2:]:
    rec, b = s.split("="); cl, order = calls(b); t, c = load(f"{W}/v2_runs/{rec}", "v2"); r = np.asarray(t) - 12; dt = float(np.median(np.diff(r))); print(rec, f"r {r[0]:.1f}-{r[-1]:.1f}, step {dt*1000:.1f} ms, {len(cl)} plants")
    for n, a in zip(order, cl):
        e = final.get((a[2], a[0])); v = np.asarray(c[n + ":VDF"], float)[:len(r)]; i = np.abs(np.asarray(c[n + ":ID"], float)[:len(r)]); k = r > r[0] + (2 if r[0] < 5 else .3)
        z = np.flatnonzero(i > .05); off = f"off r {r[z[-1]]:.2f}" if len(z) and z[-1] < len(r) - 50 else "never on" if not len(z) else "on"; o = f"  {a[2]:16s} S {float(a[3]):6.0f} {off:12s}"
        if e is None: print(o, "NO MATCH in stage C"); bad += 1; continue
        T = float(e[28]); al = dt / (T + dt); y = lfilter([al], [1, al - 1], v, zi=[v[0] * (1 - al)])[0]; o += f" max {y[k].max():.4f}"
        for j in (14, 16, 18):
            th, tt = float(e[j]), float(e[j + 1])
            if th > 1.3: continue
            d = np.diff(np.r_[0, ((y > th) & k).astype(int), 0]); p, q = np.flatnonzero(d == 1), np.flatnonzero(d == -1); L = (q - p) * dt; hit = L >= tt
            o += f" | >{th:.4f} for {tt:g} s: longest {L.max() if len(L) else 0:.2f}" + (f" WOULD TRIP r {r[p[hit][0]] + tt:.2f}" if hit.any() else ""); bad += int(hit.any())
        print(o)
print("plants that would trip early or have no match:", bad)
