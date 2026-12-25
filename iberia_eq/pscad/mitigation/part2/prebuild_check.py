r"""Rules 1 and 2 of the owner's checks (2026-12-25, via the paper session), BEFORE a Part II case is built. No solver time.
Rule 1: from the control's record, would the device start before the control's split? (P6aB never started: CAT stayed below 414.2 kV.)
Rule 2: continuous (proportional) reactors: Mvar per kV on any bus voltage signal must not exceed GMAX, the highest gain that passed the
        oscillation check (P2BK 4000: CAT, (534.4 + 178.1) Mvar / 4 kV = 178 Mvar/kV). P2sB had 1258 Mvar / 4 kV = 314 on PT_S.
How: each patch of the measure runs with --dry on a temporary copy of the control's built case (patches print their start levels and ratings);
the starts are compared with the control's zone voltages (line-to-line rms, 40 ms mean) between r 76.05 and the control's split.
  patch_auto_shunt  start a per VF signal, rating -> gain = sum(rating) / (b - a); started if the voltage exceeds a for 0.1 s
  patch_delay_apply DV_<zone> per zone (or --dv) and --delay: started if a zone with a rating stays above DV for --delay s
  patch_hvdc_q      start level printed by the patch (CAT); started if CAT exceeds it for 0.1 s
Other patches / keys (thresholds, statcom, ...): no rule-1 test (reported as "not checked").
usage: python prebuild_check.py --pat "<pat value with sizes filled in>" --control v68limD0K_0c --sep 81.88
Exit 0 = pass or not checked, 1 = refuse (reason printed).
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.normpath(os.path.join(H, "..", "..")); sys.path.insert(0, TOOLS); from legacy_out import load
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"); ROOT = os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work\claude-main"); GMAX = 180.0
VFZ = {"CAT": "CAT", "WAN": "WAN"}

def zone_v(rec, sep):
    t, c = load(os.path.join(RUNS, rec), "v2"); r = np.asarray(t) - 12.0; w = (r > 76.05) & (r < sep); dt = float(np.median(np.diff(r))); k = max(1, int(0.04 / dt))
    V = {}
    for z in {x[2:-3] for x in c if x.startswith("V_") and x.endswith("[1]")}:
        v = np.sqrt(sum(np.asarray(c[f"V_{z}[{i}]"], float) ** 2 for i in (1, 2, 3)) * 2 / 3) * np.sqrt(3) / np.sqrt(2); V[z] = np.convolve(v, np.ones(k) / k, "same")[w]
    return V, dt

def above(v, lev, dur, dt):                                      # longest run above lev [s]
    best = cur = 0
    for x in v > lev: cur = cur + 1 if x else 0; best = max(best, cur)
    return best * dt >= dur

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pat", required=True); ap.add_argument("--control", required=True); ap.add_argument("--sep", type=float, required=True); A = ap.parse_args()
    case = os.path.join(ROOT, A.control[:-1] if A.control.endswith("c") else A.control, "v2.pscx")
    V, dt = zone_v(A.control, A.sep); notes, refuse = [], []
    tmp = tempfile.mkdtemp(); px = os.path.join(tmp, "v2.pscx"); shutil.copy(case, px)
    try:
        for one in [x for x in A.pat.split(";") if x]:
            sc, ar = one.split(":", 1); args = [a_ for a_ in ar.split(",") if a_]
            o = subprocess.run([sys.executable, os.path.join(TOOLS, sc), "--pscx", px, "--dry"] + args, capture_output=True, text=True, cwd=TOOLS); out = o.stdout + o.stderr
            if sc == "patch_auto_shunt.py":
                G = {}
                for m in re.finditer(r"reactor\s+([\d.]+) Mvar\s+\(VF_(\w+): ([\d.]+) -> ([\d.]+) kV\)", out):
                    q, z, a, b = float(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4)); g = G.setdefault(z, [0.0, a, b]); g[0] += q
                if not G and "--pre=" in ar and "--v1" in ar: notes.append("auto_shunt: fixed band (--pre ''), no start test"); continue
                st = [z for z, (q, a, b) in G.items() if z in V and above(V[z], a, 0.1, dt)]
                gmax = max(((q / (b - a), z) for z, (q, a, b) in G.items()), default=(0, ""))
                notes.append(f"auto_shunt: {len(st)} of {len(G)} bus signals start before r {A.sep:g}; max gain {gmax[0]:.0f} Mvar/kV at {gmax[1]} (limit {GMAX:g})")
                if not st: refuse.append("rule 1: no reactor bus reaches its start level before the split")
                if gmax[0] > GMAX: refuse.append(f"rule 2: gain {gmax[0]:.0f} Mvar/kV at {gmax[1]} above {GMAX:g} (widen the band or lower the size)")
            elif sc == "patch_delay_apply.py":
                DV = {m.group(1): float(m.group(2)) for m in re.finditer(r"DV_(\w+) ([\d.]+) kV", out)}
                for m in re.finditer(r"DV_(\w+) set to ([\d.]+) pu", out): DV[m.group(1)] = float(m.group(2)) * 400
                dl = float(re.search(r"--delay=([\d.]+)", ar).group(1)) if re.search(r"--delay=([\d.]+)", ar) else 0.0
                if dl <= 0.0: refuse.append("delay 0: the timer fires without its input (P2Bd0K 4000, 2026-12-26); use a small delay such as 0.05 s"); continue
                bus = re.search(r"--bus=(\w+)", ar); zs = [VFZ.get(bus.group(1)[:3], bus.group(1)[:3])] if bus else list(DV)
                st = [z for z in zs if z in DV and z in V and above(V[z], DV[z], max(dl, 0.1), dt)]
                notes.append(f"delay_apply: zones {zs[:6]}..., delay {dl:g} s: {len(st)} start before r {A.sep:g}")
                if not st: refuse.append("rule 1: no zone stays above its threshold for the delay before the split")
            elif sc == "patch_hvdc_q.py":
                m = re.search(r"([\d.]+) -> ([\d.]+) kV", out)              # "VF_CAT: pre-r 76 max 412.2 kV, 414.2 -> 418.2 kV": start = 414.2
                if m and "CAT" in V:
                    lev = float(m.group(1)); ok = above(V["CAT"], lev, 0.1, dt); notes.append(f"hvdc_q: start {lev:.1f} kV at CAT, max {V['CAT'].max():.1f} kV before r {A.sep:g}: {'starts' if ok else 'never starts'}")
                    if not ok: refuse.append(f"rule 1: CAT never reaches the HVDC start level {lev:.1f} kV before the split")
                else: notes.append("hvdc_q: start level not found in the patch output (not checked)")
            else: notes.append(f"{sc}: no rule-1 test")
    finally: shutil.rmtree(tmp, ignore_errors=True)
    print("; ".join(notes)); print("REFUSE: " + "; ".join(refuse) if refuse else "PASS")
    sys.exit(1 if refuse else 0)

if __name__ == "__main__": main()
