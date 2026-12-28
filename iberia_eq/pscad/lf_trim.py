"""Start state after a change of the line reactances (RUNLOG sec 56, agent claude-paper): shunt trim per zone and the power trim that keep the start voltages and give the wanted export to France.
usage: python iberia_eq/pscad/lf_trim.py <case folder> --es 1.26 --res 0.9 --export 390 --slack CYL --out catsplit_lf_v94.json
Voltage target of every bus: the solution with es = 1 (same powers). Units keep the reactive power of that solution; what is missing goes on the fixed shunts CSH_<zone> (patch_tsoq.py --dq). The unit at --slack takes the power trim. Uses base() / flow() of lf_fresh.py."""
import sys, json, os, runpy, argparse, numpy as np, pandapower as pp
ap = argparse.ArgumentParser(); ap.add_argument("case"); ap.add_argument("--es", type=float, default=1.26); ap.add_argument("--res", type=float, default=.9); ap.add_argument("--export", type=float, default=390); ap.add_argument("--slack", default="CYL"); ap.add_argument("--out"); a = ap.parse_args(); H = os.path.dirname(os.path.abspath(__file__))
import io, contextlib
def ns(es):
    sys.argv = ["lf_fresh.py", a.case, "--res", str(a.res), "--es", str(es)]
    with contextlib.redirect_stdout(io.StringIO()): return runpy.run_path(os.path.join(H, "lf_fresh.py"))
g1 = ns(1.0); V1 = {b: g1["A"][b]["vm"] for b in g1["A"]}; Q1 = {b: g1["Q"][b] for b in g1["UN"]}; g2 = ns(a.es); UN = g2["UN"]
dp = 0.0
for it in range(12):
    net, nm, ix = g2["base"]()
    for b in V1:
        if b in ("MA", "MA-B", "FR", "CEW", "CEE") and b not in UN: continue
        pp.create_gen(net, ix[b], p_mw=UN[b][0] + (dp if b == a.slack else 0) if b in UN else 0.0, vm_pu=V1[b], name=b)
    pp.runpp(net, calculate_voltage_angles=True, init="dc", max_iteration=60); ex = g2["flow"](net)
    if abs(ex - a.export) < 0.5: break
    dp += (a.export - ex) * 1.02
Q = dict(zip(net.gen.name, net.res_gen.q_mvar)); dq = {b: Q[b] - Q1.get(b, 0.0) for b in Q}; loss = lambda n: n.res_line.pl_mw.sum()
print(f"es {a.es}: export {ex:.0f} MW with {dp:+.0f} MW at {a.slack}; line losses {loss(g1['net']):.0f} -> {loss(net):.0f} MW; FR {400*V1['FR']:.1f} -> {400*net.res_bus.vm_pu[ix['FR']]:.1f} kV")
print("shunt trim [Mvar at the bus voltage]:", " ".join(f"{b}={q:+.0f}" for b, q in dq.items()), f"| sum {sum(dq.values()):+.0f}"); print("--dq " + ",".join(f"{b}={q / V1[b] ** 2:.0f}" for b, q in dq.items() if abs(q) >= 5))
A = {nm[i]: dict(vm=float(net.res_bus.vm_pu[i]), va=float(net.res_bus.va_degree[i])) for i in nm.index}; print("angles [deg] es 1 -> new:", " ".join(f"{b} {g1['A'][b]['va']:.0f}->{A[b]['va']:.0f}" for b in V1))
l = net.res_line.loading_percent.index; T = sorted(((nm[net.line.from_bus[i]] if net.line.from_bus[i] in nm else "CE") + "-" + (nm[net.line.to_bus[i]] if net.line.to_bus[i] in nm else "CE"), g1["net"].res_line.p_from_mw[i], net.res_line.p_from_mw[i]) for i in net.line.index if i in g1["net"].line.index)
print("flows es 1 -> new, changes > 60 MW:", " ".join(f"{n} {x:.0f}->{y:.0f}" for n, x, y in T if abs(x - y) > 60))
if a.out: json.dump({b: A[b] for b in g2["old"]}, open(os.path.join(H, a.out), "w", encoding="utf-8"), indent=1); print("written", a.out)
