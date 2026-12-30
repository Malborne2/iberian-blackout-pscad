r"""What lifts the voltage after r 66: change of each machine, RES plant and voltage between two windows of a G record (RUNLOG sec 188, claude-paper).
usage: python rise_ledger.py <run> [a0 a1 b0 b1]   (default 60 65 69 75). Q in Mvar, + = more delivered to the grid; DVR = slow Q control output [pu];
"own" = part of a machine's Q change that its voltage reference (VREFO) moved, not its reaction to the voltage."""
import re, sys, numpy as np; from legacy_out import load
W = "C:/PSCAD_work/claude-main"; run = sys.argv[1]; w = [float(x) for x in sys.argv[2:6]] or [60, 65, 69, 75]; bf = f"{W}/{run[:-1]}/v2.gf81_x86"
t, c = load(f"{W}/v2_runs/{run}", "v2"); r = np.asarray(t) - 12; A, B = [(r >= x) & (r < y) for x, y in (w[:2], w[2:])]
d = lambda k: (lambda v: (v[A].mean(), v[B].mean() - v[A].mean()))(np.asarray(c[k], float)[:len(r)])
fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read()); mp = open(bf + "/v2.map", encoding="latin-1").read()
for kind in ("SyncUnit", "PumpUnit", "RES_Plant"):
    calls = [[q.strip() for q in a.split(",")] for a in re.findall(rf"CALL {kind}Dyn\((.*?)\)\s*\n", fs, flags=re.S)]; order = list(dict.fromkeys(re.findall(rf'Path="Main.0..({kind}.\d+.):', mp)))
    if not calls: print(kind, "no calls found"); continue
    print(f"{kind}: {len(calls)} calls, {len(order)} instances; first call args {calls[0][:9]}"); tot = 0
    for n, a in zip(order, calls):
        nums = [float(x.replace("D", "E")) for x in a if re.fullmatch(r"-?\d+\.?\d*(?:[EeD][-+]?\d+)?", x)]; S = max(nums[:3]) if nums else float("nan"); o = []
        for ch in ("QOUT", "POUT", "DVR", "VREFO", "QERR", "ID", "IQ", "VDF"):
            if f"{n}:{ch}" in c: x, y = d(f"{n}:{ch}"); o.append(f"{ch} {x:.4g} {y:+.3g}" + (f" = {y * S:+.0f} Mvar" if ch == "QOUT" else "")); tot += y * S if ch == "QOUT" else 0
        print(f"  {n:14s} S {S:7.0f} " + "; ".join(o))
    print(f"  total {kind} dQ {tot:+.0f} Mvar")
V = {}
for k in c:
    m = re.fullmatch(r"V_(\w+)\[1\]", k)
    if m and all(f"V_{m[1]}[{i}]" in c for i in (1, 2, 3)):
        q = np.sqrt(sum(np.asarray(c[f"V_{m[1]}[{i}]"], float)[:len(r)] ** 2 for i in (1, 2, 3))); V[m[1]] = (q[A].mean(), q[B].mean() / q[A].mean() - 1)
print("voltage change [%]: " + " ".join(f"{k} {100 * y:+.2f}" for k, (x, y) in sorted(V.items(), key=lambda z: -z[1][1])))
for k in ("PFR", "QFR", "M_ES", "M_PT", "PVF_CAT", "PVF_MAD", "PVr_CAT", "PVr_MAD", "DRS", "MHV"):
    if k in c: print(f"{k} {d(k)[0]:.4g} {d(k)[1]:+.3g}", end="; ")
