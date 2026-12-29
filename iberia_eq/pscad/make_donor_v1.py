r"""Donor case for V1 / V2 (paper, 2026-12-29): v97k with Moroccan H 16 s and XCc 0.10 pu at the 16 Iberian SyncUnits (CEW, CEE, Moroccan unit: 0).
usage: python iberia_eq\pscad\make_donor_v1.py   -> C:\PSCAD_work\claude-main\don_v1 (checked with verify_case: only SyncUnit H and XCc differ)"""
import os, shutil, subprocess, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work\claude-main")
src, dst = os.path.join(W, "v97k"), os.path.join(W, "don_v1"); os.makedirs(dst, exist_ok=True)
for f in ("v2.pscx", "replay_settings.txt"): shutil.copy(os.path.join(src, f), os.path.join(dst, f))
px = os.path.join(dst, "v2.pscx"); tree = ET.parse(px); nx = nh = 0
for u in tree.getroot().iter("User"):
    p = {q.get("name"): q for q in u.iter("param")}
    if not (u.get("defn") or "").endswith("SyncUnit"): continue
    sb = float(p["Sbase"].get("value"))
    if sb == 5556.0: p["H"].set("value", "16.0"); nh += 1
    elif sb < 40000: p["XCc"].set("value", "0.10"); nx += 1
if (nh, nx) != (1, 16): sys.exit(f"changed H on {nh} units, XCc on {nx}: expected 1 and 16")
tree.write(px, encoding="utf-8")
r = subprocess.run([sys.executable, os.path.join(HERE, "verify_case.py"), "--pscx", px, "--ref", os.path.join(src, "v2.pscx")], capture_output=True, text=True)
L = [l for l in r.stdout.splitlines() if l.startswith(("FAIL", "MISS", "full diff"))]; print("\n".join(L))
F = [l for l in L if l.startswith(("FAIL", "MISS"))]
if len(F) != 17 or any(not l.startswith(("FAIL SyncUnit : H ", "FAIL SyncUnit : XCc ")) for l in F): sys.exit("unexpected difference")
