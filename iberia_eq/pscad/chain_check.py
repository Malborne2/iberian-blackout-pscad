r"""Gate after a stage of a chain that must reproduce a reference chain (order: paper session 2026-12-28, v97 and v97r26).

usage: python iberia_eq/pscad/chain_check.py --run v97a --ref v80a --case v97 --ref-case v80 [--kv 0.5 --hz 0.01 --mw 30 --trip 0.02]
                                             [--diff-ref <case> --allow <list>]
Exit 1 on any miss. Compared at the same simulation times (the run's samples, the reference interpolated):
  Carmona rms (3 cycles), frequency (median machine speed), France exchange PFR (60 ms mean), outside +-0.1 s of switching;
  trips: every RES plant TRIP / STGSH change, BRK* channel change, unit and pump disconnection - same list, within --trip s;
  dormancy of patch_v97: P and Q of the 1,520 / 570 / 600 MW units follow the reference (0.02 pu) over the whole record and none
  is disconnected; the PT pumps (M5 + M6, one unit in v97) draw what the reference's draw (--mw);
  --diff-ref: full case diff (verify_case) with only --allow differing."""
import argparse, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser()
for k in ("run", "ref", "case", "ref_case"): ap.add_argument("--" + k.replace("_", "-"), required=True)
ap.add_argument("--kv", type=float, default=0.5); ap.add_argument("--hz", type=float, default=0.01); ap.add_argument("--mw", type=float, default=30.0)
ap.add_argument("--trip", type=float, default=0.02); ap.add_argument("--diff-ref", default=""); ap.add_argument("--allow", default="")
A = ap.parse_args()
W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); R = os.environ.get("PSCAD_RUNS", os.path.join(W, "v2_runs"))
WANT = {"BRKE1NW": (1688.9, 1520.0), "BRKG4": (1611.1, 570.0), "BRKG8": (1666.7, 600.0)}
bad = []
def miss(msg): bad.append(msg); print("MISS " + msg)


def read(run, case):
    d = os.path.join(R, run)
    t, c = load(d, "v2"); t = np.asarray(t, float)
    s = re.sub(r"&\s*\n\s*&", "", open(os.path.join(W, case, "v2.gf81_x86", "Main.f"), encoding="latin-1").read())
    infx = open(os.path.join(d, "v2.infx"), encoding="latin-1").read(); ci = {}
    for q in re.finditer(r'name="[^"]*?((?:SyncUnit|PumpUnit)\(\d+\))[^"]*"[^>]*?index="(\d+)"', infx): ci[q[1]] = min(int(q[2]), ci.get(q[1], 10 ** 9))
    units = {}
    for kind in ("SyncUnit", "PumpUnit"):
        calls = []
        for x in re.findall(rf"CALL {kind}Dyn\((.*?)\)\s*\n", s, flags=re.S):
            v = [y.strip() for y in x.split(",")]; i = next(k for k, y in enumerate(v) if re.match(r"-?\d+\.\d", y))   # Sbase
            calls.append((float(v[i]), float(v[i + 5])))                                                               # Sbase, P0
        names = sorted((u for u in ci if u.startswith(kind + "(")), key=ci.get)
        if len(names) != len(calls): sys.exit(f"{run}: {len(names)} {kind} channel groups, {len(calls)} calls in {case}")
        for u, (sb, p0) in zip(names, calls): units[(kind, sb, p0)] = u
    return t, {k: np.asarray(v, float) for k, v in c.items()}, units


def changes(t, x, level=0.5):
    y = x > level; i = np.flatnonzero(y[1:] != y[:-1]) + 1
    return [float(t[k]) for k in i]


def disconnected(t, c, u):
    """first time (t >= 1 s) from which P and Q stay below 0.001 pu for 0.05 s"""
    z = (np.abs(c[u + ":POUT"]) < 1e-3) & (np.abs(c[u + ":QOUT"]) < 1e-3) & (t >= 1.0)
    n = max(2, int(round(0.05 / np.median(np.diff(t))))); run = np.convolve(z, np.ones(n), "valid") >= n
    i = np.flatnonzero(run)
    return float(t[i[0]]) if len(i) else None


def events(t, c, units):
    ev = {}
    for k in c:
        if re.match(r"RES_Plant\(\d+\):(TRIP|STGSH)$", k):
            x = c[k]; i = np.flatnonzero((np.abs(np.diff(x)) > 0.05) & (t[1:] >= 1.0)) + 1
            if len(i): ev[k] = [float(t[j]) for n, j in enumerate(i) if n == 0 or t[j] - t[i[n - 1]] > 0.02]
        elif re.match(r"BRK[A-Z0-9]*$", k):
            e = [x for x in changes(t, c[k]) if x >= 1.0]
            if e: ev[k] = e
    for (kind, sb, p0), u in units.items():
        off = disconnected(t, c, u)
        if off is not None and abs(p0) > 1: ev[f"off {kind} {p0:g} MW"] = [off]
    return ev


