r"""Gate after a stage of a chain that must reproduce a reference chain (order: paper session 2026-12-28, v97 and v97r26).

usage: python iberia_eq/pscad/chain_check.py --run v97a --ref v80a --case v97 --ref-case v80 [--diff-ref <case> --allow <list>]
Compared at the same simulation times (the run's samples, the reference interpolated), as rolling 2 s means of the difference,
samples within +-0.1 s of a switching left out (paper session 2026-12-28, claude-paper sec 140: single moments are too noisy).
Exit 1 only for: a different trip list (RES plant TRIP / STGSH, BRK* channels, unit disconnections), a trip moved by more than
--trip s, a breaker unit of patch_v97 (1,520 / 570 / 600 MW) disconnected, Carmona more than --kv-fail kV off, a record that
ends before the reference's, or (--diff-ref) a case difference outside --allow.
Warning only (exit 0): Carmona > --kv, frequency > --hz, France exchange or PT pump power > --mw, breaker unit P or Q > --pu."""
import argparse, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu
ap = argparse.ArgumentParser()
for k in ("run", "ref", "case", "ref_case"): ap.add_argument("--" + k.replace("_", "-"), required=True)
ap.add_argument("--kv", type=float, default=1.0); ap.add_argument("--hz", type=float, default=0.01); ap.add_argument("--mw", type=float, default=60.0)
ap.add_argument("--kv-fail", type=float, default=2.0); ap.add_argument("--pu", type=float, default=0.05); ap.add_argument("--trip", type=float, default=0.5); ap.add_argument("--vt", type=float, default=0.0015); ap.add_argument("--diff-ref", default=""); ap.add_argument("--allow", default="")
A = ap.parse_args()
W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); R = os.environ.get("PSCAD_RUNS", os.path.join(W, "v2_runs"))
WANT = {"BRKE1NW": (1688.9, 1520.0), "BRKG4": (1611.1, 570.0), "BRKG8": (1666.7, 600.0)}
bad = []
warns = []
def miss(msg): bad.append(msg); print("MISS " + msg)
def warn(msg): warns.append(msg); print("WARNING " + msg)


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
def rolled(g, a, b, start):
    """rolling 2 s mean of a - b (whole record if shorter), switching samples left out; returns (times, mean difference)"""
    m = (g >= lo + start) & (g <= hi); gg = g[m]; d = (a - b)[m]; ok = quiet(g)[m] & np.isfinite(d)
    if not ok.any(): return gg[:0], d[:0]
    n = min(len(gg), max(1, int(round(2.0 / np.median(np.diff(gg))))))
    s_ = np.concatenate([[0.0], np.cumsum(np.where(ok, d, 0.0))]); k = np.concatenate([[0], np.cumsum(ok)])
    num, cnt = s_[n:] - s_[:-n], k[n:] - k[:-n]; t_ = gg[n - 1:]
    return t_[cnt > 0], (num[cnt > 0] / cnt[cnt > 0])
def cmp(label, g, a, b, lim, unit, start=0.5, fail=None):
    tt, d = rolled(g, a, b, start)
    if not len(d): miss(f"{label}: nothing to compare"); return
    i = int(np.argmax(np.abs(d))); v_, at = d[i], tt[i]
    print(f"  {label:34s} 2 s mean difference, largest {v_:+9.4f} {unit} at t {at:.3f} (warn {lim:g}{'' if fail is None else f', fail {fail:g}'})")
    if fail is not None and abs(v_) > fail: miss(f"{label}: {v_:+.4f} {unit} at t {at:.3f} (r {at - 12:.3f}), limit {fail:g}")
    elif abs(v_) > lim: warn(f"{label}: {v_:+.4f} {unit} at t {at:.3f} (r {at - 12:.3f}), limit {lim:g}")
def car(tt, cc):
    p = pmu(tt, *(cc[f"V_CAR[{k}]"] for k in (1, 2, 3)), cycles=3); return p["t"], p["V"]
tc, v = car(t, c); tc0, v0 = car(t0, c0)
cmp("Carmona rms", tc, v, np.interp(tc, tc0, v0), A.kv, "kV", fail=A.kv_fail)
freq = lambda cc: np.median([cc[k] for k in cc if re.match(r"SyncUnit\(\d+\):Wspd$", k)], axis=0) / (2 * np.pi)
cmp("frequency", t, freq(c), np.interp(t, t0, freq(c0)), A.hz, "Hz")
cmp("France exchange PFR", t, smooth(t, c["PFR"]), np.interp(t, t0, smooth(t0, c0["PFR"])), A.mw, "MW")
# dormancy of the new breakers
for name, (sb, p0) in WANT.items():
    u, u0 = U[("SyncUnit", sb, p0)], U0[("SyncUnit", sb, p0)]; off = disconnected(t, c, u)
    if off is not None: miss(f"{name}: unit {p0:g} MW disconnected from t {off:.3f}")
    for q in ("POUT", "QOUT"): cmp(f"{name} {q}", t, c[u + ":" + q], np.interp(t, t0, c0[u0 + ":" + q]), A.pu, "pu")
def pt(tt, cc, uu):
    return sum(cc[u + ":POUT"] * sb for (kind, sb, p0), u in uu.items() if kind == "PumpUnit" and round(p0) in (-438, -470, -908))
cmp("PT pumps M5 + M6", t, smooth(t, pt(t, c, U)), np.interp(t, t0, smooth(t0, pt(t0, c0, U0))), A.mw, "MW", start=1.0)
if A.diff_ref:
    allow = ",".join(x for x in A.allow.split(",") if not re.fullmatch(r"RES_Plant\.Vt\d", x))     # derived thresholds are bounded below, not just allowed
    r = subprocess.run([sys.executable, os.path.join(HERE, "verify_case.py"), "--pscx", os.path.join(W, A.case, "v2.pscx"), "--ref",
                        os.path.join(W, A.diff_ref, "v2.pscx"), "--allow", allow], capture_output=True, text=True)
    if not re.search(r"^full diff", r.stdout, flags=re.M): miss(f"case diff did not run: {(r.stdout + r.stderr)[-300:]}")
    for ln in r.stdout.splitlines():
        if ln.startswith("full diff"): print(ln); continue
        if not ln.startswith("FAIL"): continue
        m = re.match(r"FAIL RES_Plant\s*: (.*)$", ln); ch = [re.fullmatch(r"(Vt[123]) ([\d.]+) -> ([\d.]+)", x.strip()) for x in m[1].split(";")] if m else [None]
        if all(ch) and all(abs(float(x[3]) - float(x[2])) <= A.vt + 1e-9 for x in ch): print("  derived threshold " + ln[5:])
        else: miss("case diff: " + ln[5:])
print("chain_check:", "PASS" if not bad else f"{len(bad)} MISS", f"({len(warns)} warnings)"); sys.exit(1 if bad else 0)
