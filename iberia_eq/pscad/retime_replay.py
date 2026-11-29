r"""Shift the replay clock of a built replay case (S31 sec 39: owner, t0 = 12 s from now on instead of 20 s).

usage: python iberia_eq\pscad\retime_replay.py --pscx C:\PSCAD_work\<case>\v2.pscx [--old 20 --new 12]
Why: with the v6 dynamics the start-up swing after the 5 s rotor release has settled by about 8 s (v6i_b20s: machine
spread 13-19 mHz from 5 to 11 s, as low as later), so 12:32:00 can be at 12 s; every cold replay run is 8 s shorter.
What moves (by new - old seconds), on the Main canvas only:
  * every master:compare whose input label is TR (the time signal) and whose X >= old - 0.1: the replay time steps
    (RES driver steps E*, BRKFR, HVB, PVEN / PVNOT, ...). Frequency thresholds (49.5 ...) read frequency labels, not TR,
    and are left alone; so is the UF logic enable at 10 s (X < old) and a test HVDC compare at 12.0 (X < old).
  * every master:upramp whose input label is TR and whose X1 >= old - 0.1 (RRAMP; DGR if patch_drivers.py already ran).
Not moved here (set by their own tools with --t0 new): RES OV relays and nuclear trips (make_replay.py --t0), the RRAMP
end and DGR (patch_drivers.py --t0), Tforce of event 3 (set_unit_params.py, MT(57.22) = new + 57.22 / 5), the HVDC test
compare (set_live.py). Prints every change; refuses a case already retimed (a comment marker in the project).
"""
import argparse
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--old", type=float, default=20.0)
ap.add_argument("--new", type=float, default=12.0); a = ap.parse_args(); d = a.new - a.old
root = ET.parse(a.pscx).getroot(); main = [x for x in root.iter("Definition") if x.get("name") == "Main"][0]; sch = main.find("schematic")
if main.get("retimed"): raise SystemExit(f"already retimed ({main.get('retimed')})")
us = sch.findall("User"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}; xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
lab = {xy(u): pv(u)["Name"].get("value") for u in us if u.get("defn") == "master:datalabel"}
n = 0
for u in us:
    dn = u.get("defn"); x, y = xy(u)
    if lab.get((x - 2, y)) != "TR": continue
    p = pv(u)
    if dn == "master:compare" and float(p["X"].get("value")) >= a.old - 0.1:
        o = p["X"].get("value"); p["X"].set("value", f"{float(o) + d:.3f}"); n += 1; print(f"compare -> {lab.get((x + 2, y))}: X {o} -> {p['X'].get('value')}")
    elif dn == "master:upramp" and a.old - 0.1 <= float(p["X1"].get("value")) < 500:   # test hooks sit at 1000 s
        o1, o2 = p["X1"].get("value"), p["X2"].get("value")
        p["X1"].set("value", f"{float(o1) + d:g}"); p["X2"].set("value", f"{float(o2) + d:g}"); n += 1
        print(f"upramp -> {lab.get((x + 2, y))}: X1 {o1} -> {p['X1'].get('value')}, X2 {o2} -> {p['X2'].get('value')}")
main.set("retimed", f"{a.old:g}->{a.new:g}")
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"{n} blocks moved by {d:+g} s; written {a.pscx}")
