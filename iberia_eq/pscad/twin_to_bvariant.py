r"""Carry a twin pre-76 fit (lsq_block12.py levers) into a PSCAD B1-through variant of a staged base (S31 sec 84).

usage: python iberia_eq\pscad\twin_to_bvariant.py --base v15 --name v15e --cpu 16 --g1 0.003314 --g6b 0.019717 --kq2 0.006
           --kd6 1.474 --kd1 0.2 --gra 13.14 [--cal 1.8] [--gra-off -0.5] [--dry]
Mapping (build_rt.py, RUNLOG S31 sec 73 / 83): PSCAD Kiq = twin gain / 1.8 (G1 = P0 660; G6 / G7 = P0 320 / 330; the other
units P0 1045 / 1692 / 570 / 290); Kdrp G6 (P0 320) and G1 (P0 660); Granada relay at GRA pre-event (stage A of the base,
build_<base>.log) + twin dV - 0.5 kV (v13g calibration, sec 83). Restart at r 0 from <base>a.snp, B1 -> B2 -> C.
"""
import argparse, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
for k in ("base", "name", "cpu"): ap.add_argument(f"--{k}", required=True)
for k in ("g1", "g6b", "kq2", "kd6", "kd1", "gra"): ap.add_argument(f"--{k}", type=float, required=True)
ap.add_argument("--cal", type=float, default=1.8); ap.add_argument("--gra-off", type=float, default=-0.5); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
blog = open(os.path.join(HERE, f"build_{a.base}.log"), encoding="utf-8", errors="replace").read()
m = re.search(r"Granada relay at GRA: pre ([\d.]+)", blog)
if not m: sys.exit(f"no Granada pre-event value in build_{a.base}.log")
pg = float(m.group(1)); vt = (pg + a.gra + a.gra_off) / 400
S = [f"SyncUnit|P0=660.0|Kiq={a.g1 / a.cal:.6f},Kdrp={a.kd1:g}"]
S += [f"SyncUnit|P0={p}.0|Kiq={a.g6b / a.cal:.6f}" for p in ("320", "330")] + [f"SyncUnit|P0=320.0|Kdrp={a.kd6:g}"]
S += [f"SyncUnit|P0={p}.0|Kiq={a.kq2 / a.cal:.6f}" for p in ("1045", "1692", "570", "290")]
S += [f"RES_Plant|Sbase=394.44|Vt1={vt:.4f}"]
print(f"Granada: pre {pg:.1f} + {a.gra:g} {a.gra_off:+g} = {400 * vt:.1f} kV")
cmd = [sys.executable, os.path.join(HERE, "stage_variant.py"), "--base", a.base, "--from", "b1", "--through", "--name", a.name, "--cpu", a.cpu]
for s in S: cmd += ["--set", s]
print(" ".join(cmd))
if not a.dry: subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
