r"""What makes the Carmona low at r 61-64 (S36 sec 43, offline): 0.2 s means at given report times for several records.
Rows: line-to-line rms of every V_* bus (kV), France tie PFR / QFR, Moroccan tie M_ES / M_PT, the shunt and driver states (DR*, DS*, DRS), bus angles against France (50 Hz phasor),
and the sums of RES P and SyncUnit P/Q by group (Iberia / CE equivalents / Morocco, from Sbase and P0 of the build).
usage: python iberia_eq\pscad\dip_low_probe.py <rec:build> [<rec:build> ...] [--at 59.5,60.5,61,61.5,62,63,64] [--ref 60.5]
Bus rows are sorted by the change from --ref to the time of the Carmona minimum in the window, so the bus that falls most is first.
"""
import argparse, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("rb", nargs="+"); ap.add_argument("--at", default="59.5,60.5,61,61.5,62,63,64"); ap.add_argument("--ref", type=float, default=60.5)
A = ap.parse_args(); T = [float(x) for x in A.at.split(",")]
RUNS = os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs")
for rb in A.rb:
    rec = rb.split(":")[0]; t, c = load(os.path.join(RUNS, rec), "v2"); r = np.asarray(t) - 12
    def mean(x, q): k = (r > q - 0.2) & (r <= q); return float(np.mean(np.asarray(x)[:len(r)][k]))
    def rms(bus, q):                                                     # line-to-line rms over the 0.2 s window from the three phase channels (kV peak phase)
        ph = [k for k in c if re.fullmatch(r"(.*:)?%s\[[123]\]" % re.escape(bus), k)]; k_ = (r > q - 0.2) & (r <= q)
        return float(np.sqrt(np.mean([np.mean(np.asarray(c[p])[:len(r)][k_] ** 2) for p in ph])) * np.sqrt(3))
    buses = sorted({re.sub(r"\[\d\]$", "", k.split(":")[-1]) for k in c if re.fullmatch(r"V_\w+\[1\]", k.split(":")[-1])})
    car = {q: rms("V_CAR", q) for q in T}; tmin = min((q for q in T if q > A.ref), key=lambda q: car[q])
    rows = [(b, [rms(b, q) for q in T]) for b in buses]; rows.sort(key=lambda x: x[1][T.index(tmin)] - x[1][T.index(A.ref)] if A.ref in T else 0)
    print(f"== {rb}   (Carmona minimum of the window at r {tmin})"); print(f"{'r':22s}" + "".join(f"{q:8.1f}" for q in T))
    for b, v in rows: print(f"{b:22s}" + "".join(f"{x:8.1f}" for x in v))
    for n in ("PFR", "QFR", "M_ES", "M_PT", "DR1", "DR2", "DRS", "DS1", "DS2"):
        k = [x for x in c if x.split(":")[-1] == n]
        if k: print(f"{n:22s}" + "".join(f"{mean(c[k[0]], q):8.1f}" for q in T))
    for grp, pat in (("RES P sum", r"RES_Plant.*:P(OUT|S)?$"),):
        ks = [k for k in c if re.search(pat, k)]
        if ks: print(f"{grp + f' ({len(ks)})':22s}" + "".join(f"{sum(mean(c[k], q) for k in ks):8.2f}" for q in T))
    def ang(bus, q):                                                     # 50 Hz phasor angle of phase a over the 0.2 s window (deg); differences between buses cancel the drift
        k_ = (r > q - 0.2) & (r <= q); ph = [k for k in c if re.fullmatch(r"(.*:)?%s\[1\]" % re.escape(bus), k)][0]
        return float(np.angle(np.sum(np.asarray(c[ph])[:len(r)][k_] * np.exp(-2j * np.pi * 50 * np.asarray(t)[k_])), deg=True))
    for b in [x for x in buses if x not in ("V_FR",)]:
        if b in ("V_BAD", "V_CAR", "V_SCE", "V_MAD", "V_CAT", "V_MA", "V_PT_S", "V_N"):
            print(f"{'ang ' + b[2:] + '-FR':22s}" + "".join(f"{(ang(b, q) - ang('V_FR', q) + 180) % 360 - 180:8.2f}" for q in T))
    print()
