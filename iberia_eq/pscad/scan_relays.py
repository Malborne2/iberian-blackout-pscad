r"""Inventory of every protection / event element in a built v2 case, checked against the intended design (S31 sec 73).

usage: python iberia_eq\pscad\scan_relays.py --pscx C:\PSCAD_work\<case>\v2.pscx
Lists, with a FLAG where a value differs from the design:
  RES_Plant OV relays (all instances): Sbase, Vt1/Tt1/Trel/MeasSide, aggregate stages Nsub/Share/Vt2/Vt3/Tt2/Tt3, Tforce.
    Design: the 11 named plants MeasSide 0 (filtered VDF; MeasSide 1 = POI one-cycle RMS reads 2-3 kV high, sec 69),
    Trel 0.15 s, Tt1 0.1 s (Granada parked Vt1 1.5, forced Tforce 23.444); zone aggregates parked (Vt 1.5 or share 0).
  Under-frequency stages (compare -> mult UFEN -> integral -> compare): measured frequency signal, threshold, delay
    (design 0.15 s; Morocco 0.05 s); pumps M1-M7, LFDD S_ES*/S_PT*, BRKMA.
  Out-of-step relay: phasediff inputs (V_MAD, V_CEW), angle threshold, latch delay; BRKFR time compare (parked 1000).
  Time events on TR (model time): HVDC block, nuclear Ttrip, Table 3-1 steps, E2 steps (parked), PV enable.
"""
import argparse, collections
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); D = {d.get("name"): d for d in root.iter("Definition")}
main = D["Main"]; us = main.find("schematic").findall("User")
pv = lambda u: {q.get("name"): q.get("value") for q in u.iter("param")}
xy = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
L = collections.defaultdict(list)
for u in us:
    if u.get("defn") == "master:datalabel": L[xy(u)].append(pv(u)["Name"])
lab = lambda x, y: (L.get((x, y)) or [None])[0]
NAMED = {"394.44": "R1 Granada", "646.67": "R2 4a", "161.11": "R3 4b", "131.11": "R4 5b1", "120": "R7 TS3", "611.11": "R6 Sevilla",
         "170": "R9 Cadiz", "87.22": "R8 Caceres", "130": "R5 Segovia", "171.11": "R10 Malaga", "588.89": "R11 Cuenca"}
f = lambda s: f"{float(s):g}"
print("== RES_Plant OV relays")
flags = 0
for u in us:
    if not (u.get("defn") or "").endswith("RES_Plant"): continue
    p = pv(u); sb = f(p["Sbase"]); nm = NAMED.get(sb, "aggregate")
    msg = []
    if nm == "R1 Granada":
        if f(p["Vt1"]) != "1.5" or f(p.get("Tforce", "1e9")) != "23.444": msg.append("Granada: expected relay parked (Vt1 1.5) and Tforce 23.444")
    elif nm != "aggregate":
        if p.get("MeasSide") != "0": msg.append(f"MeasSide {p.get('MeasSide')} (expected 0)")
        if f(p.get("Trel", "0")) != "0.15": msg.append(f"Trel {p.get('Trel')} (expected 0.15)")
        if f(p.get("Tt1", "0")) != "0.1": msg.append(f"Tt1 {p.get('Tt1')} (expected 0.1)")
        if not 1.0 < float(p["Vt1"]) < 1.2: msg.append(f"Vt1 {p['Vt1']} outside 1.0-1.2")
    else:
        live = [k for k in ("Vt1", "Vt2", "Vt3") if float(p.get(k, "1.5")) < 1.49 and (k == "Vt1" or float(p.get("Share" + k[-1], "0")) > 0)]
        if live: msg.append(f"aggregate stage(s) armed: {live} (expected parked)")
    flags += bool(msg)
    print(f"  {nm:11s} Sbase {sb:>8s} Vt1 {p['Vt1']:>7s} Tt1 {p.get('Tt1'):>5s} Trel {p.get('Trel'):>5s} MeasSide {p.get('MeasSide')} "
          f"Nsub {p.get('Nsub')} Sh {p.get('Share1')}/{p.get('Share2')}/{p.get('Share3')} Vt2/3 {p.get('Vt2')}/{p.get('Vt3')} Tforce {p.get('Tforce')}"
          + ("   FLAG: " + "; ".join(msg) if msg else ""))
cmp = [u for u in us if u.get("defn") == "master:compare"]
ints = {lab(xy(u)[0] - 2, xy(u)[1]): pv(u).get("T") for u in us if u.get("defn") == "master:integral"}
print("== under-frequency stages (input signal, threshold, delay)")
for u in cmp:
    x, y = xy(u); i_, o_ = lab(x - 2, y), lab(x + 2, y); p = pv(u)
    if i_ and o_ and o_.endswith("b") and (i_.startswith("F_") or i_.endswith("f")):
        base = o_[:-1]; dl = ints.get(base + "c"); exp = "0.05" if base == "BRKMA" else "0.15"
        fl = "" if dl == exp else f"   FLAG: delay {dl} (expected {exp})"; flags += bool(fl)
        print(f"  {base:8s} measures {i_:12s} f < {p['X']:>6s} Hz  delay {dl}{fl}")
print("== out-of-step relay")
for u in us:
    if u.get("defn") == "master:phasediff":
        x, y = xy(u); print(f"  phasediff S1 {lab(x, y - 2)} S2 {lab(x, y + 2)} -> {lab(x + 4, y)} (DorR {pv(u).get('DorR')}, View {pv(u).get('View')})")
for u in cmp:
    x, y = xy(u); i_, o_ = lab(x - 2, y), lab(x + 2, y)
    if i_ in ("AMC", "AMCn", "OOSi"): print(f"  compare {i_} > {pv(u)['X']} -> {o_}")
print(f"  OOS latch delay {ints.get('OOSc')}")
print("== time events (compare on TR)")
ev = collections.defaultdict(list)
for u in cmp:
    x, y = xy(u); i_, o_ = lab(x - 2, y), lab(x + 2, y)
    if i_ == "TR": ev[(o_ or "?")[:3] if (o_ or "").startswith(("UN", "EN", "ES", "EO")) else o_].append(pv(u)["X"])
for k, v in sorted(ev.items(), key=lambda kv: str(kv[0])): print(f"  {k}: {', '.join(sorted(v, key=float)[:8])}{' ...' if len(v) > 8 else ''} ({len(v)})")
print("== SyncUnit trips / Q-hold")
for u in us:
    if (u.get("defn") or "").endswith("SyncUnit"):
        p = pv(u); print(f"  P0 {p['P0']:>7s} Ttrip {p.get('Ttrip'):>8s} Ptrip {p.get('Ptrip'):>8s} Kiq {p.get('Kiq')} Kdrp {p.get('Kdrp')}")
su = D["SyncUnit"].find("schematic").findall("User")
print("  SyncUnit Q-hold release compare X:", [pv(u)["X"] for u in su if u.get("defn") == "master:compare" and pv(u).get("OL") == "1"],
      "| hold labels:", sorted({pv(u)["Name"] for u in su if u.get("defn") == "master:datalabel" and pv(u)["Name"] in ("L2N", "L2Q")}))
print(f"FLAGS: {flags}")
