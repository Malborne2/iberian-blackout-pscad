r"""CE equivalent refit under a v6 Iberian design (S31 sec 26): stability first, then the T1 gate.

usage: python iberia_eq\rms\rms_cefit6.py --design v6e --xew 80 120 --kgw 10 20 40 --tgw 1 3 8 --hw 4 5.84 [--he 4.89]
                                          [--xiw 14] [--case C:\PSCAD_work\v5c_q2] [--jobs 6] [--tag c1]
Why: S31 sec 26. Under the v6 excitation set (make_v6_params.py) every PSS grid point kept one unstable pair: the CE-West
equivalent machine's own governor-electromechanical mode (0.47-0.59 Hz, w / d / DPG of CE-West on top) coupled to the
north-Iberian units without PSS. The CE parameters are [fit] (S31 sec 10-11, fitted under the v5 damping set).
Each grid point: a design file = <design> with ce.X_EW / X_IW / H_W / H_E / Kgov_W and unit_params CE-West Tgov / Kgov
replaced; rms_modes.py <case> --design <point> --eq locked --fmax 6. Acceptance: no unstable eigenvalue, inter-area
(0.12-0.30 Hz, CE-East or CE-West first) 0.18-0.22 Hz with 0.3-3 % damping, every local mode (f > 0.5 Hz, CE not first)
>= --zmin %. Output: sweep/cefit6_<tag>.txt sorted (accepted first, then by the largest unstable sigma).
"""
import argparse, itertools, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ML = re.compile(r"^\s+([\d.]+)\s+(-?[\d.]+)\s+([-+][\d.]+)\s+(\S.*?):")
ap = argparse.ArgumentParser(); ap.add_argument("--design", default="v6e"); ap.add_argument("--case", default=r"C:\PSCAD_work\v5c_q2")
for k, d in (("xew", [80.0]), ("xiw", [14.0]), ("kgw", [40.0]), ("tgw", [1.0]), ("hw", [5.84]), ("he", [4.89])):
    ap.add_argument(f"--{k}", type=float, nargs="+", default=d)
ap.add_argument("--zmin", type=float, default=5.0); ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--tag", default="c1")
a = ap.parse_args()
P0 = json.load(open(os.path.join(HERE, f"{a.design}_params.json"), encoding="utf-8"))


def run(n, xew, xiw, kgw, tgw, hw, he):
    P = json.loads(json.dumps(P0)); name = f"cf6_{a.tag}_{n}"
    P["ce"].update(X_EW=xew, X_IW=xiw, Kgov_W=kgw, H_W=hw, H_E=he)
    P["unit_params"]["CE-West"] = dict(P["unit_params"].get("CE-West", {}), Tgov=tgw, Kgov=kgw)
    P["_doc"] = f"cefit6 point {n} of {a.design}"
    json.dump(P, open(os.path.join(HERE, f"{name}_params.json"), "w", encoding="utf-8"))
    out = os.path.join(HERE, "sweep", f"{name}.txt")
    subprocess.run([sys.executable, os.path.join(HERE, "rms_modes.py"), a.case, "--design", name, "--eq", "locked", "--fmax", "6", "--out", out],
                   capture_output=True, text=True)
    os.remove(os.path.join(HERE, f"{name}_params.json"))
    txt = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
    ms = [(float(r.group(1)), float(r.group(2)), float(r.group(3)), r.group(4).strip()) for r in map(ML.match, txt.splitlines()) if r]
    m = re.search(r"positive real part: (\d+)", txt); nu = int(m.group(1)) if m else -1
    um = re.search(r"positive real part: \d+ ([-+][\d.]+)", txt); smax = float(um.group(1)) if um else 0.0
    ia = next((x for x in ms if 0.12 <= x[0] <= 0.30 and x[3].startswith("CE-")), None)
    loc = [x for x in ms if x[0] > 0.5 and not x[3].startswith("CE-")]; zl = min(loc, key=lambda x: x[1]) if loc else None
    ok = nu == 0 and ia is not None and 0.18 <= ia[0] <= 0.22 and 0.3 <= ia[1] <= 3.0 and zl is not None and zl[1] >= a.zmin
    return ok, smax, n, (xew, xiw, kgw, tgw, hw, he), nu, ia, zl


grid = list(itertools.product(a.xew, a.xiw, a.kgw, a.tgw, a.hw, a.he))
with ThreadPoolExecutor(a.jobs) as ex: res = list(ex.map(lambda p: run(p[0], *p[1]), enumerate(grid)))
res.sort(key=lambda r: (not r[0], r[1]))
f = lambda m: f"{m[0]:.3f} Hz {m[1]:5.2f} %" if m else "n/a"
lines = [f"cefit6 design {a.design}, case {a.case}; columns X_EW X_IW Kgov_W Tgov_W H_W H_E"]
for ok, smax, n, p, nu, ia, zl in res:
    lines.append(f"{n:3d} {'ACCEPT' if ok else '  --  '} unst {nu:2d} (max sigma {smax:+.4f}) | " + " ".join(f"{v:g}" for v in p)
                 + f" | IA {f(ia)} | local min {f(zl)} ({zl[3] if zl else ''})")
txt = "\n".join(lines); print(txt)
open(os.path.join(HERE, "sweep", f"cefit6_{a.tag}.txt"), "w", encoding="utf-8").write(txt + "\n")
