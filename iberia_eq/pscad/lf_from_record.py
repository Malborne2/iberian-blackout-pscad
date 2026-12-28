"""Corrected start angles from a stage A record (RUNLOG sec 60, agent claude-paper). The loads that PSCAD really has come from the measurement: unit power minus the line flows given by the measured bus voltages.
With these loads the angles are solved so that every unit runs at its design power (P0) before the release.
usage: python iberia_eq/pscad/lf_from_record.py <run folder with v2.infx, v2_*.out> <Main.f> --lf catsplit_lf_<old>.json [--es 1.26] [--cew 24] [--export 390] [--after <run folder of a run with t > 12 s>] [--out catsplit_lf_<new>.json]"""
import argparse, glob, json, os, re, warnings, numpy as np, pandapower as pp
from concurrent.futures import ThreadPoolExecutor
warnings.filterwarnings("ignore"); H = os.path.dirname(os.path.abspath(__file__)); ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("mainf"); ap.add_argument("--lf", required=True); ap.add_argument("--es", type=float, default=1.0); ap.add_argument("--cew", type=float, default=24)
ap.add_argument("--export", type=float, default=390); ap.add_argument("--after"); ap.add_argument("--dsum", type=float, default=0.0, help="load change to r 0 [MW] taken from another record"); ap.add_argument("--rec-es", type=float, help="line factor of the record, if it differs from --es (default: the same)"); ap.add_argument("--rec-cew", type=float, help="path of the record [ohm], if it differs from --cew"); ap.add_argument("--slack", default="CYL"); ap.add_argument("--out"); a = ap.parse_args(); L = json.load(open(os.path.join(H, a.lf)))
def load(d):
    t = open(d + "/v2.infx", encoding="latin1").read(); ch = {}
    for m in re.finditer(r'name="([^"]+)" index="(\d+)"[^>]*dim="(\d+)"', t):
        for j in range(int(m[3])): ch[m[1].replace("Main(0):", "").replace("Main(0)\\", "") + (f"[{j}]" if int(m[3]) > 1 else "")] = int(m[2]) + j - 1
    fs = sorted(glob.glob(d + "/v2_*.out"), key=lambda p: int(re.findall(r"_(\d+)\.out", p)[0]))
    def rd(f): q = [l.split() for l in open(f) if l.strip()][1:]; w = len(q[0]); return np.array([l for l in q if len(l) == w], float)
    with ThreadPoolExecutor(8) as ex: A = list(ex.map(rd, fs))
    n = min(len(x) for x in A); return A[0][:n, 0], np.hstack([x[:n, 1:] for x in A]), ch
f = re.sub(r"&\s*\n\s*&", "", open(a.mainf, encoding="latin1").read()); UN = [(k, [float(z) for z in g.replace(" ", "").split(",")[:12]]) for k in ("SyncUnit", "PumpUnit") for g in re.findall(rf"CALL {k}Dyn_Begin\(([^)]*)\)", f)]
net = pp.from_pickle(os.path.join(H, "catsplit_net_ls25.p")); nm = net.bus.name; B = [b for b in L if b in list(nm)] + ["CEW"]; B = [b for b in B if not b.endswith(" term") or b == "Morocco term"]; ix = {b: i for i, b in enumerate(B)}; n = len(B); Y = np.zeros((n, n), complex)
def br(p, q, z, c=0.0):
    i, j = ix[p], ix[q]; y = 1 / z; Y[i, i] += y + 1j * c / 2; Y[j, j] += y + 1j * c / 2; Y[i, j] -= y; Y[j, i] -= y
def ybus(es, cew):                                                       # one network for the record, one for the new case (RUNLOG sec 66)
    Y[:] = 0
    for _, l in net.line.iterrows():
        p, q = nm[l.from_bus], nm[l.to_bus]; z = (l.r_ohm_per_km + 1j * l.x_ohm_per_km) * l.length_km / l.parallel; k = es if not ({p, q} & {"MA", "MA-B", "BAD-TS", "WAN-TS", "FR"}) else 0.5 if l["name"] in ("CAT-FR", "FR-N") else 1.0
        br(p, q, z * k, 2 * np.pi * 50 * l.c_nf_per_km * 1e-9 * l.length_km * l.parallel)
    for _, t in net.trafo.iterrows():
        if nm[t.hv_bus] in ix and nm[t.lv_bus] in ix: zb = 160000 / t.sn_mva / t.parallel; r = t.vkr_percent / 100; br(nm[t.hv_bus], nm[t.lv_bus], (r + 1j * np.sqrt((t.vk_percent / 100) ** 2 - r * r)) * zb)
    br("FR", "CEW", cew * (.01 + 1j)); return Y.copy()
