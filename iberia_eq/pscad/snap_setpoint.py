"""Moves the operating point of a new design into an existing EMTDC snapshot (RUNLOG sec 69, agent claude-paper). Screening only.
Every value that a sample-and-hold block captured at the release of a machine (mechanical power PMH, exciter reference RT_7, reactive reference QH, stabiliser VH) is
copied from a settled snapshot of the new design (stage A, about 1 h) into the later snapshot of the old design. Currents, angles, fluxes and converter states stay; the grid moves to the new point in the run.
Renewable orders (upramp Y2, fixed values) move with the same rule: the final value of a ramp that has ended. Slots come from PSCAD's own Fortran (CALL order, storage offsets), never by value search alone.
usage: snap_setpoint.py --snp <old design, later>.snp --donor-old <old design, settled>.snp --donor-new <new design, settled>.snp --case-old <v2.gf81_x86> --case-new <v2.gf81_x86> [--out out.snp] [--frac 1.0]
Checks: same build order; each held value in the state equals donor-old (it is held, so it may not have moved), else REFUSED."""
import argparse, hashlib, json, os, re, sys, numpy as np
R = lambda p: open(p, "rb").read().decode("latin1").split("\r\n"); fl = lambda t: float(t.replace("D", "E"))
def sec(L, n):
    i = next(i for i, x in enumerate(L) if re.match(rf"\s*!\s*{n}\s*:", x)); o = []
    for k in range(i + 1, len(L)):
        if L[k].strip().startswith("!") or not L[k].strip(): break
        o += [(k, m) for m in range(len(L[k].split()))]
    return o
val = lambda L, p: fl(L[p[0]].split()[p[1]])
def g24(v):
    """gfortran G24.16E3, the format EMTDC writes; READSTORS reads fixed columns: 8 fields of 24 characters, one blank between"""
    if v == 0: return ("-" if np.signbit(v) else "").rjust(2) + "0.000000000000000" + " " * 5
    m, e = f"{abs(v):.15E}".split("E"); e = int(e) + 1; d = m.replace(".", ""); s = "-" if v < 0 else ""
    if 0 <= e <= 16: return (s + (d[:e] or "0") + "." + d[e:]).rjust(19) + " " * 5
    return f"{s}0.{d}E{e:+04d}".rjust(24)
def put(L, p, v):
    i, m = p; x = L[i]; b = 25 * m; assert x[b:b + 24].strip() == x.split()[m], f"line {i + 1}: not on the 25-column grid"
    L[i] = x[:b] + g24(v) + x[b + 24:]
def slots(case):
    """[(label, STOF offset, name)] of every sample-and-hold output, in call order"""
    f = {k: re.sub(r"&\s*\n\s*&", "", open(os.path.join(case, k + ".f"), encoding="latin1").read()) for k in ("Main", "SyncUnit", "PumpUnit", "RES_Plant", "DS")}; n, h = {}, {}
    for k, t in f.items():
        d = t[t.index(f"SUBROUTINE {k}Dyn"):]; m = re.search(r"NSTOF\s*=\s*NSTOF\s*\+\s*(\d+)", d[:d.index("END\n") if "END\n" in d else None]); n[k] = int(m[1]) if m else 0
        h[k] = [(v, int(re.search(rf"\b{v}\s*=\s*STOF\(ISTOF \+ (\d+)\)", d)[1])) for v in re.findall(r"CALL SANDH2\([^\n]*,\s*(\w+)\)", d[:d.index("SUBROUTINE", 20)])]
    b, o = n["Main"], []
    for i, (k, a) in enumerate(re.findall(r"CALL (SyncUnit|PumpUnit|RES_Plant|DS)Dyn\(([^)]*)\)", f["Main"])):
        a = [z.strip() for z in a.split(",")]; o += [(f"{k} {a[0]} P0={a[6] if len(a) > 6 else ''}", b + s, v) for v, s in h[k]]; b += n[k]
    return o, b, [tuple(map(float, z)) for z in re.findall(r"CALL RAMP1_CFG\(([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+)\)", f["Main"])]
OFF = {"SyncUnit": {"PMH": 0, "QH": 2, "RT_7": 389, "VH": 391}, "PumpUnit": {"RT_7": 0, "PMH": 379}}
def stor(L, so):
    """Index in STOR of the value each sample-and-hold block keeps for itself. PSCAD writes the STOF slot from it at EVERY step, so this copy is the one that counts (RUNLOG sec 166).
    Found by the exact value of the first block of a unit, checked by the fixed distances within a unit and by the call order; anything else is REFUSED."""
    F, X = sec(L, "STOF"), sec(L, "STOR"); xs = np.array([val(L, p) for p in X]); o, base, last = [], None, None
    for lab, i, v in so:
        k = lab.split()[0]; d = OFF[k][v] if k in OFF and v in OFF[k] else sys.exit(f"REFUSED: no STOR distance known for {lab} {v}"); x = val(L, F[i - 1])
        if d == 0:
            h = [q for q in np.flatnonzero(xs == x) if last is None or q > last]
            if not h: sys.exit(f"REFUSED: {lab} {v}: held value not in STOR")
            base = int(h[0])
        if xs[base + d] != x: sys.exit(f"REFUSED: {lab} {v}: STOR distance {d} does not hold the value")
        last = base + d; o.append(last)
    if len(set(o)) != len(so): sys.exit("REFUSED: STOR places not unique")
    return X, o
