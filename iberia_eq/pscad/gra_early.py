"""The early Granada trips of v101 / v102 K (paper 2026-12-30): trip time, voltage the relay saw, threshold."""
import numpy as np, xml.etree.ElementTree as ET, night_common as n
from legacy_out import load
for v in [int(x) for x in __import__('sys').argv[1:]] or (101, 102):
    run, build = f"v{v}kb1_first", f"v{v}k_first"
    t, c = load(f"{n.W}/v2_runs/{run}", "v2"); tr = np.asarray(c["T_R1_Granada"]); assert (tr > .5).any(); trip = float(np.asarray(t)[np.argmax(tr > .5)]) - 12
    r, u, trel = n.vdf(run, build, "394.44")
    vt = next(float(p["Vt1"]) for x in ET.parse(f"{n.W}/{build}/v2.pscx").getroot().iter("User") for p in [{q.get("name"): q.get("value") for q in x.iter("param")}] if (x.get("defn") or "").endswith("RES_Plant") and p.get("Sbase", "").startswith("394.44"))
    at = lambda s: float(np.interp(s, r, u))
    print(f"v{v}: Granada trip r {trip:.2f}; threshold {vt:.4f} pu = {vt*400:.1f} kV; relay voltage at trip {at(trip)*400:.1f} kV, peak in the 1 s before {u[(r > trip - 1) & (r <= trip)].max()*400:.1f} kV; mean r 0-1 {u[r < 1].mean()*400:.1f}, r 30-40 {u[(r > 30) & (r < 40)].mean()*400:.1f}, r {trip-5:.0f}-{trip:.0f} {u[(r > trip - 5) & (r < trip)].mean()*400:.1f} kV")
