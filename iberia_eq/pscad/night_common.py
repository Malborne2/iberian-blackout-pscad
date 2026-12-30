"""Overnight order (paper session, 2026-12-29): cold chains v101-v104. Shared pieces."""
import os, re, subprocess, sys
import numpy as np
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W = "C:/PSCAD_work/claude-main"; os.environ.update(PSCAD_WORK=W, PSCAD_RUNS=W + "/v2_runs", PSCAD_RUNROOT=W)
ZONES = "CAT:2.0+ARA:2.0+CYL:2.0+NW:2.0+N:2.0+PT_N:2.0"
GRA_BLOCK = {101, 102, 103, 105, 106, 107, 108, 109, 110, 112}   # paper 2026-12-30: Granada (394.44) own OV relay blocked in K, G, C; only the G clock trips it
PSS_P0 = {660, 1045, 1692, 570, 290, 1520, 760, 1035, 621, 414, 535}            # the units of T4
def tool(*x):
    r = subprocess.run([sys.executable, os.path.join(HERE, x[0]), *x[1:]], capture_output=True, text=True); print(r.stdout, r.stderr)
    if r.returncode: sys.exit(f"{x[0]} failed")
    return r.stdout
def units(pscx, xcc=None, h=None, pssk=None):
    """Moroccan H, XCc at the 16 Iberian SyncUnits, PSSK at the 13 units of T4 (as make_donor_v1.py / T4)."""
    tree = ET.parse(pscx); n = [0, 0, 0]; skip = []
    for u in tree.getroot().iter("User"):
        if not (u.get("defn") or "").endswith("SyncUnit"): continue
        p = {q.get("name"): q for q in u.iter("param")}; sb = float(p["Sbase"].get("value"))
        if float(p["P0"].get("value")) < 1.0 and sb <= 500:   # Part II P4 condensers (patch_condensers: P0 0.1 ... 0.8 names them): left as built
            skip.append(f"P0 {p['P0'].get('value')} Sbase {sb:g}"); continue
        if sb == 5556.0 and h: p["H"].set("value", h); n[0] += 1
        if sb < 40000 and sb != 5556.0 and xcc: p["XCc"].set("value", xcc); n[1] += 1
        if pssk and round(float(p["P0"].get("value"))) in PSS_P0: p["PSSK"].set("value", pssk); n[2] += 1
    want = [1 if h else 0, 16 if xcc else 0, 13 if pssk else 0]
    if n != want: sys.exit(f"units changed {n}, expected {want}")
    if skip:
        print(f"condensers skipped ({len(skip)}): " + "; ".join(skip))
        if len(skip) != 6: sys.exit(f"condensers skipped {len(skip)}, expected 6")
    tree.write(pscx, encoding="utf-8")
def final(ver, pscx, base=True):
    if base: tool("patch_v97.py", "--pscx", pscx)
    al, zn = ("1.2", ZONES.replace(":2.0", ":1.6")) if ver == 107 else ("1.5", ZONES)   # v107: paper 2026-12-30
    if ver in (101, 102, 103, 107):
        if "on 16 loads" not in tool("patch_alpha76.py", "--pscx", pscx, "--alpha", al, "--old", "0.8", "--zone", zn, "--run", W + "/v2_runs/v97a"): sys.exit("patch_alpha76: not 16 loads")
    if base: tool("patch_core.py", "--pscx", pscx, "--es", "95", "--pt", "40.7", "--knee", "1.21", "--xair", "0.2")
    if ver >= 102: units(pscx, xcc="0.10", h="16.0", pssk="20" if ver == 103 else None)
def vdf(run, build, sbase="646.67"):
    """(report time, VDF pu, measuring lag) of one named RES plant, as relay_fit_delay.py / shift_levels.py."""
    from legacy_out import load
    bf = f"{W}/{build}/v2.gf81_x86"
    fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read()):
        if x not in order: order.append(x)
    t, c = load(f"{W}/v2_runs/{run}", "v2"); r = np.asarray(t) - 12
    for ch, v in zip(order, cl):
        if f"{float(v[3]):g}" == f"{float(sbase):g}": return r, np.asarray(c[ch + ":VDF"], float)[:len(r)], float(v[28])
    sys.exit(f"{sbase} not in {build}")
def compact():
    import shutil
    if shutil.disk_usage(W).free > 20e9: return                                   # paper 2026-12-29: compress only below 20 GB
    subprocess.run(f'compact /c /s:"{W}\\v2_runs" /i /q *.out'.replace("/v2", "\\v2"), shell=True, stdout=subprocess.DEVNULL)
