r"""No relay hold-in for the named plants during the first moments after a restart from a snapshot (Part II base A, paper session 2026-12-25).
Code only: no new storage, node or branch.

usage: python iberia_eq/pscad/patch_holdreset.py --pscx <case>\v2.pscx [--sb 646.67] [--t0 88.0] [--dt 0.05]
Why: in base A the r 76 snapshot holds Badajoz 4a's picked-up timer (started r 69.67 at the best run's level). When a measure raises its threshold,
the 5 % hold-in of patch_hyst (XHY = 0.95 X while picked up) keeps the timer alive whenever 0.95 x the new threshold is below the measured voltage
(1.13125: 1.0747 holds; 1.1375: 1.0806 releases), so 4a trips at r 76.44 although its voltage is far below the new threshold.
Edit: v2:cmphys gets  IF (ABS(SB - sb) < 0.01 .AND. TIME < t0 + dt) XHY = X  before the comparator call: for dt after the restart the plant has no
hold-in, so a timer whose voltage is below the new threshold drops out; normal hold-in afterwards. A plant with the threshold from the start would not
have picked up. Must run after patch_hyst.py (it edits cmphys)."""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--sb", default="646.67"); ap.add_argument("--t0", type=float, default=88.0); ap.add_argument("--dt", type=float, default=0.05); a = ap.parse_args()
root = ET.parse(a.pscx).getroot(); d = [x for x in root.find("definitions") if x.get("name") == "cmphys"]
if not d: sys.exit("v2:cmphys not in the case: run patch_hyst.py first")
seg = [s for s in d[0].iter("segment") if s.get("name") == "Fortran"][0]; anchor = "      CALL EMTDC_X2COMP($INTR,0,XHY,"
if seg.text.count(anchor) != 1: sys.exit("cmphys script not as expected")
n = 0
for sb in a.sb.split(","):
    ln = f"      IF (ABS($SB-{float(sb):.2f}) .LT. 0.01 .AND. TIME .LT. {a.t0 + a.dt:.4f}) XHY = $X\n"
    if ln not in seg.text: seg.text = seg.text.replace(anchor, ln + anchor); n += 1
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"no hold-in before t = {a.t0 + a.dt:.4f} s for Sbase {a.sb} ({n} lines added); written {a.pscx}")
