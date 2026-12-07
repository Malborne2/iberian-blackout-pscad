r"""Distribution shunts leave with the shed load, without touching the bus shunt element (RUNLOG S32 sec 22, agent claude-mac).

usage: python iberia_eq/pscad/patch_dsoshed2.py --pscx C:\PSCAD_work\<agent>\<case>\v2.pscx --mode reactor|breaker [--dry]
Why a second patch: patch_dsoshed.py fed CSH_<bus> (master:varrlc) a signal C. With M = 1 and C = C_tot exactly, B1 still
drifted from its unpatched twin (WAN +5, GRA +8.5 kV by r 50-55, sec 22), while the unpatched control v22ob1 reproduced
v18b1 to the digit: a master:varrlc with a signal C is not equivalent to the fixed one. Here CSH_<bus> keeps its element
type and a fixed C; the shed share of the distribution charging (Qdso, cal_s29/base_vk3_net.p) is removed by an added branch.
  --mode reactor: per bus a v2:varrlc0 inductor (the element the loads use for their variable L) to ground at the bus node,
     L = (400 kV)^2 / (w Qs), Qs = hardlimit(Qc (1 - M), qmin, Qc), Qc = capacitive Qdso [Mvar] at 1 pu; it cancels the
     shed share (1 - M) of the DSO charging at 50 Hz. With M = 1 it absorbs qmin (default 0.01 Mvar per bus: L ~ 51 kH).
     CSH_<bus> unchanged.
  --mode breaker: CSH_<bus> C = C_tot - 3 b C_dso (still a fixed value) and three fixed blocks b C_dso (b = 0.1033, the
     model's final LFDD share 0.31 / 3), each behind a master:breaker3 that opens when M <= 1 - (k - 0.5) b
     (0.948 / 0.845 / 0.742): fixed elements only, a 0.1 C_dso step resolution. Closed: RON 0.005 ohm in series.
     LICENSE LIMIT (S32 sec 22): 200 electrical nodes; v6j12cs has ~183, each block adds 3 (v24b with 12 x 3 blocks: 291,
     refused). So: --blocks 1 --buses CAT,PT_S,N,VAL,ARA (15 nodes, ~70 % of the capacitive Qdso, opens at M <= 0.845).
M = M_ES (Spanish buses) / M_PT (PT_N, PT_S). Connections: an electrical node label DSO_<bus> on CSH_<bus>'s bus terminal
(the end of its wire from the bus) and on the new branch, which sits with its controls in an empty rectangle of Main.
Both need a new cold stage A; check: stage A + B1 identical to v18b1 (cmp_records.py) before any stage C.
"""
import argparse, copy, math, os
import xml.etree.ElementTree as ET
import pandapower as pp
G = 18; W = 2 * math.pi * 50
HERE = os.path.dirname(os.path.abspath(__file__)); IEQ = os.path.dirname(HERE)
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mode", choices=("reactor", "breaker"), required=True)
ap.add_argument("--qmin", type=float, default=0.01); ap.add_argument("--dry", action="store_true")
ap.add_argument("--blocks", type=int, default=3, help="breaker mode: blocks per bus (3 nodes each)")
ap.add_argument("--buses", help="comma list of buses to patch (default all with capacitive Qdso)"); a = ap.parse_args()
B = 0.31 / a.blocks
net = pp.from_pickle(os.path.join(IEQ, "cal_s29", "base_vk3_net.p"))
QD = {net.bus.name[sh.bus]: sh.q_mvar for _, sh in net.shunt.iterrows() if sh["name"].startswith("Qdso")}   # + absorbing
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = [u for u in sch if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
nm = lambda u: pv(u)["Name"].get("value", "") if "Name" in pv(u) else ""
if any(u.get("defn") == "master:nodelabel" and nm(u).startswith("DSO_") for u in us): raise SystemExit("already patched (DSO_ node labels exist)")
T = lambda df, f=lambda u: True: [u for u in us if u.get("defn") == df and f(u)][0]
lT, gT, cT, hlT, dvT, cmT, ndT, grT = (T(d) for d in ("master:datalabel", "master:gain", "master:const", "master:hardlimit", "master:div",
                                                      "master:compare", "master:nodelabel", "master:ground"))
sjT = T("master:sumjct", lambda u: pv(u)["F"].get("value") == "1" and pv(u)["D"].get("value") == "1")
rlT = T("v2:varrlc0", lambda u: pv(u)["RLC"].get("value") == "1")              # a load's variable inductor
bkT = T("master:breaker3")
csh = sorted([u for u in us if u.get("defn") == "master:varrlc" and nm(u).startswith("CSH_") and pv(u)["RLC"].get("value") == "2"], key=nm)
# bus terminal of each shunt: port A at the component origin, reached by a wire ending there (checked on CSH_GRA, S32 sec 22)
wend = set()
for w in sch.iter("Wire"):
    x0, y0 = int(w.get("x")), int(w.get("y"))
    for v in w.iter("vertex"): wend.add((x0 + int(v.get("x")), y0 + int(v.get("y"))))
# empty rectangle (as patch_dsoshed.py): components and wire paths occupied with a margin
occ = set()
def mark(x, y, m=3):
    for dx in range(-m, m + 1):
        for dy in range(-m, m + 1): occ.add((x + dx, y + dy))
for u in sch.iter():
    if u.get("x") is None or u.get("y") is None: continue
    bx, by = int(u.get("x")) // G, int(u.get("y")) // G; mark(bx, by)
    vs = [(bx + int(v.get("x")) // G, by + int(v.get("y")) // G) for v in u.iter("vertex")]
    for (ax, ay), (cx, cy) in zip(vs, vs[1:]):
        n_ = max(abs(cx - ax), abs(cy - ay), 1)
        for t in range(n_ + 1): mark(round(ax + t / n_ * (cx - ax)), round(ay + t / n_ * (cy - ay)), 1)
XS = [int(u.get("x")) // G for u in us]; YS = [int(u.get("y")) // G for u in us]
RW, RH = (44 if a.mode == "reactor" else 58), 7
rows = [u for u in csh if (nm(u)[4:].replace("_", "-") in QD or nm(u)[4:] in QD) and (not a.buses or nm(u)[4:] in a.buses.split(","))]
NC = 3; NR = -(-len(rows) // NC); BW, BH = (RW + 4) * NC + 4, RH * NR + 6
free = lambda x, y: all((i, j) not in occ for i in range(x - 4, x + BW) for j in range(y - 4, y + BH))
spot = next(((x, y) for y in range(min(YS) + 6, max(YS) - BH, 4) for x in range(min(XS) + 6, max(XS) - BW, 4) if free(x, y)), None)
if spot is None: raise SystemExit(f"no free {BW} x {BH} rectangle inside the canvas extents: place by hand")
x00, y00 = spot; nid = [1_530_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
print(f"mode {a.mode}: {len(rows)} bus shunts; free {BW} x {BH} rectangle at grid ({x00}, {y00})")
row = 0
for u in rows:
    sb = nm(u)[4:]; bus = sb.replace("_", "-") if sb.replace("_", "-") in QD else sb
    ctot = float(pv(u)["C"].get("value")); qc = -QD[bus]                       # capacitive Mvar at 1 pu (> 0)
    if qc <= 0: print(f"  {sb}: Qdso {QD[bus]:+.1f} Mvar not capacitive: skipped"); continue
    if (int(u.get("x")), int(u.get("y"))) not in wend: raise SystemExit(f"{sb}: no wire ends at the shunt's terminal: check by hand")
    cd = qc * 1e6 / (W * 400.0 ** 2); m = "M_PT" if sb.startswith("PT") else "M_ES"
    put(ndT, int(u.get("x")) // G, int(u.get("y")) // G, Name=f"DSO_{sb}")       # tap: node label on the shunt's bus terminal
    x0 = x00 + 4 + (RW + 4) * (row // NR); y = y00 + 4 + RH * (row % NR); row += 1
    if a.mode == "reactor":
        lmax = 400.0 ** 2 / (W * a.qmin)
        put(lT, x0, y, Name=m); put(gT, x0 + 2, y, G=f"{-qc:.6g}"); put(lT, x0 + 4, y, Name=f"DSQa_{sb}")
        put(cT, x0 + 2, y + 3, Value=f"{qc:.6g}"); put(lT, x0 + 4, y + 3, Name=f"DSQb_{sb}")
        put(lT, x0 + 8, y, Name=f"DSQa_{sb}"); put(sjT, x0 + 10, y, D="1", F="1"); put(lT, x0 + 10, y + 2, Name=f"DSQb_{sb}"); put(lT, x0 + 12, y, Name=f"DSQx_{sb}")
        hl = {"UL": f"{qc:.6g}", "LL": f"{a.qmin:.6g}"}
        put(lT, x0 + 15, y, Name=f"DSQx_{sb}"); put(hlT, x0 + 17, y, **{k: v for k, v in hl.items() if k in pv(hlT)}); put(lT, x0 + 19, y, Name=f"DSQs_{sb}")
        put(cT, x0 + 21, y + 3, Value=f"{400.0 ** 2 / W:.6g}"); put(lT, x0 + 23, y + 3, Name=f"DSK_{sb}")
        put(lT, x0 + 24, y, Name=f"DSK_{sb}"); put(dvT, x0 + 26, y); put(lT, x0 + 26, y + 2, Name=f"DSQs_{sb}"); put(lT, x0 + 28, y, Name=f"DSL_{sb}")
        put(ndT, x0 + 33, y, Name=f"DSO_{sb}")
        r = put(rlT, x0 + 33, y, Name=f"VDSO_{sb}", L=f"DSL_{sb}", **({"X0": f"{lmax:.6g}"} if "X0" in pv(rlT) else {}))
        put(grT, x0 + 35, y)
        print(f"  {sb:5s} Qc {qc:7.1f} Mvar ({m}): reactor L = {400.0 ** 2 / W:.1f} / Qs H, {lmax:.4g} H at M = 1")
    else:
        cnew = ctot - a.blocks * B * cd
        if cnew <= 0: print(f"  {sb}: C_tot {ctot:.4f} - n b C_dso {a.blocks * B * cd:.4f} <= 0: skipped"); continue
        pv(u)["C"].set("value", f"{cnew:.6g}")
        for k in range(1, a.blocks + 1):
            xk = x0 + 18 * (k - 1); thr = 1 - (k - 0.5) * B
            put(lT, xk, y, Name=m); put(cmT, xk + 2, y, X=f"{thr:.4f}", OH="0.0", OL="1.0"); put(lT, xk + 4, y, Name=f"BDSO{k}_{sb}")
            put(ndT, xk + 6, y + 3, Name=f"DSO_{sb}")
            put(bkT, xk + 8, y + 3, NAME=f"BDSO{k}_{sb}", BP=f"PBDSO{k}_{sb}")
            cap = copy.deepcopy(u); nid[0] += 1; cap.set("id", str(nid[0])); cap.set("x", str((xk + 10) * G)); cap.set("y", str((y + 3) * G))
            pv(cap)["Name"].set("value", f"CDSO{k}_{sb}"); pv(cap)["C"].set("value", f"{B * cd:.6g}"); sch.append(cap)
            put(grT, xk + 12, y + 3)
        print(f"  {sb:5s} CSH {ctot:.4f} -> {cnew:.4f} uF + {a.blocks} x {B * cd:.4f} uF behind breakers ({m} <= "
              + " / ".join(f"{1 - (k - 0.5) * B:.3f}" for k in range(1, a.blocks + 1)) + ")")
if a.dry: print("dry run: nothing written"); raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
