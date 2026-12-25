r"""--set arguments for the v78 quiet runs (S36 sec 47): stage_variant --from q restarts a v78 build at r 0 from its stage-A snapshot and runs 6 s.
mode g: every RES plant GFon 1, Tgfm <t> (grid forming released at t), TV 0.004; mode p: every plant Qmode 1, Kqv 2.67, Itot 1.1, Tp1 <t> and
Vset = VDF0 + IQ0 / Kqv from the record (0.2 s mean around --at), as net_gfm.py p1 does, so IQREF at the switch equals the recorded IQ.
usage: python iberia_eq\pscad\mitigation\gfm\quiet_sets.py --mode g|p --build v78 --rec v78a --at 11.95 --t 13.0
--fmt res prints the make_stagec res= value instead (full v78g / v78p chains). Prints one --set "..." per plant (plants by Sbase; channel order from the build's map and Main.f, as net_gfm.py).
"""
import argparse, os, re, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("--mode", choices=("g", "p"), required=True); ap.add_argument("--build", default="v78"); ap.add_argument("--rec", default="v78a")
ap.add_argument("--at", type=float, default=11.95); ap.add_argument("--t", type=float, default=13.0); ap.add_argument("--kqv", type=float, default=2.67); ap.add_argument("--itot", type=float, default=1.1)
ap.add_argument("--fmt", choices=("set", "res"), default="set", help="set: stage_variant --set list; res: make_stagec res= value (S36 sec 50)")
a = ap.parse_args()
W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); R = os.environ.get("PSCAD_RUNS", os.path.join(W, "v2_runs")); bf = os.path.join(W, a.build, "v2.gf81_x86")
import glob                                                                  # S36 sec 51: the build's plant order must be the one that wrote the record
_rf = glob.glob(os.path.join(R, a.rec, "*.out")) or glob.glob(os.path.join(R, a.rec, "*"))
if _rf and os.path.getmtime(os.path.join(bf, "v2.map")) > max(os.path.getmtime(f) for f in _rf):
    sys.exit(f"quiet_sets: build {a.build} is newer than record {a.rec}: its plant order may differ (use the build that wrote the record)")
order = []
for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
    if x not in order: order.append(x)
fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read()); tt, c = load(os.path.join(R, a.rec), "v2"); m = (tt > a.at - 0.1) & (tt <= a.at + 0.1)
sets = []
for i, v in zip(order, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)):
    sb = f"{float([q.strip() for q in v.split(',')][3]):g}"
    if a.mode == "g": sets.append(f"RES_Plant|Sbase={sb}|GFon=1,Tgfm={a.t:g},TV=0.004")      # TV 4 ms: the network value (sec 38)
    else:
        vs = float(c[i + ":VDF"][m].mean()) + float(c[i + ":IQ"][m].mean()) / a.kqv
        sets.append(f"RES_Plant|Sbase={sb}|Qmode=1,Kqv={a.kqv:g},Itot={a.itot:g},Tp1={a.t:g},Vset={vs:.5f}")
if a.fmt == "res": print("res=" + ";".join(x.split("|", 1)[1].replace("Sbase=", "", 1).replace("|", ":", 1).replace(",", "/") for x in sets))
else: print(" ".join(f'--set "{s}"' for s in sets))
