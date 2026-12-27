r"""P.O. 7.4 check run (docs/PART2_CHECK_PO74.md of the paper repository): G1-G3 and G5-G7 absorb more after r 76. Code only: no new storage, node or branch.

usage: python iberia_eq/pscad/patch_po74.py --pscx <case>\v2.pscx [--on 1] [--kr 0.05] [--tr 180] [--t0 88]
The Kiq gain of SyncUnit (input QERR, gain KIQS) becomes v2:po74gain, a copy of master:gain. Off, or for any other unit: O = KIQS x I, as before.
On, from t0, for a unit of the table (matched by Sbase and P0): d(DVR)/dt = Kr x min(0, QR - QOUT + 0.005), with QR = Q76 + (QT - Q76) x min(1, (t - t0)/TR),
Q76 and QT in p.u. of the machine base; G1 has QR = QT = -300 Mvar; G4 is not in the table. DVR limits, AVR, PSS and under-excitation limit unchanged."""
import argparse, copy, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--on", type=int, default=1); ap.add_argument("--kr", type=float, default=0.05)
ap.add_argument("--tr", type=float, default=180.0); ap.add_argument("--t0", type=float, default=88.0); a = ap.parse_args()
UNITS = ((1111.1, 660.0, -300, -300), (1222.2, 1045.0, -161, -251), (2144.4, 1692.0, -332, -440), (1222.2, 290.0, -167, -271), (844.4, 320.0, -169, -228), (911.1, 330.0, -59, -246))
lib = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot(); tree = ET.parse(a.pscx); root = tree.getroot(); defs = root.find("definitions")
pv = lambda u: {q.get("name"): q for q in u.iter("param")}
su = [d for d in root.iter("Definition") if d.get("name") == "SyncUnit"][0].find("schematic")
tgt = [u for u in su.findall("User") if u.get("defn") in ("master:gain", "v2:po74gain") and pv(u)["G"].get("value") == "KIQS"]
if len(tgt) != 1: sys.exit(f"{len(tgt)} KIQS gain blocks found")
if not [d for d in defs if d.get("name") == "po74gain"]:
    d = copy.deepcopy([x for x in lib.iter("Definition") if x.get("name") == "gain"][0]); d.set("name", "po74gain"); d.set("id", "1200000903"); d.set("crc", "0"); d.set("group", "")
    cat = d.find("form/category")
    for n, desc, ct, v in (("ON", "P.O. 7.4 rule on", "Constant", "0"), ("KR", "Integral gain", "Constant", "0.05"), ("TR", "Ramp time [s]", "Constant", "180.0"), ("T0", "Start [s]", "Constant", "88.0"),
                           ("QO", "Unit reactive power [pu]", "Variable", "0.0"), ("SB", "Unit rating [MVA]", "Variable", "0.0"), ("PZ", "Unit P0 [MW]", "Variable", "0.0")):
        cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="-1E+308" max="1E+308" unit="" group="" helpmode="Append"' + (' intent="Input" dim="1"' if ct == "Variable" else "")
                                 + f' animate="false"><value>{v}</value><cond type="Enable">true</cond><help /></parameter>'))
    seg = [s for s in d.iter("segment") if s.get("name") == "Fortran"][0]; old = "      $OUT = $G * $IN\n"
    if seg.text.count(old) != 1: sys.exit("master:gain script not as expected")
    tab = "".join(f"      IF (ABS($SB-{s}).LT.0.2 .AND. ABS($PZ-{p}).LT.0.1) THEN\n        XQ76 = {q}.0/{s}\n        XQT = {t}.0/{s}\n      ENDIF\n" for s, p, q, t in UNITS)
    seg.text = " #LOCAL REAL XQ76\n #LOCAL REAL XQT\n" + seg.text.replace(old, "      XQ76 = 1.0E9\n      XQT = 0.0\n" + tab
               + "      IF ($ON.GT.0.5 .AND. REAL(TIME).GE.$T0 .AND. XQ76.LT.1.0E8) THEN\n        $OUT = $KR*AMIN1(0.0, XQ76 + (XQT-XQ76)*AMIN1(1.0, (REAL(TIME)-$T0)/$TR) - $QO + 0.005)\n"
               + "      ELSE\n        $OUT = $G * $IN\n      ENDIF\n")
    defs.append(d)
u = tgt[0]; u.set("defn", "v2:po74gain"); u.set("name", "v2:po74gain"); pl = u.find("paramlist"); q = pv(u)
for k, v in dict(ON=str(a.on), KR=f"{a.kr:g}", TR=f"{a.tr:g}", T0=f"{a.t0:g}", QO="QOUT", SB="Sbase", PZ="P0").items():
    if k in q: q[k].set("value", v)
    else: ET.SubElement(pl, "param", name=k, value=v)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"P.O. 7.4 block: on {a.on}, Kr {a.kr:g}, ramp {a.tr:g} s from t {a.t0:g}; {len(UNITS)} units in the table; written {a.pscx}")
