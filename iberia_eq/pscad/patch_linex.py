r"""Scale the series impedance (R and L, positive and zero sequence) of named line pi-sections in a case (RUNLOG S34c sec 112, claude-main).

usage: python iberia_eq/pscad/patch_linex.py --pscx C:\PSCAD_work\<case>\v2.pscx --scale L11=2,L17=1.5,L22=0.5,L_CCS=0.3
Names: L<i> = pp_v2 line index i (L11 CAT-FR, L17 FR-N, L22 N-NW, L0 ARA-CAT), L_CCS = CAT-CAT_S (patch_catsplit).
Charging (C) is kept. R scales with L (R/X kept). The case must not be loaded in PSCAD. Prints old -> new X per line.
Why: the offline dip optimizers (sec 110-111) find the tie equivalents too strong (slip centre inside Catalonia; Madrid dip
362 vs 420 kV, Santa Llogaia [FR] Fig 3-14 230 kV too deep); the reduction fitted them to flows (PTDF), not to slip geometry.
"""
import argparse, math
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--scale", required=True); a = ap.parse_args()
W50 = 2 * math.pi * 50
tree = ET.parse(a.pscx); root = tree.getroot()
main_ = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]
pis = {}
for u in main_.find("schematic").findall("User"):
    if u.get("defn") == "master:pi_section":
        p = {q.get("name"): q for q in u.iter("param")}
        pis[p["Name"].get("value")] = p
for kv in a.scale.split(","):
    nm, s = kv.split("="); s = float(s)
    if nm not in pis: raise SystemExit(f"{nm}: no pi_section of that name")
    p = pis[nm]; x0 = float(p["Lp1"].get("value")) * W50
    for k in ("Rp1", "Lp1", "Rz1", "Lz1"): p[k].set("value", f"{float(p[k].get('value')) * s:.6g}")
    print(f"{nm}: X {x0:.1f} -> {x0 * s:.1f} ohm (x {s:g})")
tree.write(a.pscx, encoding="unicode") if False else open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
