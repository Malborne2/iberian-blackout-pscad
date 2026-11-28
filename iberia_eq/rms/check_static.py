r"""Static check of the RMS network (S30 sec 31): at the load-flow voltages, does the RMS network balance the load-flow
injections? Per bus: S_net = V conj(Y V) (lines, transformers, shunts, loads at the load-flow V, RES Cf, France source)
against unit P0 + jQ0 + RES (mw + j Kpf_lf mw, the load flow's Q/P) at that bus. Mismatch > 1 MW / Mvar is printed.

usage: python iberia_eq\rms\check_static.py C:\PSCAD_work\v4b [--no-cf]
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from case_v2 import load_case, SB
import pandapower as pp
C = load_case(sys.argv[1]); b = C["buses"]; n = len(b)
V = np.array([C["Vlf"][x] * np.exp(1j * np.radians(C["Alf"][x])) for x in b])
Y = C["Y"] + np.diag(C["shunt"])
for e in C["expl"]: Y[e["bus"], e["bus"]] += e["P"] * C["Vlf"][b[e["bus"]]] ** (e["al"] - 2) - 1j * e["Q"] * C["Vlf"][b[e["bus"]]] ** (e["be"] - 2)
if "--no-cf" in sys.argv:
    for r in C["res"]: Y[r["ib"], r["ib"]] -= r["ycf"]
yF = 1 / C["ZF"]; Y[C["ifr"], C["ifr"]] += yF
I = Y @ V; I[C["ifr"]] -= C["Ef"] * yF
Snet = V * np.conj(I) * SB                                     # injection the network needs at each bus
Sinj = np.zeros(n, complex)
for u in C["units"]: Sinj[u["ib"]] += u["P0"] + 1j * u["Q0"]
net = pp.from_pickle(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cal_s29", "base_vk3_net.p"))
qp = {}
for _, s_ in net.sgen.iterrows():
    if s_["name"].startswith("RES "): qp[s_["name"].split()[-1]] = s_.q_mvar / s_.p_mw
for r in C["res"]: Sinj[r["ib"]] += r["mw"] * (1 + 1j * qp.get(r["bus"], -0.135))
d = Snet - Sinj
print(f"sum mismatch P {d.real.sum():+.0f} MW, Q {d.imag.sum():+.0f} Mvar")
for i in range(n):
    if abs(d[i]) > 1.0: print(f"  {b[i]:13s} need {Snet[i].real:+8.1f} {Snet[i].imag:+8.1f}   have {Sinj[i].real:+8.1f} {Sinj[i].imag:+8.1f}   diff {d[i].real:+7.1f} {d[i].imag:+7.1f}")
