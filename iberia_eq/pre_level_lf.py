r"""Level and rise sensitivities of the pre-event network to shunt reactors and load growth (RUNLOG S34 sec 212): droop-aware LF (rise_droop_lf.run), droops of v38k3fb1,
driver k 0.75 (= r 0 -> 54). 100 Mvar reactor per bus: change of the r 0 level and of the r 54 level. usage: python iberia_eq\pre_level_lf.py"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault("RISE_K", "0.75"); H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
def ev(b):
    import rise_droop_lf as L
    DU = {k: min(max(v, 0.0), 0.06) for k, v in json.load(open(os.path.join(H, "droop_v38k3fb1.json"))).items() if v == v}
    sh = {b: 100.0} if b else None; return b, L.run(0.0, [], DU, sh, event=False), L.run(0.0, [], DU, sh, event=True)
if __name__ == "__main__":
    B = ["", "WAN", "SE", "GRA", "BAD", "SCE", "CAC", "MAD", "VAL", "CYL"]
    with ProcessPoolExecutor(10) as ex: R = {b: (a, c) for b, a, c in ex.map(ev, B)}
    K = ("WAN", "BAD-TS", "GRA-TS", "CAC", "MAD", "CAT"); print("100 Mvar reactor at | dV at r 0 (r 54) [kV]: " + "  ".join(K))
    for b in B[1:]: print(f"{b:5s} " + "  ".join(f"{k} {R[b][0][k] - R[''][0][k]:+.2f} ({R[b][1][k] - R[''][1][k]:+.2f})" for k in K))
