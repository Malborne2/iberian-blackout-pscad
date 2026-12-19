r"""Run-data cleanup (RUNLOG S34 sec 144, owner request 2026-12-17: remove faulty and superseded runs to free space).
Only inside PSCAD_RUNROOT (claude-main). Rules:
  DELETE whole record + work folder: faulty / superseded chains (FAULTY patterns: today's mis-built v42-family runs, the
    v39k-v42 topology chains with the mis-set Granada, aborted probes).
  STRIP (delete *.out / *.psout, keep .snp, run.log, .infx, .pscx): every other record not in KEEP (old families v26-v38):
    restartable from snapshots, results logged in RUNLOG.
  KEEP untouched: KEEP patterns (best run chain v38g*, v38gk3*, v38k3fb1, droop data v38q100b1, previous best c4t chain
    v26g0600b1 / v26g0608b / v26c4tc, chains running now v41t* / v42u* / v43* / v44*, v41a until v41t's B1 ends, v42 / v41 work
    case files used as verify references).
usage: python iberia_eq\pscad\cleanup_runs.py [--do]   (dry run without --do)
"""
import argparse, fnmatch, os, re, shutil
ap = argparse.ArgumentParser(); ap.add_argument("--do", action="store_true"); A = ap.parse_args()
ROOT = os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work\claude-main"); RUNS = os.path.join(ROOT, "v2_runs")
KEEP = ["v6i_b20s", "v38a", "v38b1", "v38gk3e*", "v38gk3f*", "v38g0[0-9][0-9][0-9]*", "v38k3fb1", "v38q100b1", "v26g0600b1", "v26g0608b", "v26c4tc",
        "v48*", "v49*", "v5[0-2]*", "v38cs*", "v41t*", "v42u*", "v43*", "v44*", "v41a", "_dashboard_hidden.json"]
FAULTY = ["v39k*", "v40*", "v41", "v41b*", "v41c*", "v41g*", "v41k3*", "v42", "v42a", "v42b*", "v42c*", "v42g*", "v42k3*", "v42t*",
          "v38v*", "hcap_*", "strm_*", "tst_*"]
WORKKEEP = ["repo", "v2_runs", "v42", "v41", "v41t*", "v42u*", "v43*", "v44*", "v38gk3e*", "v38gk3f*", "v6j12csk2V31", "v6j12csk2V4*", "v6j12csk2V38", "v38", "v45*", "v48*", "v49*", "v5[0-2]*", "v38g0300", "v38cs*", "tst_grade"]
def match(n, pats): return any(fnmatch.fnmatch(n, p) for p in pats)
def size(p):
    s = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try: s += os.path.getsize(os.path.join(dp, f))
            except OSError: pass
    return s
tot = {"delete": 0, "strip": 0}; acts = []
for n in sorted(os.listdir(RUNS)):
    p = os.path.join(RUNS, n)
    if match(n, KEEP) or not os.path.isdir(p): continue
    if match(n, FAULTY): acts.append(("delete", p, size(p))); continue
    outs = [os.path.join(p, f) for f in os.listdir(p) if re.search(r"\.(out|psout)$", f)]
    if outs: acts.append(("strip", p, sum(os.path.getsize(f) for f in outs)))
for n in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, n)
    if not os.path.isdir(p) or match(n, WORKKEEP): continue
    if match(n, FAULTY): acts.append(("delete", p, size(p))); continue
    outs = [os.path.join(dp, f) for dp, _, fs in os.walk(p) for f in fs if re.search(r"\.(out|psout)$", f)]
    if outs: acts.append(("strip", p, sum(os.path.getsize(f) for f in outs)))
for a, p, s in acts: tot[a] += s
print(f"delete {sum(1 for a in acts if a[0] == 'delete')} folders {tot['delete'] / 2**30:.1f} GB; strip outputs of "
      f"{sum(1 for a in acts if a[0] == 'strip')} folders {tot['strip'] / 2**30:.1f} GB")
for a, p, s in acts:
    if a == "delete": print(f"  delete {os.path.relpath(p, ROOT)} {s / 2**20:.0f} MB")
if A.do:
    for a, p, s in acts:
        if a == "delete": shutil.rmtree(p, ignore_errors=True)
        else:
            for dp, _, fs in os.walk(p):
                for f in fs:
                    if re.search(r"\.(out|psout)$", f):
                        try: os.remove(os.path.join(dp, f))
                        except OSError as e: print("  busy", os.path.join(dp, f), e)
    print("done")