YN = ybus(a.es, a.cew); rc = a.rec_cew or a.cew; Y = ybus(a.rec_es or a.es, rc); CEa = -0.086362
def state(d, t0, t1):
    T, X, c = load(d); w = (T >= t0) & (T <= t1); r = np.exp(2j * np.pi / 3); V = np.zeros(n, complex)
    for b in B:
        k = b.replace("-", "_").replace(" ", "_")
        if f"V_{k}[0]" in c: V[ix[b]] = (sum(X[w, c[f"V_{k}[{j}]"]] * r ** j for j in range(3)) * 2 / 3 * np.exp(-2j * np.pi * 50 * T[w])).mean() * np.sqrt(1.5)
    V *= np.exp(1j * (np.radians(L["NW"]["va"]) - np.angle(V[ix["NW"]]))); V[ix["CEW"]] = 400 * np.exp(1j * CEa)
    P = np.zeros(n); U = []
    od = {k: [z[1] for z in sorted((c[q], q[:-5]) for q in c if q.startswith(k + "(") and q.endswith(":POUT"))] for k in ("SyncUnit", "PumpUnit")}; cnt = {"SyncUnit": 0, "PumpUnit": 0}
    for k, p in UN:
        s = od[k][cnt[k]]; cnt[k] += 1; q = [b for b in L if abs(np.radians(L[b]["va"]) - p[8]) < 2e-6]; pw = X[w, c[s + ":POUT"]].mean() * p[0]
        if not q: continue
        b = min((z for z in B if abs(L.get(z, dict(va=1e9))["va"] - L[q[0]]["va"]) < 1e-9), default=None); U.append((b, k, p[5], pw, p[11] * p[0])); P[ix[b]] += pw
    return V, P, U, X[w, c["PFR"]].mean()
def out(V): return (V * np.conj(Y @ V)).real
V, P, U, pf = state(a.run, 4.3, 4.86); no = [b for b in B if V[ix[b]] == 0]; print("buses without a channel:", no)
F = out(V); LD = P - F; fr = ix["FR"]; ex = -(V[ix["CEW"]] * np.conj((V[ix["CEW"]] - V[fr]) / (rc * (.01 + 1j)))).real
print(f"record before the release: export at FR {ex:.0f} MW (PFR channel {pf:.0f}); implied load at FR {LD[fr]:.0f} MW (should be 0)")
lfl = {b: net.load.p_mw[net.load.bus.map(nm) == b].sum() - net.sgen.p_mw[(net.sgen.bus.map(nm) == b) & ~net.sgen.name.str.match(r"E\d ")].sum() for b in B if b != "CEW"}
print("net load by bus [MW], record / load flow data:", "  ".join(f"{b} {LD[ix[b]]:.0f}/{lfl[b]:.0f}" for b in B if b != "CEW"))
dL = np.zeros(n)
if a.after:
    V2, P2, U2, pf2 = state(a.after, 12.0, 12.05) if a.after == a.run else state(a.after, 12.0, 13.0); dL = (P2 - out(V2)) - LD; print("unit power change to r 0 [MW]:", "  ".join(f"{b} {k[0]}{p0:.0f} {y[3] - pw:+.0f}" for (b, k, p0, pw, tr), y in zip(U, U2) if abs(y[3] - pw) > 4), f"| sum {(P2 - P).sum():+.0f}; line losses {np.delete(out(V), ix['CEW']).sum() - ex:.0f} -> {np.delete(out(V2), ix['CEW']).sum() - pf2:.0f}"); print("load change to r 0 [MW]:", "  ".join(f"{b} {dL[ix[b]]:+.0f}" for b in B if b != "CEW" and abs(dL[ix[b]]) > 15), f"| sum {np.delete(dL, ix['CEW']).sum():+.0f}, export {pf2:.0f}")
D = np.zeros(n); trim = 0.0
for b, k, p0, pw, tr in U: D[ix[b]] += p0; trim += tr
vm = np.abs(V); it = [i for i in range(n) if i != ix["CEW"]]; dl = dL[it].sum() + a.dsum; add = 0.0
for _ in range(8):                                                       # extra power at --slack so that the export is right at r 0 without any power trim that changes the bus total
    th = np.angle(V); tg = D - LD; tg[ix[a.slack]] += add
    for _ in range(30):
        Vx = vm * np.exp(1j * th); m = tg - (Vx * np.conj(YN @ Vx)).real; J = (1j * np.diag(Vx) @ np.conj(np.diag(YN @ Vx) - YN @ np.diag(Vx))).real; dx = np.linalg.solve(J[np.ix_(it, it)], m[it]); th[it] += dx
        if np.abs(dx).max() < 1e-9: break
    Vx = vm * np.exp(1j * th); e2 = -(Vx[ix["CEW"]] * np.conj((Vx[ix["CEW"]] - Vx[fr]) / (a.cew * (.01 + 1j)))).real; add += a.export - (e2 - dl)
dt = np.degrees(np.angle(Vx * np.conj(V))); print("bus: target, record MW, angle correction deg:", "  ".join(f"{b} {D[ix[b]] + (add if b == a.slack else 0):.0f} {P[ix[b]]:.0f} {dt[ix[b]]:+.2f}" for b in B if P[ix[b]] or D[ix[b]]))
print(f"export {e2:.0f} MW before the release, load change {-dl:+.0f} MW -> r 0 {e2 - dl:.0f} MW with {add:+.0f} MW more than design at {a.slack}; power trims already in this record {trim:+.0f} MW (it reaches about {pf + trim - dl:.0f} MW at r 0)")
print("units at", a.slack, [(k, p0, round(pw)) for b, k, p0, pw, tr in U if b == a.slack], "| Pmec trims must sum to 0 there")
Qx = (Vx * np.conj(YN @ Vx)).imag - (V * np.conj(Y @ V)).imag; print("change of reactive power, Mvar (> 15):", "  ".join(f"{b} {Qx[ix[b]]:+.0f}" for b in B if abs(Qx[ix[b]]) > 15))
if a.out:
    N = {}
    for b in L: j = next((z for z in B if z in L and abs(L[z]["va"] - L[b]["va"]) < 1e-9), b); N[b] = dict(vm=L[b]["vm"], va=L[b]["va"] + (float(dt[ix[j]]) if j in ix else 0.0))
    json.dump(N, open(os.path.join(H, a.out), "w", encoding="utf-8"), indent=1); print("written", a.out)
