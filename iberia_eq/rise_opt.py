r"""Rise optimizer (RUNLOG S34 sec 134, claude-main): search unit droops / Q-holds and MAD-zone shunts in the droop-aware rise LF
(rise_droop_lf.run, per-unit D measured in v38k3fb1, k 0.75 = r 1 -> 54 driver; base within ~1 kV of PSCAD) for a higher
central (MAD) rise while the relay buses keep their base rise (Granada GRA-TS / GRA, BAD-TS, WAN, CYL, CAC: owner rule, no early
trips, r 0-78 curve kept). J = (dMAD - target)^2 + W * sum(d relay bus)^2 (+ small cost per changed lever). Random search,
then local refinement. Log: pscad/logs_s34/rise_opt.txt (all evaluated points); prints the top list.
usage: python iberia_eq\rise_opt.py [--target 4] [--w 4] [--n 300] [--par 6]
"""
import argparse, json, os, random, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--target", type=float, default=4.0); ap.add_argument("--w", type=float, default=4.0)
ap.add_argument("--n", type=int, default=300); ap.add_argument("--par", type=int, default=6); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--tag", default="")
A = ap.parse_known_args()[0]
SOUTH = ("GRA-TS", "BAD-TS", "WAN", "CAC", "GRA")
RELAY = ("GRA-TS", "GRA", "BAD-TS", "WAN", "CYL", "CAC"); UNITS = ("G1", "G2", "G3", "G4", "G5", "G6", "G7", "M1", "M2")
D0 = {k: min(max(v, 0.0), 0.06) for k, v in json.load(open(os.path.join(HERE, "droop_v38k3fb1.json"))).items() if v == v}
def ev(lev):
    os.environ.setdefault("RISE_K", "0.75")
    import rise_droop_lf as L
    DU = dict(D0)
    for u in UNITS:
        if f"d.{u}" in lev: DU[u] = D0.get(u, 0.0) * lev[f"d.{u}"] if lev[f"d.{u}"] < 5 else 0.05   # >= 5: Q-hold (D 0.05 ~ q100 measured)
    sh = {k[3:]: v for k, v in lev.items() if k.startswith("sh.") and v} or None
    try: r = L.run(0.0, [], DU, sh); r0 = L.run(0.0, [], DU, sh, event=False)
    except Exception: return lev, None
    return lev, (r, r0)
def J(rr, base):
    """absolute changes vs base at r 54 (d) and at r 0 (d0, pre-event level: relay thresholds and the tuned curve)"""
    (r, r0), (b54, b0) = rr, base; d = {b: r[b] - b54[b] for b in r}; d0 = {b: r0[b] - b0[b] for b in r0}
    return (d["MAD"] - A.target) ** 2 + d0["MAD"] ** 2 + A.w * sum(d[b] ** 2 + d0[b] ** 2 for b in RELAY), {**d, **{b + "0": v for b, v in d0.items()}}
def rnd(rng):
    lev = {}
    for u in rng.sample(UNITS, rng.randint(0, 3)): lev[f"d.{u}"] = rng.choice([0.0, 0.5, 3.0, 9.0])
    lev["sh.MAD"] = rng.choice([0, -100, -200, -300, -400])                           # pandapower: q_mvar < 0 = capacitive
    for b in rng.sample(SOUTH, rng.randint(1, 3)): lev[f"sh.{b}"] = rng.choice([50, 100, 200, 300])   # reactors in the south
    return lev
if __name__ == "__main__":
    os.chdir(HERE); sys.path.insert(0, HERE); rng = random.Random(A.seed)
    log = open(os.path.join(HERE, "pscad", "logs_s34", f"rise_opt{A.tag}.txt"), "w", buffering=1)
    _, base = ev({}); log.write(f"# rise_opt target dMAD {A.target} w {A.w}\nbase r54 " + json.dumps({b: round(float(v), 2) for b, v in base[0].items()}) + "\n")
    pts = [rnd(rng) for _ in range(A.n)]
    single = [{f"d.{u}": 9.0} for u in UNITS] + [{f"sh.{b}": 100} for b in SOUTH + ("MAD", "VAL", "CYL")] + [{"sh.MAD": -100}]
    res = []
    with Pool(A.par) as P:
        for lev, r in P.imap_unordered(ev, single + pts):
            if r is None: log.write(json.dumps(lev) + " no LF\n"); continue
            j, d = J(r, base); res.append((j, lev, d))
            log.write(f"J {j:8.3f} " + json.dumps(lev) + "  " + " ".join(f"{b} {d[b]:+.2f}" for b in ("MAD", "VAL") + RELAY) + "  r0 MAD {:+.2f} GRA-TS {:+.2f}".format(d["MAD0"], d["GRA-TS0"]) + "\n")
    res.sort(key=lambda x: x[0])
    for j, lev, d in res[:12]:
        print(f"J {j:7.3f} {json.dumps(lev):60s} " + " ".join(f"{b} {d[b]:+.1f}" for b in ("MAD", "VAL") + RELAY) + f"  r0: MAD {d['MAD0']:+.1f} GRA-TS {d['GRA-TS0']:+.1f} BAD-TS {d['BAD-TS0']:+.1f}")
