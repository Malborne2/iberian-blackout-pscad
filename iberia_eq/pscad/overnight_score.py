r"""Overnight table (claude-paper sec 139): runs the paper branch's scoring tools (extracted to score_tools) and adds the rank J.
usage: python overnight_score.py <run> [<run> ...]     e.g. v80kgAT1c
J = exchange error "all" / 700 MW + f error / 0.15 Hz + max(0, 440.8 - dip 2) / 3 kV + max(0, 454.0 - dip 3) / 3 kV (ranks only)."""
import os, re, subprocess, sys
T = r"C:\PSCAD_work\claude-main\score_tools\iberia_eq\pscad"


def run(tool, name):
    out = subprocess.run([sys.executable, os.path.join(T, tool + ".py"), name], cwd=T, capture_output=True, text=True).stdout
    hit = [x for x in out.splitlines() if x.startswith(name)]
    if not hit: raise RuntimeError(f"{tool} {name}: no line\n{out[-600:]}")
    return hit[0]


def score(name):
    f = run("fall_err", name).split(); c = run("curve_err", name); d = run("dip_measure", name); t = run("third_dip", name); s = run("fall_slope", name)
    ex = float(c.split()[1]); ferr = float(f[4])
    d2 = float(re.search(r"lowest\s+([\d.]+) kV", d)[1]); d3 = float(re.search(r"lowest\s+([\d.]+) kV", t)[1])
    v = [float(x) for x in re.search(r"at\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+\|", s).groups()]
    J = ex / 700 + ferr / 0.15 + max(0, 440.8 - d2) / 3 + max(0, 454.0 - d3) / 3
    return {"run": name, "exch": ex, "d2": d2, "d3": d3, "Vfall": float(f[2]), "t450_430": v[1] - v[0], "f": ferr, "J": J, "end": float(f[1])}


if __name__ == "__main__":
    os.environ.setdefault("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); os.environ.setdefault("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
    print("run            exch MW   dip2   dip3  V fall  450-430 s    f Hz     J  end")
    for n in sys.argv[1:]:
        try: o = score(n)
        except Exception as e: print(f"{n:14s} not scored: {str(e)[:200]}"); continue
        print(f"{o['run']:14s} {o['exch']:7.0f} {o['d2']:6.1f} {o['d3']:6.1f} {o['Vfall']:7.1f} {o['t450_430']:10.2f} {o['f']:7.2f} {o['J']:5.2f} {o['end']:4.0f}")
