"""Single-plant phasor check of the grid-forming control in GFM_DESIGN.md, before it is built in PSCAD (P11).

usage: python -X utf8 iberia_eq/pscad/mitigation/gfm/gfm_bench_rms.py [--imax 1.1] [--no-virtual-power] [--no-pmax]
Plant: voltage source E at angle d behind a virtual impedance Zv, total-current limiter, 3 ms current loop; grid: Vg behind Zg (SCR, X/R 10).
Per unit of the plant rating. It cannot show switching, filter resonance, unbalance or the first milliseconds of the current: PSCAD bench does.
"""
import argparse, cmath, math
import concurrent.futures as cf
ap = argparse.ArgumentParser(); ap.add_argument("--imax", type=float, default=1.1); ap.add_argument("--no-virtual-power", action="store_true")
ap.add_argument("--no-pmax", action="store_true"); ap.add_argument("--p", type=float, default=0.9); ap.add_argument("--q", type=float, default=-0.15); A = ap.parse_args()
W0 = 2 * math.pi * 50; MP, TP = 0.02, 0.1; NQ, TQ = 0.05, 0.05; ZV = 0.06 + 0.30j; TC = 0.003; KPM, KIM = 0.01, 0.2     # droop 2 %, H = TP / (2 MP) = 2.5 s
def sim(c):
    name, scr, kind, x = c; dt = 1e-4; zg = (0.1 + 1j) / math.hypot(1, .1) / scr if scr else 0j
    v = 1.05 + 0j; i = ((A.p + 1j * A.q) / v).conjugate(); vg0 = v - zg * i; e = v + ZV * i; d, E0, w, qf, th, wi = cmath.phase(e), abs(e), 0.0, A.q, 0.0, 0.0
    zl = v / i if kind != "island" else v / (x * i); out = []; peak = 0.0
    for n in range(int(6 / dt)):
        t = n * dt; ev = t >= 1.0; vg, z = vg0, zg
        if ev:
            if kind == "jump": vg = vg0 * cmath.exp(1j * math.radians(x))
            elif kind == "dv": vg = vg0 * (1 + x)
            elif kind == "rocof": th += W0 * x / 50 * min(t - 1, 3.0 if x == -1 else 1.0) * dt; vg = vg0 * cmath.exp(1j * th)
            elif kind == "fault" and t < 1.15: vg = vg0 * x
            elif kind == "island": vg, z = 0j, zl
        v = vg + z * i; ref = (E0 + NQ * (A.q - qf)) * cmath.exp(1j * d); iu = (ref - v) / ZV
        k = min(1.0, A.imax / max(abs(iu), 1e-9)); i += (iu * k - i) * dt / TC
        s = v * (i if A.no_virtual_power else iu).conjugate(); sr = v * i.conjugate()                  # angle loop on the unlimited (virtual) power
        pset = min(A.p, A.p * abs(v) / 0.9)                                                          # power reference falls with the voltage below 0.9 pu
        w += (MP * (pset - s.real) - w) * dt / TP; 
        ex = 0.0 if A.no_pmax else pset - s.real; wi = max(-0.12, min(0.0, wi + KIM * ex * dt)); wt = w + wi + KPM * min(0.0, ex if wi < 0 else 0.0)   # power cap: no storage
        d += W0 * wt * dt; qf += (sr.imag - qf) * dt / TQ
        peak = max(peak, abs(i))
        if n % 10 == 0: out.append((t, abs(v), sr.real, sr.imag, abs(i), 50 * wt, (i * cmath.exp(-1j * cmath.phase(v))), k))
    end = [o for o in out if o[0] > 5.0]; pre = [o for o in out if 0.9 < o[0] < 1.0][-1]; r = lambda j: max(o[j] for o in end) - min(o[j] for o in end)
    ok = r(1) < .005 and r(2) < .01 and r(5) < .01 and end[-1][1] > .8 and end[-1][7] > .999
    q30 = next(o for o in out if o[0] >= 1.03); lim = sum(o[7] < .999 for o in out) / 1000
    return f"{'stable  ' if ok else 'UNSTABLE'} {name:26s} |i| max {peak:.2f}  limited {lim:4.2f} s  V {end[-1][1]:.3f}  P {end[-1][2]:.3f}  Q {end[-1][3]:+.3f}  df {end[-1][5]:+.2f} Hz  after 30 ms: dP {q30[2]-pre[2]:+.2f} dQ {q30[3]-pre[3]:+.2f}", ok
C = []
for scr in (20, 5, 3, 1.5):
    C += [(f"SCR {scr:g} jump {x:+d} deg", scr, "jump", x) for x in (-30, -10, 10, 30)] + [(f"SCR {scr:g} V {x:+.0%}", scr, "dv", x) for x in (-.1, .05, .1, .15)]
    C += [(f"SCR {scr:g} ROCOF {x:+d} Hz/s", scr, "rocof", x) for x in (-1, -2, 1)] + [(f"SCR {scr:g} fault {x:.1f} pu", scr, "fault", x) for x in (0, .3)]
C += [("island, load 0.8 of P", 5, "island", .8), ("island, load 1.0 of P", 5, "island", 1.0)]
if __name__ == "__main__":
    with cf.ProcessPoolExecutor(4) as ex: R = list(ex.map(sim, C, chunksize=4))
    print(f"Imax {A.imax}, P {A.p}, Q {A.q}, angle loop on {'delivered' if A.no_virtual_power else 'virtual'} power"); print("\n".join(l for l, _ in R)); print(sum(o for _, o in R), "of", len(R), "stable")
