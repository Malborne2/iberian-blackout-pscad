"""Pmec trims that bring the units of a stage-B record back to the dispatch of a reference stage-B record (RUNLOG sec 45).
Units keep the power their fixed start angles give in the network at release, so every line change shifts the dispatch.
usage: (PSCAD_RUNS set) python iberia_eq/pscad/trim_calc.py <run> <case folder> <ref run> <ref case folder>   prints P per unit [MW] and trim change [pu on Sbase]
Match key: output label + Sbase + P0 + V0 (SyncUnit numbers and call order differ between builds)."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
def units(run, case):
    B = os.path.join(case, "v2.gf81_x86"); fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(B, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in x.split(",")] for x in re.findall(r"CALL SyncUnitDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    od = list(dict.fromkeys(re.findall(r'Path="Main\(0\)\\(SyncUnit\(\d+\)):', open(os.path.join(B, "v2.map"), encoding="latin-1").read()))); assert len(cl) == len(od)
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; m = (r > 0) & (r < 1); o = {}
    for u, x in zip(od, cl): o[(float(x[1]), float(x[6]), x[8], x[9])] = (float((c[u + ":TMECH"][m] - c[u + ":DPGOV"][m]).mean()) * float(x[1]), float(c[u + ":POUT"][m].mean()) * float(x[1]))
    assert len(o) == len(cl); return o, float(c["PFR"][m].mean())
if __name__ == "__main__":
    a, fa = units(*sys.argv[1:3]); b, fb = units(*sys.argv[3:5]); s = 0; print(f"France {fa:.0f} -> reference {fb:.0f} MW")
    for k in b:
        d = b[k][0] - a[k][0]; s += d if k[0] < 40000 else 0; print(f"  S {k[0]:8.1f} P0 {k[1]:7.1f} V0 {k[2]:8s} mech {a[k][0]:8.0f} ref {b[k][0]:8.0f}  loading {a[k][0]/k[0]:6.2f}  trim {d/k[0]:+.4f}")
    print(f"  sum without CE {s:+.0f} MW")
