r"""Donor case for snap_transplant.py with another inertia on the Moroccan unit (paper RUNLOG sec 152-153, T1-T5).

usage: python iberia_eq\pscad\make_donors.py <H>      H in s; 4.0 is the unchanged base
Copies C:\PSCAD_work\claude-main\v97k\v2.pscx to ...\don_mah<H>, sets H on the one SyncUnit with Sbase 5556 MVA (nothing else; the CEW unit keeps
its 4 s), and checks with verify_case that no other component differs. The donor runs themselves are run_v2.py jobs (queue_jobs_s36td.txt)."""
import os, shutil, subprocess, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work\claude-main")
h = float(sys.argv[1]); src = os.path.join(W, "v97k"); dst = os.path.join(W, f"don_mah{h:g}")
os.makedirs(dst, exist_ok=True)
for f in ("v2.pscx", "replay_settings.txt"): shutil.copy(os.path.join(src, f), os.path.join(dst, f))
px = os.path.join(dst, "v2.pscx"); tree = ET.parse(px); hits = []
for u in tree.getroot().iter("User"):
    p = {q.get("name"): q for q in u.iter("param")}
    if (u.get("defn") or "").endswith("SyncUnit") and float(p["Sbase"].get("value")) == 5556.0: hits.append(p)
if len(hits) != 1 or float(hits[0]["H"].get("value")) != 4.0: sys.exit(f"{len(hits)} units of 5556 MVA, or H not 4.0")
if h != 4.0:
    hits[0]["H"].set("value", f"{h:.1f}"); tree.write(px, encoding="utf-8")
r = subprocess.run([sys.executable, os.path.join(HERE, "verify_case.py"), "--pscx", px, "--ref", os.path.join(src, "v2.pscx")], capture_output=True, text=True)
diff = [l for l in r.stdout.splitlines() if l.startswith(("FAIL", "MISS", "full diff"))]
print(dst, diff)
want = 0 if h == 4.0 else 1
if len([l for l in diff if l.startswith("FAIL")]) != want or any("SyncUnit : H" not in l for l in diff if l.startswith("FAIL")): sys.exit("unexpected difference")
