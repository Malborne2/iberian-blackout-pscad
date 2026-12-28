"""Corrects patch_macable.py (RUNLOG sec 81, agent claude-paper): the charging of the Strait cables leaves Spain when the breaker opens (BRKMA), not while the relay timer runs (BRKMAi).
Why: with the frequency hovering at the relay threshold the timer (an integrator that never resets) creeps from 0 to 1 over 0.2-0.6 s, and up to about 700 Mvar at 400 kV was taken from WAN and CAR before Morocco opened. This made the first Carmona dip (r 79.5-80.1).
One parameter, no new component, node or storage. BRKMA and BRKMAi are both 0 until the relay picks up, so the change is dormant before the cascade.
usage: python iberia_eq/pscad/patch_macable_w.py --pscx <case>/v2.pscx [--dry]"""
import argparse, sys, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
t = ET.parse(a.pscx); root = t.getroot(); P = [q for u in root.iter("User") if u.get("defn") == "v2:divcab" for q in u.iter("param") if q.get("name") == "W"]
if len(P) != 1 or P[0].get("value") not in ("BRKMAi", "BRKMA"): sys.exit(f"{len(P)} cable blocks found, or W not as expected: nothing written")
old = P[0].get("value"); P[0].set("value", "BRKMA")
if not a.dry: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
print(f"cable charging now leaves with the breaker: W {old} -> BRKMA" + (" (dry run)" if a.dry else f"; written {a.pscx}"))
