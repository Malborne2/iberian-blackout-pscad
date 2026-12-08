r"""Pick the best Granada chain of batch S33 sec 3 and write the post-separation tuning spec on it (S33 sec 3, claude-main).

usage: python iberia_eq\pscad\s33_pick.py [--runs v26g0600 v26g0620 ...]
Best = completed chain (record to r 84.4) with no named-relay trip before r 76.4 and the Granada trip closest to r 57.22
(cascade_events output ce_<run>c.txt). Then relay_report_thr.py on its stage-C record refits the named-relay thresholds to the
Table 3-3 times on that chain's own path, and stagec_v26_tune.txt gets T1-T6 (the aggregate variants of claude-mac's v25 tune
batch, S32 sec 30) + T7 (the D6 aggregates of BASELINE_stagec.txt), all with the refit rvt and pss=1692:0.
Writes s33_pick_base.txt (the chosen chain, the base for make_stagec --base) and s33_pick.ok.
"""
import argparse, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--runs", nargs="*", default=[f"v26g{v}" for v in ("0600", "0620", "0640", "0660", "0680", "0700")])
ap.add_argument("--wait", nargs="*", default=["v26g0605"], help="S33 sec 5 (claude-mac): extra chains from another queue; wait up to 3 h for their ce file")
ap.add_argument("--tag", default="", help="S33 sec 7 (claude-mac): suffix for a second pick (v26<tag>1.., stagec_v26_tune<tag>.txt, s33_pick_base<tag>.txt, s33_pick<tag>.ok)")
A = ap.parse_args()
import time
for w_ in A.wait:                                                # sec 5: v26g0605 runs in queue jobs_s33h.txt (CPU 7, from v26g0600b1.snp)
    f_ = os.path.join(HERE, f"ce_{w_}c.txt"); t0_ = time.time()
    while not os.path.exists(f_) and time.time() - t0_ < 3 * 3600: time.sleep(60)
    if w_ not in A.runs: A.runs.append(w_)
NAMED = ("R2_Badajoz4a", "R3_Badajoz4b", "R4_Badajoz5b1", "R5_Segovia", "R6_Sevilla", "R7_BadajozTS3", "R8_Caceres", "R9_Cadiz", "R10_Malaga", "R11_Cuenca")
cand = []
for run in A.runs:
    f = os.path.join(HERE, f"ce_{run}c.txt")
    if not os.path.exists(f): print(f"{run}: no ce file"); continue
    txt = open(f, encoding="utf-8", errors="replace").read()
    m = re.search(r"report ([\d.]+) \.\. ([\d.]+) s", txt); end = float(m.group(2)) if m else 0.0
    trips = {nm: float(t) for t, nm in re.findall(r"^\s+([\d.]+)\s+(\S+)\s*$", txt, flags=re.M)}
    gra = trips.get("R1_Granada"); early = [nm for nm in NAMED if nm in trips and trips[nm] < 76.4]
    print(f"{run}: end r {end:.2f}, Granada {gra}, named before 76.4: {early}")
    if end >= 84.4 and gra is not None and not early: cand.append((abs(gra - 57.22), run))
if not cand: sys.exit("no chain passes (completed, no named trip before r 76.4): T batch not written")
best = min(cand)[1]; print(f"best chain: {best}")
o = subprocess.run([sys.executable, os.path.join(HERE, "relay_report_thr.py"), f"{best}c", "--work",
                    os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), best)], capture_output=True, text=True)
print(o.stdout[-2500:], o.stderr[-800:])
rvt = [l for l in o.stdout.splitlines() if l.startswith("rvt=")]
if not rvt: sys.exit("relay_report_thr gave no rvt")
# S33 sec 6 (claude-mac): T6 32 / 31.68 Tt3 0.5 -> 36 / 35.68 Tt3 0.5. Offline closed-loop aggregates on W1 (fullnet_swing aggcl) put
# the old T6 on the same border slip as T5 (79.74 each, bias-corrected) and 36 / 0.5 at 80.22, between T7 (80.46) and T1 (80.13).
AG = [("T1", "35.00", "34.68", "0.7"), ("T2", "34.00", "33.68", "0.7"), ("T3", "33.00", "32.68", "0.7"), ("T4", "32.00", "31.68", "0.7"),
      ("T5", "30.00", "29.68", "0.7"), ("T6", "36.00", "35.68", "0.5"), ("T7", "36.00", "35.68", "0.7")]
L = [f"# S33 sec 3 (claude-main): post-separation tuning on {best} (best Granada chain, s33_pick.py). Named-relay thresholds refit on",
     f"# {best}c's own path (relay_report_thr.py); T1-T6 = the aggregate variants of claude-mac's v25 tune batch (S32 sec 30), T7 = D6."]
for nm, d2, d3, t3 in AG:
    L.append(f"v26{A.tag + nm[1:] if A.tag else nm.lower()} | agg1=200:0.2000:2.947 agg2={d2}:0.5500:1.9 agg3={d3}:{t3} pss=1692:0 {rvt[0]}")
open(os.path.join(HERE, f"stagec_v26_tune{A.tag}.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
open(os.path.join(HERE, f"s33_pick_base{A.tag}.txt"), "w").write(best)
if os.path.exists(os.path.join(HERE, f"s33_pick{A.tag}.hold")):   # S33 sec 7 (claude-mac): spec written, T batch held (no .ok)
    print(f"s33_pick{A.tag}.hold present: no .ok written, T batch not started")
else: open(os.path.join(HERE, f"s33_pick{A.tag}.ok"), "w").write(best + "\n")
print(f"written stagec_v26_tune{A.tag}.txt:\n" + "\n".join(L))
