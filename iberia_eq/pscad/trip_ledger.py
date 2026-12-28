"""Trip ledger of a PSCAD record (RUNLOG sec 112, agent claude-paper): what is lost when, in MW and Mvar, and what the voltage sources do in the final fall.
usage: trip_ledger.py <stage-C run> [--at r ...]        env PSCAD_RUNS, PSCAD_CASES
A  every unit / plant with its trip times: own relay (TRIP), area stage (STGSH), turbine trip (TMECH to 0), breaker (P and Q to 0)
B  cumulative loss since r 76.3: order lost by relay (named, area), by the timed factor RF_S / RF_N, real RES P and Q (channels), turbine power lost, load shed (M_ES)
C  reactive power (Mvar, + = delivered to the grid) of synchronous units, RES in service, tripped RES filters, pumps, France; voltage (rms) and frequency"""
import argparse, os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from legacy_out import load
import res_loss
from swing_free import UBUS, v80lab
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--at", type=float, nargs="+", default=[77.5, 78.5, 79, 79.5, 80, 80.5, 81, 81.5, 82, 82.5, 83, 83.5, 84, 84.5, 85]); a = ap.parse_args()
R = os.environ["PSCAD_RUNS"]; os.environ["PSCAD_RUNROOT"] = os.environ["PSCAD_CASES"]; bld = res_loss.build_of(a.run); t, c = load(os.path.join(R, a.run), "v2"); r = np.asarray(t, float) - 12; T = [x for x in a.at if x < r[-1]]
n = max(1, int(round(.06 / np.median(np.diff(r))))); K = np.ones(n) / n; ch = lambda k: np.asarray(c[k], float); sm = lambda x: np.convolve(np.pad(x, (n // 2, n - 1 - n // 2), mode="edge"), K, "valid"); at = lambda x: np.interp(T, r, x); row = lambda s, x, f="{:7.0f}": print(f"  {s:34s}" + "".join(f.format(v) for v in at(x)))
F = re.sub(r"&\s*\n\s*&", "", open(os.path.join(os.environ["PSCAD_CASES"], bld, "v2.gf81_x86", "Main.f"), encoding="latin-1").read()); cl = lambda d: [[v.strip() for v in q.split(",")] for q in re.findall(rf"CALL {d}\((.*?)\)\s*\n", F, flags=re.S)]
ci = {}
for q in re.finditer(r'name="[^"]*?((?:SyncUnit|PumpUnit)\(\d+\))[^"]*"[^>]*?index="(\d+)"', open(os.path.join(R, a.run, "v2.infx"), encoding="latin-1").read()): ci[q[1]] = min(int(q[2]), ci.get(q[1], 10 ** 9))
od = lambda d: sorted((u for u in ci if u.startswith(d + "(")), key=ci.get); k0 = int(np.searchsorted(r, 76.3)); jumps = lambda x, h: [round(float(r[i]), 2) for i in np.flatnonzero(np.abs(np.diff(x)) > h) if r[i] > 76.3]
def first(m): i = np.flatnonzero(m & (r > 76.3)); return f"{r[i[0]]:.2f}" if len(i) else "-"
print(f"{a.run} (build {bld})\nA. units"); SQ = {}; tm = np.zeros(len(r)); qs = np.zeros(len(r)); ps = np.zeros(len(r)); qp = np.zeros(len(r))
for u, v in list(zip(od("SyncUnit"), v80lab(cl("SyncUnitDyn")))) + list(zip(od("PumpUnit"), cl("PumpUnitDyn"))):
    S = float(v[1]); P, Q, M = sm(ch(u + ":POUT")) * S, sm(ch(u + ":QOUT")) * S, ch(u + ":TMECH") * S; pump = u[0] == "P"; b = UBUS.get(v[0], v[0]) if not pump else "pump " + v[6]
    if v[0] in ("RT_17", "RT_18", "RT_9"): continue
    print(f"  {b:24s} S {S:6.0f}  P {P[k0]:6.0f} MW  Q {Q[k0]:6.0f} | turbine off r {first(np.abs(M) < .2 * abs(M[k0])):>5s} | breaker open r {first((np.abs(P) < 3) & (np.abs(Q) < 3)):>5s} | Q at " + " ".join(f"{x:g}:{y:.0f}" for x, y in zip(T, at(Q)) if x >= 81.5))
    if pump: qp += Q
    else: tm += M[k0] - M; qs += Q; ps += P
rl = {"named": np.zeros(len(r)), "area": np.zeros(len(r))}; tf = np.zeros(len(r)); pr = np.zeros(len(r)); qr = np.zeros(len(r)); qf = np.zeros(len(r)); Fq = {}
for h, nm, S in res_loss.instances(bld):
    P = sm(ch(h + ":VD") * ch(h + ":ID") + ch(h + ":VQ") * ch(h + ":IQ")) * S; Q = -sm(ch(h + ":VQ") * ch(h + ":ID") - ch(h + ":VD") * ch(h + ":IQ")) * S; area = nm.startswith("A"); g = ch("RF_S") if re.search("BAD|WAN|CAC|SCE|GRA|VAL|SE_|PTS|CYL|ARA", nm) and area else np.ones(len(r)); TR = ch(h + ":TRIP") > .5; sh = ch(h + ":STGSH")
    p0 = P[k0]; x = (sh[k0] - sh) / sh[k0] if area else TR * 1.; rl["area" if area else "named"] += p0 * x; tf += p0 * (1 - x) * np.clip(1 - g / g[k0], 0, 1); pr += P; Fq[nm] = Q; out = TR | (sh <= .001); qf += np.where(out, Q, 0); qr += np.where(out, 0, Q)
print("B. cumulative since r 76.3 (MW)\n  " + " " * 34 + "".join(f"{x:7.1f}" for x in T))
row("named plants, own relay", rl["named"]); row("area plants, own relay", rl["area"]); row("timed factor on plants still in", tf); row("sum of the three", rl["named"] + rl["area"] + tf); row("RES P really lost (channels)", pr[k0] - pr); row("turbine power lost (sync)", tm); row("M_ES (load factor Spain)", ch("M_ES"), "{:7.2f}")
row("RES absorption lost (Mvar)", (qr + qf) - (qr + qf)[k0]); print("C. Mvar (+ = delivered)"); row("synchronous units", qs); row("RES, plants not fully out", qr); row("RES, plants fully out (filters)", qf); row("RES total", qr + qf); row("pumps", qp); row("France tie, QFR (channel sign)", sm(ch("QFR")))
v = lambda b: np.sqrt(sm(sum(ch(f"V_{b}[{i}]") ** 2 for i in (1, 2, 3)))); [row(f"V {b} kV", v(b)) for b in ("CAR", "MAD", "CAT")]
