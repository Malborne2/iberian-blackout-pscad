r"""Clean-up of finished experiments, asked for by the owner on 2026-12-30 (RUNLOG sec 211, claude-paper).
usage: cleanup_records.py --root C:/PSCAD_work/claude-main --curves <folder of main_curves.py> --dup <list prefix of dup_check.py> [--go]     (without --go: list only)
1 discarded variants: only v2_*.out goes, and only if <curves>/<run>.npz opens and covers the same time; snapshots, run.log and v2.infx stay.
2 Part II records of the first campaign: v2.npz goes, only if dup_check.py found the OneDrive copy equal (SHA-256); logs and snapshots stay.
3 working copies of stopped or replaced runs: v2_*.out in <case>/v2.gf81_x86; the case file stays.
4 converter bench of audit findings 3 and 5 (results in S36 sec 192): resbench/*/ *.out.
A folder written to in the last 30 minutes, or named in KEEP, is refused."""
import argparse, glob, os, time, numpy as np
ap = argparse.ArgumentParser(); [ap.add_argument(x) for x in ("--root", "--curves", "--dup")]; ap.add_argument("--go", action="store_true"); a = ap.parse_args(); V = a.root + "/v2_runs/"
KEEP = {"v102a", "v102b1", "v102kb1", "v102ge2b", "v102ge2Cc", "v102p2REFc", "v102pvc", "v105a", "v105b1", "v105kb1", "v105kgb", "v105geb", "v105kgCc", "v68kb1", "v68gw4b", "v68kgb", "v68gw4S1Y6k3ec", "v67Y6k3ec"}
VAR = "v101kb1 v103kb1 v104kb1 v106kb1 v107kb1 v108kb1 v110kb1 v101kgb v101ge2b v102kgb v102kgQb v102kgHb v102kgFb v103kgb v104kgb v107kgb v101a v104a v106a v107a v101kgCc v101kgC2c v101ge2Cc v101r29Lc v101r32Lc v101r34Lc v101s31Lc v102kgCc v102kgC2c v102r29c v102r29Lc v102r31c v102r31Lc v102r31Xc v102s31Xc v102s33Lc v103kgCc v104kgCc v104kgC2c v102st1a v102st2a".split()
WORK = "v101k_first v102k_first v103k_first v103k_wrongA v102ge v101ge v102ge_first v101ge_first v109k v103kgC2".split(); tot = {}; F = []
def add(kind, L, why):
    if L and time.time() - max(os.path.getmtime(f) for f in L) < 1800: print("REFUSED (written < 30 min ago)", why); return
    F.extend(L); tot[kind] = tot.get(kind, 0) + sum(os.path.getsize(f) for f in L)
def last(f):
    with open(f, "rb") as h: h.seek(-400, 2); return float(h.read().split(b"\n")[-2].split()[0])
for r in VAR:
    L = glob.glob(V + r + "/v2_*.out"); c = f"{a.curves}/{r}.npz"
    if r in KEEP or not L: print("skipped", r, "no .out" if not L else "KEEP"); continue
    try: z = np.load(c); ok = abs(float(z["t"][-1]) - last(V + r + "/v2_01.out")) < .02 and "V_CAR" in z and "PFR" in z
    except Exception as e: ok = False; print("  ", repr(e)[:80])
    add("1 discarded variants", L, r) if ok else print("REFUSED (no good curve copy)", r)
for f in glob.glob(a.dup + "_*.txt"):
    for l in open(f):
        s, r = l.split()
        if s == "same" and r not in KEEP: add("2 Part II records with a copy", [p for p in [V + r + "/v2.npz"] if os.path.exists(p)], r)
        elif s != "same": print("kept, no equal copy:", r)
for d in WORK: add("3 stopped or replaced runs", glob.glob(f"{a.root}/{d}/v2.gf81_x86/v2_*.out"), d)
add("4 converter bench", glob.glob(a.root + "/resbench/*/*.out") + glob.glob(a.root + "/resbench/*/*.gf81_x86/*.out"), "resbench")
print("files", len(F), {k: f"{v/1e9:.2f} GB" for k, v in sorted(tot.items())}, f"total {sum(tot.values())/1e9:.2f} GB", "" if a.go else "(list only)")
if a.go:
    for f in F: os.remove(f)
    print("deleted")
