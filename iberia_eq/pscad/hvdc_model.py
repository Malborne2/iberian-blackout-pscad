"""HVDC France (INELFE) power as the PSCAD model draws it, from a run record (S33 sec 20-21).

build_v2.py builds the HVDC as an exponential branch with alpha 0 at CAT:
    R = (400 kV)^2 / 1,000 MW x VF_CAT^2 / MHV,   VF_CAT = clamp(realpole_20ms(meter_Volts(V_CAT)), 0.5, 1.5)
so P = 1,000 MW x V^2 / VF^2 x MHV (constant 1,000 MW down to 0.5 pu, 4,000 x V^2 below; MHV blocks it at r 83.96).
V_CAT (pu of 400 kV) = sqrt(va^2 + vb^2 + vc^2) / 400 from the recorded phase voltages. The bus meter (freq-meas, Ts 20 ms) is
approximated by a 20 ms lag, so this is a reconstruction of the model's own law, not an assumed law.
Use this in every tool; never 1,000 x MHV (hides the low-voltage dips) or 1,000 x (V/V0)^2 (wrong law, S33 sec 20).
"""
import numpy as np


def hvdc_mw(t, c, vbase=400.0, p0=1000.0, tmeter=0.02, tpole=0.02, vmin=0.5, vmax=1.5):
    if not all(f"V_CAT[{k}]" in c for k in (1, 2, 3)) or "MHV" not in c:
        raise KeyError("record lacks V_CAT[1..3] or MHV: cannot reconstruct the HVDC power")
    vpu = np.sqrt(sum(np.asarray(c[f"V_CAT[{k}]"], float) ** 2 for k in (1, 2, 3))) / vbase
    dt = float(np.median(np.diff(t)))
    vm = vpu
    for T in (tmeter, tpole):
        a = dt / (T + dt); y = np.empty_like(vm); y[0] = vm[0]
        for j in range(1, len(vm)): y[j] = y[j - 1] + a * (vm[j] - y[j - 1])
        vm = y
    return p0 * vpu ** 2 / np.clip(vm, vmin, vmax) ** 2 * np.asarray(c["MHV"], float)