def main(a):
    S, O, N = R(a.snp), R(a.donor_old), R(a.donor_new); so, nb, ro = slots(a.case_old); sn, nn, rn = slots(a.case_new)
    if [z[1:] for z in so] != [z[1:] for z in sn] or not len(S) == len(O) == len(N): sys.exit("REFUSED: other build order or dimensions")
    F = sec(S, "STOF"); G = sec(S, "STORF"); print(f"{len(so)} held values, storage {nb} of {len(F)}")
    if nb > len(F): sys.exit("REFUSED: storage count does not fit")
    gs, go, gn = (np.array([val(L, p) for p in G]) for L in (S, O, N)); T = list(S); bad = 0; mv = 0; H, hs = stor(S, so)
    if hs != stor(O, so)[1] or hs != stor(N, sn)[1]: sys.exit("REFUSED: STOR places differ between the snapshots")
    for (lab, i, v), (lb, _, _), q0 in zip(so, sn, hs):
        s, o, n = (val(L, F[i - 1]) for L in (S, O, N)); hit = np.flatnonzero((gs == s) & (go == o) & (gn == n)) if o != n else []
        ok = abs(s - o) < 1e-9; bad += not ok
        if o != n or not ok: a.verbose and print(f"{lb:30s} {v:5s} state {s:+.5f} old {o:+.5f} new {n:+.5f} {'' if ok else 'NOT HELD'} copies in STORF {len(hit)}")
        if ok and o != n:
            x = s + a.frac * (n - s); put(T, F[i - 1], x); put(T, H[q0], x); mv += 1
            for q in hit: put(T, G[q], x)
    d = [(k, x, y) for k, (x, y) in enumerate(zip(ro, rn)) if x != y]; done = 0; ratio = []
    for y0, y1 in sorted({(x[3], y[3]) for _, x, y in d}):       # frozen ramp ends: value pairs that differ between the donors exactly as in the two builds
        for n_, V in (("STORF", G), ("STOF", F), ("RTCF", sec(S, "RTCF"))):
            for p in V:
                s, o, w = val(S, p), val(O, p), val(N, p)
                if o != w and abs(o - y0) < 1e-6 and abs(w - y1) < 1e-6:
                    if abs(s - o) < 1e-9: put(T, p, s + a.frac * (w - s)); done += 1
                    else: ratio.append(s / o)                     # ramp output times the common renewable ramp: PSCAD recalculates it every step
    if ratio:
        print(f"{len(ratio)} derived renewable values, state / settled {min(ratio):.6f}-{max(ratio):.6f} (one common factor expected), recalculated in the run"); bad += max(ratio) - min(ratio) > 1e-6
    if d and done != 2 * len(d): print("ramp ends found", done, "expected", 2 * len(d)); bad += 1
    print(f"ramps that differ {len(d)}, stored ramp values moved {done}; setpoints moved {mv}; problems {bad}")
    if bad: sys.exit("REFUSED: values that should be held are not")
    if a.out: open(a.out, "wb").write("\r\n".join(T).encode("latin1")); print("written", a.out, "lines changed", sum(x != y for x, y in zip(S, T)))
    if a.report:                                                 # for snap_gate: the check is repeated by running this tool again with the same inputs and comparing the sha256
        h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest(); q = {k: os.path.abspath(getattr(a, k)).replace("\\", "/") for k in ("snp", "donor_old", "donor_new", "case_old", "case_new")}
        json.dump({"tool": "snap_setpoint", "sha256": h(a.out), "old_case": os.path.dirname(q["case_old"]), "new_case": os.path.dirname(q["case_new"]), "inputs": q, "inputs_sha256": {k: h(q[k]) for k in ("snp", "donor_old", "donor_new")}, "frac": a.frac, "covers": ["SyncUnit.Pmec", "SyncUnit.P0", "SyncUnit.Q0", "SyncUnit.V0", "SyncUnit.Ph0", "PumpUnit.V0", "PumpUnit.Ph0", "upramp.Y2"]}, open(a.report, "w"), indent=1); print("report", a.report)
if __name__ == "__main__":
    p = argparse.ArgumentParser(); [p.add_argument("--" + k, required=True) for k in ("snp", "donor-old", "donor-new", "case-old", "case-new")]; p.add_argument("--out"); p.add_argument("--report"); p.add_argument("--verbose", action="store_true"); p.add_argument("--frac", type=float, default=1.0); main(p.parse_args())
