"""Reactive power that patch_macable.py takes from the south BEFORE the Morocco tie opens (RUNLOG sec 81, agent claude-paper). The block follows the relay timer BRKMAi, not the breaker BRKMA.
The load admittance step is read from the record: Q drawn = I x V is not recorded, so the timer is rebuilt from the frequency at the Moroccan bus (V_MA, one-cycle phasor slope) and checked against the breaker time.
usage: macable_check.py <run> ..."""
import os, sys, numpy as np; from legacy_out import load
a = np.exp(2j * np.pi / 3)
for run in sys.argv[1:]:
    t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); r = t - 12; dt = t[1] - t[0]; n = int(round(.02 / dt)); w = (r > 78.8) & (r < 81.2)
    z = (np.asarray(c["V_MA[1]"], float) + a * np.asarray(c["V_MA[2]"], float) + a * a * np.asarray(c["V_MA[3]"], float))[w] * np.exp(-2j * np.pi * 50 * t[w]); x = np.convolve(z, np.ones(n) / n, "same"); f = 50 + np.gradient(np.unwrap(np.angle(x)), dt) / (2 * np.pi); f = np.convolve(f, np.ones(n) / n, "same"); q = r[w]
    b = np.asarray(c["BRKMA"])[w] > .5; tb = q[b][0] if b.any() else np.nan; V = np.sqrt(sum(np.asarray(c[f"V_WAN[{i}]"], float) ** 2 for i in (1, 2, 3)))[w]
    print(f"{run}: breaker opens r {tb:.3f}; f at the Moroccan bus " + " ".join(f"{x_:.2f}:{np.interp(x_, q, f):.3f}" for x_ in np.arange(79.3, min(tb, 81) + .02, .05)))
    for k in sorted(k for k in c if "BRKMA" in k or "F_MA" in k): print("  channel", k)
