r"""v6 PSS group tuning in the RMS twin (S31 sec 24): sensitivity of the target modes to each PSS group, then a grid.

usage:
  python iberia_eq\rms\rms_v6tune.py sens --base "--ka 80 --nuc ac1c" [--case C:\PSCAD_work\v5c_q2] [--tag s1]
      base + one run per group (ccgt, pt, ma, ptp) with that group's Kpss x 1.5 (ptp: -10 -> -15); prints d(sigma) of the
      target modes: inter-area (0.15-0.26 Hz, CE-East first), CE-West (0.3-0.5 Hz, CE-West first), and every mode with
      damping < 5 % in the base (matched by nearest frequency)
  python iberia_eq\rms\rms_v6tune.py grid --base "--ka 80 --nuc ac1c" --ccgt 20:0.391:0.02 30:0.391:0.02 --pt ... --ma ... --ptp ...
      every combination; acceptance as rms_robust.py (all stable, local f > 0.5 Hz >= --zmin %, inter-area 0.18-0.22 Hz
      and 0.3-3 %); output sweep/v6_<tag>.txt sorted
Each point: make_v6_params.py --name v6t_<tag>_<n> <base> --groups ... ; rms_modes.py <case> --design v6t_<tag>_<n>
--eq locked --fmax 6. The generated design files are deleted after parsing (the mode files are kept).
"""
import argparse, itertools, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ML = re.compile(r"^\s+([\d.]+)\s+(-?[\d.]+)\s+([-+][\d.]+)\s+(\S.*?):")
ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=("sens", "grid")); ap.add_argument("--base", default="--ka 80 --nuc ac1c")
ap.add_argument("--case", default=r"C:\PSCAD_work\v5c_q2"); ap.add_argument("--tag", default="t1"); ap.add_argument("--jobs", type=int, default=6)
ap.add_argument("--zmin", type=float, default=5.0)
for g in ("ccgt", "pt", "ma", "ptp"): ap.add_argument(f"--{g}", nargs="*", default=[])
a = ap.parse_args()
DEF = dict(ccgt="20:0.391:0.02", pt="20:0.391:0.02", ma="40:0.262:0.02", ptp="-10:0.391:0.02")


def modes(txt):
    out = []
    for ln in txt.splitlines():
        r = ML.match(ln)
        if r: out.append((float(r.group(1)), float(r.group(2)), float(r.group(3)), r.group(4).strip()))
    m = re.search(r"positive real part: (\d+)", txt); return out, (int(m.group(1)) if m else -1)


def run(n, groups):
    name = f"v6t_{a.tag}_{n}"; out = os.path.join(HERE, "sweep", f"{name}.txt")
    subprocess.run([sys.executable, os.path.join(HERE, "make_v6_params.py"), "--name", name, *a.base.split(), "--groups",
                    *[f"{g}={v}" for g, v in groups.items()]], capture_output=True, text=True)
    subprocess.run([sys.executable, os.path.join(HERE, "rms_modes.py"), a.case, "--design", name, "--eq", "locked", "--fmax", "6",
                    "--out", out], capture_output=True, text=True)
    try: os.remove(os.path.join(HERE, f"{name}_params.json"))
    except OSError: pass
    return modes(open(out, encoding="utf-8").read() if os.path.exists(out) else "")


def targets(ms):
    ia = next((m for m in ms if 0.15 <= m[0] <= 0.26 and m[3].startswith("CE-East")), None)
    cw = next((m for m in ms if 0.3 <= m[0] <= 0.5 and m[3].startswith("CE-West")), None)
    return ia, cw


if a.mode == "sens":
    pts = [dict(DEF)]
    for g in ("ccgt", "pt", "ma", "ptp"):
        d = dict(DEF); k, t1, t2 = d[g].split(":"); d[g] = f"{float(k) * 1.5}:{t1}:{t2}"; pts.append(d)
    with ThreadPoolExecutor(a.jobs) as ex: res = list(ex.map(lambda p: run(p[0], p[1]), enumerate(pts)))
    base, nb = res[0]; weak = [m for m in base if m[1] < 5.0 and m[0] > 0.1]
    lines = [f"base {a.base} {DEF}: {nb} unstable; target modes (f, damping, sigma, first participant):"]
    lines += [f"  {m[0]:.3f} Hz {m[1]:6.2f} % sigma {m[2]:+.4f}  {m[3]}" for m in weak]
    lines.append("d(sigma) for Kpss x 1.5 of each group (negative = more damping); unstable count:")
    for g, (ms, nu) in zip(("ccgt", "pt", "ma", "ptp"), res[1:]):
        ds = []
        for w in weak:
            near = min(ms, key=lambda m: abs(m[0] - w[0]) + (0 if m[3] == w[3] else 0.05)) if ms else None
            ds.append(f"{w[0]:.2f} Hz {near[2] - w[2]:+.4f}" if near else "n/a")
        lines.append(f"  {g:5s} unst {nu:2d}: " + "; ".join(ds))
else:
    gl = {g: ([v for it in getattr(a, g) for v in it.split(",")] or [DEF[g]]) for g in ("ccgt", "pt", "ma", "ptp")}   # comma lists: --ptp=-5:0.391:0.02,-10:...
    pts = [dict(zip(gl, c)) for c in itertools.product(*gl.values())]
    with ThreadPoolExecutor(a.jobs) as ex: res = list(ex.map(lambda p: run(p[0], p[1]), enumerate(pts)))
    rows = []
    for n, (p, (ms, nu)) in enumerate(zip(pts, res)):
        loc = [m for m in ms if m[0] > 0.5 and not m[3].startswith("CE-")]; zl = min(loc) if loc else None
        zl = min(loc, key=lambda m: m[1]) if loc else None; ia, cw = targets(ms)
        ok = nu == 0 and zl is not None and zl[1] >= a.zmin and ia is not None and 0.18 <= ia[0] <= 0.22 and 0.3 <= ia[1] <= 3.0
        rows.append((ok, zl[1] if zl else -99, n, p, nu, zl, ia, cw))
    rows.sort(key=lambda r: (not r[0], -r[1]))
    lines = [f"grid base {a.base}, case {a.case}, zmin {a.zmin} %"]
    for ok, _, n, p, nu, zl, ia, cw in rows:
        f = lambda m: f"{m[0]:.3f} Hz {m[1]:5.2f} %" if m else "n/a"
        lines.append(f"{n:3d} {'ACCEPT' if ok else '  --  '} unst {nu:2d} | " + " ".join(f"{g}={v}" for g, v in p.items())
                     + f" | local min {f(zl)} ({zl[3] if zl else ''}) | IA {f(ia)} | CE-W {f(cw)}")
txt = "\n".join(lines); print(txt)
open(os.path.join(HERE, "sweep", f"v6_{a.mode}_{a.tag}.txt"), "w", encoding="utf-8").write(txt + "\n")
