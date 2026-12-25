r"""Early check of a Part II run (owner, 2026-12-25): did the measure act, and is the voltage free of a control oscillation, before the result is used?

usage: python iberia_eq/pscad/mitigation/part2/early_check.py <record> --control <record> [--by 79.5] [--sizes <record> ...] [--allow Def.Param ...]
  record = a finished record (<run>c in PSCAD_RUNS) or the full path of a case folder that is still running (then it is judged on what exists).
  --control: the run without a measure on the same base and the same control settings (A: v68limA0K_0c, B: v68limB0K_0c, D: v68limD0K_0c).
  --by: last second (r) by which the measure must have acted; give the switching time + 0.5 s for devices that act later.
  --allow: settings that the measure is meant to change, e.g. varrlc0.HQ or RES_Plant.Vt1; a name ending in * matches the start.
  --sizes: other sizes of the same measure; two sizes with the same voltages mean that the size does nothing.
Flags:  NO EFFECT  no zone voltage differs from the control by more than 1 kV for 0.1 s between r 76.05 and --by;
        SAME       the largest difference to another size is below 0.05 kV in the same window;
        OSCILLATION  8-45 Hz part of a zone voltage above 8 kV and above twice the control in the same 0.6 s window;
        GROWING    the same part more than doubles from one window to the next twice in a row, to above 3 kV and twice the control;
        SETTINGS   a value differs from the control's case and is not in --allow (P6aB ran with another reactive control than its control).
Voltages: line-to-line rms of V_<zone>, 40 ms mean (effect) or 5 ms mean (oscillation). Exit code 0 = OK, 1 = flagged, 2 = error or too short.
P6aB (never started), P6bB and P2sB (oscillations) of 2026-12-25 are the cases that led to it; they were used for a day before they were noticed.
"""
import argparse, os, re, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
# settings that each measure is meant to change (longest matching start of the run name after v68lim is used); --allow adds to them
PRESET = {"P2": "varrlc0.A*", "P2s": "varrlc0.A*", "P2Bd": "varrlc0.D* const.Value", "P2sBd": "varrlc0.D* const.Value", "P4b": "varrlc0.S*", "P5": "RES_Plant.Vt*", "P5c": "RES_Plant.Tt*",
          "P6a": "varrlc0.H*", "P6aT": "varrlc0.D* const.Value", "P6b": "varrlc0.P*", "P6bT": "varrlc0.D* varrlc0.P* const.Value"}
TRIG, EARLY = 76.42, 5.0                                          # Badajoz 4a trips at r 76.443 (P2Bd0K: a 0 s timer fired at the restart, 397 instead of 426 kV)
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); T0, KV, SAME, OSC, WIN, FLO = 76.05, 1.0, 0.05, 8.0, 0.6, 8.0      # FLO: a switching step leaks into 5-7 Hz (P6aT, 29 kV step)

def zones(rec, by):
    from legacy_out import load
    src = rec if os.path.isabs(rec) else os.path.join(RUNS, rec)
    if os.path.isdir(os.path.join(src, "v2.gf81_x86")): src = os.path.join(src, "v2.gf81_x86")   # a running case folder: its record is in the build folder
    t, c = load(src, "v2"); r = np.asarray(t) - 12.0; n = 1e-3 / float(np.median(np.diff(r)))
    w = (r > T0 - 0.05) & (r < by + 0.05); g = np.arange(T0, min(by, float(r[-1]) - 0.05), 1e-3); V = {}
    for z in sorted({k[2:-3] for k in c if k.startswith("V_") and k.endswith("[1]") and not k.endswith("_TS[1]") and "Morocco" not in k and k != "V_MA[1]"}):
        v = np.sqrt(sum(np.asarray(c[f"V_{z}[{i}]"])[w] ** 2 for i in (1, 2, 3))); m = lambda k: np.convolve(v, np.ones(k) / k, mode="same")
        V[z] = (np.interp(g, r[w], m(max(1, int(40 * n)))), np.interp(g, r[w], m(max(1, int(5 * n)))))
    return g, V

