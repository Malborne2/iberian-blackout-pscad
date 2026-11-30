r"""Regional 400 kV voltages of twin replays against every local voltage the report gives (S31 sec 53).

usage: python iberia_eq\rms\regional_fit.py <twin tag> ...       (reads sweep\cal_<tag>.npz; t0 12, tw 5)
Anchors (SOURCES §4, §5, §12.1): Fig 2-4 SCADA at 12:32:00; [CA] p.39 Olmedilla 413 -> 428 kV and Arroyo de San Serván
411 -> 424 kV in 57 s; [FR] p.122 Badajoz TS1 SCADA 434.0 kV at 12:33:10; Cáceres TS3 PMU 431.72 / 440.0 kV at
16.42 / 16.68; Table 3-3 voltages at trip (Badajoz 4a 435.0, Segovia 436.5, Sevilla 437.7, Cádiz 248.2/220x400,
Málaga 448.6, Cuenca 448.6). Model bus = the zone node of that substation. Prints the error (model - report) per anchor and
the rms error before 76 s and after.
"""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
A = [("BAD-TS", 57, 424.0, "San Serván 57 s"), ("BAD-TS", 70, 434.0, "Badajoz SCADA 70 s"), ("BAD-TS", 76.44, 435.0, "4a trip"),
     ("CAC", 76.42, 431.72, "Cáceres PMU 76.42"), ("CAC", 76.68, 440.0, "Cáceres PMU 76.68"), ("VAL", 57, 428.0, "Olmedilla 57 s"),
     ("VAL", 78.95, 448.6, "Cuenca trip"), ("WAN-TS", 77.78, 437.7, "Sevilla trip"), ("WAN-TS", 78.68, 248.2 / 220 * 400, "Cádiz trip"),
     ("GRA", 57.2, 417.9, "Granada trip"), ("GRA", 78.85, 448.6, "Málaga trip"), ("CYL", 77.37, 436.5, "Segovia trip")]
for tag in sys.argv[1:]:
    d = np.load(os.path.join(HERE, "sweep", f"cal_{tag}.npz"), allow_pickle=True); t = d["t"]; r = np.where(t < 27.2, (t - 12) * 5, 76 + (t - 27.2)); bl = list(d["buses"])
    e = [(rr, d["V"][np.argmin(abs(r - rr)), bl.index(b)] - ref, lab) for b, rr, ref, lab in A]
    pre = [x for rr, x, _ in e if rr < 76]; post = [x for rr, x, _ in e if rr >= 76]
    print(f"{tag:16s} rms pre-76 {np.sqrt(np.mean(np.square(pre))):5.1f} kV, post {np.sqrt(np.mean(np.square(post))):5.1f} kV | "
          + " ".join(f"{lab.split()[0][:7]}{rr:.0f}:{x:+.0f}" for rr, x, lab in e))
