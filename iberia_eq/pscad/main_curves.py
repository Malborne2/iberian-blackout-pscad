r"""Compact copy of the curves that every figure and score needs, for records that are deleted afterwards (RUNLOG sec 211, claude-paper).
usage: main_curves.py <out folder> <record folder> ... [--jobs 3]
Per record <out>/<run>.npz: t (5 ms means), 400 kV bus voltages as kV (V_<bus>, three phases joined), PFR (AC exchange, both circuits), QFR, HVDC and frequency
channels, speed and power of all units, and every relay trip time (T_*: first time above 0.5, full resolution). Reads only the .out files needed. Read back and checked."""
import sys, os, re, numpy as np, pandas as pd, xml.etree.ElementTree as ET; from concurrent.futures import ProcessPoolExecutor
KEEP = re.compile(r"^(PFR|PFRB|QFR|QFRB|PHV.*|MHV|AMC|BRKFR|OOS|RF_[SN]|F_.*|FES|FPT|FFR|(SyncUnit|PumpUnit)\(\d+\):(Wspd|POUT|QOUT)|RES_Plant\(\d+\):(POUT|P|PM|PT|VMF|VDF))$")
def one(a):
    out, d = a; run = os.path.basename(os.path.normpath(d)); own = os.path.join(d, "v2.npz")
    if not os.path.exists(os.path.join(d, "v2.infx")): return f"{run}: no raw record" + (" (v2.npz there)" if os.path.exists(own) else "")
    I = {}
    for x in ET.parse(os.path.join(d, "v2.infx")).getroot().iter("Analog"):
        n = re.sub(r"^Main\(0\)[:\\]", "", x.get("name")); k = int(x.get("dim", "1")); i = int(x.get("index"))
        for j in range(k): I[n if k == 1 else f"{n}[{j+1}]"] = i + j
    use = [n for n in I if re.match(r"V_\w+\[[123]\]$", n) or KEEP.match(n) or n.startswith("T_")]; F = {}
    for n in use: F.setdefault((I[n] - 1) // 10, []).append(n)
    C = {}; t = None
    for f, L in F.items():
        D = pd.read_csv(os.path.join(d, f"v2_{f+1:02d}.out"), sep=r"\s+", skiprows=1, header=None, usecols=[0] + sorted({(I[n] - 1) % 10 + 1 for n in L}), dtype=np.float64)
        t = D[0].to_numpy() if t is None or len(D) < len(t) else t
        for n in L: C[n] = D[(I[n] - 1) % 10 + 1].to_numpy()
    m = len(t) // 5; g = lambda y: y[:m * 5].reshape(m, 5).mean(1).astype(np.float32); o = {"t": t[:m * 5].reshape(m, 5).mean(1)}
    for n in [n for n in C if re.match(r"V_\w+\[1\]$", n)]: b = n[:-3]; o[b] = g(np.sqrt(sum(C[f"{b}[{i}]"][:len(t)] ** 2 for i in (1, 2, 3))))
    T = {n: float(t[np.argmax(C[n][:len(t)] > .5)]) if C[n][:len(t)].max() > .5 else np.nan for n in C if n.startswith("T_")}
    if "PFR" in C: o["PFR"] = g(C["PFR"][:len(t)] + (C["PFRB"][:len(t)] if "PFRB" in C else 0))
    for n in C:
        if not n.startswith(("V_", "T_", "PFR")): o[n] = g(C[n][:len(t)])
    p = os.path.join(out, run + ".npz"); np.savez_compressed(p, trips=np.array(sorted(T)), trip_t=np.array([T[k] for k in sorted(T)]), **o)
    with np.load(p) as z: assert all(np.array_equal(z[k], o[k], equal_nan=True) for k in o)
    return f"{run}: t {t[0]:.2f}-{t[-1]:.2f}, {len(o)-1} curves, {sum(np.isfinite(v) for v in T.values())} of {len(T)} relays tripped, {os.path.getsize(p)/1e6:.1f} MB"
if __name__ == "__main__":
    A = sys.argv[1:]; j = int(A[A.index("--jobs") + 1]) if "--jobs" in A else 3; A = [a for i, a in enumerate(A) if a != "--jobs" and (i == 0 or A[i - 1] != "--jobs")]; os.makedirs(A[0], exist_ok=True)
    with ProcessPoolExecutor(j) as e: [print(r, flush=True) for r in e.map(one, [(A[0], d) for d in A[1:]])]
