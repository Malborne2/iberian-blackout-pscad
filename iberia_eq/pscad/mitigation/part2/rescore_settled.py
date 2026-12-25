r"""Re-score finished Part II runs without a separation with the owner's outcome rule (settled_check.py, S36 sec 63). Driver stopped first (STOP).
Candidates: state.json runs that are done, outcome prevented / unsettled, in searches that are neither retired nor invalid. Writes the new outcome and
the reason ('settled') into state.json; the driver rewrites results.csv and STATUS.md from it. usage: python rescore_settled.py [--dry]
"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from settled_check import check
if __name__ == "__main__":
    dry = "--dry" in sys.argv; H = os.path.dirname(os.path.abspath(__file__))
    if not dry and not os.path.exists(os.path.join(H, "STOP")): sys.exit("stop the driver first (touch STOP, wait for .lock to go)")
    J = json.load(open(os.path.join(H, "part2_runs.json"), encoding="utf-8")); bad = {q["id"] for q in J["searches"] if q.get("retired") or q.get("invalid")}
    S = json.load(open(os.path.join(H, "state.json"), encoding="utf-8"))
    C = [(k, r) for k, r in S["runs"].items() if r["state"] == "done" and r["sid"] not in bad and (r.get("res") or {}).get("outcome") in ("prevented", "unsettled")]
    with ProcessPoolExecutor(3) as ex: out = list(ex.map(check, [r["name"] + "c" for _, r in C]))
    ch = []
    for (k, r), (rec, v, why) in zip(C, out):
        new = {"prevented": "prevented", "not settled": "unsettled"}.get(v)
        print(f"{k:22s} {r['res']['outcome']:10s} -> {v:12s} {why[:130]}")
        if new and new != r["res"]["outcome"]: ch.append(f"{k}: {r['res']['outcome']} -> {new}"); r["res"]["outcome"] = new
        if new: r["res"]["settled"] = why
    if not dry: json.dump(S, open(os.path.join(H, "state.json"), "w", encoding="utf-8"), indent=1)
    print("changed:", ch or "none")
