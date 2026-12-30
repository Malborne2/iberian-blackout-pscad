"""Stage C of a cold chain (paper 2026-12-29): from gp if Badajoz 4a on its relay trips within 0.2 s of r 76.44, else from g with the clock.
Other relays: N1 (v97kgY1) plus the chain's level shift (shift_levels.py --zones). usage: python night_c.py <101..104> <extra ramp MW> <cpu>"""
import json, os, re, subprocess, sys
import numpy as np
import night_common as n
ver, extra, cpu = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; os.chdir(n.HERE)
mw = {101: 3730, 102: 3930, 103: 3930, 104: 3930, 105: 3430, 106: 3730, 107: 3630, 108: 3430, 109: 3730, 110: 3430}[ver] + extra
vt = float(open(f"night_v{ver}_vt.txt").read()) if os.path.exists(f"night_v{ver}_vt.txt") else None
base = f"v{ver}kg"
if vt and os.path.exists(f"{n.W}/v2_runs/v{ver}kgpb"):
    r, v, trel = n.vdf(f"v{ver}kgpb", f"v{ver}kgp"); y = v.copy()
    for k in range(1, len(v)): y[k] = y[k - 1] + (v[k] - y[k - 1]) * (r[k] - r[k - 1]) / max(trel, 1e-4)
    below = np.flatnonzero(y <= vt); pick = r[below[-1] + 1] if len(below) and below[-1] + 1 < len(r) else (r[0] if not len(below) else None)
    print("Badajoz 4a pickup r", pick, "-> trip", None if pick is None else round(float(pick) + 6.77, 3))
    # paper 2026-12-30: C always starts from g (4a by clock); the gp pickup is reported only
name = base + "C" + ("2" if extra else "")
p = subprocess.run([sys.executable, "shift_levels.py", "stagec_w.txt", "v97kgY1", "v97kgb", base + "b", name, "--zones"], capture_output=True, text=True)
if p.returncode: sys.exit("shift_levels failed:\n" + p.stderr[-1500:])
print(p.stdout.splitlines()[0], flush=True)   # shifted levels, logged in every C build
s = next(l for l in p.stdout.splitlines() if l.startswith(name + " |")).split("|", 1)[1].split(); K = dict(x.split("=", 1) for x in s)
pat = K["pat"].split(";"); pat = [re.sub(r"--mw=\d+", f"--mw={mw}", x) for x in pat]
if ver == 104: pat = [re.sub(r"--run=.*$", f"--run={n.W}/v2_runs/{base}b", x) for x in pat]
else:
    pat = [x for x in pat if not x.startswith("patch_alpha76.py")]; K.pop("screen", None)
K["pat"] = ";".join(pat); K.pop("casebase", None); K.pop("caseallow", None)
if base.endswith("p"):
    K["tforce"] = ",".join(x for x in K["tforce"].split(",") if not x.startswith("646.67:")); K.pop("rforce", None); K["drop"] = ",".join(filter(None, [K.get("drop"), "rforce"]))
    K["rvt"] = ",".join(f"646.67:{vt:.5f}" if x.startswith("646.67:") else x for x in K["rvt"].split(","))
if True:   # paper 2026-12-30: Granada by clock only, own relay blocked in every C
    assert "394.44:" not in K["rvt"]; K["rvt"] += ",394.44:1.5000"
ref = dict(x.split("=", 1) for x in next(l for l in open("stagec_w.txt", encoding="utf-8") if l.split("|")[0].strip() == "v97kgY1").split("|", 1)[1].split())
pubv = lambda k: {x.split(":")[0]: float(x.split(":")[1]) for x in k["rvt"].split(",") if x.split(":")[0] in ("611.11", "87.22", "171.11")}
assert len(pubv(K)) == 3 and pubv(K) == pubv(ref), ("published setting moved", pubv(K), pubv(ref))
print("published settings unchanged [pu]:", pubv(K), flush=True)
if ver >= 105: K["unlate"] = "1.5@80"   # paper 2026-12-30
open(f"stagec_night_{name}.txt", "w", encoding="utf-8", newline="\n").write(name + " | " + " ".join(f"{a}={b}" for a, b in K.items()) + "\n")
if "dry" in sys.argv: raise SystemExit("dry: spec written, not launched")
n.compact()
print("stage C from", base, "ramp", mw, flush=True); os.chdir(n.W + "/w36")
raise SystemExit(subprocess.run([sys.executable, n.HERE + "/make_stagec.py", "--base", base, "--pre-from", "v49", "--cpus", cpu, "--spec", f"{n.HERE}/stagec_night_{name}.txt", "--only", name, "--dur-c", "100"]).returncode)
