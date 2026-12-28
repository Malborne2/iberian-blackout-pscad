"""Settling after the generator powers are changed suddenly inside a running state (RUNLOG sec 69, agent claude-paper), swing model.
usage: power_step_test.py <record A> <record B, wanted powers> [fraction of the change per step, e.g. 1 or 0.5]   both records at r 0-1. Unit mechanical power and renewable output of A are moved to those of B at once; prints how exchange, voltages and unit powers approach B."""
import sys, os, numpy as np, swing_free as sf, snap_setpoint as sp
if __name__ == "__main__":
    r0 = float(os.environ.get("R0", ".5")); fr = float(os.environ.get("FRAC", "1")); A0, B = (sf.prep(x, .5) for x in sys.argv[1:3]); A = sf.prep(sys.argv[1], r0) if r0 != .5 else A0; d = []   # R0: time of the change in the old record; FRAC: share of it
    for u, u0, w in zip(A["U"], A0["U"], B["U"]):
        assert u["Sbase"] == w["Sbase"], u["lab"]
        if u["lab"] not in ("RT_17", "RT_18"): dm = fr * ((w["Tm"] - w["DPG"]) - (u0["Tm"] - u0["DPG"])); u["Tm"] += dm; d.append(dm * u["Sbase"])
    if len(sys.argv) > 3:                                        # full copy: exciter and reactive references as in snap_setpoint.py: <settled snp A> <settled snp B> <case A> <case B>
        L = [sp.R(q) for q in sys.argv[3:5]]; F = sp.sec(L[0], "STOF"); S = [sp.slots(q)[0] for q in sys.argv[5:7]]; seq = {}
        for i, (lab, k, v) in enumerate(S[0]): seq.setdefault(lab, []).append((v, sp.val(L[1], F[k - 1]) - sp.val(L[0], F[k - 1])))
        for u in A["U"]:
            key = [q for q in seq if q.startswith("SyncUnit " + u["lab"] + " ") or q.startswith("PumpUnit") and u.get("pump") and abs(float(q.split("P0=")[1]) - u.get("P0", 1e9)) < 1e-3]
            if len(key) != 1: print("no single match", u["lab"], u.get("P0"), key); continue
            z = dict(seq[key[0]]); u["dVref"] = fr * z["RT_7"]; u["QERR"] += fr * (z.get("QH", 0.0) + u.get("Kdrp", 0.0) * z.get("VH", 0.0))
        print("largest reference steps", sorted(((round(u.get("dVref", 0), 3), u["lab"]) for u in A["U"]), key=lambda z: -abs(z[0]))[:4])
    for x, x0, y in zip(A["R"], A0["R"], B["R"]): x["rf"] = np.full(len(x["rf"]), 1 + fr * (y["p"] / x0["p"] - 1) if abs(x0["p"]) > .01 else 1.0); x["sh"] = np.ones(len(x["sh"]))
    q = sf.simulate(A, {"ff": 1}, r0 + 20); o = q["o"]; r = o[:, 0]; print(f"units {sum(d):+.0f} MW, largest {max(d, key=abs):+.0f}; {q.get('err', '')} log {q.get('log', [])[:4]}")
    C = sf.COL; print("t after     export    f    " + "    ".join(C[3:9])); print("  B     ", f"{B['pf'][:200].mean():6.0f} {B['f'][:200].mean():7.3f} " + " ".join(f"{B['rec'][b][:200].mean() if b in B['rec'] and B['rec'][b] is not None else float('nan'):6.1f}" for b in C[3:9]))
    for s in (0.01, .5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 18, 19.9): i = int(np.searchsorted(r, r[0] + s)); w = o[max(0, i - 15):i + 15]; print(f"{s:6.2f}   {w[:, 1].mean():6.0f} {w[:, 2].mean():7.3f} " + " ".join(f"{w[:, k].mean():6.1f}" for k in range(3, 9)))
