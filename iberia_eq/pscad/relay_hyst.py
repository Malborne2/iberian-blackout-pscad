r"""Published overvoltage settings of the named plants, with relay hysteresis, on a recorded path (RUNLOG S34 sec 202).

usage: python iberia_eq\pscad\relay_hyst.py <stage-C run> --prefix <B2 run> [--trel 0.04]
[FR] p.150-171: 4b 435.6 kV / 1.5 s; 5a2 Sevilla 436.6 / 1.0; 5a3 Segovia 1.1 pu (132 kV side) / 0.5; 6a4 Caceres 440 / 1.5; 6a8 Malaga 439.56 / 1.0;
6b Cuenca 1.11 pu (444) / 1.2. p.157: a picked-up relay resets only below ~0.95 x pickup, so trip = first pickup + delay (dropout 5 % lower is never
reached here). Required pickup = report trip time - delay. Prints, per plant, the highest level before the required pickup, the level there, when the
model reaches the published value, and the offset (kV) the model path needs for a pickup at the required time."""
import argparse, os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--prefix", required=True); ap.add_argument("--trel", type=float, default=0.04); A = ap.parse_args()
SET = {"R3_Badajoz4b": (76.820, 435.6, 1.5), "R6_Sevilla": (77.780, 436.6, 1.0), "R5_Segovia": (77.940, 440.0, 0.5), "R8_Caceres": (78.410, 440.0, 1.5),
       "R10_Malaga": (78.846, 439.56, 1.0), "R11_Cuenca": (78.951, 444.0, 1.2),
       "R2_Badajoz4a": (76.443, None, 1.0), "R4_Badajoz5b1": (77.520, None, 1.0), "R7_BadajozTS3": (78.360, None, 1.0), "R9_Cadiz": (78.680, None, 1.0)}
def inst(run):
    bf = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    return {v.split(",")[2].strip()[2:]: i for i, v in zip(order, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S))}
I, P = inst(A.run), inst(A.prefix); rd = lambda n: load(os.path.join(os.environ["PSCAD_RUNS"], n), "v2"); t, c = rd(A.run); tp, cp = rd(A.prefix); r, rp = t - 12, tp - 12
print(f"{'plant':14s} trip   set kV  delay pickup | level@pickup  max before | model reaches set at  -> trip (err) | offset for exact pickup")
for n, (tr, sv, dl) in SET.items():
    m = (rp > 60) & (rp < r[0]); x = np.r_[rp[m], r]; a = np.r_[cp[P[n] + ":VDF"][m], c[I[n] + ":VDF"]]; f = np.empty_like(a); f[0] = a[0]; k = 0.001 / A.trel
    for j in range(1, len(a)): f[j] = f[j - 1] + (a[j] - f[j - 1]) * k
    f *= 400; pu = tr - dl; lv = float(np.interp(pu, x, f)); mx = float(f[x < pu - 0.05].max())
    if sv: z = np.flatnonzero(f >= sv); first = float(x[z[0]]) if len(z) else np.nan; txt = f"{first:7.2f} -> {first + dl:6.2f} ({first + dl - tr:+.2f})   | {f[x <= pu].max() - sv:+6.1f} kV"
    else: txt = "no published setting"
    print(f"{n:14s} {tr:.2f}  {sv or 0:6.1f}  {dl:.1f}  {pu:.2f}  |  {lv:6.1f}      {mx:6.1f}    | {txt}")
