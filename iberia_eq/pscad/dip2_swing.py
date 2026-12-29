r"""Second dip after the Granada trip (r 61-64) in the phasor model swing_free.py, started at r 56.6 from a stage B2 record (RUNLOG sec 152, agent claude-paper).
usage: python dip2_swing.py <run> [--r0 56.6] [--to 70] [--par 7] [--out <dir>] [--var "name:key=val,..." ...]
keys: all keys of swing_free.py, and  U.<field>.<label|MA|IB|CE|ALL>=x  scale of a unit parameter (S.<field>.<...>=v sets the value; e.g. U.PSSK.MA=0, U.H.CE=2, U.Kgov.IB=0.5)
Score over the full curve ("shape" = the same without a constant offset): rms of Carmona (error against the report Fig 1-8, level removed at the start) over r 57.3-66 and of the difference to the PSCAD record; the record is the reference of the 'pscad' line."""
import argparse, copy, os, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "..", "rms")]
import swing_free as sf
CE = ("RT_17", "RT_18")
def who(D, s):
    U = D["U"]; ib = [i for i, u in enumerate(U) if not u["pump"] and u["lab"] not in CE and u["PSSK"] <= 50 and u["bus"] not in ("MA", "MA-B", "Morocco term")]
    if s == "MA": return [i for i, u in enumerate(U) if u["bus"] in ("MA", "MA-B", "Morocco term")]
    return ib if s == "IB" else [i for i, u in enumerate(U) if u["lab"] in CE] if s == "CE" else list(range(len(U))) if s == "ALL" else [i for i, u in enumerate(U) if u["lab"] == s]
def init(run, r0): global D0; D0 = sf.prep(run, r0)
def job(a):
    nm, v, to = a; D = copy.deepcopy(D0); v = dict(v)
    for k in [k for k in v if k[:2] in ("U.", "S.")]:
        _, f, s = k.split("."); x = v.pop(k); I = who(D, s)
        if not I: return nm, dict(err=f"no unit for {s}")
        for i in I: D["U"][i][f] = x if k[0] == "S" else D["U"][i][f] * x
    try: return nm, sf.simulate(D, v, to)
    except Exception as e: return nm, dict(err=repr(e))
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--r0", type=float, default=56.6); ap.add_argument("--to", type=float, default=70); ap.add_argument("--par", type=int, default=7); ap.add_argument("--out"); ap.add_argument("--var", nargs="*", default=[]); A = ap.parse_args()
    import carmona_ref as CR; tc, vc = (np.asarray(x) for x in CR.fig18()); init(A.run, A.r0); D = D0; g = D["g"]; T = [57.6, 58.3, 59, 60, 61.1, 61.6, 62.5, 63.5, 64.5, 66]
    J = [("base", {}, A.to)] + [(z.split(":", 1)[0], {k: float(q) for k, q in (y.split("=") for y in z.split(":", 1)[1].split(","))}, A.to) for z in A.var]
    e = np.arange(57.3, 66, .02); rep = np.interp(e, tc, vc) - np.interp(56.8, tc, vc); sm = lambda y: np.convolve(np.pad(y, 10, "edge"), np.ones(21) / 21, "valid")
    pr = sm(D["rec"]["CAR"]); P0 = np.interp(56.8, g, pr); kv = 1 if P0 > 50 else 400; ps = (np.interp(e, g, pr) - P0) * kv
    def line(nm, y, f, p, ext=""): print(f"{nm:9s} rms to report {np.sqrt(np.mean((y - rep) ** 2)):5.2f} shape {np.std(y - rep):4.2f} to PSCAD {np.sqrt(np.mean((y - ps) ** 2)):5.2f} | CAR change " + " ".join(f"{np.interp(q, e, y):+5.1f}" for q in T) + f" | f mHz " + " ".join(f"{1000 * (np.interp(q, *f) - np.interp(56.8, *f)):+4.0f}" for q in (57.9, 60, 61.6, 63.2)) + " | exch " + " ".join(f"{np.interp(q, *p):6.0f}" for q in (58.4, 60, 61.6, 65)), ext)
    print(" " * 45 + "at r      " + " ".join(f"{q:5.1f}" for q in T)); print("report" + " " * 48 + " ".join(f"{np.interp(q, e, rep):+5.1f}" for q in T)); line("pscad", ps, (g, D["f"]), (g, D["pf"]))
    with ProcessPoolExecutor(min(A.par, len(J)), initializer=init, initargs=(A.run, A.r0)) as ex:
        for nm, q in ex.map(job, J):
            if "o" not in q or len(q["o"]) < 100: print(nm, q.get("err")); continue
            o = q["o"]; c = o[:, sf.COL.index("CAR")] if "CAR" in sf.COL else o[:, sf.COL.index("WAN")]; y = np.interp(e, o[:, 0], c) - np.interp(56.8, o[:, 0], c)
            line(nm, y, (o[:, 0], o[:, 2]), (o[:, 0], o[:, 1]), q.get("err", ""))
            if A.out: os.makedirs(A.out, exist_ok=True); np.save(os.path.join(A.out, f"{A.run}_{nm}.npy"), o)
