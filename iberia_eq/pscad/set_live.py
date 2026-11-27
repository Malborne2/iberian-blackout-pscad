r"""Set compare-block thresholds of a built v2 case, value only, so they act in a run started FROM A SNAPSHOT (S30 sec 27).

usage: python iberia_eq\pscad\set_live.py --pscx <v2.pscx> --cmp 10.0=28.5 49.5=50.3 53.160=28.500 [--expect 10.0=1 ...]
Why: blocks whose data EMTDC keeps in storage from t = 0 (upramp: RAMP1_EXE; source3: ESYS651_CFG; machines) are FROZEN
in a snapshot, so set_test.py (upramp hooks) and set_frz.py (source3) do nothing / are inconsistent after a snapshot
start (tst_pv: VTEST stayed 0). master:compare passes X inline every step (EMTDC_X2COMP(..., X, IN, ...)), so its
threshold is live. Each OLD=NEW replaces the X of every compare whose X equals OLD exactly (string match) and prints
how many. Replay-logic compares (build_v2.py): UFEN X 10.0 (under-frequency logic enable time), stage thresholds (Hz),
time steps (tstep: model time with 3 decimals, e.g. HVDC block 53.160 when t0 = 30, tw = 5), PVEN X = t0.
"""
import argparse, re

ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--cmp", nargs="+", required=True); a = ap.parse_args()
t = open(a.pscx, encoding="utf-8").read(); rep = dict(x.split("=") for x in a.cmp); n = {k: 0 for k in rep}
def edit(m):
    blk = m.group(0); x = re.search(r'<param name="X" value="([^"]*)"', blk)
    if x and x.group(1) in rep:
        n[x.group(1)] += 1; blk = blk.replace(x.group(0), f'<param name="X" value="{rep[x.group(1)]}"')
    return blk
t = re.sub(r'<User [^>]*defn="master:compare".*?</User>', edit, t, flags=re.S)
if not all(n.values()): raise SystemExit(f"set_live: some thresholds not found: {n}")
open(a.pscx, "w", encoding="utf-8").write(t); print(f"{a.pscx}: " + ", ".join(f"X {k} -> {rep[k]} on {n[k]} compare(s)" for k in rep))
