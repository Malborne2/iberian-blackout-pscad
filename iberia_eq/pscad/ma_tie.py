r"""Morocco tie of PSCAD records: P / Q taken from Spain at the MA-B end, Moroccan 400 kV voltage, and the Moroccan unit's regulator signals (RUNLOG S34 sec 222).
usage: python iberia_eq\pscad\ma_tie.py <run> [<run> ..]   (env PSCAD_RUNS; AT=r1,r2,.. sets the times). Line L29: R 2 ohm, X 2 pi 50 x 0.0805324 ohm (built case); + = Spain to Morocco. Unit found by its P0 argument (4033 MW) in Main.f."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
Z = 2 + 1j * 2 * np.pi * 50 * 0.0805324; a = np.exp(2j * np.pi / 3); T = [0, 2, 10, 20, 30, 40, 50, 54, 56.5, 58, 60, 65, 70, 75, 76.2, 77, 78, 78.5, 79, 79.5, 80, 80.2, 80.28]
if os.environ.get("AT"): T = [float(x) for x in os.environ["AT"].split(",")]
def unit(run):
    w = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); o = []
    for x in re.findall(r'Path="Main.0..(SyncUnit.\d+.):', open(os.path.join(w, "v2.map"), encoding="latin-1").read()):
        if x not in o: o.append(x)
    f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(w, "Main.f"), encoding="latin-1").read()); A = re.findall(r"CALL SyncUnitDyn.(.*?).\s*\n", f, flags=re.S)
    return next((i for i, v in zip(o, A) if "4033" in v), None)
for run in sys.argv[1:]:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; G = [x for x in T if r[0] + .1 < x < r[-1] - .05]; R = {k: [] for k in ("P", "Q", "VB", "VM")}
    def ph(b, x):
        m = (r > x - .04) & (r <= x); e = np.exp(-2j * np.pi * 50 * t[m]); X = [2 * np.mean(c[f"V_{b}[{k}]"][m] * e) for k in (1, 2, 3)]; return (X[0] + a * X[1] + a * a * X[2]) / 3
    for x in G: A, B = ph("MA_B", x), ph("MA", x); S = 1.5 * A * np.conj((A - B) / Z); R["P"].append(S.real); R["Q"].append(S.imag); R["VB"].append(abs(A) * 1.2247); R["VM"].append(abs(B) * 1.2247)
    print(f"{run}\n{'r':10s}" + "".join(f"{x:8.2f}" for x in G)); [print(f"{k:10s}" + "".join(f"{y:8.0f}" for y in v)) for k, v in R.items()]
    w = lambda y, x: float(np.mean(y[np.abs(r - x) < .03])); u = unit(run)
    print("Moroccan unit (P0 4033):", u, sorted({k.split(":")[1] for k in c if k.startswith(str(u))}))
    for s in ("POUT", "QOUT", "QERR", "DVR", "VREFO", "EFD0ch", "DPGOV"):
        if f"{u}:{s}" in c: print(f"{s:10s}" + "".join(f"{w(c[f'{u}:{s}'], x):8.3f}" for x in G))
