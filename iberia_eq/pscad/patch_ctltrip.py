"""Partial and full relay trips also act on grid-forming and voltage-control plants (RUNLOG sec 229, agent claude-paper).
usage: python iberia_eq/pscad/patch_ctltrip.py --pscx <case .pscx> [--out <file>] [--dry]      run it BEFORE patch_gateon.py
As built, only the current orders of plants in fixed power factor are scaled with the connected share STGSH. A grid-forming plant replaces the orders by GFID / GFIQ
and a plant with Qmode 1 takes its reactive order from the voltage, so both went on at full strength after a trip of stage 2 or 3.
Change in the two summing blocks sumgfmd / sumgfmq: the orders are multiplied by STGSH. No component, node, signal or storage is added; STGSH = 1 before a trip."""
import argparse, sys
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--out"); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
s = open(a.pscx, encoding="utf-8", newline="").read()
if "GFID*STGSH" in s: sys.exit("already patched")
nl = "\r\n" if "$OUT = GFIQ\r\n" in s else "\n"
for old, new in (("IF (GFREL .GT. 0.5) $OUT = GFID", "IF (GFREL .GT. 0.5) $OUT = GFID*STGSH"),
                 ("IF (GFREL .GT. 0.5) $OUT = GFIQ", "IF (GFREL .GT. 0.5) $OUT = GFIQ*STGSH" + nl + "      IF (GFREL .LE. 0.5 .AND. Qmode .GT. 0.5) $OUT = $OUT*STGSH")):
    assert s.count(old) == 1, f"{s.count(old)} x '{old}', 1 expected"; s = s.replace(old, new)
print("current orders of grid-forming and voltage-control plants scaled with STGSH (2 blocks)")
if not a.dry: open(a.out or a.pscx, "w", encoding="utf-8", newline="").write(s); print("written", a.out or a.pscx)
