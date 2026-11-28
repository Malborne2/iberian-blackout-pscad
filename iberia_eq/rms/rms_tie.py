r"""France tie step tests of S30 sec 27, repeated in the RMS model (S30 sec 32).

usage: python iberia_eq\rms\rms_tie.py [--cases v3r_a v3z14] [--tstep 20] [--tend 26] [--set k=v ...] [--tag name]
Per case (built PSCAD case folder under C:\PSCAD_work), two runs from a cold start, the step at --tstep:
  export: HVDC block (1,000 MW) at ts; 0.15 s later the four 49.5 Hz stages: pumps M1 + M2, Portuguese pump M6,
          Portuguese DSO -575 MW (sec 27: net Iberian surplus ~2.9 GW);
  import: RES drivers RF_N 1 -> 0.45, RF_S 1 -> 0.89 at ts (1,442 + 1,424 MW = 2.87 GW generation loss).
Reported per run: tie P before the step (1 s mean), peak export / import, time of slip (mean unit f off 50 by > 0.5 Hz or
unit spread > 1 Hz, check_tie.py rule), swing frequency of the tie P after the step (FFT of 0.5-5 s), minimum mean f.
PSCAD values for comparison (RUNLOG S30 sec 27; outputs deleted): export 20 ohm peak 3,250 MW, slip from 1.7 s;
14 ohm peak 3,600 MW, slip from 2.05 s; import 20 ohm peak 4,000 MW, no slip, swing 0.30 Hz; 14 ohm 4,340 MW, 0.36 Hz;
f dips to ~49.7 Hz. Figure figs/rms_tie_<tag>.png, text appended to iberia_eq/rms/rms_tie.txt.
"""
import argparse, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from rms_sim import Sim

PSCAD = {("v3r_a", "export"): "peak 3250 MW, slip 1.7 s", ("v3z14", "export"): "peak 3600 MW, slip 2.05 s",
         ("v3r_a", "import"): "peak -4000 MW, no slip, 0.30 Hz", ("v3z14", "import"): "peak -4340 MW, no slip, 0.36 Hz"}


def tests(ts):
    return {"export": [(ts, "hvdc", "off", None), (ts + 0.15, "trip", "M1", None), (ts + 0.15, "trip", "M2", None),
                       (ts + 0.15, "trip", "M6", None), (ts + 0.15, "load", "PT", 575.0)],
            "import": [(ts, "resfac", "N", 0.45), (ts, "resfac", "S", 0.89)]}


def swingf(t, y):
    dt = np.median(np.diff(t)); y = y - y.mean(); n = 2 ** 15
    F = np.fft.rfftfreq(n, dt); A = np.abs(np.fft.rfft(y * np.hanning(len(y)), n)); m = (F > 0.1) & (F < 1.5)
    return F[m][np.argmax(A[m])]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--cases", nargs="+", default=["v3r_a", "v3z14"])
    ap.add_argument("--tstep", type=float, default=20.0); ap.add_argument("--tend", type=float, default=26.0)
    ap.add_argument("--set", nargs="*", default=[]); ap.add_argument("--tag", default="s27")
    a = ap.parse_args(); over = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.set}
    fig, ax = plt.subplots(2, 2, figsize=(13, 8), sharex=True); lines = []
    for j, (kind, evs) in enumerate(tests(a.tstep).items()):
        for case in a.cases:
            C = load_case(os.path.join(r"C:\PSCAD_work", case)); sm = Sim(C, 0.001, over); sm.events = evs
            o = sm.run(a.tend); t = o["t"]; ts = a.tstep
            mo = np.array([u["kind"] == "unit" for u in C["units"]]); W = o["w"][:, mo] * 50
            fm, sp = W.mean(1), W.max(1) - W.min(1); P = o["Ptie"]
            pre = P[(t >= ts - 1) & (t < ts)].mean(); post = t >= ts
            slip = t[post][(sp[post] > 1.0) | (np.abs(fm[post] - 50) > 0.5)]
            pre_slip = post & (t < (slip[0] if len(slip) else np.inf))          # peak before the slip (sec 27 quotes that)
            pk = P[pre_slip].max() if kind == "export" else P[pre_slip].min()
            ws = (t >= ts + 0.5) & (t <= min(ts + 5, t[-1])); f_sw = swingf(t[ws], P[ws]) if not len(slip) else np.nan
            line = (f"{case:6s} {kind:6s}: tie before {pre:+6.0f} MW; peak {pk:+6.0f} MW at {t[pre_slip][np.argmax(P[pre_slip] if kind == 'export' else -P[pre_slip])] - ts:.2f} s; "
                    f"{'SLIP at %.2f s' % (slip[0] - ts) if len(slip) else 'no slip'}; swing {f_sw:.2f} Hz; min mean f {fm[post].min():.3f}, max {fm[post].max():.3f} Hz"
                    f"   | PSCAD: {PSCAD.get((case, kind), '-')}")
            print(line); lines.append(line)
            ax[0, j].plot(t - ts, P, label=f"RMS {case}"); ax[1, j].plot(t - ts, fm, label=f"RMS {case}")
        ax[0, j].set_title(f"{kind} step (S30 sec 27 test)"); ax[0, j].set_ylabel("tie P Iberia -> France [MW]")
        ax[1, j].set_ylabel("mean unit f [Hz]"); ax[1, j].set_xlabel("t - step [s]"); ax[1, j].set_ylim(49.4, 50.8)
    for x_ in ax.flat: x_.grid(alpha=.3); x_.axvline(0, c="grey", ls=":"); x_.legend(fontsize=8)
    ax[0, 0].axhline(3250, c="k", ls="--", lw=.8); ax[0, 0].text(-1.8, 3300, "PSCAD 20 ohm peak 3,250 (slip 1.7 s)", fontsize=8)
    ax[0, 1].axhline(-4000, c="k", ls="--", lw=.8); ax[0, 1].text(-1.8, -3900, "PSCAD 20 ohm peak -4,000 (holds)", fontsize=8)
    fig.tight_layout(); fp = os.path.join(HERE, "..", "pscad", "figs", f"rms_tie_{a.tag}.png"); fig.savefig(fp, dpi=110); print(fp)
    open(os.path.join(HERE, "rms_tie.txt"), "a", encoding="utf-8").write(f"== {a.tag} {over}\n" + "\n".join(lines) + "\n")
