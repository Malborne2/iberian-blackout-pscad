r"""SyncUnit: hold QH / VH and release the Q-hold integrator just before 12:32:00 instead of at the 5 s rotor release
(S31 sec 67; twin: rms_replay.py --qhold-t).

usage: python iberia_eq\pscad\patch_qhold.py --pscx C:\PSCAD_work\<case>\v2.pscx [--t 11.5]
Why (v8 stage 1 against the twin, RUNLOG S31 sec 67): QH = QOUT and VH = |Vt| are sampled at 5 s (L2N) and the outer Q
loop integrator is released at 5 s (RQ). In PSCAD the units are still settling after the release, so QH / VH differ
from where they settle and the integrators drift during 5-12 s (DVR +0.02-0.03 pu on several units by 12 s), lifting the
pre-event voltages 3-4 kV above the twin. Holding at t0 - 0.5 s makes the units hold the state they settled to (the
PO 7.4 behaviour from 12:32:00 on) and removes the drift.
Edits inside the SyncUnit definition (all instances; project unloaded, skill P12; cold start):
  1 the RQ compare (X 5, OL 1, OH 0) -> X = t;
  2 a new time-sig + compare (X t, OL 0, OH 1) -> label L2Q;
  3 the two sample-and-hold control labels of QH and VH (L2N at (72, 14) and (72, 20)) -> L2Q.
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--t", type=float, default=11.5); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); su = [d for d in root.iter("Definition") if d.get("name") == "SyncUnit"][0]; sch = su.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
lab = lambda u: pv(u)["Name"].get("value") if "Name" in pv(u) else None
labs = [u for u in us if u.get("defn") == "master:datalabel"]
if any(lab(l) == "L2Q" for l in labs): raise SystemExit("already patched (label L2Q exists)")
rq = [u for u in us if u.get("defn") == "master:compare" and xy(u) == (84, 54) and pv(u)["X"].get("value") == "5"]
if len(rq) != 1: raise SystemExit("RQ compare (84, 54) X 5 not found")
pv(rq[0])["X"].set("value", f"{a.t:g}")
hl = [l for l in labs if lab(l) == "L2N" and xy(l) in ((72, 14), (72, 20))]
if len(hl) != 2: raise SystemExit(f"{len(hl)} QH / VH hold control labels found (expected 2)")
for l in hl: pv(l)["Name"].set("value", "L2Q")
ts = [u for u in us if u.get("defn") == "master:time-sig" and xy(u) == (80, 54)][0]
nid = [1_401_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
x0, y0 = 104, 6
put(ts, x0 - 4, y0); put(rq[0], x0, y0, X=f"{a.t:g}", OL="0", OH="1"); put(hl[0], x0 + 2, y0, Name="L2Q")
print(f"SyncUnit: QH / VH held and the Q-hold integrator released at {a.t:g} s (was 5 s); L2Q block at ({x0}, {y0})")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
