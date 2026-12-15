r"""S34c sec 92 (claude-main): is EFD0ch the exciter output (Efd) or the field current in Efd units (Ifd = Xad ifd)?
Short-horizon open-loop test on a record: from many start times, run the AC1C (KA scaled) on the recorded inputs (VREFO, VIT,
P, Q) for H s, then (hyp I) compare its Efd with EFD0ch, or (hyp F) pass it through the d-axis flux (Td0' dE'q/dt = Efd - Ifd,
Ifd = E'q + (Xd - X'd) Id_rec) and compare Ifd with EFD0ch. The start state: steady exciter at Efd0 = EFD0ch (both hyps).
usage: python iberia_eq/pscad/exc_efd_test.py <run> <build> [--h 0.4]
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import exc_chain as X
from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("build"); ap.add_argument("--h", type=float, default=0.4); A = ap.parse_args()
t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), A.run), "v2"); r = t - 12
UP = X.unit_params(os.path.join(os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"), A.build))
for u, P in UP.items():
    if P["P0"] not in (320.0, 330.0, 600.0, 570.0, 290.0, 660.0): continue
    S = X.record_signals(c, u, P, t); res = {}
    for hyp in ("I", "F"):
        for ks in (1.0, 0.5, 0.25, 0.125):
            errs = []
            for t0 in np.arange(76.5, 79.3, 0.2):
                k0 = int(np.searchsorted(r, t0)); H = int(A.h / 1e-3)
                ifd0 = S["efd"][k0] if hyp == "F" else S["ifd"][k0]
                ex = X.Exciter(P, ka=P["KA"] * ks); ex.init(S["vref"][k0], S["vc"][k0], ifd0, S["efd"][k0])
                ep = S["efd"][k0] - (P["XmD"] - P["XmD1"]) * S["id"][k0]      # hyp F: E'q from Ifd0 = EFD0ch
                for k in range(k0 + 1, k0 + H):
                    dt = t[k] - t[k - 1]; ifd = ep + (P["XmD"] - P["XmD1"]) * S["id"][k] if hyp == "F" else S["ifd"][k]
                    efd = ex.step(S["vref"][k], S["vc"][k], ifd, dt)
                    if hyp == "F": ep += dt * (efd - ifd) / X.TD0P
                out = (ep + (P["XmD"] - P["XmD1"]) * S["id"][k0 + H - 1]) if hyp == "F" else efd
                errs.append(out - S["efd"][k0 + H - 1])
            res[(hyp, ks)] = np.sqrt(np.mean(np.square(errs)))
    print(f"{X.NAME[P['P0']]:3s} " + "  ".join(f"{h}{k:g}:{v:.3f}" for (h, k), v in res.items()))
