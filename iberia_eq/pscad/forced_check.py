r"""Forced trips must disconnect the plant, on current and not only on the TRIP flag (S36 sec 64, paper session). For every RES plant of the case
whose Tforce lies inside the record, from Tforce + 0.3 s (0.2 s mean): |I| < 0.15 pu, |P| < 10 MW, |Q| < 30 Mvar, VDF in 0.8-1.2 (terminal still
energised, plant not feeding it). A grid-forming / P1 plant whose gates stayed on after a forced trip failed this (v78gkgb, v78pkgb).
usage: python iberia_eq\pscad\forced_check.py --case <case folder> --rec <record or build output folder> [--wait] [--stop PID] [--tag TAG]
  --wait: wait until the record passes the last check time (live run); --stop PID: on a failure stop that run_v2 supervisor tree (taskkill /T).
Exit 0 pass, 1 fail, 2 error. Plants by Sbase and call order (as settled_check.py).
"""
import argparse, os, re, subprocess, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("--case", required=True); ap.add_argument("--rec", required=True); ap.add_argument("--wait", action="store_true")
ap.add_argument("--stop", type=int); ap.add_argument("--tag", help="live run: wait for the run_v2.py of this tag, stop it on a failure (implies --wait)"); A = ap.parse_args()
if A.tag:                                                         # find the supervisor of a run that has not started yet
    A.wait = True
    while not A.stop:
        o = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \"$($_.ProcessId)`t$($_.CommandLine)\" }"], capture_output=True, text=True).stdout
        m = [l.split("\t")[0] for l in o.splitlines() if re.search(rf"run_v2\.py\s+{re.escape(A.tag)}\s", l)]
        if m: A.stop = int(m[0]); print(f"watching {A.tag} (supervisor PID {A.stop})", flush=True)
        else: time.sleep(30)
b = os.path.join(A.case, "v2.gf81_x86"); names = list(dict.fromkeys(re.findall(r"(RES_Plant\(\d+\)):", open(os.path.join(b, "v2.map"), encoding="latin-1").read())))
f = re.sub(r"&\s*\n\s*&", "", open(os.path.join(b, "Main.f"), encoding="latin-1").read())
sb = [f"{float(v.split(',')[3]):g}" for v in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", f, flags=re.S)]
px = open(os.path.join(A.case, "v2.pscx"), encoding="utf-8", errors="ignore").read(); TF = {}
for u in re.findall(r'<User [^>]*defn="v2:RES_Plant".*?</User>', px, re.S):
    q = dict(re.findall(r'name="(\w+)" value="([^"]*)"', u)); TF[f"{float(q['Sbase'].split()[0]):g}"] = float(q.get("Tforce", "1e9").split()[0])
src = os.path.join(A.rec, "v2.gf81_x86") if os.path.isdir(os.path.join(A.rec, "v2.gf81_x86")) else A.rec
def last_t():
    try:
        with open(os.path.join(src, "v2_01.out"), "rb") as fh: fh.seek(0, 2); n = fh.tell(); fh.seek(max(0, n - 3000)); return float(fh.read().decode(errors="replace").strip().split("\n")[-2].split()[0])
    except Exception: return None
cand = sorted((TF[s] + 0.3, n, s) for n, s in zip(names, sb) if s in TF and TF[s] < 1e5)
if A.wait:
    while (last_t() or 0) < max([x[0] for x in cand if x[0] < 1e5] or [0]) + 0.25 and (last_t() or 0) < 1e9: time.sleep(30)
t, c = load(src, "v2"); t = np.asarray(t); bad = []
want = [x for x in cand if x[0] > t[0] + 0.05]                    # forced inside this record (a stage restart keeps earlier forced plants: checked at their own stage)
if not want: print("forced_check: no forced plant inside the record"); sys.exit(0)
for tc, n, s in want:
    if t[-1] < tc + 0.2: continue                                  # after the end of this record
    w = (t > tc) & (t <= tc + 0.2); g = lambda k: np.asarray(c[n + ":" + k])[w]; VD, VQ, ID, IQ = g("VD"), g("VQ"), g("ID"), g("IQ")
    I = float(np.mean(np.hypot(ID, IQ))); P = float(np.mean(VD * ID + VQ * IQ)) * float(s); Q = float(np.mean(VQ * ID - VD * IQ)) * float(s); V = float(np.mean(g("VDF")))
    ok = I < 0.15 and abs(P) < 10 and abs(Q) < max(30.0, 0.1 * float(s)) and (0.8 < V < 1.2 or abs(V) < 0.01)   # sec 71: filter capacitor stays on (gates blocked,
                                                                   # 0.07 pu of the rating, 48 Mvar on 646.67 MVA); a tripped GFM plant holds VDF at 0
    print(f"{s:>8} MVA forced at t {tc - 0.3:.3f}: |I| {I:.3f} pu, P {P:+.1f} MW, Q {Q:+.1f} Mvar, VDF {V:.3f}  {'ok' if ok else 'FAIL'}")
    if not ok: bad.append(s)
if bad and A.stop: subprocess.run(["taskkill", "/T", "/F", "/PID", str(A.stop)], capture_output=True); print(f"stopped run (PID {A.stop})")
print("forced_check:", "FAIL " + ", ".join(bad) if bad else "PASS"); sys.exit(1 if bad else 0)
