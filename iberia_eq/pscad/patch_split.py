r"""Split the Badajoz 400 kV substation bus: TS2 (event 4b) and TS3 (event 6a3) on their own links to BAD (S31 sec 65-66).

usage: python iberia_eq\pscad\patch_split.py --pscx C:\PSCAD_work\<case>\v2.pscx [--plants 161.11:B_BAD_TS2 120.00:B_BAD_TS3]
Why (twin v9h_a, RUNLOG S31 sec 65): all Badajoz plants exported through one 14 ohm link BAD - BAD_TS (pi_section L31);
losing 4a + 4b cut its I^2 X loss by about 100 Mvar and lifted BAD_TS 4-5 kV above the report, so 5b1 and TS3 tripped at
once. TS1 / TS2 / TS3-Badajoz are separate substations (Table 3-3). [inf] each new link = a copy of L31 (14 ohm).
Edits on Main (project unloaded, skill P12; topology change, so a cold start):
  1 for each plant (RES_Plant matched by Sbase): its AC drop wire from the B_BAD_TS bus (y 244) to the AC port is cut
    short to start 2 grid units above the port, and a node label with the new bus name is put at its new top end;
  2 a copy of pi_section L31 per new bus, N1 on node label B_BAD, N2 on the new label (+6 nodes in total).
"""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--plants", nargs="*", default=["161.11:B_BAD_TS2", "120.00:B_BAD_TS3"]); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main.find("schematic")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
num = lambda s: f"{float(s):g}"
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
if any(u.get("defn") == "master:nodelabel" and pv(u)["Name"].get("value", "").startswith("B_BAD_TS2") for u in us): raise SystemExit("already split")
def wpts(w):
    x0, y0 = int(w.get("x")), int(w.get("y")); return [((x0 + int(v.get("x"))) // G, (y0 + int(v.get("y"))) // G) for v in w.findall("vertex")]
wires = [w for w in sch if w.tag == "Wire" and w.get("classid") != "Bus"]
nl = [u for u in us if u.get("defn") == "master:nodelabel" and pv(u)["Name"].get("value") == "B_BAD_TS"][0]
l31 = [u for u in us if u.get("defn") == "master:pi_section" and pv(u)["Name"].get("value") == "L31"]
if len(l31) != 1: raise SystemExit("pi_section L31 not found")
nid = [1_400_000_000]
def put(tmpl, x, y, **kv):
    e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G))
    q = pv(e)
    for k, v in kv.items(): q[k].set("value", str(v))
    sch.append(e); return e
ymax = max(xy(u)[1] for u in us)
for j, spec in enumerate(a.plants):
    sb, newbus = spec.split(":")
    ins = [u for u in us if (u.get("defn") or "").endswith("RES_Plant") and num(pv(u)["Sbase"].get("value")) == num(sb)]
    if len(ins) != 1: raise SystemExit(f"{len(ins)} RES_Plant with Sbase {sb}")
    x, y = xy(ins[0]); ac = (x + 3, y - 2)
    dw = [w for w in wires if ac in wpts(w) and len(wpts(w)) == 2]
    if len(dw) != 1: raise SystemExit(f"plant Sbase {sb}: {len(dw)} wires at its AC port {ac}")
    w = dw[0]; top = min(wpts(w), key=lambda p: p[1])
    if top[1] != 244: raise SystemExit(f"plant Sbase {sb}: drop wire top {top}, expected the B_BAD_TS bus at y 244")
    w.set("x", str(ac[0] * G)); w.set("y", str((ac[1] - 2) * G)); vs = w.findall("vertex"); vs[0].set("x", "0"); vs[0].set("y", "0"); vs[1].set("x", "0"); vs[1].set("y", str(2 * G))
    put(nl, ac[0], ac[1] - 2, Name=newbus)
    px, py = 10 + 12 * j, ymax + 8
    put(l31[0], px, py, Name=f"L31{chr(98 + j)}"); put(nl, px - 1, py, Name="B_BAD"); put(nl, px + 1, py, Name=newbus)
    print(f"plant Sbase {sb}: AC drop cut off B_BAD_TS, now on {newbus}; link L31{chr(98 + j)} (copy of L31, 14 ohm) B_BAD - {newbus} at ({px}, {py})")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
