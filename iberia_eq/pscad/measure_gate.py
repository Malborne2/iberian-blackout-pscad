r"""Pre-run gate for prevention-measure chains (owner, 2026-12-25). Replaces only the match-the-event twin benchmark (bench_twin.py):
a measure that avoids the collapse cannot match the event. Every other check stays.

A measure chain is declared in best_chain.json with
  "measure": {"control": {"b_rt": "<control build>", "b1": ..., "b2": ...}, "levers": ["<Def.param>", ...], "control_a": "<control stage A record>"}
 1. prediction: mitigation/predictions/<chain>.md, written from an offline run before the PSCAD run, committed, with the lines
      chain: <chain> | command: <offline command> | outcome: collapsed / prevented / unsettled | reason: <why>
 2. state: python measure_gate.py --state <chain> <measure stage A record> writes logs_s34/state_<chain>.txt: last second before the event
    (r -1..0) against the control chain: every 400 kV bus within 0.5 kV, frequency 5 mHz, France exchange 30 MW, plant P 0.01 pu, no trip.
 3. ref_check.py calls gate(): the built case differs from the control chain's build of the same stage only in the levers.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); LIM = dict(V=0.5, f=0.005, PFR=30.0, P=0.01)
def state(run, ctl, runs, lo=-1.0, hi=0.0):
    sys.path.insert(0, HERE); from legacy_out import load; from pmu import pmu; out = []
    A, B = (load(os.path.join(runs, x), "v2") for x in (run, ctl)); W = []
    for t, c in (A, B):
        r = t - 12
        if r[-1] < hi or r[0] > lo: return False, [f"record covers r {r[0]:.2f}..{r[-1]:.2f}, needs {lo}..{hi}"]
        W.append(((r >= lo) & (r <= hi)))
    def one(k, f, lim, unit):
        a, b = f(*A, W[0]), f(*B, W[1]); d = a - b; out.append((not np.isfinite(d) or abs(d) > lim, f"{k:16s} {a:9.3f} {b:9.3f}  diff {d:+8.4f} {unit} (limit {lim})"))
    buses = sorted({m.group(1) for k in A[1] if (m := re.match(r"(V_\w+)\[1\]$", k)) and k in B[1]})
    for b in buses:
        def fv(t, c, w, b=b): p = pmu(t, *(c[f"{b}[{k}]"] for k in (1, 2, 3)), cycles=3); m = (p["t"] - 12 >= lo) & (p["t"] - 12 <= hi); return float(np.nanmean(p["V"][m]))
        one(b, fv, LIM["V"], "kV")
    def ff(t, c, w): p = pmu(t, *(c[f"V_MAD[{k}]"] for k in (1, 2, 3)), cycles=3); m = (p["t"] - 12 >= lo) & (p["t"] - 12 <= hi); return 50.0 + float(np.polyfit(p["t"][m], np.unwrap(p["ph"][m] if "ph" in p else np.zeros(m.sum())), 1)[0]) / (2 * np.pi) if "ph" in p else float(np.nanmean(p["f"][m]))
    one("f Madrid", ff, LIM["f"], "Hz"); one("PFR", lambda t, c, w: float(c["PFR"][w].mean()), LIM["PFR"], "MW")
    ch = lambda c: sorted({k.rsplit(":", 1)[0] for k in c if re.match(r"RES_(Plant|GFM)\W\d+\W:VD$", k)}, key=lambda s: int(re.findall(r"\d+", s)[-1]))
    pw = lambda c, i, w: float((c[i + ":VD"][w] * c[i + ":ID"][w] + c[i + ":VQ"][w] * c[i + ":IQ"][w]).mean()); pa, pb = (sorted(pw(c, i, w) for i in ch(c)) for (t, c), w in zip((A, B), W))
    bad = len(pa) != len(pb) or max(abs(x - y) for x, y in zip(pa, pb)) > LIM["P"]
    out.append((bad, f"plant P, {len(pa)} and {len(pb)} plants, largest difference {max((abs(x - y) for x, y in zip(pa, pb)), default=float('nan')):.4f} pu (limit {LIM['P']})"))
    tr = [k for k in A[1] if k.startswith("T_R") and (A[1][k] > .5).any()]; out.append((bool(tr), f"trips before the event: {tr or 'none'}"))
    return not any(b for b, _ in out) and bool(buses), [("FAIL " if b else "ok   ") + x for b, x in out]
def prediction(ch):
    f = os.path.join(HERE, "mitigation", "predictions", ch + ".md")
    if not os.path.exists(f): return f"no prediction file {f}"
    s = open(f, encoding="utf-8").read(); g = lambda k: (re.search(rf"^{k}:\s*(\S.*)$", s, re.M) or [None, ""])[1].strip()
    if g("chain") != ch: return "prediction file names another chain"
    if not g("command") or not g("reason"): return "prediction file lacks the command or the reason"
    if g("outcome").split()[:1] not in (["collapsed"], ["prevented"], ["unsettled"]): return "prediction outcome must be collapsed, prevented or unsettled"
    d = subprocess.run(["git", "status", "--porcelain", "--", f], cwd=HERE, capture_output=True, text=True)
    return "prediction file is not committed" if d.returncode or d.stdout.strip() else ""
def gate(ch, C, stage, px, root):
    """Called by ref_check.py for a chain with a "measure" entry; returns '' or the reason of refusal."""
    M = C["measure"]; ref = M["control"].get(stage)
    if not ref: return f"no control build declared for stage {stage}"
    if not M.get("levers"): return "no levers declared"
    ref = os.path.join(root, ref, "v2.pscx")
    if not os.path.exists(ref): return f"control build {ref} missing"
    r = subprocess.run([sys.executable, os.path.join(HERE, "verify_case.py"), "--pscx", px, "--ref", ref, "--allow", ",".join(M["levers"])], capture_output=True, text=True)
    print(f"measure chain {ch}, stage {stage}, against its control {ref}"); print("\n".join(l for l in r.stdout.splitlines() if l.startswith(("FAIL", "full diff", "verify_case"))))
    if r.returncode: return "the case differs from its control chain beyond the declared levers"
    if (e := prediction(ch)): return e
    sf = os.path.join(HERE, "logs_s34", f"state_{ch}.txt"); s = open(sf, encoding="utf-8").read() if os.path.exists(sf) else ""
    if "STATE PASS" not in s or f"control {M['control_a']} " not in s: return f"no passing pre-event state check {sf} (python iberia_eq/pscad/measure_gate.py --state {ch} <stage A record>)"
    print(f"offline prediction and pre-event state: present and passing ({sf})"); return ""
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--state", nargs=2, metavar=("CHAIN", "RECORD")); ap.add_argument("--control"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    ch, run = a.state; C = json.load(open(os.path.join(HERE, "best_chain.json"), encoding="utf-8"))["chains"].get(ch, {})
    ctl = a.control if a.dry else C["measure"]["control_a"]; lo_, hi_ = C.get("measure", {}).get("state_window", [-1.0, 0.0])   # S36 sec 78: a lever active from t 0 (P7 inertia) shifts the phase of the pre-event swing; its chain may name a window of whole swing periods
    dev_ = C.get("measure", {}).get("state_limits", {}); LIM.update(dev_)   # S36 sec 97: a chain may carry recorded deviation limits (P4: V 2.0 kV)
    ok, L = state(run, ctl, os.environ.get("PSCAD_RUNS") or sys.exit("PSCAD_RUNS not set"), lo_, hi_)
    L = [f"measure_gate state {ch}: {run} against control {ctl} , r {lo_:g}..{hi_:g}" + (f" (DEVIATION limits {dev_})" if dev_ else "")] + L + [("STATE PASS" + (" with deviation limits" if dev_ else "")) if ok else "STATE FAIL"]; print("\n".join(L))
    if not a.dry: os.makedirs(os.path.join(HERE, "logs_s34"), exist_ok=True); open(os.path.join(HERE, "logs_s34", f"state_{ch}.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    sys.exit(0 if ok else 1)
