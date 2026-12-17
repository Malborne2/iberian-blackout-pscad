r"""Exciter ceiling of the SyncUnit definition (RUNLOG S34 sec 141, claude-main): EFMX_1 of the master:excac_2016_2 inside the
SyncUnit definition (built 6.03, = twin key vrmax, group A = every SyncUnit; PumpUnit untouched). Twin o18: vrmax.A 9 +
ka.C 1.25 on the v42 point -> MAD min 402.4 vs 393.6. Exciter data is frozen in snapshots: apply before stage A.
usage: python iberia_eq/pscad/patch_efmx.py --pscx C:\PSCAD_work\<case>\v2.pscx --efmx 9
"""
import argparse, re
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--efmx", type=float, required=True); a = ap.parse_args()
s = open(a.pscx, encoding="utf-8").read()
i = s.index('<Definition classid="UserCmpDefn" name="SyncUnit"'); j = s.index("</Definition>", i)
blk, n = re.subn(r'(<param name="EFMX_1" value=")([^"]+)(")', lambda m: f"{m.group(1)}{a.efmx:g}{m.group(3)}", s[i:j])
if n != 1: raise SystemExit(f"expected 1 EFMX_1 in SyncUnit, found {n}")
open(a.pscx, "w", encoding="utf-8").write(s[:i] + blk + s[j:]); print(f"SyncUnit EFMX_1 -> {a.efmx:g}")