def osc(g, y):
    out = []; k = int(WIN * 1000)
    for a in range(0, len(g) - k + 1, k // 2):
        x = np.arange(k); q = y[a:a + k] - np.polyval(np.polyfit(x, y[a:a + k], 2), x); f = np.fft.rfftfreq(k, 1e-3); A = np.abs(np.fft.rfft(q * np.hanning(k))) * 4 / k; A[(f < FLO) | (f > 45)] = 0
        out.append((float(A.max()), float(f[A.argmax()]), float(g[a])))
    return out

def effect(X, Y):
    g = X[0] if len(X[0]) < len(Y[0]) else Y[0]; n = len(g); s = 40; best = (0.0, "", 0.0)
    for z in X[1]:
        if z not in Y[1]: continue
        d = np.abs(X[1][z][0][s:n - s] - Y[1][z][0][s:n - s])
        if len(d) < 100: continue
        h = np.lib.stride_tricks.sliding_window_view(d, 100).min(axis=1); i = int(h.argmax())         # held for 0.1 s
        if h[i] > best[0]: best = (float(h[i]), z, float(g[s + i]))
    return best

def settings(rec, ctrl, allow):
    """{Definition.Parameter: number of components} that differ between the two built cases; parameters that only one case has are listed with a +."""
    import xml.etree.ElementTree as ET
    root = os.environ.get("PSCAD_CASES", os.path.dirname(os.path.normpath(RUNS))); P = []
    for n in (rec, ctrl):
        d = n if os.path.isabs(n) else os.path.join(root, n[:-1] if n.endswith("c") else n); o = {}
        for D in ET.parse(os.path.join(d, "v2.pscx")).getroot().iter("Definition"):
            for u in (D.find("schematic").iter("User") if D.find("schematic") is not None else ()): o[D.get("name"), u.get("id")] = (u.get("defn").split(":")[-1], {q.get("name"): q.get("value") for q in u.iter("param")})
        P.append(o)
    num = lambda v: float(v) if v is not None and re.fullmatch(r"[-+]?[0-9.]+([eE][-+]?[0-9]+)?", v.strip()) else v
    out = {}
    for k in set(P[0]) | set(P[1]):
        a, b = P[0].get(k), P[1].get(k)
        if a is None or b is None: key = (a or b)[0] + ".(component)"; out[key] = out.get(key, 0) + 1; continue
        for q in set(a[1]) | set(b[1]):
            if num(a[1].get(q)) != num(b[1].get(q)): key = f"{a[0]}.{q}" + ("+" if (q in a[1]) != (q in b[1]) else ""); out[key] = out.get(key, 0) + 1
    ok = lambda k: any(k.rstrip("+") == w or (w.endswith("*") and k.startswith(w[:-1])) for w in allow)
    return {k: v for k, v in sorted(out.items()) if not ok(k)}

def judge(X, C, sizes=()):
    if len(X[0]) < 1000: return ["TOO SHORT"], ""
    fl = []; e = effect(X, C); txt = f"effect {e[0]:.1f} kV ({e[1]}, r {e[2]:.1f})"
    if e[0] < KV: fl.append("NO EFFECT")
    q = X[0] < TRIG; p = effect((X[0][q], {z: (v[0][q],) for z, v in X[1].items()}), C)                     # before the first cascade trip every measure must still be dormant
    txt += f", before r {TRIG:g}: {p[0]:.1f} kV"
    if p[0] > EARLY: fl.append(f"TOO EARLY {p[0]:.0f} kV at {p[1]} before the trigger")
    for n, S in sizes:
        q = effect(X, S)[0]; txt += f", against {n} {q:.2f} kV"
        if q < SAME: fl.append("SAME as " + n)
    top = (0.0, 0.0, 0.0, ""); hit = []; grow = []
    for z in X[1]:
        o = osc(*(X[0], X[1][z][1])); c = osc(*(C[0], C[1][z][1])) if z in C[1] else []
        x = [a[0] for a in o]; y = [q[0] for q in c]
        for i in range(2, len(x)):
            if x[i] > 3 and x[i] > 2 * x[i - 1] > 4 * x[i - 2] and (i >= len(y) or x[i] > 2 * y[i]): grow.append((x[i], f"GROWING {x[i - 2]:.1f} to {x[i]:.1f} kV, {o[i][1]:.0f} Hz at {z}")); break
        for i, a in enumerate(o):
            if a[0] > top[0]: top = (*a, z)
            if a[0] > OSC and (i >= len(c) or a[0] > 2 * c[i][0]): hit.append((a[0], f"OSCILLATION {a[0]:.0f} kV, {a[1]:.0f} Hz at {z} from r {a[2]:.1f}")); break
    fl += [max(h)[1] for h in (hit, grow) if h]
    return fl, txt + f", largest 8-45 Hz part {top[0]:.1f} kV ({top[3]})"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("record"); ap.add_argument("--control", required=True); ap.add_argument("--by", type=float, default=79.5)
    ap.add_argument("--sizes", nargs="*", default=[]); ap.add_argument("--allow", nargs="*", default=[]); a = ap.parse_args()
    try:
        X, C = zones(a.record, a.by), zones(a.control, a.by); fl, txt = judge(X, C, [(s, zones(s, a.by)) for s in a.sizes]); nm = os.path.basename(a.record).replace("v68lim", ""); pre = max((p for p in PRESET if nm.startswith(p)), key=len, default="")
        D = settings(a.record, a.control, a.allow + PRESET.get(pre, "").split()); fl += ["SETTINGS " + ", ".join(f"{k} x{v}" for k, v in D.items())] if D else []
    except Exception as x: print(f"{a.record:26s} ERROR {x!r}"[:200]); sys.exit(2)
    print(f"{a.record:26s} {'FLAG: ' + '; '.join(fl) if fl else 'OK'}   [{txt}]"); sys.exit(2 if fl == ["TOO SHORT"] else int(bool(fl)))
