"""V3 / V4 / V5 donors and snapshots (paper overnight order). usage: python night_patch.py donor <3|4|5> | snap <3|4|5>"""
import hashlib, json, os, shutil, subprocess, sys
import night_common as n
step, v = sys.argv[1], int(sys.argv[2]); W = n.W; xcc, h = {3: ("0.06", "16.0"), 4: ("0.15", "16.0"), 5: ("0.10", "8.0"), 8: ("0.30", "16.0")}[v]
d = f"{W}/don_v{v}"
if step == "donor":
    os.makedirs(d, exist_ok=True)
    for f in ("v2.pscx", "replay_settings.txt"): shutil.copy(f"{W}/v97k/{f}", f"{d}/{f}")
    n.units(d + "/v2.pscx", xcc=xcc, h=h); sys.exit()
out = f"{W}/snap_t/V{v}"; os.makedirs(out, exist_ok=True); R = W + "/v2_runs"
don = [f"{R}/don_mah4t1/don_mah4t1.snp", f"{R}/don_v{v}t1/don_v{v}t1.snp", f"{R}/don_mah4t2/don_mah4t2.snp", f"{R}/don_v{v}t2/don_v{v}t2.snp"]
src, step1, pat = f"{R}/v97kb1/v97kb1.snp", f"{out}/V{v}_step1.snp", f"{out}/V{v}.snp"
n.tool("snap_transplant.py", "--snp", src, "--old", don[0], "--new", don[1], "--old2", don[2], "--new2", don[3], "--mainf-old", f"{W}/don_mah4/v2.gf81_x86/Main.f", "--mainf-new", d + "/v2.gf81_x86/Main.f", "--out", step1)
log = n.tool("snap_droop_ref.py", "--orig", src, "--snp", step1, "--case", f"{W}/v97kg/v2.gf81_x86", "--out", pat); open(out + "/droop_ref.txt", "w").write(log)
n.tool("check_snapformat.py", src, pat); shutil.copy(f"{R}/v97kb1/run.log", out + "/run.log")
json.dump(dict(tool="snap_transplant", sha256=hashlib.sha256(open(pat, "rb").read()).hexdigest(), old_case=W + "/v97k", new_case=d, donors=don, donor_cases=[W + "/don_mah4", d],
    note=f"state v97kb1.snp; Moroccan H {h}, XCc {xcc} at 16 Iberian units; step 2 snap_droop_ref.py (058dacb6); screening only", rt7_changes=[l.strip() for l in log.splitlines() if l.startswith("SyncUnit")]), open(f"{out}/V{v}.report.json", "w"), indent=1)