t, c, U = read(A.run, A.case); t0, c0, U0 = read(A.ref, A.ref_case)
lo, hi = max(t[0], t0[0]), min(t[-1], t0[-1])
print(f"{A.run} against {A.ref}: t {lo:.2f} to {hi:.2f} (r {lo - 12:.2f} to {hi - 12:.2f})")
if t[-1] < t0[-1] - 0.02: miss(f"record ends at t {t[-1]:.3f}, the reference at {t0[-1]:.3f}")
ev, ev0 = events(t, c, U), events(t0, c0, U0)
# trips (the pump units are compared by total power below; M5 / M6 are one unit in the run)
skip = lambda k: k.startswith("off PumpUnit")
for k in sorted(set(ev) | set(ev0)):
    a, b = ev.get(k, []), ev0.get(k, [])
    if skip(k): continue
    if len(a) != len(b) or any(abs(x - y) > A.trip for x, y in zip(a, b)): miss(f"trip {k}: run {[round(x, 3) for x in a]} ref {[round(x, 3) for x in b]}")
print(f"trips / switchings: {sum(len(v) for v in ev.values())} in the run, {sum(len(v) for v in ev0.values())} in the reference")
sw = sorted({x for e in (ev, ev0) for v in e.values() for x in v})
def quiet(g):
    m = (g >= lo) & (g <= hi)
    for x in sw: m &= np.abs(g - x) > 0.1
    return m
def smooth(tt, x, w=0.06):
    n = max(1, int(round(w / np.median(np.diff(tt))))); return np.convolve(np.pad(x, (n // 2, n - 1 - n // 2), mode="edge"), np.ones(n) / n, "valid")
def cmp(label, g, a, b, lim, unit, start=0.5):
    m = quiet(g) & (g >= lo + start) & np.isfinite(a) & np.isfinite(b)
    if not m.any(): miss(f"{label}: nothing to compare"); return
    d = np.abs(a - b)[m]; i = int(np.argmax(d)); at = g[m][i]
    print(f"  {label:34s} max difference {d[i]:9.4f} {unit} at t {at:.3f} (limit {lim:g})")
    if d[i] > lim: miss(f"{label}: {d[i]:.4f} {unit} at t {at:.3f} (r {at - 12:.3f}), limit {lim:g}; run {a[m][i]:.4f} ref {b[m][i]:.4f}")
def car(tt, cc):
    p = pmu(tt, *(cc[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3); return p["t"], p["V"]
tc, v = car(t, c); tc0, v0 = car(t0, c0)
cmp("Carmona rms", tc, v, np.interp(tc, tc0, v0), A.kv, "kV")
freq = lambda cc: np.median([cc[k] for k in cc if re.match(r"SyncUnit\(\d+\):Wspd$", k)], axis=0) / (2 * np.pi)
cmp("frequency", t, freq(c), np.interp(t, t0, freq(c0)), A.hz, "Hz")
cmp("France exchange PFR", t, smooth(t, c["PFR"]), np.interp(t, t0, smooth(t0, c0["PFR"])), A.mw, "MW")
# dormancy of the new breakers
for name, (sb, p0) in WANT.items():
    u, u0 = U[("SyncUnit", sb, p0)], U0[("SyncUnit", sb, p0)]; off = disconnected(t, c, u)
    if off is not None: miss(f"{name}: unit {p0:g} MW disconnected from t {off:.3f}")
    for q in ("POUT", "QOUT"):
        a, b = c[u + ":" + q], np.interp(t, t0, c0[u0 + ":" + q]); m = quiet(t); d = np.abs(a - b)[m]
        print(f"  {name} {q} max difference {d.max():.4f} pu (limit 0.02), t {t[m][int(np.argmax(d))]:.3f}")
        if d.max() > 0.02: miss(f"{name} {q}: {d.max():.4f} pu from the reference at t {t[m][int(np.argmax(d))]:.3f}")
def pt(tt, cc, uu):
    return sum(cc[u + ":POUT"] * sb for (kind, sb, p0), u in uu.items() if kind == "PumpUnit" and round(p0) in (-438, -470, -908))
cmp("PT pumps M5 + M6", t, smooth(t, pt(t, c, U)), np.interp(t, t0, smooth(t0, pt(t0, c0, U0))), A.mw, "MW", start=1.0)
if A.diff_ref:
    r = subprocess.run([sys.executable, os.path.join(HERE, "verify_case.py"), "--pscx", os.path.join(W, A.case, "v2.pscx"), "--ref",
                        os.path.join(W, A.diff_ref, "v2.pscx"), "--allow", A.allow], capture_output=True, text=True)
    print("\n".join(x for x in r.stdout.splitlines() if x.startswith(("FAIL", "full diff", "verify_case"))))
    if r.returncode: miss(f"case diff: {A.case} differs from {A.diff_ref} beyond the allowed list")
print("chain_check:", "PASS" if not bad else f"{len(bad)} MISS"); sys.exit(1 if bad else 0)
