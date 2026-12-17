r"""Retune predictor (RUNLOG S34 sec 136, claude-main): for a set of network / shunt / droop levers, the change of the r 0 -> 54
rise at the relay buses in the droop LF (rise_droop_lf, k 0.75, D from v38k3fb1) and the Granada threshold that keeps the
trip at r 57.6 (relay on GRA_TS at own stage-A level + dv; base dv 13.9 kV, base LF rise 13.2 kV by r 54).
Lever keys: lx.A-B=scale (catfr = CAT-FR), sh.BUS=Mvar, d.UNIT=factor (>=5: Q-hold). French-side keys (cew, frsplit, frl) are
not represented (FR is the LF slack): their rise effect is reported as unknown.
usage: python iberia_eq\rise_retune.py "name:key=v,key=v" ...   (also validates on the v40/v41/v42 tie levers with --check)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); sys.path.insert(0, HERE)
os.environ.setdefault("RISE_K", "0.75")
import rise_droop_lf as L
D0 = {k: min(max(v, 0.0), 0.06) for k, v in json.load(open("droop_v38k3fb1.json")).items() if v == v}
RELAY = ("GRA-TS", "GRA", "BAD-TS", "WAN", "CYL", "CAC", "MAD", "VAL")
CHECK = ["v40:catfr=2.5,lx.FR-N=1.75,lx.N-NW=0.5", "v41:catfr=2.5,lx.FR-N=1.75,lx.N-NW=0.5,lx.ARA-CAT=0.7",
         "v42:catfr=1.15,lx.FR-N=0.29"]
def parse(spec):
    lx, sh, DU, unk = {}, {}, dict(D0), []
    for kv in [x for x in spec.split(",") if x]:
        k, v = kv.split("="); v = float(v)
        if k == "catfr": lx["CAT-FR"] = v
        elif k.startswith("lx."): lx[k[3:]] = v
        elif k.startswith("sh."): sh[k[3:]] = v
        elif k.startswith("d."): DU[k[2:]] = D0.get(k[2:], 0.0) * v if v < 5 else 0.05
        else: unk.append(k)
    return lx, sh, DU, unk
base, _ = L.rise(D0)
specs = (CHECK if "--check" in sys.argv else []) + [a for a in sys.argv[1:] if a != "--check"]
for s in specs:
    name, spec = s.split(":", 1); lx, sh, DU, unk = parse(spec)
    try: r, _ = L.rise(DU, lx, sh)
    except Exception as e: print(f"{name}: no LF ({type(e).__name__})"); continue
    d = {b: r[b] - base[b] for b in RELAY}; g = d["GRA-TS"]
    rate = base["GRA-TS"] / 54.0; early = g / rate * (54.0 / 57.6)      # s earlier at the old threshold (rise ~ linear in r)
    print(f"{name:8s} rise change " + " ".join(f"{b} {d[b]:+.1f}" for b in RELAY) + f" | Granada ~{early:+.1f} s early at dv 13.9;"
          f" retune dv {13.9 + g * 13.9 / base['GRA-TS']:.1f}" + (f" | not modelled: {','.join(unk)}" if unk else ""))
