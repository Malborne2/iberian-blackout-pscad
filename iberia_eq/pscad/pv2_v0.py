r"""Start voltages of the v112 small-PV law: highest held voltage of each load bus before r 76 plus an offset (RUNLOG sec 219, claude-paper).
usage: pv2_v0.py <weights json> <offset kV> <G record> [...]    held = lowest of five samples 0.25 s apart, as in patch_pv2.py; from V_<bus> (40 ms mean) and from VF_<bus> when recorded"""
import sys, json, numpy as np; from legacy_out import load; from concurrent.futures import ProcessPoolExecutor
B = list(json.load(open(sys.argv[1]))); off = float(sys.argv[2])
def one(d):
    t, c = load(d, "v2"); r = np.asarray(t) - 12; g = np.arange(r[0] + .1, min(r[-1], 76.0), .002); o = {}
    for b in B:
        y = np.sqrt(sum(np.asarray(c[f"V_{b}[{i}]"], float)[:len(r)]**2 for i in (1, 2, 3))); s = np.r_[0, np.cumsum(y)]; q = [np.interp(g, r[20:20 + len(s) - 40], (s[40:] - s[:-40]) / 40)]
        k = next((k for k in (f"VF_{b}", f"VF_{b[:3]}") if k in c), None); q += [np.interp(g, r, np.asarray(c[k], float)[:len(r)])] if k else []
        o[b] = [float(np.min([x[500 - 125 * j:len(x) - 125 * j] for j in range(5)], 0).max()) for x in q]
    p = [k for k in c if k.startswith("PV2s")]; return d.split("/")[-1], r[-1], o, max([abs(np.asarray(c[k])).max() for k in p] or [np.nan])
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as e:
        for n, end, o, m in e.map(one, sys.argv[3:]): print(f"{n} to r {end:.2f}, largest PV2 share {m:.4f}\n  held max:", {b: [round(x, 2) for x in v] for b, v in o.items()}, "\n  v0:", ",".join(f"{b}:{v[-1] + off:.2f}" for b, v in o.items()))
