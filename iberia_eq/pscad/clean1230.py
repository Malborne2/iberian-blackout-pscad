"""Clean-up of cleanup_20261230.txt (paper list; owner rule: delete recorded results, keep reference runs and snapshots).
usage: python clean1230.py check | apply"""
import glob, json, os, re, shutil, sys
import numpy as np
W = "C:/PSCAD_work/claude-main"; R = W + "/v2_runs"; S = W + "/w36/iberia_eq/pscad"; Q = W + "/repo/iberia_eq/pscad/queue.d"
D = "C:/Users/Ibrahim/OneDrive - Østfold University College/PhD Projects/PSCAD/Paper_data/v2_runs"
G, g = {}, None
for l in open("C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad/cleanup_20261230.txt", encoding="utf-8"):
    l = l.strip()
    if l.startswith("["): g = l[1:].split()[0]; G[g] = []
    elif l and not l.startswith("#"): G[g] += l.split()
# what may still be needed: active queue files, the specs they name, the chain and guard settings, patched-snapshot reports
def pending(f):   # job lines of an active queue file that have not ended, been skipped or been dropped
    lg = W + "/repo/iberia_eq/pscad/" + os.path.splitext(os.path.basename(f))[0] + ".log"
    log = open(lg, encoding="utf-8", errors="replace").read() if os.path.exists(lg) else ""
    out = []
    for l in open(f, encoding="utf-8", errors="replace"):
        m = re.match(r"(\w+) *\|", l)
        if not m: continue
        ev = re.findall(rf" (start|end|skip|drop|retry) +{m[1]}\b", log)
        if not ev or ev[-1] in ("start", "retry"): out.append(l)
    return "".join(out)
src = {f: pending(f) for f in glob.glob(Q + "/*.txt")}
src = {f: t for f, t in src.items() if t}
for t in list(src.values()):
    for f in re.findall(r"--spec (\S+)", t):
        p = f if os.path.exists(f) else f"{W}/w36/{f}" if os.path.exists(f"{W}/w36/{f}") else f"{S}/{f}"
        for only in re.findall(rf"--spec {re.escape(f)} --only (\S+)", "\n".join(src.values())):
            src[f"spec {f} {only}"] = "".join(l for l in open(p, encoding="utf-8") if l.split("|")[0].strip() == only)
J = json.load(open(S + "/best_chain.json", encoding="utf-8"))
src["best_chain best/stage_build/best_twin"] = json.dumps([J["best"], J["stage_build"], J["best_twin"]])
for f in ("night_check.py", "night_c.py", "night_g.py", "night_ge.py", "night_cge.py", "night_common.py", "ref_check.py"): src[f] = open(f"{S}/{f}", encoding="utf-8").read()
src["run_guard.py"] = open(W + "/repo/iberia_eq/pscad/run_guard.py", encoding="utf-8").read()
reports = {f: open(f, encoding="utf-8").read() for f in glob.glob(W + "/*.report.json") + glob.glob(W + "/snap_t/*/*.report.json")}
def used(n): return [os.path.basename(k) for k, t in src.items() if re.search(rf"(?<![A-Za-z0-9_]){re.escape(n)}(?![A-Za-z0-9_])", t)]
def size(fs): return sum(os.path.getsize(f) for f in fs)
def files(n): return [os.path.join(a, x) for a, _, b in os.walk(f"{R}/{n}") for x in b]
def npz_ok(n):
    from legacy_out import load
    p = f"{D}/{n}/v2.npz"
    if not os.path.exists(p): return "no copy"
    try:
        with np.load(p, allow_pickle=True) as z: nc, tc = len(z["names"]), float(z["t"][-1])
        t, c = load(f"{R}/{n}", "v2")
        return "" if (nc == len(c) and abs(tc - float(t[-1])) < 1e-6) else f"mismatch copy {nc} ch / {tc:.3f} s, raw {len(c)} ch / {float(t[-1]):.3f} s"
    except Exception as e: return "compare failed " + repr(e)[:80]
if __name__ == "__main__":
    sys.path.insert(0, S)
    apply = sys.argv[1] == "apply"; groups = sys.argv[2].split(",")
    for g in groups:
        freed, done, kept, snaps = 0, 0, [], []
        for n in G[g]:
            d = f"{R}/{n}"
            if not os.path.isdir(d): kept.append(f"{n}: folder not there"); continue
            u = used(n)
            if u: kept.append(f"{n}: needed by {', '.join(u[:3])}"); continue
            F = files(n); snp = [f for f in F if f.endswith(".snp")]; out = [f for f in F if re.search(r"v2_\d+\.out$", f)]
            if g == "2":
                why = npz_ok(n)
                if why: kept.append(f"{n}: {why}"); continue
            if g in ("1", "2", "3b"):
                rm = [f for f in F if not (snp and (f.endswith(".snp") or os.path.basename(f) == "run.log"))]
                if snp: snaps.append(n)
            elif g == "4b": rm = out
            else: kept.append(f"{n}: group {g} not handled here"); continue
            freed += size(rm); done += 1
            if apply:
                for f in rm: os.remove(f)
                if not os.listdir(d): os.rmdir(d)
        print(f"group {g}: {done} of {len(G[g])} {'removed' if apply else 'would go'}, {freed / 1e9:.2f} GB; snapshot + run.log kept in {len(snaps)}: {' '.join(snaps)}")
        for k in kept: print("  keep", k)
