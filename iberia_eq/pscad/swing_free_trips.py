"""Plant trips by the relays inside swing_free.py against the PSCAD record. usage: swing_free_trips.py <run>"""
import sys, numpy as np, swing_free as sf
D = sf.prep(sys.argv[1]); a = sf.simulate(D, {}, 81.4)["log"]; q = sf.simulate(D, {"relays": 1}, 81.4); b = q["log"]; nm = {z["name"]: z for z in D["R"]}
for n, z in nm.items(): print(f"{n:14s} Vt {z['Vt1']:.3f}/{z['Tt1']:.2f} {z['Vt2']}/{z['Tt2']} {z['Vt3']}/{z['Tt3']} sh {z['Share1']}/{z['Share2']}/{z['Share3']} N{z['Nsub']:.0f} Tf {z['Tforce'] if isinstance(z['Tforce'], float) else z['Tforce']} | record", [(x[0], x[2]) for x in a if x[1] == n], "| relays", [(x[0], x[2]) for x in b if x[1] == n])
o = q["o"]; print(sf.line("relays", sf.marks(o[:, 0], o[:, 1], {b: o[:, sf.COL.index(b)] for b in ("WAN", "MAD", "CAT", "N", "FR")}), o[:, 2], o[:, 0]))
